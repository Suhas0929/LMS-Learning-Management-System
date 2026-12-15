import calendar
import datetime
import oracledb
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS, generate_verification_id
from .gamification import (
    award_xp_once,
    check_and_grant_achievements,
    record_qualifying_activity,
)
from .sandbox_runner import execute_sandboxed_code
from .security_utils import sanitize_http_url, sanitize_plain_text
from .ml_engine import get_user_roadmap
from .tasks import dispatch_task, task_recompute_student_skills
from .views_courses import UnenrollCourseView


class StudentDashboardView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        now = datetime.date.today()
        year = int(request.query_params.get("year", now.year))
        month = int(request.query_params.get("month", now.month))

        user_stats = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.ROLE,
                   u.TOTAL_XP, u.CURRENT_LEVEL,
                   p.AVATAR_URL, p.THEME_PREF,
                   NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                   NVL(s.LONGEST_STREAK, 0) AS LONGEST_STREAK,
                   (
                       SELECT rk FROM (
                           SELECT USER_ID, DENSE_RANK() OVER (ORDER BY TOTAL_XP DESC, USER_ID ASC) AS rk
                           FROM LMS_USERS
                           WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE'
                       ) WHERE USER_ID = u.USER_ID
                   ) AS GLOBAL_RANK
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
            WHERE u.USER_ID = :usr_id
            """,
            {"usr_id": uid},
        )

        # Enrollments with current module & completed lessons
        enrollments = oracle_db.query(
            """
            SELECT e.ENROLLMENT_ID, e.COURSE_ID, e.STATUS, e.PROGRESS_PCT,
                   e.CURRENT_MOD_ID, e.CURRENT_LSN_ID,
                   c.TITLE AS COURSE_TITLE, c.SLUG, c.THUMBNAIL_URL, c.DIFFICULTY, c.XP_REWARD,
                   m.TITLE AS CURRENT_MODULE_TITLE,
                   (SELECT COUNT(*) FROM LMS_LESSONS l WHERE l.COURSE_ID = c.COURSE_ID AND l.IS_PUBLISHED = 1) AS TOTAL_LESSONS,
                   (SELECT COUNT(*) FROM LMS_LESSON_PROGRESS lp WHERE lp.COURSE_ID = c.COURSE_ID AND lp.USER_ID = e.USER_ID AND lp.IS_COMPLETED = 1) AS COMPLETED_LESSONS
            FROM LMS_ENROLLMENTS e
            JOIN LMS_COURSES c ON c.COURSE_ID = e.COURSE_ID
            LEFT JOIN LMS_MODULES m ON m.MODULE_ID = e.CURRENT_MOD_ID
            WHERE e.USER_ID = :usr_id
            ORDER BY e.ENROLLED_AT DESC
            """,
            {"usr_id": uid},
        )
        ongoing_courses = [e for e in enrollments if e["status"] == "ONGOING"][:5]
        completed_courses = [e for e in enrollments if e["status"] == "COMPLETED"]

        # Today's Challenge
        today_challenge = oracle_db.query_one(
            """
            SELECT dc.CHALLENGE_ID, dc.CHALLENGE_DATE, dc.TITLE, dc.DESCRIPTION,
                   dc.LANGUAGE, dc.DIFFICULTY, dc.TIME_LIMIT_MIN, dc.XP_REWARD,
                   dc.STARTER_CODE, dc.HINT_TEXT,
                   NVL(sub.IS_PASSED, 0) AS IS_COMPLETED
            FROM LMS_DAILY_CHALLENGES dc
            LEFT JOIN LMS_DAILY_CHAL_SUBS sub
              ON sub.CHALLENGE_ID = dc.CHALLENGE_ID AND sub.USER_ID = :usr_id
            WHERE dc.CHALLENGE_DATE = TRUNC(SYSDATE)
            """,
            {"usr_id": uid},
        )

        # Learning Efficiency Metrics
        quiz_stats = oracle_db.query_one(
            """
            SELECT NVL(ROUND(AVG(SCORE_PCT), 1), 0) AS QUIZ_ACCURACY,
                   COUNT(*) AS COMPLETED_TESTS
            FROM LMS_TEST_ATTEMPTS
            WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED'
            """,
            {"usr_id": uid},
        ) or {"quiz_accuracy": 0, "completed_tests": 0}

        active_days_row = oracle_db.query_one(
            """
            SELECT COUNT(*) AS ACTIVE_DAYS
            FROM LMS_DAILY_ACTIVITY
            WHERE USER_ID = :usr_id AND ACTIVITY_DATE >= TRUNC(SYSDATE) - 29
            """,
            {"usr_id": uid},
        ) or {"active_days": 0}

        incomplete_asg_row = oracle_db.query_one(
            """
            SELECT COUNT(*) AS INCOMPLETE_COUNT
            FROM LMS_ASSIGNMENTS a
            JOIN LMS_ENROLLMENTS e ON e.COURSE_ID = a.COURSE_ID AND e.USER_ID = :usr_id
            WHERE a.IS_PUBLISHED = 1
              AND NOT EXISTS (
                  SELECT 1 FROM LMS_ASSIGNMENT_SUBS s
                  WHERE s.ASSIGNMENT_ID = a.ASSIGNMENT_ID AND s.USER_ID = :usr_id
              )
            """,
            {"usr_id": uid},
        ) or {"incomplete_count": 0}

        weekly_xp = oracle_db.query(
            """
            SELECT TO_CHAR(ACTIVITY_DATE, 'Dy') AS DAY_LABEL,
                   TO_CHAR(ACTIVITY_DATE, 'YYYY-MM-DD') AS ACT_DATE,
                   XP_EARNED
            FROM LMS_DAILY_ACTIVITY
            WHERE USER_ID = :usr_id AND ACTIVITY_DATE >= TRUNC(SYSDATE) - 6
            ORDER BY ACTIVITY_DATE ASC
            """,
            {"usr_id": uid},
        )

        quiz_acc = float(quiz_stats.get("quiz_accuracy") or 0)
        active_days = int(active_days_row.get("active_days") or 0)
        consistency_score = min(100.0, (active_days / 15.0) * 100.0)
        efficiency_pct = round((quiz_acc * 0.6) + (consistency_score * 0.4), 1)

        # Monthly Calendar Activities
        month_start = datetime.date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        month_end = datetime.date(year, month, last_day)

        month_activities = oracle_db.query(
            """
            SELECT TO_CHAR(ACTIVITY_DATE, 'YYYY-MM-DD') AS ACT_DATE,
                   ACTIVITY_TYPE, XP_EARNED
            FROM LMS_DAILY_ACTIVITY
            WHERE USER_ID = :usr_id
              AND ACTIVITY_DATE BETWEEN :mstart AND :mend
            ORDER BY ACTIVITY_DATE ASC
            """,
            {"usr_id": uid, "mstart": month_start, "mend": month_end},
        )

        # Global & Weekly Top 5 Leaderboard
        global_lb = oracle_db.query(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, AVATAR_URL,
                   TOTAL_XP AS XP_POINTS, CURRENT_STREAK, RANK_POS
            FROM (
                SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                       p.AVATAR_URL, u.TOTAL_XP,
                       NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                       DENSE_RANK() OVER (ORDER BY u.TOTAL_XP DESC, u.USER_ID ASC) AS RANK_POS
                FROM LMS_USERS u
                LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
                LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
                WHERE u.ROLE = 'STUDENT' AND u.STATUS = 'ACTIVE'
            )
            WHERE ROWNUM <= 8
            """
        )

        weekly_lb = oracle_db.query(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, AVATAR_URL,
                   WEEKLY_XP AS XP_POINTS, CURRENT_STREAK, RANK_POS
            FROM (
                SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                       p.AVATAR_URL,
                       NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                       NVL((
                           SELECT SUM(xe.XP_AMOUNT)
                           FROM LMS_XP_EVENTS xe
                           WHERE xe.USER_ID = u.USER_ID
                             AND xe.CREATED_AT >= TRUNC(SYSDATE) - 7
                       ), 0) AS WEEKLY_XP,
                       DENSE_RANK() OVER (
                           ORDER BY NVL((
                               SELECT SUM(xe.XP_AMOUNT)
                               FROM LMS_XP_EVENTS xe
                               WHERE xe.USER_ID = u.USER_ID
                                 AND xe.CREATED_AT >= TRUNC(SYSDATE) - 7
                           ), 0) DESC, u.TOTAL_XP DESC, u.USER_ID ASC
                       ) AS RANK_POS
                FROM LMS_USERS u
                LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
                LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
                WHERE u.ROLE = 'STUDENT' AND u.STATUS = 'ACTIVE'
            )
            WHERE ROWNUM <= 8
            """
        )

        # Smart Learning & Practical Developer Training Dashboard Summary
        roadmap_info = oracle_db.query_one(
            "SELECT ROADMAP_ID, CAREER_GOAL, SKILL_LEVEL, COMPLETION_PCT FROM LMS_ROADMAPS WHERE USER_ID = :usr_id",
            {"usr_id": uid},
        )
        skill_gaps = oracle_db.query(
            """
            SELECT SKILL_NAME, CURRENT_SCORE, TARGET_SCORE, (TARGET_SCORE - CURRENT_SCORE) AS GAP
            FROM (
                SELECT SKILL_NAME, CURRENT_SCORE, TARGET_SCORE
                FROM LMS_SKILL_PROFILES
                WHERE USER_ID = :usr_id
                ORDER BY (TARGET_SCORE - CURRENT_SCORE) DESC
            ) WHERE ROWNUM <= 4
            """,
            {"usr_id": uid},
        )
        revision_summary = oracle_db.query_one(
            """
            SELECT COUNT(*) AS DUE_COUNT,
                   MAX(TOPIC_TAG) KEEP (DENSE_RANK FIRST ORDER BY MISTAKE_COUNT DESC) AS TOP_TOPIC
            FROM LMS_REVISION_QUEUE
            WHERE USER_ID = :usr_id AND STATUS = 'DUE' AND NEXT_REVIEW_AT <= CURRENT_TIMESTAMP
            """,
            {"usr_id": uid},
        ) or {"due_count": 0, "top_topic": None}
        project_stats = oracle_db.query_one(
            """
            SELECT (SELECT COUNT(*) FROM LMS_PROJECTS WHERE IS_ACTIVE = 1) AS TOTAL_PROJECTS,
                   (SELECT COUNT(*) FROM LMS_PROJECT_SUBMISSIONS WHERE USER_ID = :usr_id) AS STARTED_PROJECTS,
                   (SELECT COUNT(*) FROM LMS_PROJECT_SUBMISSIONS WHERE USER_ID = :usr_id AND STATUS = 'EVALUATED') AS EVALUATED_PROJECTS
            FROM DUAL
            """,
            {"usr_id": uid},
        ) or {"total_projects": 0, "started_projects": 0, "evaluated_projects": 0}
        upcoming_competitions = oracle_db.query(
            """
            SELECT COMPETITION_ID, TITLE, COMP_TYPE, DIFFICULTY, XP_REWARD, ENDS_AT
            FROM (
                SELECT COMPETITION_ID, TITLE, COMP_TYPE, DIFFICULTY, XP_REWARD, ENDS_AT
                FROM LMS_COMPETITIONS
                WHERE IS_ACTIVE = 1 AND ENDS_AT >= CURRENT_TIMESTAMP
                ORDER BY ENDS_AT ASC
            ) WHERE ROWNUM <= 3
            """
        )
        latest_interview = oracle_db.query_one(
            """
            SELECT SESSION_ID, JOB_ROLE, DIFFICULTY, OVERALL_SCORE, STATUS, STARTED_AT
            FROM (
                SELECT SESSION_ID, JOB_ROLE, DIFFICULTY, OVERALL_SCORE, STATUS, STARTED_AT
                FROM LMS_INTERVIEW_SESSIONS
                WHERE USER_ID = :usr_id
                ORDER BY STARTED_AT DESC
            ) WHERE ROWNUM = 1
            """,
            {"usr_id": uid},
        )
        recommended_courses = oracle_db.query(
            """
            SELECT COURSE_ID, TITLE, SLUG, DIFFICULTY, XP_REWARD
            FROM (
                SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.XP_REWARD
                FROM LMS_COURSES c
                WHERE c.IS_PUBLISHED = 1
                  AND NOT EXISTS (
                      SELECT 1 FROM LMS_ENROLLMENTS e WHERE e.COURSE_ID = c.COURSE_ID AND e.USER_ID = :usr_id
                  )
                ORDER BY c.IS_FEATURED DESC, c.IS_TRENDING DESC
            ) WHERE ROWNUM <= 3
            """,
            {"usr_id": uid},
        )
        unread_notifs = oracle_db.query_one(
            "SELECT COUNT(*) AS CNT FROM LMS_NOTIFICATIONS WHERE USER_ID = :usr_id AND IS_READ = 0",
            {"usr_id": uid},
        ) or {"cnt": 0}

        return Response(
            {
                "student": user_stats,
                "ongoing_courses": ongoing_courses,
                "completed_courses": completed_courses,
                "today_challenge": today_challenge,
                "efficiency": {
                    "quiz_accuracy": quiz_acc,
                    "completed_tests": int(quiz_stats.get("completed_tests") or 0),
                    "active_learning_days": active_days,
                    "incomplete_assignments": int(incomplete_asg_row.get("incomplete_count") or 0),
                    "efficiency_percentage": efficiency_pct,
                    "weekly_report": weekly_xp,
                },
                "calendar": {
                    "year": year,
                    "month": month,
                    "today": now.isoformat(),
                    "completed_dates": month_activities,
                },
                "leaderboards": {
                    "global": global_lb,
                    "weekly": weekly_lb,
                },
                "smart_summary": {
                    "roadmap": roadmap_info,
                    "skill_gaps": skill_gaps,
                    "recommended_courses": recommended_courses,
                    "revision": revision_summary,
                    "project_progress": project_stats,
                    "upcoming_competitions": upcoming_competitions,
                    "latest_interview": latest_interview,
                    "unread_notifications": int(unread_notifs.get("cnt") or 0),
                },
            }
        )


class EnrollCourseView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, course_id: int):
        uid = request.user.user_id
        course = oracle_db.query_one(
            "SELECT COURSE_ID, TITLE FROM LMS_COURSES WHERE COURSE_ID = :cid AND IS_PUBLISHED = 1",
            {"cid": course_id},
        )
        if not course:
            return Response({"error": "Course not found or unpublished."}, status=status.HTTP_404_NOT_FOUND)

        existing = oracle_db.query_one(
            "SELECT ENROLLMENT_ID, STATUS FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if existing:
            return Response({"message": "Already enrolled in this course.", "enrollment": existing})

        # Enforce max ongoing courses (default 5 from LMS_SETTINGS)
        setting = oracle_db.query_one(
            "SELECT SETTING_VALUE FROM LMS_SETTINGS WHERE SETTING_KEY = 'MAX_ONGOING_COURSES'"
        )
        max_ongoing = int(setting["setting_value"]) if setting else 5

        ongoing_row = oracle_db.query_one(
            "SELECT COUNT(*) AS CNT FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND STATUS = 'ONGOING'",
            {"usr_id": uid},
        )
        if ongoing_row and int(ongoing_row["cnt"]) >= max_ongoing:
            return Response(
                {"error": f"Maximum {max_ongoing} ongoing courses allowed. Complete one before enrolling in another."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        first_lesson = oracle_db.query_one(
            """
            SELECT MODULE_ID, LESSON_ID FROM (
                SELECT l.MODULE_ID, l.LESSON_ID
                FROM LMS_LESSONS l
                JOIN LMS_MODULES m ON m.MODULE_ID = l.MODULE_ID
                WHERE l.COURSE_ID = :cid AND l.IS_PUBLISHED = 1 AND NVL(l.REVIEW_STATUS, 'APPROVED') = 'APPROVED'
                ORDER BY m.MODULE_ORDER ASC, l.LESSON_ORDER ASC
            ) WHERE ROWNUM = 1
            """,
            {"cid": course_id},
        )

        oracle_db.execute(
            """
            INSERT INTO LMS_ENROLLMENTS (USER_ID, COURSE_ID, STATUS, PROGRESS_PCT, CURRENT_MOD_ID, CURRENT_LSN_ID)
            VALUES (:usr_id, :cid, 'ONGOING', 0, :mod_id, :lsn_id)
            """,
            {
                "usr_id": uid,
                "cid": course_id,
                "mod_id": first_lesson["module_id"] if first_lesson else None,
                "lsn_id": first_lesson["lesson_id"] if first_lesson else None,
            },
        )
        return Response({"message": f"Enrolled in {course['title']}!"}, status=status.HTTP_201_CREATED)

    def delete(self, request, course_id: int):
        return UnenrollCourseView().delete(request, course_id)


class ToggleSaveCourseView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, course_id: int):
        uid = request.user.user_id
        existing = oracle_db.query_one(
            "SELECT SAVED_ID FROM LMS_SAVED_COURSES WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if existing:
            oracle_db.execute(
                "DELETE FROM LMS_SAVED_COURSES WHERE SAVED_ID = :sid",
                {"sid": existing["saved_id"]},
            )
            return Response({"saved": False, "message": "Removed from saved courses."})

        oracle_db.execute(
            "INSERT INTO LMS_SAVED_COURSES (USER_ID, COURSE_ID) VALUES (:usr_id, :cid)",
            {"usr_id": uid, "cid": course_id},
        )
        return Response({"saved": True, "message": "Course saved to your list."})


class MyLearningView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        enrolled = oracle_db.query(
            """
            SELECT e.ENROLLMENT_ID, e.COURSE_ID, e.STATUS, e.PROGRESS_PCT, e.ENROLLED_AT, e.COMPLETED_AT,
                   e.CURRENT_LSN_ID,
                   c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL, c.DIFFICULTY, c.XP_REWARD,
                   c.ESTIMATED_HOURS, c.INSTRUCTOR_NAME,
                   cat.NAME AS CATEGORY_NAME,
                   m.TITLE AS CURRENT_MODULE_TITLE,
                   (SELECT COUNT(*) FROM LMS_LESSONS l WHERE l.COURSE_ID = c.COURSE_ID AND l.IS_PUBLISHED = 1) AS TOTAL_LESSONS,
                   (SELECT COUNT(*) FROM LMS_LESSON_PROGRESS lp WHERE lp.COURSE_ID = c.COURSE_ID AND lp.USER_ID = e.USER_ID AND lp.IS_COMPLETED = 1) AS COMPLETED_LESSONS
            FROM LMS_ENROLLMENTS e
            JOIN LMS_COURSES c ON c.COURSE_ID = e.COURSE_ID
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN LMS_MODULES m ON m.MODULE_ID = e.CURRENT_MOD_ID
            WHERE e.USER_ID = :usr_id
            ORDER BY e.ENROLLED_AT DESC
            """,
            {"usr_id": uid},
        )
        for item in enrolled:
            tot = int(item.get("total_lessons") or 0)
            done = int(item.get("completed_lessons") or 0)
            item["remaining_lessons"] = max(0, tot - done)
            pct = float(item.get("progress_pct") or 0)
            hrs = float(item.get("estimated_hours") or 10)
            item["estimated_remaining_hours"] = round(hrs * max(0.0, (100.0 - pct) / 100.0), 1)

        saved = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL,
                   c.DIFFICULTY, c.XP_REWARD, c.ESTIMATED_HOURS, cat.NAME AS CATEGORY_NAME, sc.SAVED_AT
            FROM LMS_SAVED_COURSES sc
            JOIN LMS_COURSES c ON c.COURSE_ID = sc.COURSE_ID
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE sc.USER_ID = :usr_id
            ORDER BY sc.SAVED_AT DESC
            """,
            {"usr_id": uid},
        )
        wishlist = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL,
                   c.DIFFICULTY, c.XP_REWARD, c.ESTIMATED_HOURS, cat.NAME AS CATEGORY_NAME, w.CREATED_AT
            FROM LMS_WISHLIST w
            JOIN LMS_COURSES c ON c.COURSE_ID = w.COURSE_ID
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE w.USER_ID = :usr_id
            ORDER BY w.CREATED_AT DESC
            """,
            {"usr_id": uid},
        )
        goal = oracle_db.query_one(
            "SELECT WEEKLY_HOURS, TARGET_DATE, INTEREST_TAGS, COURSE_ID FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id",
            {"usr_id": uid},
        )
        return Response(
            {
                "ongoing": [c for c in enrolled if c["status"] == "ONGOING"],
                "completed": [c for c in enrolled if c["status"] == "COMPLETED"],
                "saved": saved,
                "wishlist": wishlist,
                "learning_goal": goal,
            }
        )


class CourseLearnView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, course_id: int):
        uid = request.user.user_id
        enrollment = oracle_db.query_one(
            "SELECT * FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if not enrollment:
            return Response(
                {"error": "Please enroll in this course first to access the learning workspace."},
                status=status.HTTP_403_FORBIDDEN,
            )

        course = oracle_db.query_one(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.XP_REWARD,
                   c.INSTRUCTOR_NAME, c.REAL_PROJECTS, c.TOOLS_TECH, c.ESTIMATED_HOURS,
                   cat.NAME AS CATEGORY_NAME
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.COURSE_ID = :cid
            """,
            {"cid": course_id},
        )
        modules = oracle_db.query(
            """
            SELECT MODULE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE
            FROM LMS_MODULES
            WHERE COURSE_ID = :cid
            ORDER BY MODULE_ORDER ASC
            """,
            {"cid": course_id},
        )
        lessons = oracle_db.query(
            """
            SELECT l.*, NVL(lp.IS_COMPLETED, 0) AS IS_COMPLETED
            FROM LMS_LESSONS l
            JOIN LMS_MODULES m ON m.MODULE_ID = l.MODULE_ID
            LEFT JOIN LMS_LESSON_PROGRESS lp
              ON lp.LESSON_ID = l.LESSON_ID AND lp.USER_ID = :usr_id
            WHERE l.COURSE_ID = :cid AND l.IS_PUBLISHED = 1 AND NVL(l.REVIEW_STATUS, 'APPROVED') = 'APPROVED'
            ORDER BY m.MODULE_ORDER ASC, l.LESSON_ORDER ASC
            """,
            {"cid": course_id, "usr_id": uid},
        )

        for mod in modules:
            mod["lessons"] = [
                {
                    "lesson_id": l["lesson_id"],
                    "module_id": l["module_id"],
                    "title": l["title"],
                    "lesson_order": l["lesson_order"],
                    "duration_min": l["duration_min"],
                    "xp_reward": l["xp_reward"],
                    "is_completed": int(l["is_completed"]),
                }
                for l in lessons
                if l["module_id"] == mod["module_id"]
            ]

        return Response(
            {
                "course": course,
                "enrollment": enrollment,
                "modules": modules,
                "lessons": lessons,
            }
        )


