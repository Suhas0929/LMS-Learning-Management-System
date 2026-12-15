import json
from typing import Any, Dict, List
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS
from .consumers import broadcast_room_event, push_notification
from .gamification import award_xp_once, check_and_grant_achievements, record_qualifying_activity
from .ml_engine import compute_skill_profile_and_gaps, recommend_courses_ml
from .sandbox_runner import execute_sandboxed_code, run_test_cases
from .security_utils import sanitize_http_url, sanitize_plain_text
from .tasks import dispatch_task, task_recompute_student_skills

DEFAULT_LANGUAGE_TEMPLATES = {
    "python": "# Python 3 Isolated Sandbox\nname = input().strip() if False else 'LMS Learner'\nprint(f'Hello, {name}!')\n",
    "javascript": "// Node.js Isolated Sandbox\nconst nums = [1, 2, 3, 4];\nconsole.log('Sum:', nums.reduce((a, b) => a + b, 0));\n",
    "java": "public class Main {\n  public static void main(String[] args) {\n    System.out.println(\"Hello from Java Sandbox!\");\n  }\n}\n",
    "c": "#include <stdio.h>\nint main() {\n  printf(\"Hello from C Sandbox!\\n\");\n  return 0;\n}\n",
    "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n  cout << \"Hello from C++ Sandbox!\" << endl;\n  return 0;\n}\n",
    "sql": "-- Read-only Oracle SQL Sandbox\nSELECT COURSE_ID, TITLE, DIFFICULTY, XP_REWARD\nFROM LMS_COURSES\nORDER BY COURSE_ID;\n",
    "html": "<div class=\"hero\">\n  <h2>LMS Live Preview</h2>\n  <p>Edit HTML & CSS on the left and view live rendered output.</p>\n</div>\n",
    "css": "body { font-family: system-ui, sans-serif; padding: 16px; background: #eff6ff; }\n.hero { padding: 16px; border-radius: 12px; background: #2563eb; color: #fff; }\n",
}

INTERVIEW_QUESTION_BANK: List[Dict[str, Any]] = [
    {
        "id": "iv1", "topic": "Python", "difficulty": "BEGINNER", "type": "WRITTEN",
        "prompt": "Explain the difference between a Python list, tuple, and set, and when to choose each.",
        "keywords": ["mutable", "immutable", "hash", "o(1)", "unique", "ordered", "lookup"],
        "criteria": "Mention mutability (list vs tuple), uniqueness/O(1) hash lookup (set), and practical use-cases.",
    },
    {
        "id": "iv2", "topic": "SQL", "difficulty": "BEGINNER", "type": "WRITTEN",
        "prompt": "What is the difference between INNER JOIN and LEFT JOIN in Oracle SQL, and why use bind variables?",
        "keywords": ["matching", "null", "unmatched", "injection", "execution plan", "bind"],
        "criteria": "Explain matching rows vs preserving left-table rows with NULLs, plus SQL injection protection & plan sharing.",
    },
    {
        "id": "iv3", "topic": "Java", "difficulty": "INTERMEDIATE", "type": "WRITTEN",
        "prompt": "Compare String, StringBuilder, and StringBuffer in Java regarding immutability and thread safety.",
        "keywords": ["immutable", "mutable", "synchronized", "thread", "performance", "concat"],
        "criteria": "Clarify String immutability vs mutable builders and StringBuffer synchronization overhead.",
    },
    {
        "id": "iv4", "topic": "Aptitude", "difficulty": "BEGINNER", "type": "WRITTEN",
        "prompt": "An API handles 120 requests/sec on average, and a database index speeds up queries by 4x (from 40ms to 10ms). What is the percentage reduction in query latency?",
        "keywords": ["75", "30ms", "reduction", "latency"],
        "criteria": "Correct calculation: (40 - 10) / 40 = 75% latency reduction.",
    },
    {
        "id": "iv5", "topic": "Python", "difficulty": "INTERMEDIATE", "type": "CODING",
        "language": "python",
        "prompt": "Write a Python program that reads space-separated integers and prints the count of unique even numbers.",
        "stdin": "2 4 2 6 7 8 4",
        "expected": "4",
        "starter": "nums = list(map(int, input().split()))\n# Print count of unique even numbers\n",
        "criteria": "Correctly filters even integers, deduplicates with a set, and prints count.",
    },
    {
        "id": "iv6", "topic": "Data Structures", "difficulty": "ADVANCED", "type": "CODING",
        "language": "python",
        "prompt": "Write a Python program to read a string and print YES if it is a palindrome (ignoring case), else NO.",
        "stdin": "RaceCar",
        "expected": "YES",
        "starter": "s = input().strip().lower()\nprint('YES' if s == s[::-1] else 'NO')\n",
        "criteria": "Normalize case and check symmetry in O(n) time.",
    },
    {
        "id": "iv7", "topic": "System Design", "difficulty": "ADVANCED", "type": "WRITTEN",
        "prompt": "Design a rate limiter and background notification pipeline for an LMS using Django, Redis, and Celery.",
        "keywords": ["token bucket", "sliding window", "redis", "celery", "async", "websocket", "429"],
        "criteria": "Cover Redis atomic counters/windowing, 429 responses, Celery worker offloading, and WebSocket delivery.",
    },
    {
        "id": "iv8", "topic": "SQL", "difficulty": "ADVANCED", "type": "WRITTEN",
        "prompt": "How do you diagnose a slow Oracle query joining 3 tables, and how do composite indexes help?",
        "keywords": ["explain plan", "index", "full table scan", "selectivity", "leading column", "bind"],
        "criteria": "Mention execution plans, avoiding full table scans, index column order, and cardinality.",
    },
]


