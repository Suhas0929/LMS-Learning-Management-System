import json
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS
from .consumers import push_notification
from .gamification import award_xp_once, check_and_grant_achievements, record_qualifying_activity
from .ml_engine import (
    compute_skill_profile_and_gaps,
    generate_personalized_roadmap,
    get_user_roadmap,
    recompute_roadmap_completion,
    schedule_spaced_repetition,
    update_adaptive_topic,
)
from .tasks import dispatch_task, task_recompute_student_skills, task_schedule_revision_reminders

DIAGNOSTIC_QUESTIONS = [
    {
        "id": "d1",
        "skill": "Python",
        "prompt": "What is the time complexity of checking key membership (`k in my_dict`) in Python?",
        "options": ["O(1) average", "O(n log n)", "O(n) always", "O(log n)"],
        "answer": "O(1) average",
    },
    {
        "id": "d2",
        "skill": "Oracle SQL",
        "prompt": "Which Oracle SQL clause prevents ties from leaving numeric gaps in a ranking query?",
        "options": ["RANK()", "DENSE_RANK()", "ROWNUM", "GROUP BY"],
        "answer": "DENSE_RANK()",
    },
    {
        "id": "d3",
        "skill": "Django & REST APIs",
        "prompt": "Why should SQL queries in Django REST APIs always use bind parameters (:usr_id) instead of f-strings?",
        "options": [
            "Prevent SQL injection & enable Oracle plan reuse",
            "Increase HTML rendering speed",
            "Bypass JWT validation",
            "Convert JSON to XML automatically",
        ],
        "answer": "Prevent SQL injection & enable Oracle plan reuse",
    },
    {
        "id": "d4",
        "skill": "React & TypeScript",
        "prompt": "Which React hook persists mutable values across renders without triggering a re-render?",
        "options": ["useState", "useEffect", "useRef", "useMemo"],
        "answer": "useRef",
    },
    {
        "id": "d5",
        "skill": "Data Structures & Algorithms",
        "prompt": "Which data structure best implements Breadth-First Search (BFS) on a graph?",
        "options": ["Stack (LIFO)", "Queue (FIFO)", "Min-Heap", "Trie"],
        "answer": "Queue (FIFO)",
    },
    {
        "id": "d6",
        "skill": "System Design",
        "prompt": "Why do Django platforms pair Celery workers with a Redis broker?",
        "options": [
            "Run heavy/scheduled tasks asynchronously outside HTTP requests",
            "Replace Oracle primary keys",
            "Compile TypeScript in the browser",
            "Disable WebSockets",
        ],
        "answer": "Run heavy/scheduled tasks asynchronously outside HTTP requests",
    },
]