class CompleteLessonView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, lesson_id: int):
        uid = request.user.user_id
        lesson = oracle_db.query_one(
            """
            SELECT l.LESSON_ID, l.COURSE_ID, l.MODULE_ID, l.TITLE, l.XP_REWARD, c.XP_REWARD AS COURSE_XP
            FROM LMS_LESSONS l
            JOIN LMS_COURSES c ON c.COURSE_ID = l.COURSE_ID
            WHERE l.LESSON_ID = :lid AND l.IS_PUBLISHED = 1
            """,
            {"lid": lesson_id},
        )
        if not lesson:
            return Response({"error": "Lesson not found."}, status=status.HTTP_404_NOT_FOUND)

        course_id = int(lesson["course_id"])
        enrollment = oracle_db.query_one(
            "SELECT ENROLLMENT_ID FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if not enrollment:
            return Response({"error": "Not enrolled in this course."}, status=status.HTTP_403_FORBIDDEN)

        # Upsert LMS_LESSON_PROGRESS
        existing_lp = oracle_db.query_one(
            "SELECT PROGRESS_ID, IS_COMPLETED FROM LMS_LESSON_PROGRESS WHERE USER_ID = :usr_id AND LESSON_ID = :lid",
            {"usr_id": uid, "lid": lesson_id},
        )
        if existing_lp:
            if int(existing_lp["is_completed"]) == 0:
                oracle_db.execute(
                    """
                    UPDATE LMS_LESSON_PROGRESS
                    SET IS_COMPLETED = 1, COMPLETED_AT = CURRENT_TIMESTAMP, LAST_VIEWED_AT = CURRENT_TIMESTAMP
                    WHERE PROGRESS_ID = :pid
                    """,
                    {"pid": existing_lp["progress_id"]},
                )
        else:
            oracle_db.execute(
                """
                INSERT INTO LMS_LESSON_PROGRESS (USER_ID, COURSE_ID, LESSON_ID, IS_COMPLETED, COMPLETED_AT)
                VALUES (:usr_id, :cid, :lid, 1, CURRENT_TIMESTAMP)
                """,
                {"usr_id": uid, "cid": course_id, "lid": lesson_id},
            )

        # Award XP once for this lesson
        xp_awarded = award_xp_once(
            user_id=uid,
            event_key=f"LESSON_{lesson_id}",
            source_type="LESSON",
            source_id=lesson_id,
            xp_amount=int(lesson["xp_reward"]),
            description=f"Completed lesson: {lesson['title']}",
        )
        xp_gained = int(lesson["xp_reward"]) if xp_awarded else 0

        # Recompute progress %
        prog = oracle_db.query_one(
            """
            SELECT
                (SELECT COUNT(*) FROM LMS_LESSONS WHERE COURSE_ID = :cid AND IS_PUBLISHED = 1) AS TOTAL_LSN,
                (SELECT COUNT(*) FROM LMS_LESSON_PROGRESS WHERE USER_ID = :usr_id AND COURSE_ID = :cid AND IS_COMPLETED = 1) AS DONE_LSN
            FROM DUAL
            """,
            {"cid": course_id, "usr_id": uid},
        )
        total_lsn = max(1, int(prog["total_lsn"]))
        done_lsn = int(prog["done_lsn"])
        pct = round((done_lsn / total_lsn) * 100.0, 2)
        course_completed = done_lsn >= total_lsn

        if course_completed:
            oracle_db.execute(
                """
                UPDATE LMS_ENROLLMENTS
                SET PROGRESS_PCT = 100, STATUS = 'COMPLETED', COMPLETED_AT = CURRENT_TIMESTAMP,
                    CURRENT_MOD_ID = :mid, CURRENT_LSN_ID = :lid
                WHERE USER_ID = :usr_id AND COURSE_ID = :cid
                """,
                {"mid": lesson["module_id"], "lid": lesson_id, "usr_id": uid, "cid": course_id},
            )
            crs_xp_ok = award_xp_once(
                user_id=uid,
                event_key=f"COURSE_COMPLETE_{course_id}",
                source_type="COURSE",
                source_id=course_id,
                xp_amount=int(lesson["course_xp"]),
                description="Course 100% completion reward",
            )
            if crs_xp_ok:
                xp_gained += int(lesson["course_xp"])

            # Issue certificate if not yet issued
            cert_exists = oracle_db.query_one(
                "SELECT CERTIFICATE_ID FROM LMS_CERTIFICATES WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
                {"usr_id": uid, "cid": course_id},
            )
            if not cert_exists:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_CERTIFICATES (USER_ID, COURSE_ID, VERIFICATION_ID, FINAL_SCORE)
                    VALUES (:usr_id, :cid, :vid, 100)
                    """,
                    {"usr_id": uid, "cid": course_id, "vid": generate_verification_id()},
                )
        else:
            oracle_db.execute(
                """
                UPDATE LMS_ENROLLMENTS
                SET PROGRESS_PCT = :pct, CURRENT_MOD_ID = :mid, CURRENT_LSN_ID = :lid
                WHERE USER_ID = :usr_id AND COURSE_ID = :cid
                """,
                {"pct": pct, "mid": lesson["module_id"], "lid": lesson_id, "usr_id": uid, "cid": course_id},
            )

        # Qualifying activity -> Daily Streak update & Smart Roadmap/Skill sync
        streak_info = record_qualifying_activity(uid, "LESSON_COMPLETED", xp_gained)
        new_achievements = check_and_grant_achievements(uid)
        if course_completed:
            get_user_roadmap(uid)
        dispatch_task(task_recompute_student_skills, uid)

        return Response(
            {
                "message": "Lesson marked as completed!",
                "progress_pct": pct,
                "course_completed": course_completed,
                "xp_gained": xp_gained,
                "streak": streak_info,
                "new_achievements": new_achievements,
            }
        )


class DailyChallengeRunView(APIView):
    permission_classes = [IsAuthenticatedLMS]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "sandbox"

    def post(self, request):
        uid = request.user.user_id
        code = str(request.data.get("code", ""))
        submit = bool(request.data.get("submit", False))
        time_taken = int(request.data.get("time_taken_sec", 0))

        challenge = oracle_db.query_one(
            """
            SELECT CHALLENGE_ID, TITLE, LANGUAGE, EXPECTED_OUTPUT, XP_REWARD
            FROM LMS_DAILY_CHALLENGES
            WHERE CHALLENGE_DATE = TRUNC(SYSDATE)
            """
        )
        if not challenge:
            return Response({"error": "No daily challenge published for today."}, status=status.HTTP_404_NOT_FOUND)

        result = execute_sandboxed_code(challenge["language"], code)
        passed = (
            not result["stderr"]
            and result["stdout"].strip() == str(challenge["expected_output"]).strip()
        )

        xp_gained = 0
        streak_info = None
        new_achievements = []

        if submit and passed:
            existing = oracle_db.query_one(
                "SELECT SUB_ID, IS_PASSED FROM LMS_DAILY_CHAL_SUBS WHERE CHALLENGE_ID = :cid AND USER_ID = :usr_id",
                {"cid": challenge["challenge_id"], "usr_id": uid},
            )
            if not existing:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_DAILY_CHAL_SUBS (CHALLENGE_ID, USER_ID, SUBMITTED_CODE, ACTUAL_OUTPUT, IS_PASSED, TIME_TAKEN_SEC)
                    VALUES (:cid, :usr_id, :code, :outp, 1, :tt)
                    """,
                    {
                        "cid": challenge["challenge_id"],
                        "usr_id": uid,
                        "code": code,
                        "outp": result["stdout"][:480],
                        "tt": time_taken,
                    },
                )
            elif int(existing["is_passed"]) == 0:
                oracle_db.execute(
                    "UPDATE LMS_DAILY_CHAL_SUBS SET IS_PASSED = 1, SUBMITTED_CODE = :code, ACTUAL_OUTPUT = :outp WHERE SUB_ID = :sid",
                    {"code": code, "outp": result["stdout"][:480], "sid": existing["sub_id"]},
                )

            awarded = award_xp_once(
                user_id=uid,
                event_key=f"DAILY_CHAL_{challenge['challenge_id']}",
                source_type="DAILY_CHALLENGE",
                source_id=int(challenge["challenge_id"]),
                xp_amount=int(challenge["xp_reward"]),
                description=f"Solved daily challenge: {challenge['title']}",
            )
            xp_gained = int(challenge["xp_reward"]) if awarded else 0
            streak_info = record_qualifying_activity(uid, "DAILY_CHALLENGE", xp_gained)
            new_achievements = check_and_grant_achievements(uid)

        return Response(
            {
                "stdout": result["stdout"],
                "stderr": result["stderr"],
                "sandbox_mode": result["mode"],
                "passed": passed,
                "expected_output": challenge["expected_output"] if submit else None,
                "xp_gained": xp_gained,
                "streak": streak_info,
                "new_achievements": new_achievements,
            }
        )