class PlaygroundWorkspaceView(APIView):
    """List Coding Playground problems, starter templates, and student practice history."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        course_id = request.query_params.get("course_id")
        difficulty = request.query_params.get("difficulty")

        where = ["p.IS_PUBLISHED = 1"]
        binds: Dict[str, Any] = {"usr_id": uid}
        if course_id:
            where.append("p.COURSE_ID = :cid")
            binds["cid"] = int(course_id)
        if difficulty:
            where.append("UPPER(p.DIFFICULTY) = UPPER(:diff)")
            binds["diff"] = difficulty.strip()

        problems = oracle_db.query(
            f"""
            SELECT p.PROBLEM_ID, p.COURSE_ID, p.LESSON_ID, p.TITLE, p.SLUG, p.DIFFICULTY,
                   p.CATEGORY, p.DESCRIPTION, p.CONSTRAINTS_TEXT, p.STARTER_CODE_JSON,
                   p.TEST_CASES_JSON, p.XP_REWARD, c.TITLE AS COURSE_TITLE,
                   (SELECT MAX(CASE WHEN s.TOTAL_CASES > 0 AND s.PASSED_CASES = s.TOTAL_CASES THEN 1 ELSE 0 END)
                    FROM LMS_PLAYGROUND_SUBS s
                    WHERE s.PROBLEM_ID = p.PROBLEM_ID AND s.USER_ID = :usr_id AND s.IS_SUBMITTED = 1) AS IS_SOLVED
            FROM LMS_CODE_PROBLEMS p
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = p.COURSE_ID
            WHERE {' AND '.join(where)}
            ORDER BY p.PROBLEM_ID ASC
            """,
            binds,
        )
        for pb in problems:
            try:
                pb["starter_code"] = json.loads(pb.get("starter_code_json") or "{}")
            except Exception:
                pb["starter_code"] = {}
            try:
                pb["test_cases"] = json.loads(pb.get("test_cases_json") or "[]")
            except Exception:
                pb["test_cases"] = []
            pb.pop("starter_code_json", None)
            pb.pop("test_cases_json", None)

        history = oracle_db.query(
            """
            SELECT SUB_ID, PROBLEM_ID, TITLE, LANGUAGE, CODE_TEXT, STDOUT_TEXT, STDERR_TEXT,
                   PASSED_CASES, TOTAL_CASES, IS_SUBMITTED, STATUS, CREATED_AT
            FROM (
                SELECT s.SUB_ID, s.PROBLEM_ID, NVL(p.TITLE, NVL(s.TITLE, 'Freeform Snippet')) AS TITLE,
                       s.LANGUAGE, s.CODE_TEXT, s.STDOUT_TEXT, s.STDERR_TEXT,
                       s.PASSED_CASES, s.TOTAL_CASES, s.IS_SUBMITTED, s.STATUS, s.CREATED_AT
                FROM LMS_PLAYGROUND_SUBS s
                LEFT JOIN LMS_CODE_PROBLEMS p ON p.PROBLEM_ID = s.PROBLEM_ID
                WHERE s.USER_ID = :usr_id
                ORDER BY s.CREATED_AT DESC
            ) WHERE ROWNUM <= 20
            """,
            {"usr_id": uid},
        )
        return Response(
            {
                "problems": problems,
                "history": history,
                "templates": DEFAULT_LANGUAGE_TEMPLATES,
                "supported_languages": list(DEFAULT_LANGUAGE_TEMPLATES.keys()),
            }
        )


class PlaygroundRunView(APIView):
    """Run, Save, or Submit multi-language code against isolated sandbox & automated tests."""

    permission_classes = [IsAuthenticatedLMS]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "sandbox"

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        action = str(d.get("action", "run")).lower()  # run | save | submit
        language = str(d.get("language", "python")).strip().lower()
        code = str(d.get("code", ""))
        custom_input = str(d.get("custom_input", ""))
        problem_id = d.get("problem_id")
        title = str(d.get("title", "Playground Snippet")).strip()[:180]

        if not code.strip():
            return Response({"error": "Code editor cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)

        problem = None
        test_cases = []
        if problem_id:
            problem = oracle_db.query_one(
                "SELECT PROBLEM_ID, TITLE, XP_REWARD, TEST_CASES_JSON FROM LMS_CODE_PROBLEMS WHERE PROBLEM_ID = :pid",
                {"pid": int(problem_id)},
            )
            if problem and problem.get("test_cases_json"):
                try:
                    test_cases = json.loads(problem["test_cases_json"])
                except Exception:
                    test_cases = []

        stdout = ""
        stderr = ""
        case_results = []
        passed_cases = 0
        total_cases = 0
        exec_mode = "saved"
        status_label = "SAVED"
        xp_gained = 0
        streak = None

        if action == "run":
            res = execute_sandboxed_code(language, code, stdin_data=custom_input)
            stdout = res.get("stdout", "")
            stderr = res.get("stderr", "")
            exec_mode = res.get("mode", "")
            status_label = "ERROR" if stderr else "RAN"
        elif action == "submit":
            if test_cases and language in ("python", "javascript", "java", "c", "cpp"):
                graded = run_test_cases(language, code, test_cases)
                passed_cases = graded["passed"]
                total_cases = graded["total"]
                case_results = graded["results"]
                all_passed = passed_cases == total_cases and total_cases > 0
                status_label = "ACCEPTED" if all_passed else "FAILED_CASES"
                stdout = f"Passed {passed_cases}/{total_cases} automated test cases."
                exec_mode = "automated_tests"
            else:
                res = execute_sandboxed_code(language, code, stdin_data=custom_input)
                stdout = res.get("stdout", "")
                stderr = res.get("stderr", "")
                exec_mode = res.get("mode", "")
                all_passed = not stderr
                passed_cases = 1 if all_passed else 0
                total_cases = 1
                status_label = "SUBMITTED" if all_passed else "ERROR"

            if status_label in ("ACCEPTED", "SUBMITTED"):
                xp_amt = int(problem["xp_reward"]) if problem else 25
                ev_key = f"PG_PROB_{problem['problem_id']}" if problem else f"PG_FREE_{oracle_db.query_one('SELECT TO_CHAR(SYSDATE, \'YYYYMMDD\') AS D FROM DUAL')['d']}"
                if award_xp_once(uid, ev_key, "PLAYGROUND", problem["problem_id"] if problem else None, xp_amt, f"Solved Playground: {problem['title'] if problem else title}"):
                    xp_gained = xp_amt
                streak = record_qualifying_activity(uid, "CODING_PLAYGROUND", xp_gained)
                check_and_grant_achievements(uid)
                if problem:
                    oracle_db.execute(
                        """
                        UPDATE LMS_ROADMAP_STEPS
                        SET IS_COMPLETED = 1, COMPLETED_AT = CURRENT_TIMESTAMP
                        WHERE STEP_TYPE = 'PRACTICE'
                          AND ROADMAP_ID IN (SELECT ROADMAP_ID FROM LMS_ROADMAPS WHERE USER_ID = :usr_id)
                          AND LOWER(TITLE) LIKE LOWER(:ttl)
                        """,
                        {"usr_id": uid, "ttl": f"%{problem['title']}%"},
                    )
                dispatch_task(task_recompute_student_skills, uid)

        sub_id = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_PLAYGROUND_SUBS
                (USER_ID, PROBLEM_ID, TITLE, LANGUAGE, CODE_TEXT, CUSTOM_INPUT, STDOUT_TEXT, STDERR_TEXT,
                 PASSED_CASES, TOTAL_CASES, IS_SUBMITTED, STATUS)
            VALUES
                (:usr_id, :pid, :ttl, :lang, :code, :cin, :sout, :serr, :pc, :tc, :issub, :st)
            RETURNING SUB_ID INTO :out_id
            """,
            {
                "usr_id": uid,
                "pid": int(problem_id) if problem_id else None,
                "ttl": problem["title"] if problem else title,
                "lang": language[:24],
                "code": code,
                "cin": custom_input[:2000],
                "sout": stdout[:4000],
                "serr": stderr[:4000],
                "pc": passed_cases,
                "tc": total_cases,
                "issub": 1 if action == "submit" else 0,
                "st": status_label,
            },
        )

        return Response(
            {
                "sub_id": sub_id,
                "action": action,
                "status": status_label,
                "mode": exec_mode,
                "stdout": stdout,
                "stderr": stderr,
                "passed_cases": passed_cases,
                "total_cases": total_cases,
                "test_results": case_results,
                "xp_gained": xp_gained,
                "streak": streak,
            }
        )


