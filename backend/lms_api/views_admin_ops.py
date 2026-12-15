import csv
import datetime
import io
import json
from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import generate_student_code, hash_secret, require_admin_module
from .consumers import push_notification
from .security_utils import sanitize_csv_cell, validate_password_strength
from .views_admin import _log_admin


class AdminCodingProblemsView(APIView):
    """Manage Coding Playground challenges, limits, languages, submission stats & bug reports."""

    permission_classes = [require_admin_module("coding")]

    def get(self, request):
        problems = oracle_db.query(
            """
            SELECT p.*, c.TITLE AS COURSE_TITLE,
                   (SELECT COUNT(*) FROM LMS_PLAYGROUND_SUBS s WHERE s.PROBLEM_ID = p.PROBLEM_ID AND s.IS_SUBMITTED = 1) AS SUB_COUNT,
                   (SELECT COUNT(*) FROM LMS_PLAYGROUND_SUBS s WHERE s.PROBLEM_ID = p.PROBLEM_ID AND s.STATUS = 'ACCEPTED') AS ACCEPTED_COUNT
            FROM LMS_CODE_PROBLEMS p
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = p.COURSE_ID
            ORDER BY p.PROBLEM_ID DESC
            """
        )
        reports = oracle_db.query(
            "SELECT * FROM LMS_SUPPORT_REPORTS WHERE CATEGORY = 'PROBLEM_BUG' ORDER BY CREATED_AT DESC"
        )
        return Response({"problems": problems, "bug_reports": reports})

    def post(self, request):
        d = request.data or {}
        title = str(d.get("title", "")).strip()
        slug = str(d.get("slug") or title.lower().replace(" ", "-")).strip()
        descr = str(d.get("description", "")).strip()
        if not title or not descr:
            return Response({"error": "Problem title and description are required."}, status=status.HTTP_400_BAD_REQUEST)

        pid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_CODE_PROBLEMS
                (COURSE_ID, TITLE, SLUG, DIFFICULTY, CATEGORY, DESCRIPTION, CONSTRAINTS_TEXT,
                 STARTER_CODE_JSON, TEST_CASES_JSON, XP_REWARD, TIME_LIMIT_MS, MEMORY_LIMIT_MB,
                 ALLOWED_LANGUAGES, IS_PUBLISHED)
            VALUES
                (:cid, :ttl, :slg, :diff, :cat, :descr, :cons, :sc, :tc, :xp, :tlim, :mlim, :langs, :pub)
            RETURNING PROBLEM_ID INTO :out_id
            """,
            {
                "cid": d.get("course_id") or None,
                "ttl": title,
                "slg": slug,
                "diff": str(d.get("difficulty", "MEDIUM")).upper(),
                "cat": str(d.get("category", "Algorithms")),
                "descr": descr,
                "cons": str(d.get("constraints_text", "")),
                "sc": d.get("starter_code_json") or json.dumps({"python": "# Write your solution here\n"}),
                "tc": d.get("test_cases_json") or json.dumps([{"input": "1", "expected": "1"}]),
                "xp": int(d.get("xp_reward", 75)),
                "tlim": int(d.get("time_limit_ms", 3000)),
                "mlim": int(d.get("memory_limit_mb", 256)),
                "langs": str(d.get("allowed_languages", "python,javascript,java,c,cpp,sql,html,css")),
                "pub": int(d.get("is_published", 1)),
            },
        )
        _log_admin(request.user.user_id, "CREATE_CODE_PROBLEM", "CODE_PROBLEM", pid, title)
        return Response({"problem_id": pid, "message": "Coding challenge created cleanly."}, status=status.HTTP_201_CREATED)

    def put(self, request, problem_id: int):
        d = request.data or {}
        field_map = {
            "title": "TITLE", "difficulty": "DIFFICULTY", "category": "CATEGORY",
            "description": "DESCRIPTION", "constraints_text": "CONSTRAINTS_TEXT",
            "starter_code_json": "STARTER_CODE_JSON", "test_cases_json": "TEST_CASES_JSON",
            "xp_reward": "XP_REWARD", "time_limit_ms": "TIME_LIMIT_MS",
            "memory_limit_mb": "MEMORY_LIMIT_MB", "allowed_languages": "ALLOWED_LANGUAGES",
            "is_published": "IS_PUBLISHED",
        }
        clauses, binds = [], {"pid": problem_id}
        for k, col in field_map.items():
            if k in d and d[k] is not None:
                clauses.append(f"{col} = :{k}")
                binds[k] = d[k]
        if clauses:
            oracle_db.execute(f"UPDATE LMS_CODE_PROBLEMS SET {', '.join(clauses)} WHERE PROBLEM_ID = :pid", binds)
        _log_admin(request.user.user_id, "UPDATE_CODE_PROBLEM", "CODE_PROBLEM", problem_id, "Updated coding challenge")
        return Response({"message": "Coding challenge updated."})

    def delete(self, request, problem_id: int):
        oracle_db.execute("DELETE FROM LMS_CODE_PROBLEMS WHERE PROBLEM_ID = :pid", {"pid": problem_id})
        _log_admin(request.user.user_id, "DELETE_CODE_PROBLEM", "CODE_PROBLEM", problem_id, "Deleted coding challenge")
        return Response({"message": "Coding challenge deleted."})


class AdminCompetitionsManageView(APIView):
    """Manage competitions, scheduling, questions, status, participants, and leaderboards."""

    permission_classes = [require_admin_module("competitions")]

    def get(self, request):
        comps = oracle_db.query(
            """
            SELECT cp.*, c.TITLE AS COURSE_TITLE,
                   (SELECT COUNT(*) FROM LMS_COMPETITION_SUBMISSIONS s WHERE s.COMPETITION_ID = cp.COMPETITION_ID) AS PARTICIPANTS
            FROM LMS_COMPETITIONS cp
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = cp.COURSE_ID
            ORDER BY cp.COMPETITION_ID DESC
            """
        )
        leaderboard = oracle_db.query(
            """
            SELECT cs.SUBMISSION_ID, cs.COMPETITION_ID, cp.TITLE AS COMP_TITLE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME,
                   u.STUDENT_CODE, cs.SCORE, cs.MAX_SCORE, cs.TIME_TAKEN_SEC, cs.XP_EARNED, cs.SUBMITTED_AT
            FROM LMS_COMPETITION_SUBMISSIONS cs
            JOIN LMS_COMPETITIONS cp ON cp.COMPETITION_ID = cs.COMPETITION_ID
            JOIN LMS_USERS u ON u.USER_ID = cs.USER_ID
            ORDER BY cs.COMPETITION_ID DESC, cs.SCORE DESC, cs.TIME_TAKEN_SEC ASC
            """
        )
        return Response({"competitions": comps, "results": leaderboard})

    def post(self, request):
        d = request.data or {}
        ends_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(days=int(d.get("duration_days", 14)))
        cid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_COMPETITIONS
                (COURSE_ID, TITLE, COMP_TYPE, DIFFICULTY, DESCRIPTION, TIME_LIMIT_MIN, XP_REWARD, QUESTIONS_JSON, ENDS_AT, IS_ACTIVE)
            VALUES
                (:cid, :ttl, :ct, :df, :descr, :tlim, :xp, :qj, :ends, :act)
            RETURNING COMPETITION_ID INTO :out_id
            """,
            {
                "cid": d.get("course_id") or None,
                "ttl": str(d.get("title", "")).strip(),
                "ct": str(d.get("comp_type", "CODING")).upper(),
                "df": str(d.get("difficulty", "MEDIUM")).upper(),
                "descr": str(d.get("description", "")),
                "tlim": int(d.get("time_limit_min", 30)),
                "xp": int(d.get("xp_reward", 250)),
                "qj": d.get("questions_json") or '[{"id":1,"prompt":"Compute SQL complexity","options":["O(log n)","O(n!)"],"answer":"O(log n)"}]',
                "ends": ends_at,
                "act": int(d.get("is_active", 1)),
            },
        )
        _log_admin(request.user.user_id, "CREATE_COMPETITION", "COMPETITION", cid, str(d.get("title")))
        return Response({"competition_id": cid, "message": "Competition scheduled & published!"}, status=status.HTTP_201_CREATED)

    def put(self, request, comp_id: int):
        d = request.data or {}
        field_map = {"title": "TITLE", "difficulty": "DIFFICULTY", "time_limit_min": "TIME_LIMIT_MIN", "xp_reward": "XP_REWARD", "is_active": "IS_ACTIVE", "description": "DESCRIPTION"}
        clauses, binds = [], {"cid": comp_id}
        for k, col in field_map.items():
            if k in d and d[k] is not None:
                clauses.append(f"{col} = :{k}")
                binds[k] = d[k]
        if clauses:
            oracle_db.execute(f"UPDATE LMS_COMPETITIONS SET {', '.join(clauses)} WHERE COMPETITION_ID = :cid", binds)
        _log_admin(request.user.user_id, "UPDATE_COMPETITION", "COMPETITION", comp_id, "Updated competition")
        return Response({"message": "Competition updated."})

    def delete(self, request, comp_id: int):
        oracle_db.execute("DELETE FROM LMS_COMPETITIONS WHERE COMPETITION_ID = :cid", {"cid": comp_id})
        _log_admin(request.user.user_id, "DELETE_COMPETITION", "COMPETITION", comp_id, "Deleted competition")
        return Response({"message": "Competition deleted."})