def _build_profile_showcase(uid: int) -> dict:
    """Gather live Oracle DB coding stats, difficulty breakdown, heatmap, badges, certs, and activity."""
    stats = oracle_db.query_one(
        """
        SELECT
            NVL((SELECT CURRENT_STREAK FROM LMS_STREAKS WHERE USER_ID = :usr_id), 0) AS CURRENT_STREAK,
            NVL((SELECT LONGEST_STREAK FROM LMS_STREAKS WHERE USER_ID = :usr_id), 0) AS LONGEST_STREAK,
            (SELECT rk FROM (
                SELECT USER_ID, DENSE_RANK() OVER (ORDER BY TOTAL_XP DESC, USER_ID ASC) AS rk
                FROM LMS_USERS WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE'
            ) WHERE USER_ID = :usr_id) AS GLOBAL_RANK,
            (SELECT COUNT(*) FROM LMS_LESSON_PROGRESS WHERE USER_ID = :usr_id AND IS_COMPLETED = 1) AS LESSONS_COMPLETED,
            (SELECT COUNT(*) FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED') AS COURSES_COMPLETED,
            (SELECT COUNT(*) FROM LMS_TEST_ATTEMPTS WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED') AS TESTS_COMPLETED,
            NVL((SELECT ROUND(AVG(SCORE_PCT), 1) FROM LMS_TEST_ATTEMPTS WHERE USER_ID = :usr_id AND STATUS = 'COMPLETED'), 0) AS QUIZ_ACCURACY,
            (SELECT COUNT(*) FROM LMS_DAILY_CHAL_SUBS WHERE USER_ID = :usr_id AND IS_PASSED = 1) AS CHALLENGES_SOLVED,
            (SELECT COUNT(*) FROM LMS_COMPETITION_SUBMISSIONS WHERE USER_ID = :usr_id) AS COMPETITIONS_JOINED,
            (SELECT COUNT(*) FROM LMS_FRIENDSHIPS WHERE STATUS = 'ACCEPTED' AND (REQUESTER_ID = :usr_id OR ADDRESSEE_ID = :usr_id)) AS FRIENDS_COUNT
        FROM DUAL
        """,
        {"usr_id": uid},
    ) or {}

    diff_rows = oracle_db.query(
        """
        SELECT q.DIFFICULTY,
               COUNT(DISTINCT CASE WHEN tan.IS_CORRECT = 1 AND ta.USER_ID = :usr_id THEN q.QUESTION_ID END) AS SOLVED_CNT,
               COUNT(DISTINCT q.QUESTION_ID) AS TOTAL_CNT
        FROM LMS_QUESTIONS q
        LEFT JOIN LMS_TEST_ANSWERS tan ON tan.QUESTION_ID = q.QUESTION_ID
        LEFT JOIN LMS_TEST_ATTEMPTS ta ON ta.ATTEMPT_ID = tan.ATTEMPT_ID AND ta.USER_ID = :usr_id
        WHERE q.IS_ACTIVE = 1
        GROUP BY q.DIFFICULTY
        """,
        {"usr_id": uid},
    )

    heatmap = oracle_db.query(
        """
        SELECT TO_CHAR(ACTIVITY_DATE, 'YYYY-MM-DD') AS ACT_DATE, ACTIVITY_TYPE, XP_EARNED
        FROM LMS_DAILY_ACTIVITY
        WHERE USER_ID = :usr_id AND ACTIVITY_DATE >= TRUNC(SYSDATE) - 111
        ORDER BY ACTIVITY_DATE ASC
        """,
        {"usr_id": uid},
    )

    badges = oracle_db.query(
        """
        SELECT a.ACHIEVEMENT_ID, a.CODE, a.TITLE, a.DESCRIPTION, a.BADGE_ICON, a.BADGE_COLOR,
               a.XP_BONUS, ua.AWARDED_AT
        FROM LMS_USER_ACHIEVEMENTS ua
        JOIN LMS_ACHIEVEMENTS a ON a.ACHIEVEMENT_ID = ua.ACHIEVEMENT_ID
        WHERE ua.USER_ID = :usr_id
        ORDER BY ua.AWARDED_AT DESC
        """,
        {"usr_id": uid},
    )

    recent_activity = oracle_db.query(
        """
        SELECT EVENT_ID, SOURCE_TYPE, XP_AMOUNT, DESCRIPTION, CREATED_AT
        FROM (
            SELECT EVENT_ID, SOURCE_TYPE, XP_AMOUNT, DESCRIPTION, CREATED_AT
            FROM LMS_XP_EVENTS
            WHERE USER_ID = :usr_id
            ORDER BY CREATED_AT DESC
        )
        WHERE ROWNUM <= 8
        """,
        {"usr_id": uid},
    )

    certs = oracle_db.query(
        """
        SELECT c.CERTIFICATE_ID, c.VERIFICATION_ID, c.FINAL_SCORE, c.ISSUED_AT,
               cr.TITLE AS COURSE_TITLE, cr.DIFFICULTY
        FROM LMS_CERTIFICATES c
        JOIN LMS_COURSES cr ON cr.COURSE_ID = c.COURSE_ID
        WHERE c.USER_ID = :usr_id
        ORDER BY c.ISSUED_AT DESC
        """,
        {"usr_id": uid},
    )

    portfolio_projects = oracle_db.query(
        """
        SELECT ps.PROJ_SUB_ID, ps.PROJECT_ID, p.TITLE, p.SLUG, p.CATEGORY, p.TECH_STACK,
               ps.REPO_URL, ps.LIVE_URL, ps.SCORE, ps.EVALUATED_AT
        FROM LMS_PROJECT_SUBMISSIONS ps
        JOIN LMS_PROJECTS p ON p.PROJECT_ID = ps.PROJECT_ID
        WHERE ps.USER_ID = :usr_id AND ps.ADDED_TO_PORTFOLIO = 1 AND ps.STATUS = 'EVALUATED'
        ORDER BY ps.EVALUATED_AT DESC
        """,
        {"usr_id": uid},
    )

    return {
        "stats": stats,
        "difficulty_breakdown": diff_rows,
        "heatmap": heatmap,
        "badges": badges,
        "recent_activity": recent_activity,
        "certificates": certs,
        "portfolio_projects": portfolio_projects,
    }