class RoadmapView(APIView):
    """Retrieve or generate/modify an AI-personalized learning roadmap."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        data = get_user_roadmap(uid)
        benchmarks = oracle_db.query("SELECT CAREER_ROLE, DESCRIPTION FROM LMS_CAREER_BENCHMARKS ORDER BY BENCHMARK_ID")
        last_diag = oracle_db.query_one(
            """
            SELECT DIAG_ID, CAREER_GOAL, SCORE_PCT, ASSESSED_LEVEL, CREATED_AT
            FROM (
                SELECT DIAG_ID, CAREER_GOAL, SCORE_PCT, ASSESSED_LEVEL, CREATED_AT
                FROM LMS_INITIAL_ASSESSMENTS
                WHERE USER_ID = :usr_id
                ORDER BY CREATED_AT DESC
            ) WHERE ROWNUM = 1
            """,
            {"usr_id": uid},
        )
        goal_row = oracle_db.query_one(
            "SELECT INTEREST_TAGS, WEEKLY_HOURS FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id",
            {"usr_id": uid},
        )
        return Response(
            {
                **data,
                "available_roles": benchmarks,
                "last_diagnostic": last_diag,
                "learning_goal": goal_row,
            }
        )

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        career_goal = str(d.get("career_goal", "Backend & Oracle Systems Engineer")).strip()[:120]
        skill_level = str(d.get("skill_level", "BEGINNER")).strip().upper()
        interests = str(d.get("interests_text", "Python, Oracle SQL, Django, React")).strip()[:500]

        result = generate_personalized_roadmap(uid, career_goal, skill_level, interests)
        # Sync LMS_LEARNING_GOALS interests automatically
        existing_g = oracle_db.query_one("SELECT GOAL_ID FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id", {"usr_id": uid})
        if existing_g:
            oracle_db.execute(
                "UPDATE LMS_LEARNING_GOALS SET INTEREST_TAGS = :tags, UPDATED_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
                {"tags": interests, "usr_id": uid},
            )
        else:
            oracle_db.execute(
                "INSERT INTO LMS_LEARNING_GOALS (USER_ID, WEEKLY_HOURS, INTEREST_TAGS) VALUES (:usr_id, 6, :tags)",
                {"usr_id": uid, "tags": interests},
            )
        push_notification(
            uid,
            "ROADMAP",
            "Learning Roadmap Updated",
            f"Your AI roadmap for '{career_goal}' ({skill_level}) has been personalized.",
            "/smart-learning",
        )
        return Response({"message": "AI Learning Roadmap generated!", **result})


class RoadmapDiagnosticView(APIView):
    """Conduct initial skill assessment to calibrate AI roadmap & initial skill gaps."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        safe = [
            {"id": q["id"], "skill": q["skill"], "prompt": q["prompt"], "options": q["options"]}
            for q in DIAGNOSTIC_QUESTIONS
        ]
        return Response({"questions": safe})

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        career_goal = str(d.get("career_goal", "Backend & Oracle Systems Engineer")).strip()[:120]
        interests = str(d.get("interests_text", "Python, Oracle SQL, REST APIs")).strip()[:500]
        answers = d.get("answers", {}) or {}

        correct = 0
        skill_scores = {}
        for q in DIAGNOSTIC_QUESTIONS:
            chosen = str(answers.get(q["id"], "")).strip()
            ok = chosen == q["answer"]
            if ok:
                correct += 1
            skill_scores[q["skill"]] = 80.0 if ok else 35.0

        score_pct = round((correct / len(DIAGNOSTIC_QUESTIONS)) * 100.0, 1)
        assessed_level = "ADVANCED" if score_pct >= 80 else ("INTERMEDIATE" if score_pct >= 50 else "BEGINNER")

        oracle_db.execute(
            """
            INSERT INTO LMS_INITIAL_ASSESSMENTS (USER_ID, CAREER_GOAL, SCORE_PCT, ASSESSED_LEVEL, SKILL_SNAPSHOT_JSON)
            VALUES (:usr_id, :cg, :sc, :lvl, :js)
            """,
            {
                "usr_id": uid,
                "cg": career_goal,
                "sc": score_pct,
                "lvl": assessed_level,
                "js": json.dumps(skill_scores),
            },
        )

        # Seed baseline skill profile from diagnostic
        for sk, val in skill_scores.items():
            ex = oracle_db.query_one(
                "SELECT SKILL_PROF_ID FROM LMS_SKILL_PROFILES WHERE USER_ID = :usr_id AND SKILL_NAME = :sn",
                {"usr_id": uid, "sn": sk},
            )
            if ex:
                oracle_db.execute(
                    "UPDATE LMS_SKILL_PROFILES SET CURRENT_SCORE = :cs, SOURCE_SUMMARY = 'Initial Diagnostic', UPDATED_AT = CURRENT_TIMESTAMP WHERE SKILL_PROF_ID = :spid",
                    {"cs": val, "spid": ex["skill_prof_id"]},
                )
            else:
                oracle_db.execute(
                    "INSERT INTO LMS_SKILL_PROFILES (USER_ID, SKILL_NAME, CURRENT_SCORE, TARGET_SCORE, SOURCE_SUMMARY) VALUES (:usr_id, :sn, :cs, 85, 'Initial Diagnostic')",
                    {"usr_id": uid, "sn": sk, "cs": val},
                )

        rm_data = generate_personalized_roadmap(uid, career_goal, assessed_level, interests, diagnostic_score=score_pct)
        xp_ok = award_xp_once(uid, "DIAG_INIT_BONUS", "ROADMAP", None, 40, "Completed Initial Skill Assessment")
        streak = record_qualifying_activity(uid, "DIAGNOSTIC_COMPLETED", 40 if xp_ok else 0)
        dispatch_task(task_recompute_student_skills, uid, career_goal)

        return Response(
            {
                "score_pct": score_pct,
                "correct_count": correct,
                "total": len(DIAGNOSTIC_QUESTIONS),
                "assessed_level": assessed_level,
                "skill_scores": skill_scores,
                "xp_gained": 40 if xp_ok else 0,
                "streak": streak,
                **rm_data,
            }
        )