class ProjectsLabView(APIView):
    """Browse Real-World Industry Projects & student milestone/submission progress."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        cat = str(request.query_params.get("category", "")).strip()
        diff = str(request.query_params.get("difficulty", "")).strip()
        tech = str(request.query_params.get("tech", "")).strip()

        where = ["p.IS_ACTIVE = 1"]
        binds: Dict[str, Any] = {"usr_id": uid}
        if cat:
            where.append("LOWER(p.CATEGORY) = LOWER(:cat)")
            binds["cat"] = cat
        if diff:
            where.append("UPPER(p.DIFFICULTY) = UPPER(:diff)")
            binds["diff"] = diff
        if tech:
            where.append("LOWER(p.TECH_STACK) LIKE LOWER(:tech)")
            binds["tech"] = f"%{tech}%"

        rows = oracle_db.query(
            f"""
            SELECT p.PROJECT_ID, p.COURSE_ID, p.TITLE, p.SLUG, p.CATEGORY, p.TECH_STACK, p.DIFFICULTY,
                   p.DESCRIPTION, p.PROBLEM_STATEMENT, p.SKILLS_REQUIRED, p.MILESTONES_JSON,
                   p.EVAL_CRITERIA_JSON, p.XP_REWARD, p.ESTIMATED_HOURS, c.TITLE AS COURSE_TITLE,
                   ps.PROJ_SUB_ID, ps.REPO_URL, ps.LIVE_URL, ps.DOC_TEXT, ps.SCREENSHOT_URL,
                   ps.CODE_SNIPPET, ps.MILESTONES_DONE_JSON, ps.SCORE, ps.FEEDBACK,
                   ps.CRITERIA_SCORES_JSON, ps.STATUS AS SUB_STATUS, ps.ADDED_TO_PORTFOLIO, ps.EVALUATED_AT
            FROM LMS_PROJECTS p
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = p.COURSE_ID
            LEFT JOIN LMS_PROJECT_SUBMISSIONS ps ON ps.PROJECT_ID = p.PROJECT_ID AND ps.USER_ID = :usr_id
            WHERE {' AND '.join(where)}
            ORDER BY p.PROJECT_ID ASC
            """,
            binds,
        )
        for r in rows:
            for jcol, outcol in (
                ("milestones_json", "milestones"),
                ("eval_criteria_json", "eval_criteria"),
                ("milestones_done_json", "milestones_done"),
                ("criteria_scores_json", "criteria_scores"),
            ):
                try:
                    r[outcol] = json.loads(r.get(jcol) or "[]")
                except Exception:
                    r[outcol] = []
                r.pop(jcol, None)

        return Response({"projects": rows})


class ProjectDetailSubmitView(APIView):
    """Save project milestones or submit & evaluate a real-world project against rubric criteria."""

    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, project_id: int):
        uid = request.user.user_id
        d = request.data or {}
        proj = oracle_db.query_one("SELECT * FROM LMS_PROJECTS WHERE PROJECT_ID = :pid AND IS_ACTIVE = 1", {"pid": project_id})
        if not proj:
            return Response({"error": "Project not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            repo_url = sanitize_http_url(d.get("repo_url"), max_len=400) or ""
            live_url = sanitize_http_url(d.get("live_url"), max_len=400) or ""
            screenshot_url = sanitize_http_url(d.get("screenshot_url"), max_len=500) or ""
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        doc_text = sanitize_plain_text(d.get("doc_text", ""), 8000)
        code_snippet = str(d.get("code_snippet", "")).strip()
        milestones_done = d.get("milestones_done", []) or []
        submit_final = bool(d.get("submit", False))
        add_portfolio = 1 if d.get("add_to_portfolio", True) else 0

        criteria = json.loads(proj.get("eval_criteria_json") or "[]")
        milestones = json.loads(proj.get("milestones_json") or "[]")
        total_ms = max(1, len(milestones))
        done_ratio = min(1.0, len(milestones_done) / total_ms)

        score = 0.0
        feedback = ""
        criteria_scores = []
        sub_status = "IN_PROGRESS"

        if submit_final:
            if not repo_url and not code_snippet:
                return Response(
                    {"error": "Provide a GitHub repository URL or source code submission before submitting for evaluation."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            sub_status = "EVALUATED"
            suggestions = []
            for cr in criteria:
                max_pts = float(cr.get("max_points", 25))
                cname = cr.get("criterion", "Quality")
                factor = 0.45
                if "database" in cname.lower() or "sql" in cname.lower() or "schema" in cname.lower():
                    factor = 0.9 if (len(code_snippet) > 60 or len(doc_text) > 80) else 0.7
                elif "security" in cname.lower() or "api" in cname.lower() or "reliability" in cname.lower():
                    factor = 0.88 if repo_url.startswith("http") else 0.68
                elif "doc" in cname.lower() or "screenshot" in cname.lower():
                    factor = 0.95 if (len(doc_text) >= 80 and (screenshot_url or live_url)) else (0.75 if len(doc_text) >= 40 else 0.5)
                    if not screenshot_url:
                        suggestions.append("Add a live screenshot URL to strengthen portfolio presentation.")
                else:
                    factor = 0.55 + 0.4 * done_ratio
                    if done_ratio < 1.0:
                        suggestions.append("Complete all remaining project milestones for full implementation marks.")

                earned = round(max_pts * factor, 1)
                score += earned
                criteria_scores.append({"criterion": cname, "earned": earned, "max_points": max_pts})

            score = min(100.0, round(score, 1))
            if not repo_url:
                suggestions.append("Push your solution to GitHub and attach the repository link.")
            if not live_url:
                suggestions.append("Include a deployed or local demo URL in documentation.")
            feedback = (
                f"Evaluated at {score}/100 across {len(criteria_scores)} criteria. "
                + ("Strong industry-ready submission!" if not suggestions else "Improvements: " + " ".join(suggestions))
            )

        existing = oracle_db.query_one(
            "SELECT PROJ_SUB_ID FROM LMS_PROJECT_SUBMISSIONS WHERE PROJECT_ID = :pid AND USER_ID = :usr_id",
            {"pid": project_id, "usr_id": uid},
        )
        ms_json = json.dumps(milestones_done)[:990]
        cs_json = json.dumps(criteria_scores)

        if existing:
            oracle_db.execute(
                """
                UPDATE LMS_PROJECT_SUBMISSIONS
                SET REPO_URL = :rep, LIVE_URL = :liv, DOC_TEXT = :doc, SCREENSHOT_URL = :scr,
                    CODE_SNIPPET = :cod, MILESTONES_DONE_JSON = :msd, SCORE = :sc, FEEDBACK = :fb,
                    CRITERIA_SCORES_JSON = :cs, STATUS = :st, ADDED_TO_PORTFOLIO = :atp,
                    SUBMITTED_AT = CURRENT_TIMESTAMP,
                    EVALUATED_AT = CASE WHEN :st = 'EVALUATED' THEN CURRENT_TIMESTAMP ELSE EVALUATED_AT END
                WHERE PROJ_SUB_ID = :psid
                """,
                {
                    "rep": repo_url, "liv": live_url, "doc": doc_text, "scr": screenshot_url,
                    "cod": code_snippet, "msd": ms_json, "sc": score, "fb": feedback,
                    "cs": cs_json, "st": sub_status, "atp": add_portfolio if submit_final else 0,
                    "psid": existing["proj_sub_id"],
                },
            )
            psid = existing["proj_sub_id"]
        else:
            psid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_PROJECT_SUBMISSIONS
                    (PROJECT_ID, USER_ID, REPO_URL, LIVE_URL, DOC_TEXT, SCREENSHOT_URL, CODE_SNIPPET,
                     MILESTONES_DONE_JSON, SCORE, FEEDBACK, CRITERIA_SCORES_JSON, STATUS, ADDED_TO_PORTFOLIO, EVALUATED_AT)
                VALUES
                    (:pid, :usr_id, :rep, :liv, :doc, :scr, :cod, :msd, :sc, :fb, :cs, :st, :atp,
                     CASE WHEN :st = 'EVALUATED' THEN CURRENT_TIMESTAMP ELSE NULL END)
                RETURNING PROJ_SUB_ID INTO :out_id
                """,
                {
                    "pid": project_id, "usr_id": uid, "rep": repo_url, "liv": live_url,
                    "doc": doc_text, "scr": screenshot_url, "cod": code_snippet, "msd": ms_json,
                    "sc": score, "fb": feedback, "cs": cs_json, "st": sub_status,
                    "atp": add_portfolio if submit_final else 0,
                },
            )

        xp_gained = 0
        streak = None
        if submit_final:
            if award_xp_once(uid, f"PROJ_{project_id}", "PROJECT", project_id, int(proj["xp_reward"]), f"Completed Real-World Project: {proj['title']}"):
                xp_gained = int(proj["xp_reward"])
            streak = record_qualifying_activity(uid, "PROJECT_EVALUATED", xp_gained)
            check_and_grant_achievements(uid)
            push_notification(
                uid,
                "PROJECT",
                "Project Evaluated",
                f"'{proj['title']}' scored {score}/100 and was added to your portfolio.",
                "/projects",
            )
            dispatch_task(task_recompute_student_skills, uid)

        return Response(
            {
                "proj_sub_id": psid,
                "status": sub_status,
                "score": score,
                "feedback": feedback,
                "criteria_scores": criteria_scores,
                "added_to_portfolio": bool(add_portfolio and submit_final),
                "xp_gained": xp_gained,
                "streak": streak,
            }
        )