class ProfileView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        profile = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.EMAIL, u.MOBILE_NUMBER,
                   u.ADDRESS, u.ROLE, u.TOTAL_XP, u.CURRENT_LEVEL, u.CREATED_AT,
                   p.AVATAR_URL, p.ABOUT_BIO, p.CITY, p.EDUCATION, p.EXPERIENCE,
                   p.SKILLS_JSON, p.PROJECTS_JSON, p.RESUME_URL, p.GITHUB_URL,
                   p.HACKERRANK_URL, p.LEETCODE_URL, p.LINKEDIN_URL, p.PORTFOLIO_URL,
                   p.OTHER_LINKS_JSON, p.PROFILE_VIS, p.FRIEND_REQ_POL, p.FRIEND_LIST_VIS,
                   p.MSG_POLICY, p.SHOW_ONLINE, p.SHARED_FIELDS, p.THEME_PREF
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE u.USER_ID = :usr_id
            """,
            {"usr_id": uid},
        )
        showcase = _build_profile_showcase(uid)
        return Response({"profile": profile, **showcase})

    def put(self, request):
        uid = request.user.user_id
        d = request.data or {}

        if any(k in d for k in ("first_name", "last_name", "address")):
            oracle_db.execute(
                """
                UPDATE LMS_USERS
                SET FIRST_NAME = COALESCE(:fn, FIRST_NAME),
                    LAST_NAME = COALESCE(:ln, LAST_NAME),
                    ADDRESS = COALESCE(:addr, ADDRESS),
                    UPDATED_AT = CURRENT_TIMESTAMP
                WHERE USER_ID = :usr_id
                """,
                {
                    "fn": sanitize_plain_text(d.get("first_name"), 80) or None,
                    "ln": sanitize_plain_text(d.get("last_name"), 80) or None,
                    "addr": sanitize_plain_text(d.get("address"), 300) if "address" in d else None,
                    "usr_id": uid,
                },
            )

        url_fields = {
            "avatar_url", "resume_url", "github_url", "hackerrank_url",
            "leetcode_url", "linkedin_url", "portfolio_url",
        }
        editable_cols = {
            "avatar_url": "AVATAR_URL",
            "about_bio": "ABOUT_BIO",
            "city": "CITY",
            "education": "EDUCATION",
            "experience": "EXPERIENCE",
            "skills_json": "SKILLS_JSON",
            "projects_json": "PROJECTS_JSON",
            "resume_url": "RESUME_URL",
            "github_url": "GITHUB_URL",
            "hackerrank_url": "HACKERRANK_URL",
            "leetcode_url": "LEETCODE_URL",
            "linkedin_url": "LINKEDIN_URL",
            "portfolio_url": "PORTFOLIO_URL",
            "other_links_json": "OTHER_LINKS_JSON",
            "profile_vis": "PROFILE_VIS",
            "friend_req_pol": "FRIEND_REQ_POL",
            "friend_list_vis": "FRIEND_LIST_VIS",
            "msg_policy": "MSG_POLICY",
            "show_online": "SHOW_ONLINE",
            "shared_fields": "SHARED_FIELDS",
            "theme_pref": "THEME_PREF",
        }
        set_clauses = []
        binds: dict = {"usr_id": uid}
        try:
            for key, col in editable_cols.items():
                if key in d:
                    val = d.get(key)
                    if key in url_fields:
                        val = sanitize_http_url(val, max_len=400)
                    elif key in ("about_bio", "city", "education", "experience"):
                        val = sanitize_plain_text(val, max_len=2000)
                    set_clauses.append(f"{col} = :{key}")
                    binds[key] = val
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if set_clauses:
            set_clauses.append("UPDATED_AT = CURRENT_TIMESTAMP")
            oracle_db.execute(
                f"UPDATE LMS_USER_PROFILES SET {', '.join(set_clauses)} WHERE USER_ID = :usr_id",
                binds,
            )
        return Response({"message": "Profile & privacy settings updated."})


class PublicUserProfileView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, student_code: str):
        viewer_id = request.user.user_id
        target = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.EMAIL,
                   u.TOTAL_XP, u.CURRENT_LEVEL, u.CREATED_AT,
                   p.AVATAR_URL, p.ABOUT_BIO, p.CITY, p.EDUCATION, p.EXPERIENCE,
                   p.SKILLS_JSON, p.PROJECTS_JSON, p.RESUME_URL, p.GITHUB_URL, p.HACKERRANK_URL,
                   p.LEETCODE_URL, p.LINKEDIN_URL, p.PORTFOLIO_URL,
                   p.PROFILE_VIS, p.SHARED_FIELDS, p.SHOW_ONLINE, p.IS_ONLINE
            FROM LMS_USERS u
            JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE UPPER(u.STUDENT_CODE) = UPPER(:code)
            """,
            {"code": student_code.strip()},
        )
        if not target:
            return Response({"error": "Student not found."}, status=status.HTTP_404_NOT_FOUND)

        target_id = int(target["user_id"])
        if target_id == viewer_id:
            return Response({"visibility": "SELF", "profile": target, **_build_profile_showcase(target_id)})

        vis = target["profile_vis"]
        is_friend = bool(
            oracle_db.query_one(
                """
                SELECT FRIENDSHIP_ID FROM LMS_FRIENDSHIPS
                WHERE STATUS = 'ACCEPTED'
                  AND ((REQUESTER_ID = :v AND ADDRESSEE_ID = :t)
                    OR (REQUESTER_ID = :t AND ADDRESSEE_ID = :v))
                """,
                {"v": viewer_id, "t": target_id},
            )
        )

        if vis == "PRIVATE":
            return Response(
                {
                    "visibility": "PRIVATE",
                    "profile": {
                        "student_code": target["student_code"],
                        "first_name": target["first_name"],
                        "last_name": target["last_name"],
                        "message": "This student profile is set to Private.",
                    },
                }
            )
        if vis == "FRIENDS" and not is_friend:
            return Response(
                {
                    "visibility": "FRIENDS_ONLY",
                    "profile": {
                        "student_code": target["student_code"],
                        "first_name": target["first_name"],
                        "last_name": target["last_name"],
                        "message": "Connect as friends to view this student's profile.",
                    },
                }
            )

        # Public or accepted friend: filter strictly to SHARED_FIELDS
        allowed = set(
            (target.get("shared_fields") or "FIRST_NAME,LAST_NAME,STUDENT_CODE,AVATAR_URL")
            .upper()
            .split(",")
        )
        filtered = {
            "user_id": target["user_id"],
            "student_code": target["student_code"],
            "first_name": target["first_name"],
            "last_name": target["last_name"],
            "avatar_url": target.get("avatar_url"),
            "total_xp": target["total_xp"],
            "current_level": target["current_level"],
            "created_at": target.get("created_at"),
            "is_online": target["is_online"] if int(target.get("show_online") or 0) == 1 else None,
        }
        field_map = {
            "EMAIL": "email",
            "ABOUT_BIO": "about_bio",
            "CITY": "city",
            "EDUCATION": "education",
            "EXPERIENCE": "experience",
            "SKILLS_JSON": "skills_json",
            "PROJECTS_JSON": "projects_json",
            "RESUME_URL": "resume_url",
            "GITHUB_URL": "github_url",
            "HACKERRANK_URL": "hackerrank_url",
            "LEETCODE_URL": "leetcode_url",
            "LINKEDIN_URL": "linkedin_url",
            "PORTFOLIO_URL": "portfolio_url",
        }
        for key_upper, col in field_map.items():
            if key_upper in allowed or is_friend:
                filtered[col] = target.get(col)

        return Response({"visibility": vis, "is_friend": is_friend, "profile": filtered, **_build_profile_showcase(target_id)})