class RoadmapStepToggleView(APIView):
    """Mark a roadmap step completed and recalculate roadmap completion."""

    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, step_id: int):
        uid = request.user.user_id
        step = oracle_db.query_one(
            """
            SELECT s.STEP_ID, s.ROADMAP_ID, s.IS_COMPLETED, s.TITLE, r.USER_ID
            FROM LMS_ROADMAP_STEPS s
            JOIN LMS_ROADMAPS r ON r.ROADMAP_ID = s.ROADMAP_ID
            WHERE s.STEP_ID = :sid AND r.USER_ID = :usr_id
            """,
            {"sid": step_id, "usr_id": uid},
        )
        if not step:
            return Response({"error": "Roadmap step not found."}, status=status.HTTP_404_NOT_FOUND)

        new_val = 0 if step["is_completed"] else 1
        oracle_db.execute(
            """
            UPDATE LMS_ROADMAP_STEPS
            SET IS_COMPLETED = :nv,
                COMPLETED_AT = CASE WHEN :nv = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE STEP_ID = :sid
            """,
            {"nv": new_val, "sid": step_id},
        )
        pct = recompute_roadmap_completion(step["roadmap_id"])
        xp_gained = 0
        if new_val == 1:
            if award_xp_once(uid, f"RM_STEP_{step_id}", "ROADMAP", step_id, 20, f"Roadmap milestone: {step['title']}"):
                xp_gained = 20
            record_qualifying_activity(uid, "ROADMAP_STEP", xp_gained)

        return Response({"is_completed": bool(new_val), "completion_pct": pct, "xp_gained": xp_gained})


