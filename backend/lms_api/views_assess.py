import json
import oracledb
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS
from .gamification import (
    award_xp_once,
    check_and_grant_achievements,
    record_qualifying_activity,
)
from .ml_engine import schedule_spaced_repetition, update_adaptive_topic
from .sandbox_runner import execute_sandboxed_code
from .tasks import dispatch_task, task_recompute_student_skills, task_schedule_revision_reminders


class StartRandomizedTestView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request):
        uid = request.user.user_id
        course_id = int(request.data.get("course_id", 0))
        difficulty = str(request.data.get("difficulty", "EASY")).upper()
        topic_tag = str(request.data.get("topic_tag", "")).strip()

        if difficulty not in ("EASY", "MEDIUM", "HARD"):
            return Response({"error": "Difficulty must be EASY, MEDIUM, or HARD."}, status=status.HTTP_400_BAD_REQUEST)

        # Enforce configurable daily test limit per course per student
        limit_row = oracle_db.query_one(
            "SELECT SETTING_VALUE FROM LMS_SETTINGS WHERE SETTING_KEY = 'DAILY_TEST_LIMIT'"
        )
        daily_limit = int(limit_row["setting_value"]) if limit_row else 3

        used_today_row = oracle_db.query_one(
            """
            SELECT COUNT(*) AS CNT
            FROM LMS_TEST_ATTEMPTS
            WHERE USER_ID = :usr_id
              AND COURSE_ID = :cid
              AND TRUNC(STARTED_AT) = TRUNC(SYSDATE)
            """,
            {"usr_id": uid, "cid": course_id},
        )
        used_today = int(used_today_row["cnt"]) if used_today_row else 0
        if used_today >= daily_limit:
            return Response(
                {
                    "error": f"Daily limit reached: maximum {daily_limit} tests per course per day.",
                    "used_today": used_today,
                    "daily_limit": daily_limit,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        # Pull randomized questions from Oracle DB
        topic_clause = "AND LOWER(TOPIC_TAG) = LOWER(:topic)" if topic_tag else ""
        binds = {"cid": course_id, "diff": difficulty}
        if topic_tag:
            binds["topic"] = topic_tag

        questions = oracle_db.query(
            f"""
            SELECT QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE,
                   DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
            FROM (
                SELECT QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE,
                       DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM LMS_QUESTIONS
                WHERE COURSE_ID = :cid
                  AND DIFFICULTY = :diff
                  AND IS_ACTIVE = 1
                  {topic_clause}
                ORDER BY DBMS_RANDOM.VALUE
            )
            WHERE ROWNUM <= 5
            """,
            binds,
        )
        if not questions:
            # Fallback to any active questions in this course if exact difficulty/topic has few items
            questions = oracle_db.query(
                """
                SELECT QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE,
                       DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM (
                    SELECT QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE,
                           DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                    FROM LMS_QUESTIONS
                    WHERE COURSE_ID = :cid AND IS_ACTIVE = 1
                    ORDER BY DBMS_RANDOM.VALUE
                )
                WHERE ROWNUM <= 5
                """,
                {"cid": course_id},
            )
        if not questions:
            return Response({"error": "No questions available in the question bank for this course yet."}, status=status.HTTP_404_NOT_FOUND)

        time_limit_sec = 600 if difficulty == "EASY" else (720 if difficulty == "MEDIUM" else 900)
        attempt_id = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_TEST_ATTEMPTS
                (USER_ID, COURSE_ID, DIFFICULTY, TOTAL_QUESTIONS, TIME_LIMIT_SEC, STATUS)
            VALUES
                (:usr_id, :cid, :diff, :tot, :tlim, 'IN_PROGRESS')
            RETURNING ATTEMPT_ID INTO :out_id
            """,
            {
                "usr_id": uid,
                "cid": course_id,
                "diff": difficulty,
                "tot": len(questions),
                "tlim": time_limit_sec,
            },
        )

        # Pre-create answer slots so only these randomized questions belong to this attempt
        for q in questions:
            oracle_db.execute(
                "INSERT INTO LMS_TEST_ANSWERS (ATTEMPT_ID, QUESTION_ID) VALUES (:aid, :qid)",
                {"aid": attempt_id, "qid": q["question_id"]},
            )
            if q.get("options_json"):
                try:
                    q["options"] = json.loads(q["options_json"])
                except Exception:
                    q["options"] = []
            else:
                q["options"] = []

        return Response(
            {
                "attempt_id": attempt_id,
                "difficulty": difficulty,
                "time_limit_sec": time_limit_sec,
                "remaining_today": max(0, daily_limit - (used_today + 1)),
                "questions": questions,
            },
            status=status.HTTP_201_CREATED,
        )


class SubmitTestAttemptView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, attempt_id: int):
        uid = request.user.user_id
        answers_map = request.data.get("answers", {})
        time_taken_sec = int(request.data.get("time_taken_sec", 0))

        attempt = oracle_db.query_one(
            "SELECT * FROM LMS_TEST_ATTEMPTS WHERE ATTEMPT_ID = :aid AND USER_ID = :usr_id",
            {"aid": attempt_id, "usr_id": uid},
        )
        if not attempt:
            return Response({"error": "Test attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        if attempt["status"] != "IN_PROGRESS":
            return Response({"error": "This test attempt has already been submitted."}, status=status.HTTP_400_BAD_REQUEST)

        attempt_questions = oracle_db.query(
            """
            SELECT q.QUESTION_ID, q.TOPIC_TAG, q.QUESTION_TYPE, q.CORRECT_ANSWER,
                   q.EXPLANATION, q.XP_VALUE, q.PROMPT_TEXT
            FROM LMS_TEST_ANSWERS ta
            JOIN LMS_QUESTIONS q ON q.QUESTION_ID = ta.QUESTION_ID
            WHERE ta.ATTEMPT_ID = :aid
            """,
            {"aid": attempt_id},
        )

        correct_count = 0
        total_xp_potential = 0
        topic_breakdown = {}
        results = []

        for q in attempt_questions:
            qid = str(q["question_id"])
            user_ans = str(answers_map.get(qid, "")).strip()
            is_correct = 0

            if q["question_type"] == "CODING" and user_ans:
                exec_res = execute_sandboxed_code("python", user_ans)
                if not exec_res["stderr"] and exec_res["stdout"].strip() == str(q["correct_answer"]).strip():
                    is_correct = 1
            elif user_ans.lower() == str(q["correct_answer"]).strip().lower():
                is_correct = 1

            if is_correct:
                correct_count += 1
                total_xp_potential += int(q["xp_value"])

            topic = q.get("topic_tag") or "General"
            if topic not in topic_breakdown:
                topic_breakdown[topic] = {"correct": 0, "total": 0}
            topic_breakdown[topic]["total"] += 1
            topic_breakdown[topic]["correct"] += is_correct

            oracle_db.execute(
                """
                UPDATE LMS_TEST_ANSWERS
                SET USER_ANSWER = :ans, IS_CORRECT = :corr
                WHERE ATTEMPT_ID = :aid AND QUESTION_ID = :qid
                """,
                {"ans": user_ans[:950], "corr": is_correct, "aid": attempt_id, "qid": q["question_id"]},
            )
            update_adaptive_topic(uid, topic, bool(is_correct))
            if not is_correct:
                schedule_spaced_repetition(uid, topic, "WRONG_QUESTION", quality=1, question_id=q["question_id"])
            results.append(
                {
                    "question_id": q["question_id"],
                    "prompt_text": q["prompt_text"],
                    "topic_tag": topic,
                    "user_answer": user_ans,
                    "correct_answer": q["correct_answer"],
                    "is_correct": bool(is_correct),
                    "explanation": q["explanation"],
                }
            )

        total_q = max(1, len(attempt_questions))
        score_pct = round((correct_count / total_q) * 100.0, 2)

        oracle_db.execute(
            """
            UPDATE LMS_TEST_ATTEMPTS
            SET CORRECT_COUNT = :corr, SCORE_PCT = :pct, XP_EARNED = :xp,
                TIME_TAKEN_SEC = :tt, STATUS = 'COMPLETED', SUBMITTED_AT = CURRENT_TIMESTAMP
            WHERE ATTEMPT_ID = :aid
            """,
            {
                "corr": correct_count,
                "pct": score_pct,
                "xp": total_xp_potential,
                "tt": time_taken_sec,
                "aid": attempt_id,
            },
        )

        awarded = award_xp_once(
            user_id=uid,
            event_key=f"TEST_{attempt_id}",
            source_type="TEST",
            source_id=attempt_id,
            xp_amount=total_xp_potential,
            description=f"Scored {score_pct}% on {attempt['difficulty']} course assessment",
        )
        xp_gained = total_xp_potential if awarded else 0
        streak_info = record_qualifying_activity(uid, "TEST_COMPLETED", xp_gained)
        new_achievements = check_and_grant_achievements(uid)
        dispatch_task(task_recompute_student_skills, uid)
        dispatch_task(task_schedule_revision_reminders, uid)

        strengths = [t for t, v in topic_breakdown.items() if (v["correct"] / v["total"]) >= 0.7]
        weaknesses = [t for t, v in topic_breakdown.items() if (v["correct"] / v["total"]) < 0.7]

        return Response(
            {
                "attempt_id": attempt_id,
                "score_pct": score_pct,
                "correct_count": correct_count,
                "total_questions": len(attempt_questions),
                "xp_gained": xp_gained,
                "streak": streak_info,
                "new_achievements": new_achievements,
                "strengths": strengths,
                "weaknesses": weaknesses,
                "results": results,
            }
        )


class TestHistoryView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        attempts = oracle_db.query(
            """
            SELECT ta.ATTEMPT_ID, ta.COURSE_ID, c.TITLE AS COURSE_TITLE, ta.DIFFICULTY,
                   ta.TOTAL_QUESTIONS, ta.CORRECT_COUNT, ta.SCORE_PCT, ta.XP_EARNED,
                   ta.TIME_TAKEN_SEC, ta.STATUS, ta.STARTED_AT, ta.SUBMITTED_AT
            FROM LMS_TEST_ATTEMPTS ta
            JOIN LMS_COURSES c ON c.COURSE_ID = ta.COURSE_ID
            WHERE ta.USER_ID = :usr_id
            ORDER BY ta.STARTED_AT DESC
            """,
            {"usr_id": uid},
        )
        # Topic strength/weakness aggregation
        topic_stats = oracle_db.query(
            """
            SELECT NVL(q.TOPIC_TAG, 'General') AS TOPIC_TAG,
                   COUNT(*) AS TOTAL_ANSWERS,
                   SUM(tan.IS_CORRECT) AS CORRECT_ANSWERS,
                   ROUND(AVG(tan.IS_CORRECT) * 100, 1) AS ACCURACY_PCT
            FROM LMS_TEST_ANSWERS tan
            JOIN LMS_TEST_ATTEMPTS ta ON ta.ATTEMPT_ID = tan.ATTEMPT_ID
            JOIN LMS_QUESTIONS q ON q.QUESTION_ID = tan.QUESTION_ID
            WHERE ta.USER_ID = :usr_id AND ta.STATUS = 'COMPLETED'
            GROUP BY NVL(q.TOPIC_TAG, 'General')
            ORDER BY ACCURACY_PCT DESC
            """,
            {"usr_id": uid},
        )

        courses = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.DIFFICULTY,
                   (SELECT COUNT(*) FROM LMS_TEST_ATTEMPTS ta
                    WHERE ta.USER_ID = :usr_id AND ta.COURSE_ID = c.COURSE_ID AND TRUNC(ta.STARTED_AT) = TRUNC(SYSDATE)) AS USED_TODAY
            FROM LMS_COURSES c
            WHERE c.IS_PUBLISHED = 1
            ORDER BY c.COURSE_ID ASC
            """,
            {"usr_id": uid},
        )
        limit_row = oracle_db.query_one(
            "SELECT SETTING_VALUE FROM LMS_SETTINGS WHERE SETTING_KEY = 'DAILY_TEST_LIMIT'"
        )
        daily_limit = int(limit_row["setting_value"]) if limit_row else 3

        return Response(
            {
                "attempts": attempts,
                "topic_stats": topic_stats,
                "courses": courses,
                "daily_limit": daily_limit,
            }
        )


class AssignmentsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        rows = oracle_db.query(
            """
            SELECT a.ASSIGNMENT_ID, a.COURSE_ID, c.TITLE AS COURSE_TITLE, a.TITLE,
                   a.DESCRIPTION, a.DIFFICULTY, a.XP_REWARD, a.DUE_DATE,
                   s.SUBMISSION_ID, s.SUBMISSION_TEXT, s.CODE_URL, s.STATUS AS SUB_STATUS,
                   s.SCORE, s.FEEDBACK, s.SUBMITTED_AT
            FROM LMS_ASSIGNMENTS a
            JOIN LMS_COURSES c ON c.COURSE_ID = a.COURSE_ID
            LEFT JOIN LMS_ASSIGNMENT_SUBS s
              ON s.ASSIGNMENT_ID = a.ASSIGNMENT_ID AND s.USER_ID = :usr_id
            WHERE a.IS_PUBLISHED = 1
            ORDER BY a.ASSIGNMENT_ID ASC
            """,
            {"usr_id": uid},
        )
        return Response({"assignments": rows})


class SubmitAssignmentView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, assignment_id: int):
        uid = request.user.user_id
        submission_text = str(request.data.get("submission_text", "")).strip()
        code_url = str(request.data.get("code_url", "")).strip()

        if not submission_text and not code_url:
            return Response({"error": "Provide solution notes or a repository/code link."}, status=status.HTTP_400_BAD_REQUEST)

        asg = oracle_db.query_one(
            "SELECT ASSIGNMENT_ID, TITLE, XP_REWARD FROM LMS_ASSIGNMENTS WHERE ASSIGNMENT_ID = :aid AND IS_PUBLISHED = 1",
            {"aid": assignment_id},
        )
        if not asg:
            return Response({"error": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)

        existing = oracle_db.query_one(
            "SELECT SUBMISSION_ID FROM LMS_ASSIGNMENT_SUBS WHERE ASSIGNMENT_ID = :aid AND USER_ID = :usr_id",
            {"aid": assignment_id, "usr_id": uid},
        )
        if existing:
            oracle_db.execute(
                """
                UPDATE LMS_ASSIGNMENT_SUBS
                SET SUBMISSION_TEXT = :txt, CODE_URL = :url, STATUS = 'SUBMITTED', SUBMITTED_AT = CURRENT_TIMESTAMP
                WHERE SUBMISSION_ID = :sid
                """,
                {"txt": submission_text, "url": code_url, "sid": existing["submission_id"]},
            )
        else:
            oracle_db.execute(
                """
                INSERT INTO LMS_ASSIGNMENT_SUBS (ASSIGNMENT_ID, USER_ID, SUBMISSION_TEXT, CODE_URL, STATUS)
                VALUES (:aid, :usr_id, :txt, :url, 'SUBMITTED')
                """,
                {"aid": assignment_id, "usr_id": uid, "txt": submission_text, "url": code_url},
            )

        awarded = award_xp_once(
            user_id=uid,
            event_key=f"ASG_{assignment_id}",
            source_type="ASSIGNMENT",
            source_id=assignment_id,
            xp_amount=int(asg["xp_reward"]),
            description=f"Submitted assignment: {asg['title']}",
        )
        xp_gained = int(asg["xp_reward"]) if awarded else 0
        streak_info = record_qualifying_activity(uid, "ASSIGNMENT_SUBMITTED", xp_gained)
        new_achievements = check_and_grant_achievements(uid)

        return Response(
            {
                "message": "Assignment submitted successfully!",
                "xp_gained": xp_gained,
                "streak": streak_info,
                "new_achievements": new_achievements,
            }
        )


class CareerGuidanceView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        summary = oracle_db.query_one(
            """
            SELECT
                u.TOTAL_XP, u.CURRENT_LEVEL,
                (SELECT COUNT(*) FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED') AS COMPLETED_COURSES,
                (SELECT COUNT(*) FROM LMS_CERTIFICATES WHERE USER_ID = :usr_id) AS CERTIFICATES_CNT,
                NVL((SELECT ROUND(AVG(SCORE_PCT), 1) FROM LMS_TEST_ATTEMPTS WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED'), 0) AS AVG_QUIZ_SCORE
            FROM LMS_USERS u
            WHERE u.USER_ID = :usr_id
            """,
            {"usr_id": uid},
        ) or {}

        weak_topics = oracle_db.query(
            """
            SELECT NVL(q.TOPIC_TAG, 'General') AS TOPIC_TAG,
                   ROUND(AVG(tan.IS_CORRECT) * 100, 1) AS ACCURACY_PCT
            FROM LMS_TEST_ANSWERS tan
            JOIN LMS_TEST_ATTEMPTS ta ON ta.ATTEMPT_ID = tan.ATTEMPT_ID
            JOIN LMS_QUESTIONS q ON q.QUESTION_ID = tan.QUESTION_ID
            WHERE ta.USER_ID = :usr_id AND ta.STATUS = 'COMPLETED'
            GROUP BY NVL(q.TOPIC_TAG, 'General')
            HAVING AVG(tan.IS_CORRECT) < 0.75
            """,
            {"usr_id": uid},
        )

        readiness = min(
            100,
            round(
                int(summary.get("completed_courses") or 0) * 20
                + float(summary.get("avg_quiz_score") or 0) * 0.4
                + min(40, int(summary.get("total_xp") or 0) / 100)
            ),
        )

        roadmaps = [
            {
                "track": "Backend & Database Engineer",
                "steps": [
                    "Python Programming: Zero to Industry",
                    "Oracle SQL & Database Architecture",
                    "Django & REST API Engineering",
                    "Data Structures & Algorithms Mastery",
                ],
                "target_roles": ["Python Developer", "Oracle Database Developer", "Backend Engineer"],
            },
            {
                "track": "Full-Stack Product Engineer",
                "steps": [
                    "Full-Stack React & TypeScript",
                    "Python Programming: Zero to Industry",
                    "Oracle SQL & Database Architecture",
                    "System Design & Cloud Deployment",
                ],
                "target_roles": ["Full-Stack Developer", "Frontend Engineer", "Software Engineer"],
            },
        ]

        return Response(
            {
                "job_readiness_pct": readiness,
                "summary": summary,
                "skill_gaps": weak_topics,
                "roadmaps": roadmaps,
                "interview_tips": [
                    "Practice explaining time & space complexity (Big-O) before coding.",
                    "Be ready to explain Oracle analytic functions (DENSE_RANK vs RANK) and bind variables.",
                    "Showcase completed LMS certificates and GitHub projects on your public profile.",
                ],
                "resume_checklist": [
                    "Include your verified LMS Certificate IDs.",
                    "Quantify project outcomes and algorithmic optimizations.",
                    "Link GitHub, LeetCode, HackerRank, and LinkedIn in your LMS Profile.",
                ],
            }
        )