class AdminProjectsManageView(APIView):
    """Manage Real-World Projects & review/grade student GitHub submissions."""

    permission_classes = [require_admin_module("projects")]

    def get(self, request):
        projects = oracle_db.query("SELECT * FROM LMS_PROJECTS ORDER BY PROJECT_ID DESC")
        submissions = oracle_db.query(
            """
            SELECT ps.*, p.TITLE AS PROJECT_TITLE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE
            FROM LMS_PROJECT_SUBMISSIONS ps
            JOIN LMS_PROJECTS p ON p.PROJECT_ID = ps.PROJECT_ID
            JOIN LMS_USERS u ON u.USER_ID = ps.USER_ID
            ORDER BY ps.SUBMITTED_AT DESC
            """
        )
        return Response({"projects": projects, "submissions": submissions})

    def post(self, request):
        d = request.data or {}
        title = str(d.get("title", "")).strip()
        slug = str(d.get("slug") or title.lower().replace(" ", "-")).strip()
        if not title:
            return Response({"error": "Project title is required."}, status=status.HTTP_400_BAD_REQUEST)
        pid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_PROJECTS
                (COURSE_ID, TITLE, SLUG, CATEGORY, TECH_STACK, DIFFICULTY, DESCRIPTION,
                 PROBLEM_STATEMENT, SKILLS_REQUIRED, MILESTONES_JSON, EVAL_CRITERIA_JSON, XP_REWARD, ESTIMATED_HOURS)
            VALUES (:cid, :ttl, :slg, :cat, :st, :df, :descr, :ps, :sk, :ms, :ev, :xp, :hrs)
            RETURNING PROJECT_ID INTO :out_id
            """,
            {
                "cid": d.get("course_id") or None,
                "ttl": title,
                "slg": slug,
                "cat": str(d.get("category", "Backend API")),
                "st": str(d.get("tech_stack", "Python, Django, Oracle SQL")),
                "df": str(d.get("difficulty", "INTERMEDIATE")).upper(),
                "descr": str(d.get("description", title)),
                "ps": str(d.get("problem_statement", d.get("description", title))),
                "sk": str(d.get("skills_required", "Python, SQL, REST APIs")),
                "ms": d.get("milestones_json") or json.dumps([{"id": "m1", "title": "Schema & API Design", "done": False}]),
                "ev": d.get("eval_criteria_json") or json.dumps([{"criterion": "Code & SQL Quality", "max_points": 50}, {"criterion": "Documentation", "max_points": 50}]),
                "xp": int(d.get("xp_reward", 350)),
                "hrs": int(d.get("estimated_hours", 12)),
            },
        )
        _log_admin(request.user.user_id, "CREATE_PROJECT", "PROJECT", pid, title)
        return Response({"project_id": pid, "message": "Real-world project created!"}, status=status.HTTP_201_CREATED)

    def put(self, request, proj_sub_id: int):
        d = request.data or {}
        score = float(d.get("score", 85))
        feedback = str(d.get("feedback", "")).strip()
        st = str(d.get("status", "EVALUATED")).upper()
        oracle_db.execute(
            """
            UPDATE LMS_PROJECT_SUBMISSIONS
            SET SCORE = :sc, FEEDBACK = :fb, STATUS = :st, EVALUATED_AT = CURRENT_TIMESTAMP
            WHERE PROJ_SUB_ID = :psid
            """,
            {"sc": score, "fb": feedback, "st": st, "psid": proj_sub_id},
        )
        sub = oracle_db.query_one("SELECT USER_ID FROM LMS_PROJECT_SUBMISSIONS WHERE PROJ_SUB_ID = :psid", {"psid": proj_sub_id})
        if sub:
            push_notification(sub["user_id"], "PROJECT", "Mentor Feedback Received", f"Your project received {score}/100: {feedback[:120]}", "/projects")
        _log_admin(request.user.user_id, "REVIEW_PROJECT", "PROJECT_SUB", proj_sub_id, f"Graded {score}/100")
        return Response({"message": "Project submission reviewed & feedback sent."})


class AdminCommunityModView(APIView):
    """Moderate Course Discussions, Peer Comments, Support Complaints & Community Guidelines."""

    permission_classes = [require_admin_module("community")]

    def get(self, request):
        discussions = oracle_db.query(
            """
            SELECT d.DISCUSSION_ID, d.COURSE_ID, c.TITLE AS COURSE_TITLE, d.USER_ID,
                   u.FIRST_NAME || ' ' || u.LAST_NAME AS AUTHOR_NAME, u.STATUS AS AUTHOR_STATUS,
                   d.TITLE, d.BODY, d.CREATED_AT
            FROM LMS_COURSE_DISCUSSIONS d
            JOIN LMS_COURSES c ON c.COURSE_ID = d.COURSE_ID
            JOIN LMS_USERS u ON u.USER_ID = d.USER_ID
            ORDER BY d.CREATED_AT DESC
            """
        )
        review_comments = oracle_db.query(
            """
            SELECT cm.COMMENT_ID, cm.REVIEW_REQ_ID, cm.REVIEWER_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS REVIEWER_NAME,
                   cm.COMMENT_TEXT, cm.VERDICT, cm.CREATED_AT
            FROM LMS_CODE_REVIEW_COMMENTS cm
            JOIN LMS_USERS u ON u.USER_ID = cm.REVIEWER_ID
            ORDER BY cm.CREATED_AT DESC
            """
        )
        reports = oracle_db.query("SELECT * FROM LMS_SUPPORT_REPORTS ORDER BY CREATED_AT DESC")
        guidelines = oracle_db.query_one("SELECT SETTING_VALUE FROM LMS_SETTINGS WHERE SETTING_KEY = 'COMMUNITY_GUIDELINES'")
        return Response(
            {
                "discussions": discussions,
                "review_comments": review_comments,
                "reports": reports,
                "guidelines": (guidelines or {}).get("setting_value", ""),
            }
        )

    def post(self, request):
        d = request.data or {}
        action = str(d.get("action", "")).lower()
        if action == "delete_discussion":
            did = int(d["discussion_id"])
            oracle_db.execute("DELETE FROM LMS_COURSE_DISCUSSIONS WHERE DISCUSSION_ID = :did", {"did": did})
            _log_admin(request.user.user_id, "MOD_DELETE_DISC", "DISCUSSION", did, "Removed inappropriate discussion")
            return Response({"message": "Discussion deleted cleanly."})
        if action == "delete_comment":
            cid = int(d["comment_id"])
            oracle_db.execute("DELETE FROM LMS_CODE_REVIEW_COMMENTS WHERE COMMENT_ID = :cid", {"cid": cid})
            _log_admin(request.user.user_id, "MOD_DELETE_COMMENT", "COMMENT", cid, "Removed inappropriate code comment")
            return Response({"message": "Comment removed cleanly."})
        if action == "resolve_report":
            rid = int(d["report_id"])
            new_st = str(d.get("status", "RESOLVED")).upper()
            note = str(d.get("resolution_note", "")).strip()
            oracle_db.execute(
                "UPDATE LMS_SUPPORT_REPORTS SET STATUS = :st, RESOLUTION_NOTE = :nt, HANDLED_BY = :hb, RESOLVED_AT = CURRENT_TIMESTAMP WHERE REPORT_ID = :rid",
                {"st": new_st, "nt": note, "hb": request.user.user_id, "rid": rid},
            )
            _log_admin(request.user.user_id, f"REPORT_{new_st}", "REPORT", rid, note or new_st)
            return Response({"message": f"Report marked {new_st}."})
        if action == "update_guidelines":
            txt = str(d.get("guidelines", "")).strip()
            oracle_db.execute(
                "UPDATE LMS_SETTINGS SET SETTING_VALUE = :v, UPDATED_AT = CURRENT_TIMESTAMP WHERE SETTING_KEY = 'COMMUNITY_GUIDELINES'",
                {"v": txt},
            )
            _log_admin(request.user.user_id, "UPDATE_GUIDELINES", "SETTINGS", None, "Updated community guidelines")
            return Response({"message": "Community guidelines updated."})

        return Response({"error": "Invalid moderation action."}, status=status.HTTP_400_BAD_REQUEST)


class AdminCareerSmartView(APIView):
    """Manage Career Paths, Skill Gap Benchmarks, Career Resources & Smart Learning Analytics."""

    permission_classes = [require_admin_module("career")]

    def get(self, request):
        benchmarks = oracle_db.query("SELECT * FROM LMS_CAREER_BENCHMARKS ORDER BY BENCHMARK_ID ASC")
        resources = oracle_db.query("SELECT * FROM LMS_CAREER_RESOURCES ORDER BY RES_ID DESC")
        flashcards = oracle_db.query("SELECT * FROM LMS_FLASHCARDS ORDER BY CARD_ID DESC")
        smart_stats = oracle_db.query_one(
            """
            SELECT
                (SELECT COUNT(*) FROM LMS_ROADMAPS) AS TOTAL_ROADMAPS,
                (SELECT COUNT(*) FROM LMS_INITIAL_ASSESSMENTS) AS TOTAL_DIAGNOSTICS,
                (SELECT COUNT(*) FROM LMS_REVISION_QUEUE WHERE STATUS = 'DUE') AS DUE_REVISIONS,
                (SELECT COUNT(*) FROM LMS_REVISION_QUEUE WHERE STATUS = 'MASTERED') AS MASTERED_REVISIONS,
                (SELECT COUNT(*) FROM LMS_INTERVIEW_SESSIONS WHERE STATUS = 'COMPLETED') AS INTERVIEWS_DONE
            FROM DUAL
            """
        ) or {}
        return Response({"benchmarks": benchmarks, "resources": resources, "flashcards": flashcards, "smart_stats": smart_stats})

    def post(self, request):
        d = request.data or {}
        kind = str(d.get("kind", "")).lower()
        if kind == "benchmark":
            bid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_CAREER_BENCHMARKS (CAREER_ROLE, DESCRIPTION, SKILLS_JSON, COURSE_IDS_JSON)
                VALUES (:rl, :descr, :sj, :cids)
                RETURNING BENCHMARK_ID INTO :out_id
                """,
                {
                    "rl": str(d["career_role"]).strip(),
                    "descr": str(d.get("description", "")),
                    "sj": d.get("skills_json") or json.dumps({"Python": 80, "Oracle SQL": 80}),
                    "cids": d.get("course_ids_json") or json.dumps([1, 3]),
                },
            )
            _log_admin(request.user.user_id, "CREATE_CAREER_ROLE", "BENCHMARK", bid, str(d["career_role"]))
            return Response({"benchmark_id": bid, "message": "Career role & skill benchmark added."}, status=status.HTTP_201_CREATED)
        if kind == "resource":
            rid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_CAREER_RESOURCES (CATEGORY, TITLE, CONTENT, RESOURCE_URL, CREATED_BY)
                VALUES (:cat, :ttl, :cnt, :url, :cb)
                RETURNING RES_ID INTO :out_id
                """,
                {
                    "cat": str(d.get("category", "INTERVIEW_HR")).upper(),
                    "ttl": str(d["title"]).strip(),
                    "cnt": str(d["content"]).strip(),
                    "url": str(d.get("resource_url", "")),
                    "cb": request.user.user_id,
                },
            )
            _log_admin(request.user.user_id, "CREATE_CAREER_RES", "CAREER_RES", rid, str(d["title"]))
            return Response({"res_id": rid, "message": "Career / interview resource published."}, status=status.HTTP_201_CREATED)
        if kind == "flashcard":
            cid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_FLASHCARDS (COURSE_ID, TOPIC_TAG, FRONT_TEXT, BACK_TEXT, DIFFICULTY, CREATED_BY)
                VALUES (:crs, :tp, :fr, :bk, :df, :cb)
                RETURNING CARD_ID INTO :out_id
                """,
                {
                    "crs": d.get("course_id") or None,
                    "tp": str(d["topic_tag"]),
                    "fr": str(d["front_text"]),
                    "bk": str(d["back_text"]),
                    "df": str(d.get("difficulty", "INTERMEDIATE")).upper(),
                    "cb": request.user.user_id,
                },
            )
            _log_admin(request.user.user_id, "CREATE_FLASHCARD", "FLASHCARD", cid, str(d["topic_tag"]))
            return Response({"card_id": cid, "message": "Smart Revision flashcard added."}, status=status.HTTP_201_CREATED)
        return Response({"error": "Invalid kind."}, status=status.HTTP_400_BAD_REQUEST)