class SkillGapAnalyzerView(APIView):
    """Evaluate technical skills using scikit-learn clustering & career benchmarks."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        role = request.query_params.get("career_role") or None
        report = compute_skill_profile_and_gaps(uid, role)
        return Response(report)


class AdaptivePracticeView(APIView):
    """Adaptive difficulty engine: adjust question difficulty based on topic mastery."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        topic_tag = str(request.query_params.get("topic_tag", "")).strip()

        stats = oracle_db.query(
            """
            SELECT TOPIC_TAG, CURRENT_LEVEL, MASTERY_SCORE, CORRECT_STREAK, ATTEMPT_COUNT, MISTAKE_COUNT, LAST_PRACTICED
            FROM LMS_ADAPTIVE_TOPIC_STATS
            WHERE USER_ID = :usr_id
            ORDER BY MASTERY_SCORE ASC, LAST_PRACTICED DESC
            """,
            {"usr_id": uid},
        )
        topics_rows = oracle_db.query(
            "SELECT DISTINCT NVL(TOPIC_TAG, 'General') AS TOPIC_TAG FROM LMS_QUESTIONS WHERE IS_ACTIVE = 1 ORDER BY TOPIC_TAG"
        )
        available_topics = [r["topic_tag"] for r in topics_rows]

        # Determine recommended topic (lowest mastery or first available)
        rec_topic = topic_tag or (stats[0]["topic_tag"] if stats else (available_topics[0] if available_topics else "Python Basics"))
        topic_stat = next((s for s in stats if s["topic_tag"].lower() == rec_topic.lower()), None)
        adaptive_level = topic_stat["current_level"] if topic_stat else "BEGINNER"
        q_diff = {"BEGINNER": "EASY", "INTERMEDIATE": "MEDIUM", "ADVANCED": "HARD"}.get(adaptive_level, "EASY")

        question = oracle_db.query_one(
            """
            SELECT QUESTION_ID, COURSE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
            FROM (
                SELECT QUESTION_ID, COURSE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM LMS_QUESTIONS
                WHERE IS_ACTIVE = 1
                  AND LOWER(NVL(TOPIC_TAG, 'General')) = LOWER(:tp)
                  AND DIFFICULTY = :qd
                ORDER BY DBMS_RANDOM.VALUE
            ) WHERE ROWNUM = 1
            """,
            {"tp": rec_topic, "qd": q_diff},
        )
        if not question:
            question = oracle_db.query_one(
                """
                SELECT QUESTION_ID, COURSE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM (
                    SELECT QUESTION_ID, COURSE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                    FROM LMS_QUESTIONS
                    WHERE IS_ACTIVE = 1 AND (:tp IS NULL OR LOWER(NVL(TOPIC_TAG, 'General')) = LOWER(:tp))
                    ORDER BY DBMS_RANDOM.VALUE
                ) WHERE ROWNUM = 1
                """,
                {"tp": rec_topic if topic_tag else None},
            )

        if question and question.get("options_json"):
            try:
                question["options"] = json.loads(question["options_json"])
            except Exception:
                question["options"] = []

        recommendations = [
            {
                "topic_tag": s["topic_tag"],
                "action": "Basic Revision Recommended" if float(s["mastery_score"]) < 55 else ("Ready for Advanced Drills" if float(s["mastery_score"]) >= 80 else "Continue Intermediate Practice"),
                "current_level": s["current_level"],
                "mastery_score": s["mastery_score"],
            }
            for s in stats
        ]

        return Response(
            {
                "adaptive_level": adaptive_level,
                "target_difficulty": q_diff,
                "selected_topic": rec_topic,
                "available_topics": available_topics,
                "topic_stats": stats,
                "recommendations": recommendations,
                "question": question,
            }
        )

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        qid = int(d.get("question_id", 0))
        user_ans = str(d.get("answer", "")).strip()

        q = oracle_db.query_one(
            "SELECT QUESTION_ID, TOPIC_TAG, DIFFICULTY, CORRECT_ANSWER, EXPLANATION, XP_VALUE FROM LMS_QUESTIONS WHERE QUESTION_ID = :qid",
            {"qid": qid},
        )
        if not q:
            return Response({"error": "Question not found."}, status=status.HTTP_404_NOT_FOUND)

        is_correct = user_ans.lower() == str(q["correct_answer"]).strip().lower()
        topic = q.get("topic_tag") or "General"
        updated_stat = update_adaptive_topic(uid, topic, is_correct)

        xp_gained = 0
        revision_added = False
        if is_correct:
            # Allow 1 XP award per question per day to keep practice rewarding without infinite spam
            xp_amt = min(30, int(q.get("xp_value") or 15))
            if award_xp_once(uid, f"ADAPT_{qid}_{oracle_db.query_one('SELECT TO_CHAR(SYSDATE, \'YYYYMMDD\') AS D FROM DUAL')['d']}", "ADAPTIVE", qid, xp_amt, f"Adaptive mastery ({updated_stat['current_level']}): {topic}"):
                xp_gained = xp_amt
            record_qualifying_activity(uid, "ADAPTIVE_PRACTICE", xp_gained)
        else:
            schedule_spaced_repetition(uid, topic, "WRONG_QUESTION", quality=1, question_id=qid)
            revision_added = True

        check_and_grant_achievements(uid)
        dispatch_task(task_recompute_student_skills, uid)

        return Response(
            {
                "is_correct": is_correct,
                "correct_answer": q["correct_answer"],
                "explanation": q["explanation"],
                "xp_gained": xp_gained,
                "added_to_revision": revision_added,
                "adaptive_state": updated_stat,
            }
        )