def _can_access_review(req_row: Dict[str, Any], uid: int) -> bool:
    if int(req_row["author_id"]) == uid or req_row.get("assigned_reviewer_id") == uid:
        return True
    if req_row["visibility"] == "PEER_POOL":
        return True
    if req_row["visibility"] == "FRIENDS":
        fr = oracle_db.query_one(
            """
            SELECT FRIENDSHIP_ID FROM LMS_FRIENDSHIPS
            WHERE STATUS = 'ACCEPTED'
              AND ((REQUESTER_ID = :a AND ADDRESSEE_ID = :b) OR (REQUESTER_ID = :b AND ADDRESSEE_ID = :a))
            """,
            {"a": req_row["author_id"], "b": uid},
        )
        return bool(fr)
    return False


class PeerReviewsView(APIView):
    """List authorized Peer Code Reviews & available peer reviewers."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        rows = oracle_db.query(
            """
            SELECT r.REVIEW_REQ_ID, r.AUTHOR_ID, r.TITLE, r.LANGUAGE, r.CODE_TEXT, r.DESCRIPTION,
                   r.VISIBILITY, r.ASSIGNED_REVIEWER_ID, r.STATUS, r.CREATED_AT, r.UPDATED_AT,
                   au.FIRST_NAME || ' ' || au.LAST_NAME AS AUTHOR_NAME, au.STUDENT_CODE AS AUTHOR_CODE,
                   rv.FIRST_NAME || ' ' || rv.LAST_NAME AS REVIEWER_NAME,
                   (SELECT COUNT(*) FROM LMS_CODE_REVIEW_COMMENTS c WHERE c.REVIEW_REQ_ID = r.REVIEW_REQ_ID) AS COMMENT_COUNT
            FROM LMS_CODE_REVIEW_REQUESTS r
            JOIN LMS_USERS au ON au.USER_ID = r.AUTHOR_ID
            LEFT JOIN LMS_USERS rv ON rv.USER_ID = r.ASSIGNED_REVIEWER_ID
            WHERE r.AUTHOR_ID = :usr_id
               OR r.ASSIGNED_REVIEWER_ID = :usr_id
               OR r.VISIBILITY = 'PEER_POOL'
               OR (r.VISIBILITY = 'FRIENDS' AND EXISTS (
                   SELECT 1 FROM LMS_FRIENDSHIPS f
                   WHERE f.STATUS = 'ACCEPTED'
                     AND ((f.REQUESTER_ID = r.AUTHOR_ID AND f.ADDRESSEE_ID = :usr_id)
                       OR (f.REQUESTER_ID = :usr_id AND f.ADDRESSEE_ID = r.AUTHOR_ID))
               ))
            ORDER BY r.UPDATED_AT DESC
            """,
            {"usr_id": uid},
        )
        peers = oracle_db.query(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME
            FROM LMS_USERS
            WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE' AND USER_ID <> :usr_id
            ORDER BY FIRST_NAME ASC
            """,
            {"usr_id": uid},
        )
        return Response({"reviews": rows, "peers": peers})