class AdminCertificatesManageView(APIView):
    """Manage Certificate Templates, Issuance Criteria, Verification & Revocation Audit."""

    permission_classes = [require_admin_module("certificates")]

    def get(self, request):
        templates = oracle_db.query("SELECT * FROM LMS_CERT_TEMPLATES ORDER BY TEMPLATE_ID ASC")
        certs = oracle_db.query(
            """
            SELECT ct.*, cr.TITLE AS COURSE_TITLE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE
            FROM LMS_CERTIFICATES ct
            JOIN LMS_COURSES cr ON cr.COURSE_ID = ct.COURSE_ID
            JOIN LMS_USERS u ON u.USER_ID = ct.USER_ID
            ORDER BY ct.ISSUED_AT DESC
            """
        )
        return Response({"templates": templates, "certificates": certs})

    def post(self, request):
        d = request.data or {}
        action = str(d.get("action", "template")).lower()
        if action == "revoke":
            cid = int(d["certificate_id"])
            reason = str(d.get("reason", "Administrative audit revocation")).strip()
            oracle_db.execute(
                """
                UPDATE LMS_CERTIFICATES
                SET STATUS = 'REVOKED', REVOKE_REASON = :rsn, REVOKED_BY = :rb, REVOKED_AT = CURRENT_TIMESTAMP
                WHERE CERTIFICATE_ID = :cid
                """,
                {"rsn": reason, "rb": request.user.user_id, "cid": cid},
            )
            _log_admin(request.user.user_id, "REVOKE_CERTIFICATE", "CERTIFICATE", cid, reason)
            return Response({"message": "Certificate revoked with audit trail."})
        if action == "reinstate":
            cid = int(d["certificate_id"])
            oracle_db.execute(
                "UPDATE LMS_CERTIFICATES SET STATUS = 'ACTIVE', REVOKE_REASON = NULL WHERE CERTIFICATE_ID = :cid",
                {"cid": cid},
            )
            _log_admin(request.user.user_id, "REINSTATE_CERTIFICATE", "CERTIFICATE", cid, "Reinstated certificate")
            return Response({"message": "Certificate reinstated."})

        tid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_CERT_TEMPLATES (NAME, ORG_NAME, PRIMARY_COLOR, MIN_SCORE_PCT, REQUIRE_LESSONS_PCT, FOOTER_NOTE, IS_DEFAULT)
            VALUES (:nm, :org, :clr, :ms, :rl, :ft, 0)
            RETURNING TEMPLATE_ID INTO :out_id
            """,
            {
                "nm": str(d.get("name", "Custom LMS Template")),
                "org": str(d.get("org_name", "LMS – Learning Management System")),
                "clr": str(d.get("primary_color", "#2563EB")),
                "ms": float(d.get("min_score_pct", 70)),
                "rl": float(d.get("require_lessons_pct", 100)),
                "ft": str(d.get("footer_note", "Verified Free Digital Credential.")),
            },
        )
        _log_admin(request.user.user_id, "CREATE_CERT_TEMPLATE", "CERT_TEMPLATE", tid, str(d.get("name")))
        return Response({"template_id": tid, "message": "Certificate template created!"}, status=status.HTTP_201_CREATED)


class AdminNotificationsBroadcastView(APIView):
    """Broadcast announcements and live WebSocket alerts to all, enrolled, or selected students."""

    permission_classes = [require_admin_module("notifications")]

    def get(self, request):
        announcements = oracle_db.query("SELECT * FROM LMS_ANNOUNCEMENTS ORDER BY CREATED_AT DESC")
        history = oracle_db.query(
            """
            SELECT NOTIF_ID, USER_ID, STUDENT_NAME, NOTIF_TYPE, TITLE, MESSAGE, CREATED_AT FROM (
                SELECT n.NOTIF_ID, n.USER_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME,
                       n.NOTIF_TYPE, n.TITLE, n.MESSAGE, n.CREATED_AT
                FROM LMS_NOTIFICATIONS n JOIN LMS_USERS u ON u.USER_ID = n.USER_ID
                ORDER BY n.CREATED_AT DESC
            ) WHERE ROWNUM <= 30
            """
        )
        return Response({"announcements": announcements, "delivery_history": history})

    def post(self, request):
        d = request.data or {}
        audience = str(d.get("audience", "ALL")).upper()  # ALL | COURSE | SELECTED | ANNOUNCEMENT
        ntype = str(d.get("notif_type", "SYSTEM")).upper()
        title = str(d.get("title", "")).strip()
        message = str(d.get("message", "")).strip()
        link_url = str(d.get("link_url", "/dashboard")).strip()

        if not title or not message:
            return Response({"error": "Title and message are required."}, status=status.HTTP_400_BAD_REQUEST)

        if d.get("also_announcement", True):
            oracle_db.execute(
                "INSERT INTO LMS_ANNOUNCEMENTS (TITLE, CONTENT, CATEGORY, IS_PUBLIC, CREATED_BY) VALUES (:t, :c, :cat, 1, :cb)",
                {"t": title[:200], "c": message, "cat": ntype[:30], "cb": request.user.user_id},
            )

        recipients = []
        if audience == "ALL":
            recipients = [r["user_id"] for r in oracle_db.query("SELECT USER_ID FROM LMS_USERS WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE'")]
        elif audience == "COURSE" and d.get("course_id"):
            recipients = [
                r["user_id"]
                for r in oracle_db.query("SELECT USER_ID FROM LMS_ENROLLMENTS WHERE COURSE_ID = :cid", {"cid": int(d["course_id"])})
            ]
        elif audience == "SELECTED" and d.get("user_ids"):
            recipients = [int(x) for x in d["user_ids"]]

        for uid in recipients:
            push_notification(uid, ntype, title, message, link_url)

        _log_admin(request.user.user_id, "BROADCAST_NOTIFICATION", audience, len(recipients), f"{title} -> {len(recipients)} recipients")
        return Response({"delivered_count": len(recipients), "message": f"Delivered live to {len(recipients)} student(s)!"})


class AdminReportsView(APIView):
    """Filterable & CSV-exportable Admin Analytics Reports across 10 platform domains."""

    permission_classes = [require_admin_module("reports")]

    def get(self, request):
        rtype = str(request.query_params.get("type", "courses")).lower()
        export_fmt = str(request.query_params.get("export", "")).lower()

        queries = {
            "students": "SELECT STUDENT_CODE, FIRST_NAME || ' ' || LAST_NAME AS NAME, EMAIL, STATUS, TOTAL_XP, CURRENT_LEVEL, TO_CHAR(CREATED_AT,'YYYY-MM-DD') AS JOINED FROM LMS_USERS WHERE ROLE='STUDENT' ORDER BY TOTAL_XP DESC",
            "courses": "SELECT c.COURSE_ID, c.TITLE, c.DIFFICULTY, c.IS_PUBLISHED, COUNT(e.ENROLLMENT_ID) AS ENROLLED, SUM(CASE WHEN e.STATUS='COMPLETED' THEN 1 ELSE 0 END) AS COMPLETED FROM LMS_COURSES c LEFT JOIN LMS_ENROLLMENTS e ON e.COURSE_ID=c.COURSE_ID GROUP BY c.COURSE_ID, c.TITLE, c.DIFFICULTY, c.IS_PUBLISHED ORDER BY ENROLLED DESC",
            "enrollments": "SELECT u.STUDENT_CODE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT, c.TITLE AS COURSE, e.STATUS, e.PROGRESS_PCT, TO_CHAR(e.ENROLLED_AT,'YYYY-MM-DD') AS ENROLLED_AT FROM LMS_ENROLLMENTS e JOIN LMS_USERS u ON u.USER_ID=e.USER_ID JOIN LMS_COURSES c ON c.COURSE_ID=e.COURSE_ID ORDER BY e.ENROLLED_AT DESC",
            "completions": "SELECT u.STUDENT_CODE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT, c.TITLE AS COURSE, TO_CHAR(e.COMPLETED_AT,'YYYY-MM-DD') AS COMPLETED_AT FROM LMS_ENROLLMENTS e JOIN LMS_USERS u ON u.USER_ID=e.USER_ID JOIN LMS_COURSES c ON c.COURSE_ID=e.COURSE_ID WHERE e.STATUS='COMPLETED'",
            "assessments": "SELECT u.STUDENT_CODE, c.TITLE AS COURSE, ta.DIFFICULTY, ta.SCORE_PCT, ta.CORRECT_COUNT, ta.TOTAL_QUESTIONS, TO_CHAR(ta.SUBMITTED_AT,'YYYY-MM-DD') AS SUBMITTED_AT FROM LMS_TEST_ATTEMPTS ta JOIN LMS_USERS u ON u.USER_ID=ta.USER_ID JOIN LMS_COURSES c ON c.COURSE_ID=ta.COURSE_ID WHERE ta.STATUS='COMPLETED' ORDER BY ta.SUBMITTED_AT DESC",
            "competitions": "SELECT cp.TITLE AS COMPETITION, u.STUDENT_CODE, cs.SCORE, cs.TIME_TAKEN_SEC, cs.XP_EARNED FROM LMS_COMPETITION_SUBMISSIONS cs JOIN LMS_COMPETITIONS cp ON cp.COMPETITION_ID=cs.COMPETITION_ID JOIN LMS_USERS u ON u.USER_ID=cs.USER_ID ORDER BY cs.SCORE DESC",
            "coding": "SELECT u.STUDENT_CODE, NVL(p.TITLE, s.TITLE) AS PROBLEM, s.LANGUAGE, s.STATUS, s.PASSED_CASES, s.TOTAL_CASES, TO_CHAR(s.CREATED_AT,'YYYY-MM-DD') AS RUN_AT FROM LMS_PLAYGROUND_SUBS s JOIN LMS_USERS u ON u.USER_ID=s.USER_ID LEFT JOIN LMS_CODE_PROBLEMS p ON p.PROBLEM_ID=s.PROBLEM_ID ORDER BY s.CREATED_AT DESC",
            "projects": "SELECT p.TITLE AS PROJECT, u.STUDENT_CODE, ps.SCORE, ps.STATUS, ps.ADDED_TO_PORTFOLIO, ps.REPO_URL FROM LMS_PROJECT_SUBMISSIONS ps JOIN LMS_PROJECTS p ON p.PROJECT_ID=ps.PROJECT_ID JOIN LMS_USERS u ON u.USER_ID=ps.USER_ID ORDER BY ps.SUBMITTED_AT DESC",
            "certificates": "SELECT ct.VERIFICATION_ID, u.STUDENT_CODE, cr.TITLE AS COURSE, ct.FINAL_SCORE, NVL(ct.STATUS,'ACTIVE') AS STATUS, TO_CHAR(ct.ISSUED_AT,'YYYY-MM-DD') AS ISSUED_AT FROM LMS_CERTIFICATES ct JOIN LMS_USERS u ON u.USER_ID=ct.USER_ID JOIN LMS_COURSES cr ON cr.COURSE_ID=ct.COURSE_ID ORDER BY ct.ISSUED_AT DESC",
            "moderation": "SELECT REPORT_ID, REPORTER_NAME, CATEGORY, SUBJECT, STATUS, TO_CHAR(CREATED_AT,'YYYY-MM-DD') AS CREATED_AT FROM LMS_SUPPORT_REPORTS ORDER BY CREATED_AT DESC",
        }
        sql = queries.get(rtype, queries["courses"])
        rows = oracle_db.query(sql)

        if export_fmt == "csv":
            _log_admin(request.user.user_id, "EXPORT_REPORT", "REPORT", None, f"Exported {rtype} CSV ({len(rows)} rows)")
            buf = io.StringIO()
            writer = csv.writer(buf)
            if rows:
                cols = list(rows[0].keys())
                writer.writerow(cols)
                for r in rows:
                    writer.writerow([sanitize_csv_cell(r.get(c, "")) for c in cols])
            resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = f'attachment; filename="lms_report_{rtype}.csv"'
            return resp

        return Response({"type": rtype, "rows": rows, "available_types": list(queries.keys())})


class AdminSecurityRBACView(APIView):
    """Super-Admin ONLY: Manage Admin Accounts, 7 RBAC Role Permissions, Admin Logins & Audit Logs."""

    permission_classes = [require_admin_module("security")]

    def get(self, request):
        if request.user.admin_role != "SUPER_ADMIN":
            return Response({"error": "Only Super Admin can manage Admin RBAC & Security."}, status=status.HTTP_403_FORBIDDEN)

        admins = oracle_db.query(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, ROLE, NVL(ADMIN_ROLE,'SUPER_ADMIN') AS ADMIN_ROLE,
                   STATUS, LAST_LOGIN_AT, CREATED_AT
            FROM LMS_USERS WHERE ROLE = 'ADMIN' ORDER BY USER_ID ASC
            """
        )
        roles = oracle_db.query("SELECT * FROM LMS_ADMIN_ROLE_PERMS ORDER BY ROLE_KEY ASC")
        for r in roles:
            try:
                r["permissions"] = json.loads(r.get("permissions_json") or "[]")
            except Exception:
                r["permissions"] = []
        logins = oracle_db.query(
            """
            SELECT LOGIN_ID, USER_ID, ADMIN_NAME, ADMIN_ROLE, IP_ADDRESS, STATUS, CREATED_AT FROM (
                SELECT l.LOGIN_ID, l.USER_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS ADMIN_NAME,
                       l.ADMIN_ROLE, l.IP_ADDRESS, l.STATUS, l.CREATED_AT
                FROM LMS_ADMIN_LOGINS l JOIN LMS_USERS u ON u.USER_ID = l.USER_ID
                ORDER BY l.CREATED_AT DESC
            ) WHERE ROWNUM <= 25
            """
        )
        audit_logs = oracle_db.query(
            """
            SELECT LOG_ID, ACTION, TARGET_TYPE, TARGET_ID, DETAILS, ADMIN_NAME, CREATED_AT FROM (
                SELECT a.LOG_ID, a.ACTION, a.TARGET_TYPE, a.TARGET_ID, a.DETAILS,
                       u.FIRST_NAME || ' ' || u.LAST_NAME AS ADMIN_NAME, a.CREATED_AT
                FROM LMS_ADMIN_LOGS a JOIN LMS_USERS u ON u.USER_ID = a.ADMIN_USER_ID
                ORDER BY a.CREATED_AT DESC
            ) WHERE ROWNUM <= 40
            """
        )
        return Response({"admins": admins, "roles": roles, "logins": logins, "audit_logs": audit_logs})

    def post(self, request):
        if request.user.admin_role != "SUPER_ADMIN":
            return Response({"error": "Only Super Admin can create or alter Admin accounts."}, status=status.HTTP_403_FORBIDDEN)
        d = request.data or {}
        action = str(d.get("action", "create_admin")).lower()

        if action == "update_role_perms":
            rkey = str(d["role_key"]).upper()
            perms = d.get("permissions", [])
            oracle_db.execute(
                "UPDATE LMS_ADMIN_ROLE_PERMS SET PERMISSIONS_JSON = :pj, UPDATED_AT = CURRENT_TIMESTAMP WHERE ROLE_KEY = :rk",
                {"pj": json.dumps(perms), "rk": rkey},
            )
            _log_admin(request.user.user_id, "UPDATE_RBAC_PERMS", "ROLE", None, f"Updated {rkey} permissions: {perms}")
            return Response({"message": f"Permissions updated for {rkey}."})

        if action == "update_admin":
            target_id = int(d["user_id"])
            if target_id == request.user.user_id and (d.get("status") == "SUSPENDED" or (d.get("admin_role") and d.get("admin_role") != "SUPER_ADMIN")):
                return Response({"error": "Super Admin cannot suspend or demote their own active account."}, status=status.HTTP_400_BAD_REQUEST)
            clauses, binds = [], {"usr_id": target_id}
            if d.get("admin_role"):
                clauses.append("ADMIN_ROLE = :ar")
                binds["ar"] = str(d["admin_role"]).upper()
            if d.get("status"):
                clauses.append("STATUS = :st")
                binds["st"] = str(d["status"]).upper()
            if clauses:
                oracle_db.execute(f"UPDATE LMS_USERS SET {', '.join(clauses)} WHERE USER_ID = :usr_id AND ROLE = 'ADMIN'", binds)
            _log_admin(request.user.user_id, "UPDATE_ADMIN_USER", "ADMIN", target_id, f"Updated admin account {target_id}")
            return Response({"message": "Admin account updated."})

        # Create new Admin account
        email = str(d.get("email", "")).strip().lower()
        first = str(d.get("first_name", "")).strip()
        last = str(d.get("last_name", "")).strip()
        password = str(d.get("password", ""))
        arole = str(d.get("admin_role", "COURSE_ADMIN")).upper()
        if not all([email, first, last, password]):
            return Response({"error": "First name, last name, email, and password are required."}, status=status.HTTP_400_BAD_REQUEST)
        pwd_err = validate_password_strength(password)
        if pwd_err:
            return Response({"error": pwd_err}, status=status.HTTP_400_BAD_REQUEST)
        if oracle_db.query_one("SELECT USER_ID FROM LMS_USERS WHERE LOWER(EMAIL) = LOWER(:em)", {"em": email}):
            return Response({"error": "Email already exists."}, status=status.HTTP_409_CONFLICT)

        code = generate_student_code().replace("LMS-", "ADM-")
        new_id = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_USERS
                (STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, MOBILE_NUMBER, PASSWORD_HASH, ROLE, ADMIN_ROLE, STATUS, IS_VERIFIED)
            VALUES
                (:cd, :fn, :ln, :em, :mob, :ph, 'ADMIN', :ar, 'ACTIVE', 1)
            RETURNING USER_ID INTO :out_id
            """,
            {"cd": code, "fn": first, "ln": last, "em": email, "mob": str(d.get("mobile_number", code))[:20], "ph": hash_secret(password), "ar": arole},
        )
        oracle_db.execute("INSERT INTO LMS_USER_PROFILES (USER_ID) VALUES (:usr_id)", {"usr_id": new_id})
        _log_admin(request.user.user_id, "CREATE_ADMIN", "ADMIN", new_id, f"Created {arole} admin {email}")
        return Response({"user_id": new_id, "admin_role": arole, "message": f"Created {arole} admin account cleanly!"}, status=status.HTTP_201_CREATED)