class RevisionSystemView(APIView):
    """Spaced-repetition flashcards, mistake queue, and revision reminder tracker."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        dispatch_task(task_schedule_revision_reminders, uid)

        # Ensure flashcards exist in user's queue if their queue is empty
        cnt_row = oracle_db.query_one("SELECT COUNT(*) AS CNT FROM LMS_REVISION_QUEUE WHERE USER_ID = :usr_id", {"usr_id": uid}) or {"cnt": 0}
        if int(cnt_row["cnt"]) == 0:
            cards = oracle_db.query("SELECT CARD_ID, TOPIC_TAG FROM LMS_FLASHCARDS WHERE ROWNUM <= 5")
            for c in cards:
                schedule_spaced_repetition(uid, c["topic_tag"], "FLASHCARD", quality=3, card_id=c["card_id"])
                oracle_db.execute(
                    "UPDATE LMS_REVISION_QUEUE SET NEXT_REVIEW_AT = CURRENT_TIMESTAMP, STATUS = 'DUE' WHERE USER_ID = :usr_id AND CARD_ID = :cid",
                    {"usr_id": uid, "cid": c["card_id"]},
                )

        queue = oracle_db.query(
            """
            SELECT rq.REVISION_ID, rq.TOPIC_TAG, rq.SOURCE_TYPE, rq.QUESTION_ID, rq.CARD_ID,
                   rq.EASE_FACTOR, rq.INTERVAL_DAYS, rq.REPETITIONS, rq.MISTAKE_COUNT,
                   rq.NEXT_REVIEW_AT, rq.LAST_REVIEWED_AT, rq.STATUS,
                   q.PROMPT_TEXT AS Q_PROMPT, q.OPTIONS_JSON AS Q_OPTIONS, q.CORRECT_ANSWER AS Q_ANSWER, q.EXPLANATION AS Q_EXPLANATION,
                   f.FRONT_TEXT AS CARD_FRONT, f.BACK_TEXT AS CARD_BACK, f.DIFFICULTY AS CARD_DIFF
            FROM LMS_REVISION_QUEUE rq
            LEFT JOIN LMS_QUESTIONS q ON q.QUESTION_ID = rq.QUESTION_ID
            LEFT JOIN LMS_FLASHCARDS f ON f.CARD_ID = rq.CARD_ID
            WHERE rq.USER_ID = :usr_id
            ORDER BY CASE WHEN rq.NEXT_REVIEW_AT <= CURRENT_TIMESTAMP AND rq.STATUS = 'DUE' THEN 0 ELSE 1 END,
                     rq.MISTAKE_COUNT DESC, rq.NEXT_REVIEW_AT ASC
            """,
            {"usr_id": uid},
        )
        for item in queue:
            if item.get("q_options"):
                try:
                    item["q_options_list"] = json.loads(item["q_options"])
                except Exception:
                    item["q_options_list"] = []

        mistake_topics = oracle_db.query(
            """
            SELECT TOPIC_TAG, SUM(MISTAKE_COUNT) AS TOTAL_MISTAKES,
                   SUM(CASE WHEN STATUS = 'DUE' THEN 1 ELSE 0 END) AS DUE_ITEMS,
                   SUM(CASE WHEN STATUS = 'MASTERED' THEN 1 ELSE 0 END) AS MASTERED_ITEMS
            FROM LMS_REVISION_QUEUE
            WHERE USER_ID = :usr_id
            GROUP BY TOPIC_TAG
            ORDER BY TOTAL_MISTAKES DESC
            """,
            {"usr_id": uid},
        )
        flashcards = oracle_db.query(
            """
            SELECT f.CARD_ID, f.TOPIC_TAG, f.FRONT_TEXT, f.BACK_TEXT, f.DIFFICULTY, c.TITLE AS COURSE_TITLE
            FROM LMS_FLASHCARDS f
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = f.COURSE_ID
            ORDER BY f.CARD_ID DESC
            """
        )

        due_now = sum(1 for item in queue if item["status"] == "DUE")
        mastered = sum(1 for item in queue if item["status"] == "MASTERED")

        return Response(
            {
                "summary": {
                    "total_items": len(queue),
                    "due_now": due_now,
                    "mastered": mastered,
                    "retention_pct": round((mastered / max(1, len(queue))) * 100, 1),
                },
                "queue": queue,
                "mistake_topics": mistake_topics,
                "flashcards": flashcards,
            }
        )

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        rev_id = d.get("revision_id")
        card_id = d.get("card_id")
        quality = int(d.get("quality", 4))

        if rev_id:
            item = oracle_db.query_one(
                "SELECT * FROM LMS_REVISION_QUEUE WHERE REVISION_ID = :rid AND USER_ID = :usr_id",
                {"rid": int(rev_id), "usr_id": uid},
            )
            if not item:
                return Response({"error": "Revision item not found."}, status=status.HTTP_404_NOT_FOUND)
            res = schedule_spaced_repetition(
                uid,
                item["topic_tag"],
                item["source_type"],
                quality,
                question_id=item.get("question_id"),
                card_id=item.get("card_id"),
            )
            topic = item["topic_tag"]
        elif card_id:
            card = oracle_db.query_one("SELECT CARD_ID, TOPIC_TAG FROM LMS_FLASHCARDS WHERE CARD_ID = :cid", {"cid": int(card_id)})
            if not card:
                return Response({"error": "Flashcard not found."}, status=status.HTTP_404_NOT_FOUND)
            res = schedule_spaced_repetition(uid, card["topic_tag"], "FLASHCARD", quality, card_id=card["card_id"])
            topic = card["topic_tag"]
        else:
            return Response({"error": "revision_id or card_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        update_adaptive_topic(uid, topic, quality >= 3)
        today_str = oracle_db.query_one("SELECT TO_CHAR(SYSDATE, 'YYYYMMDD') AS D FROM DUAL")["d"]
        xp_gained = 0
        if award_xp_once(uid, f"REV_{res['revision_id']}_{today_str}", "REVISION", res["revision_id"], 15, f"Spaced repetition review: {topic}"):
            xp_gained = 15
        streak = record_qualifying_activity(uid, "SMART_REVISION", xp_gained)
        return Response({"message": "Revision scheduled via SM-2!", "xp_gained": xp_gained, "streak": streak, **res})


class FlashcardsCreateView(APIView):
    """Create a study flashcard for spaced repetition."""

    permission_classes = [IsAuthenticatedLMS]

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        topic = str(d.get("topic_tag", "")).strip()[:80]
        front = str(d.get("front_text", "")).strip()[:500]
        back = str(d.get("back_text", "")).strip()
        diff = str(d.get("difficulty", "INTERMEDIATE")).upper()
        if not (topic and front and back):
            return Response({"error": "topic_tag, front_text, and back_text are required."}, status=status.HTTP_400_BAD_REQUEST)

        cid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_FLASHCARDS (COURSE_ID, TOPIC_TAG, FRONT_TEXT, BACK_TEXT, DIFFICULTY, CREATED_BY)
            VALUES (:crs, :tp, :fr, :bk, :df, :usr_id)
            RETURNING CARD_ID INTO :out_id
            """,
            {
                "crs": d.get("course_id") or None,
                "tp": topic,
                "fr": front,
                "bk": back,
                "df": diff if diff in ("BEGINNER", "INTERMEDIATE", "ADVANCED") else "INTERMEDIATE",
                "usr_id": uid,
            },
        )
        schedule_spaced_repetition(uid, topic, "FLASHCARD", quality=2, card_id=cid)
        oracle_db.execute(
            "UPDATE LMS_REVISION_QUEUE SET NEXT_REVIEW_AT = CURRENT_TIMESTAMP, STATUS = 'DUE' WHERE USER_ID = :usr_id AND CARD_ID = :cid",
            {"usr_id": uid, "cid": cid},
        )
        return Response({"card_id": cid, "message": "Flashcard added to your revision deck!"}, status=status.HTTP_201_CREATED)