class PeerReviewCreateView(APIView):
    """Submit code for Peer Review (open peer pool, friends, or private assigned reviewer)."""

    permission_classes = [IsAuthenticatedLMS]

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        title = str(d.get("title", "")).strip()[:180]
        language = str(d.get("language", "python")).strip().lower()[:24]
        code_text = str(d.get("code_text", ""))
        description = str(d.get("description", "")).strip()
        visibility = str(d.get("visibility", "PEER_POOL")).upper()
        assigned_id = d.get("assigned_reviewer_id") or None
        if assigned_id:
            assigned_id = int(assigned_id)

        if not title or not code_text.strip():
            return Response({"error": "Title and code snippet are required."}, status=status.HTTP_400_BAD_REQUEST)
        if visibility not in ("PEER_POOL", "FRIENDS", "PRIVATE_ASSIGNED"):
            visibility = "PEER_POOL"
        if visibility == "PRIVATE_ASSIGNED" and not assigned_id:
            return Response({"error": "Select an assigned reviewer for private code reviews."}, status=status.HTTP_400_BAD_REQUEST)

        req_id = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_CODE_REVIEW_REQUESTS
                (AUTHOR_ID, TITLE, LANGUAGE, CODE_TEXT, DESCRIPTION, VISIBILITY, ASSIGNED_REVIEWER_ID, STATUS)
            VALUES (:usr_id, :ttl, :lang, :cod, :descr, :vis, :asg, 'OPEN')
            RETURNING REVIEW_REQ_ID INTO :out_id
            """,
            {
                "usr_id": uid, "ttl": title, "lang": language, "cod": code_text,
                "descr": description, "vis": visibility, "asg": assigned_id,
            },
        )
        if assigned_id:
            push_notification(
                assigned_id,
                "PEER_REVIEW",
                "New Peer Review Assigned",
                f"You were invited to review '{title}'.",
                "/peer-review",
            )
        return Response({"review_req_id": req_id, "message": "Submitted for peer code review!"}, status=status.HTTP_201_CREATED)


class PeerReviewDetailCommentView(APIView):
    """Inspect a permitted review & add line-by-line comments or Approve / Request Changes."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, review_req_id: int):
        uid = request.user.user_id
        req_row = oracle_db.query_one(
            """
            SELECT r.*, au.FIRST_NAME || ' ' || au.LAST_NAME AS AUTHOR_NAME, au.STUDENT_CODE AS AUTHOR_CODE
            FROM LMS_CODE_REVIEW_REQUESTS r
            JOIN LMS_USERS au ON au.USER_ID = r.AUTHOR_ID
            WHERE r.REVIEW_REQ_ID = :rid
            """,
            {"rid": review_req_id},
        )
        if not req_row:
            return Response({"error": "Review request not found."}, status=status.HTTP_404_NOT_FOUND)
        if not _can_access_review(req_row, uid) and request.user.role != "ADMIN":
            return Response({"error": "This submission is private."}, status=status.HTTP_403_FORBIDDEN)

        comments = oracle_db.query(
            """
            SELECT c.COMMENT_ID, c.REVIEW_REQ_ID, c.REVIEWER_ID, c.LINE_NUMBER, c.COMMENT_TEXT,
                   c.VERDICT, c.IS_HELPFUL, c.CREATED_AT,
                   u.FIRST_NAME || ' ' || u.LAST_NAME AS REVIEWER_NAME, u.STUDENT_CODE AS REVIEWER_CODE
            FROM LMS_CODE_REVIEW_COMMENTS c
            JOIN LMS_USERS u ON u.USER_ID = c.REVIEWER_ID
            WHERE c.REVIEW_REQ_ID = :rid
            ORDER BY NVL(c.LINE_NUMBER, 999999) ASC, c.CREATED_AT ASC
            """,
            {"rid": review_req_id},
        )
        return Response({"review": req_row, "comments": comments})

    def post(self, request, review_req_id: int):
        uid = request.user.user_id
        req_row = oracle_db.query_one("SELECT * FROM LMS_CODE_REVIEW_REQUESTS WHERE REVIEW_REQ_ID = :rid", {"rid": review_req_id})
        if not req_row:
            return Response({"error": "Review request not found."}, status=status.HTTP_404_NOT_FOUND)
        if not _can_access_review(req_row, uid) and request.user.role != "ADMIN":
            return Response({"error": "Unauthorized to comment on private submission."}, status=status.HTTP_403_FORBIDDEN)

        d = request.data or {}
        line_no = d.get("line_number")
        line_no = int(line_no) if line_no not in (None, "") else None
        comment_text = str(d.get("comment_text", "")).strip()
        verdict = str(d.get("verdict", "COMMENT")).upper()
        if verdict not in ("COMMENT", "SUGGESTION", "APPROVE", "REQUEST_CHANGES"):
            verdict = "COMMENT"
        if not comment_text:
            return Response({"error": "Comment text is required."}, status=status.HTTP_400_BAD_REQUEST)
        if verdict in ("APPROVE", "REQUEST_CHANGES") and int(req_row["author_id"]) == uid:
            return Response({"error": "Authors cannot approve or request changes on their own code."}, status=status.HTTP_400_BAD_REQUEST)

        cid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_CODE_REVIEW_COMMENTS (REVIEW_REQ_ID, REVIEWER_ID, LINE_NUMBER, COMMENT_TEXT, VERDICT)
            VALUES (:rid, :usr_id, :ln, :txt, :vd)
            RETURNING COMMENT_ID INTO :out_id
            """,
            {"rid": review_req_id, "usr_id": uid, "ln": line_no, "txt": comment_text, "vd": verdict},
        )

        if verdict == "APPROVE":
            oracle_db.execute("UPDATE LMS_CODE_REVIEW_REQUESTS SET STATUS = 'APPROVED', UPDATED_AT = CURRENT_TIMESTAMP WHERE REVIEW_REQ_ID = :rid", {"rid": review_req_id})
        elif verdict == "REQUEST_CHANGES":
            oracle_db.execute("UPDATE LMS_CODE_REVIEW_REQUESTS SET STATUS = 'CHANGES_REQUESTED', UPDATED_AT = CURRENT_TIMESTAMP WHERE REVIEW_REQ_ID = :rid", {"rid": review_req_id})

        xp_gained = 0
        if int(req_row["author_id"]) != uid:
            if award_xp_once(uid, f"PR_REV_{review_req_id}", "PEER_REVIEW", review_req_id, 25, f"Peer code review contribution on '{req_row['title']}'"):
                xp_gained = 25
            record_qualifying_activity(uid, "PEER_REVIEW", xp_gained)
            push_notification(
                int(req_row["author_id"]),
                "PEER_REVIEW",
                f"Code Review Feedback ({verdict.replace('_', ' ').title()})",
                f"New feedback on '{req_row['title']}'" + (f" at line {line_no}" if line_no else ""),
                "/peer-review",
            )

        broadcast_room_event(f"review_{review_req_id}", {"event": "review_comment", "review_req_id": review_req_id, "comment_id": cid})
        return Response({"comment_id": cid, "xp_gained": xp_gained, "message": "Review comment posted!"})


class InterviewSimulatorView(APIView):
    """Technical Interview Simulator: create timed mock interviews & list reports."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        sessions = oracle_db.query(
            """
            SELECT SESSION_ID, JOB_ROLE, DIFFICULTY, DURATION_MIN, OVERALL_SCORE,
                   WEAK_AREAS_JSON, STATUS, STARTED_AT, COMPLETED_AT
            FROM LMS_INTERVIEW_SESSIONS
            WHERE USER_ID = :usr_id
            ORDER BY STARTED_AT DESC
            """,
            {"usr_id": uid},
        )
        for s in sessions:
            try:
                s["weak_areas"] = json.loads(s.get("weak_areas_json") or "[]")
            except Exception:
                s["weak_areas"] = []
            s.pop("weak_areas_json", None)

        roles = [
            "Backend & Oracle Systems Engineer",
            "Full-Stack React & Django Developer",
            "Software Development Engineer (DSA & Systems)",
            "Database & Data Platform Developer",
            "Python & SQL Analyst",
        ]
        topics = ["Python", "Java", "SQL", "Aptitude", "Data Structures", "System Design"]
        return Response({"sessions": sessions, "roles": roles, "topics": topics})

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        job_role = str(d.get("job_role", "Backend & Oracle Systems Engineer")).strip()[:120]
        difficulty = str(d.get("difficulty", "INTERMEDIATE")).upper()
        if difficulty not in ("BEGINNER", "INTERMEDIATE", "ADVANCED"):
            difficulty = "INTERMEDIATE"
        topics = d.get("topics", ["Python", "SQL", "Aptitude"]) or ["Python", "SQL"]
        duration_min = max(10, min(60, int(d.get("duration_min", 20))))

        # Filter questions matching topics or difficulty cleanly, always returning 4-5 questions
        pool = [q for q in INTERVIEW_QUESTION_BANK if q["topic"] in topics]
        if len(pool) < 4:
            pool = list(INTERVIEW_QUESTION_BANK)
        pool.sort(key=lambda q: (0 if q["difficulty"] == difficulty else 1, 0 if q["topic"] in topics else 1))
        selected = pool[:5]

        safe_qs = [
            {
                "id": q["id"],
                "topic": q["topic"],
                "difficulty": q["difficulty"],
                "type": q["type"],
                "prompt": q["prompt"],
                "language": q.get("language", "python"),
                "starter": q.get("starter", ""),
                "criteria": q["criteria"],
            }
            for q in selected
        ]

        sid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_INTERVIEW_SESSIONS
                (USER_ID, JOB_ROLE, DIFFICULTY, TOPICS_JSON, DURATION_MIN, QUESTIONS_JSON, STATUS)
            VALUES
                (:usr_id, :role, :diff, :tp, :dur, :qs, 'IN_PROGRESS')
            RETURNING SESSION_ID INTO :out_id
            """,
            {
                "usr_id": uid,
                "role": job_role,
                "diff": difficulty,
                "tp": json.dumps(topics),
                "dur": duration_min,
                "qs": json.dumps(selected),
            },
        )
        return Response(
            {
                "session_id": sid,
                "job_role": job_role,
                "difficulty": difficulty,
                "duration_min": duration_min,
                "questions": safe_qs,
            },
            status=status.HTTP_201_CREATED,
        )


class InterviewSubmitView(APIView):
    """Evaluate written, voice-transcribed, and coding interview answers and generate report."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, session_id: int):
        uid = request.user.user_id
        s = oracle_db.query_one(
            "SELECT * FROM LMS_INTERVIEW_SESSIONS WHERE SESSION_ID = :sid AND USER_ID = :usr_id",
            {"sid": session_id, "usr_id": uid},
        )
        if not s:
            return Response({"error": "Interview session not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "session_id": s["session_id"],
                "job_role": s["job_role"],
                "difficulty": s["difficulty"],
                "status": s["status"],
                "overall_score": s["overall_score"],
                "report": json.loads(s.get("report_json") or "{}"),
                "weak_areas": json.loads(s.get("weak_areas_json") or "[]"),
            }
        )

    def post(self, request, session_id: int):
        uid = request.user.user_id
        s = oracle_db.query_one(
            "SELECT * FROM LMS_INTERVIEW_SESSIONS WHERE SESSION_ID = :sid AND USER_ID = :usr_id",
            {"sid": session_id, "usr_id": uid},
        )
        if not s:
            return Response({"error": "Interview session not found."}, status=status.HTTP_404_NOT_FOUND)
        if s["status"] == "COMPLETED":
            return Response({"error": "Interview session already submitted."}, status=status.HTTP_400_BAD_REQUEST)

        answers = (request.data or {}).get("answers", {}) or {}
        questions = json.loads(s["questions_json"])

        item_reports = []
        topic_scores: Dict[str, List[float]] = {}
        total_score = 0.0

        for q in questions:
            qid = q["id"]
            ans = str(answers.get(qid, "")).strip()
            score = 0.0
            feedback = ""

            if q["type"] == "CODING":
                if ans:
                    exec_res = execute_sandboxed_code(q.get("language", "python"), ans, stdin_data=q.get("stdin", ""))
                    if not exec_res["stderr"] and exec_res["stdout"].strip() == str(q.get("expected", "")).strip():
                        score = 100.0
                        feedback = "Code compiled & matched expected interview test case cleanly."
                    elif not exec_res["stderr"]:
                        score = 45.0
                        feedback = f"Ran without syntax errors, output '{exec_res['stdout']}' vs expected '{q.get('expected')}'."
                    else:
                        score = 20.0
                        feedback = f"Execution error: {exec_res['stderr'][:180]}"
                else:
                    feedback = "No code submitted."
            else:
                keywords = q.get("keywords", [])
                low = ans.lower()
                hits = sum(1 for kw in keywords if kw in low)
                kw_score = (hits / max(1, len(keywords))) * 70.0
                depth_score = min(30.0, (len(ans.split()) / 24.0) * 30.0) if ans else 0.0
                score = round(min(100.0, kw_score + depth_score), 1)
                missing = [kw for kw in keywords if kw not in low][:3]
                feedback = (
                    "Clear, structured explanation covering key engineering points."
                    if score >= 75
                    else f"Could expand on: {', '.join(missing) or q['criteria']}."
                )

            total_score += score
            topic_scores.setdefault(q["topic"], []).append(score)
            item_reports.append(
                {
                    "id": qid,
                    "topic": q["topic"],
                    "type": q["type"],
                    "prompt": q["prompt"],
                    "user_answer": ans,
                    "score": score,
                    "feedback": feedback,
                    "criteria": q["criteria"],
                }
            )

        overall = round(total_score / max(1, len(questions)), 1)
        weak_areas = [
            {"topic": tp, "avg_score": round(sum(vals) / len(vals), 1)}
            for tp, vals in topic_scores.items()
            if (sum(vals) / len(vals)) < 70.0
        ]

        courses = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.SKILLS_GAINED, c.TOOLS_TECH, c.SHORT_DESC,
                   cat.NAME AS CATEGORY_NAME
            FROM LMS_COURSES c
            LEFT JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.IS_PUBLISHED = 1
            """
        )
        weak_q = " ".join(w["topic"] for w in weak_areas) or s["job_role"]
        rec_courses = recommend_courses_ml(weak_q, courses)[:3]
        report_payload = {
            "overall_score": overall,
            "items": item_reports,
            "recommended_courses": rec_courses,
        }

        oracle_db.execute(
            """
            UPDATE LMS_INTERVIEW_SESSIONS
            SET ANSWERS_JSON = :ans, OVERALL_SCORE = :ov, REPORT_JSON = :rep,
                WEAK_AREAS_JSON = :wk, STATUS = 'COMPLETED', COMPLETED_AT = CURRENT_TIMESTAMP
            WHERE SESSION_ID = :sid
            """,
            {
                "ans": json.dumps(answers),
                "ov": overall,
                "rep": json.dumps(report_payload),
                "wk": json.dumps(weak_areas),
                "sid": session_id,
            },
        )

        xp_gained = 0
        if award_xp_once(uid, f"INTERVIEW_{session_id}", "INTERVIEW", session_id, 60, f"Completed Mock Interview ({s['job_role']}: {overall}%)"):
            xp_gained = 60
        streak = record_qualifying_activity(uid, "INTERVIEW_COMPLETED", xp_gained)
        check_and_grant_achievements(uid)
        push_notification(
            uid,
            "INTERVIEW",
            "Mock Interview Report Ready",
            f"You scored {overall}% on {s['job_role']} ({s['difficulty']}).",
            "/interviews",
        )
        compute_skill_profile_and_gaps(uid, s["job_role"])

        return Response(
            {
                "session_id": session_id,
                "overall_score": overall,
                "weak_areas": weak_areas,
                "report": report_payload,
                "xp_gained": xp_gained,
                "streak": streak,
            }
        )