class NotificationsView(APIView):
    """Retrieve and mark real-time LMS notifications read."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        rows = oracle_db.query(
            """
            SELECT NOTIF_ID, NOTIF_TYPE, TITLE, MESSAGE, LINK_URL, IS_READ, CREATED_AT
            FROM (
                SELECT NOTIF_ID, NOTIF_TYPE, TITLE, MESSAGE, LINK_URL, IS_READ, CREATED_AT
                FROM LMS_NOTIFICATIONS
                WHERE USER_ID = :usr_id
                ORDER BY CREATED_AT DESC
            ) WHERE ROWNUM <= 25
            """,
            {"usr_id": uid},
        )
        unread = sum(1 for r in rows if not r["is_read"])
        return Response({"notifications": rows, "unread_count": unread})

    def post(self, request):
        uid = request.user.user_id
        nid = (request.data or {}).get("notif_id")
        if nid:
            oracle_db.execute(
                "UPDATE LMS_NOTIFICATIONS SET IS_READ = 1 WHERE NOTIF_ID = :nid AND USER_ID = :usr_id",
                {"nid": int(nid), "usr_id": uid},
            )
        else:
            oracle_db.execute(
                "UPDATE LMS_NOTIFICATIONS SET IS_READ = 1 WHERE USER_ID = :usr_id",
                {"usr_id": uid},
            )
        return Response({"message": "Notifications marked as read."})
