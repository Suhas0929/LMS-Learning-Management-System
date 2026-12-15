import logging
import re
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import oracle_db
from .security_utils import sanitize_plain_text

logger = logging.getLogger(__name__)


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            oracle_db.query_one("SELECT 1 AS OK FROM DUAL")
            return Response({"status": "ok", "platform": "LMS – Learning Management System"})
        except Exception as exc:
            logger.warning("HealthCheck Oracle error: %s", exc)
            return Response(
                {"status": "degraded", "platform": "LMS – Learning Management System"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )


class PublicHomeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        stats = oracle_db.query_one(
            """
            SELECT
                (SELECT COUNT(*) FROM LMS_COURSES WHERE IS_PUBLISHED = 1) AS TOTAL_COURSES,
                (SELECT COUNT(*) FROM LMS_LESSONS WHERE IS_PUBLISHED = 1) AS TOTAL_LESSONS,
                (SELECT COUNT(*) FROM LMS_USERS WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE') AS TOTAL_STUDENTS,
                (SELECT COUNT(*) FROM LMS_CERTIFICATES) AS TOTAL_CERTIFICATES
            FROM DUAL
            """
        ) or {}

        featured_courses = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL,
                   c.DIFFICULTY, c.ESTIMATED_HOURS, c.XP_REWARD, cat.NAME AS CATEGORY_NAME,
                   (SELECT COUNT(*) FROM LMS_MODULES m WHERE m.COURSE_ID = c.COURSE_ID) AS MODULE_COUNT,
                   (SELECT COUNT(*) FROM LMS_LESSONS l WHERE l.COURSE_ID = c.COURSE_ID) AS LESSON_COUNT
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.IS_PUBLISHED = 1
            ORDER BY c.IS_FEATURED DESC, c.COURSE_ID ASC
            """
        )

        announcements = oracle_db.query(
            """
            SELECT ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, CREATED_AT
            FROM (
                SELECT ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, CREATED_AT
                FROM LMS_ANNOUNCEMENTS
                WHERE IS_PUBLIC = 1
                ORDER BY CREATED_AT DESC
            )
            WHERE ROWNUM <= 4
            """
        )

        top_learners = oracle_db.query(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, TOTAL_XP, CURRENT_LEVEL,
                   CURRENT_STREAK, AVATAR_URL, GLOBAL_RANK
            FROM (
                SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.TOTAL_XP,
                       u.CURRENT_LEVEL, NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                       p.AVATAR_URL,
                       DENSE_RANK() OVER (ORDER BY u.TOTAL_XP DESC, u.USER_ID ASC) AS GLOBAL_RANK
                FROM LMS_USERS u
                LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
                LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
                WHERE u.ROLE = 'STUDENT' AND u.STATUS = 'ACTIVE'
            )
            WHERE ROWNUM <= 5
            """
        )

        return Response(
            {
                "brand": "LMS – Learning Management System",
                "tagline": "Learn. Practice. Achieve.",
                "stats": stats,
                "featured_courses": featured_courses,
                "announcements": announcements,
                "top_learners": top_learners,
            }
        )


class PublicCoursesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        search = str(request.query_params.get("q", "")).strip()
        category = str(request.query_params.get("category", "")).strip()
        difficulty = str(request.query_params.get("difficulty", "")).strip().upper()
        sort = str(request.query_params.get("sort", "featured")).strip().lower()

        conditions = ["c.IS_PUBLISHED = 1"]
        binds: dict = {}

        if search:
            conditions.append(
                "(LOWER(c.TITLE) LIKE LOWER(:q) OR LOWER(c.SHORT_DESC) LIKE LOWER(:q) OR LOWER(NVL(c.SKILLS_GAINED, '')) LIKE LOWER(:q))"
            )
            binds["q"] = f"%{search}%"
        if category and category.upper() != "ALL":
            conditions.append("cat.SLUG = :cat")
            binds["cat"] = category
        if difficulty and difficulty != "ALL":
            conditions.append("c.DIFFICULTY = :diff")
            binds["diff"] = difficulty

        order_map = {
            "featured": "c.IS_FEATURED DESC, c.COURSE_ID ASC",
            "top_rated": "AVG_RATING DESC, REVIEW_COUNT DESC, c.COURSE_ID ASC",
            "most_enrolled": "ENROLLED_COUNT DESC, c.COURSE_ID ASC",
            "trending": "c.IS_TRENDING DESC, ENROLLED_COUNT DESC, c.COURSE_ID ASC",
            "recent": "c.UPDATED_AT DESC, c.COURSE_ID DESC",
        }
        order_sql = order_map.get(sort, order_map["featured"])
        where_sql = " AND ".join(conditions)

        courses = oracle_db.query(
            f"""
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL,
                   c.DIFFICULTY, c.ESTIMATED_HOURS, c.XP_REWARD, c.IS_FEATURED,
                   c.IS_TRENDING, c.IS_FREE, c.INSTRUCTOR_NAME, c.INSTRUCTOR_ROLE,
                   c.SKILLS_GAINED, c.TOOLS_TECH, c.UPDATED_AT,
                   cat.CATEGORY_ID, cat.NAME AS CATEGORY_NAME, cat.SLUG AS CATEGORY_SLUG,
                   (SELECT COUNT(*) FROM LMS_MODULES m WHERE m.COURSE_ID = c.COURSE_ID) AS MODULE_COUNT,
                   (SELECT COUNT(*) FROM LMS_LESSONS l WHERE l.COURSE_ID = c.COURSE_ID) AS LESSON_COUNT,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.COURSE_ID = c.COURSE_ID) AS ENROLLED_COUNT,
                   NVL((SELECT ROUND(AVG(r.RATING), 1) FROM LMS_COURSE_REVIEWS r WHERE r.COURSE_ID = c.COURSE_ID), 4.8) AS AVG_RATING,
                   (SELECT COUNT(*) FROM LMS_COURSE_REVIEWS r WHERE r.COURSE_ID = c.COURSE_ID) AS REVIEW_COUNT
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE {where_sql}
            ORDER BY {order_sql}
            """,
            binds,
        )
        categories = oracle_db.query(
            "SELECT CATEGORY_ID, NAME, SLUG, DESCRIPTION, ICON_NAME FROM LMS_CATEGORIES ORDER BY CATEGORY_ID ASC"
        )
        return Response({"courses": courses, "categories": categories})


class PublicCourseDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, course_key: str):
        is_num = course_key.isdigit()
        course = oracle_db.query_one(
            f"""
            SELECT c.COURSE_ID, c.CATEGORY_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.FULL_DESC,
                   c.THUMBNAIL_URL, c.DIFFICULTY, c.ESTIMATED_HOURS, c.XP_REWARD,
                   c.INSTRUCTOR_NAME, c.INSTRUCTOR_ROLE, c.PREREQUISITES, c.SKILLS_GAINED,
                   c.LEARNING_OUTCOMES, c.TOOLS_TECH, c.REAL_PROJECTS, c.IS_FEATURED,
                   c.IS_TRENDING, c.IS_FREE, c.NEXT_COURSE_ID, c.UPDATED_AT,
                   cat.NAME AS CATEGORY_NAME, cat.SLUG AS CATEGORY_SLUG,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.COURSE_ID = c.COURSE_ID) AS ENROLLED_COUNT,
                   NVL((SELECT ROUND(AVG(r.RATING), 1) FROM LMS_COURSE_REVIEWS r WHERE r.COURSE_ID = c.COURSE_ID), 4.8) AS AVG_RATING,
                   (SELECT COUNT(*) FROM LMS_COURSE_REVIEWS r WHERE r.COURSE_ID = c.COURSE_ID) AS REVIEW_COUNT
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.IS_PUBLISHED = 1 AND {'c.COURSE_ID = :k' if is_num else 'c.SLUG = :k'}
            """,
            {"k": int(course_key) if is_num else course_key},
        )
        if not course:
            return Response({"error": "Course not found."}, status=status.HTTP_404_NOT_FOUND)

        modules = oracle_db.query(
            """
            SELECT MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE
            FROM LMS_MODULES
            WHERE COURSE_ID = :cid
            ORDER BY MODULE_ORDER ASC
            """,
            {"cid": course["course_id"]},
        )
        lessons = oracle_db.query(
            """
            SELECT LESSON_ID, MODULE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD
            FROM LMS_LESSONS
            WHERE COURSE_ID = :cid AND IS_PUBLISHED = 1 AND NVL(REVIEW_STATUS, 'APPROVED') = 'APPROVED'
            ORDER BY LESSON_ORDER ASC
            """,
            {"cid": course["course_id"]},
        )
        for mod in modules:
            mod["lessons"] = [l for l in lessons if l["module_id"] == mod["module_id"]]

        # Free preview of the first lesson so visitors can inspect notes before enrolling
        preview_lesson = oracle_db.query_one(
            """
            SELECT LESSON_ID, TITLE, DEFINITION_TXT, EXPLANATION_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, YOUTUBE_URL
            FROM (
                SELECT l.LESSON_ID, l.TITLE, l.DEFINITION_TXT, l.EXPLANATION_TXT,
                       l.CODE_SNIPPET, l.EXPECTED_OUTPUT, l.YOUTUBE_URL
                FROM LMS_LESSONS l
                JOIN LMS_MODULES m ON m.MODULE_ID = l.MODULE_ID
                WHERE l.COURSE_ID = :cid AND l.IS_PUBLISHED = 1
                ORDER BY m.MODULE_ORDER ASC, l.LESSON_ORDER ASC
            )
            WHERE ROWNUM = 1
            """,
            {"cid": course["course_id"]},
        )

        reviews = oracle_db.query(
            """
            SELECT r.REVIEW_ID, r.RATING, r.FEEDBACK_TAG, r.REVIEW_TEXT, r.CREATED_AT,
                   u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE
            FROM LMS_COURSE_REVIEWS r
            JOIN LMS_USERS u ON u.USER_ID = r.USER_ID
            WHERE r.COURSE_ID = :cid
            ORDER BY r.CREATED_AT DESC
            """,
            {"cid": course["course_id"]},
        )

        related_courses = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.ESTIMATED_HOURS, c.XP_REWARD,
                   c.THUMBNAIL_URL, cat.NAME AS CATEGORY_NAME
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.IS_PUBLISHED = 1 AND c.COURSE_ID <> :cid
            ORDER BY CASE WHEN c.CATEGORY_ID = :cat_id THEN 0 ELSE 1 END, c.IS_FEATURED DESC
            """,
            {"cid": course["course_id"], "cat_id": course["category_id"]},
        )[:3]

        next_course = None
        if course.get("next_course_id"):
            next_course = oracle_db.query_one(
                "SELECT COURSE_ID, TITLE, SLUG, DIFFICULTY, ESTIMATED_HOURS, XP_REWARD FROM LMS_COURSES WHERE COURSE_ID = :nid AND IS_PUBLISHED = 1",
                {"nid": course["next_course_id"]},
            )

        return Response(
            {
                "course": course,
                "modules": modules,
                "preview_lesson": preview_lesson,
                "reviews": reviews,
                "related_courses": related_courses,
                "next_course": next_course,
            }
        )


class PublicAnnouncementsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        items = oracle_db.query(
            """
            SELECT ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, CREATED_AT
            FROM LMS_ANNOUNCEMENTS
            WHERE IS_PUBLIC = 1
            ORDER BY CREATED_AT DESC
            """
        )
        return Response({"announcements": items})


class PublicLeaderboardView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        mode = str(request.query_params.get("mode", "global")).lower()
        if mode == "weekly":
            rows = oracle_db.query(
                """
                SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, AVATAR_URL,
                       WEEKLY_XP AS XP_POINTS, CURRENT_LEVEL, CURRENT_STREAK, RANK_POS
                FROM (
                    SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                           p.AVATAR_URL, u.CURRENT_LEVEL,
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
                WHERE ROWNUM <= 50
                """
            )
        elif mode == "streak":
            rows = oracle_db.query(
                """
                SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, AVATAR_URL,
                       TOTAL_XP AS XP_POINTS, CURRENT_LEVEL, CURRENT_STREAK, LONGEST_STREAK, RANK_POS
                FROM (
                    SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                           p.AVATAR_URL, u.TOTAL_XP, u.CURRENT_LEVEL,
                           NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                           NVL(s.LONGEST_STREAK, 0) AS LONGEST_STREAK,
                           DENSE_RANK() OVER (
                               ORDER BY NVL(s.CURRENT_STREAK, 0) DESC, NVL(s.LONGEST_STREAK, 0) DESC, u.TOTAL_XP DESC
                           ) AS RANK_POS
                    FROM LMS_USERS u
                    LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
                    LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
                    WHERE u.ROLE = 'STUDENT' AND u.STATUS = 'ACTIVE'
                )
                WHERE ROWNUM <= 50
                """
            )
        else:
            rows = oracle_db.query(
                """
                SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, AVATAR_URL,
                       TOTAL_XP AS XP_POINTS, CURRENT_LEVEL, CURRENT_STREAK, RANK_POS
                FROM (
                    SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                           p.AVATAR_URL, u.TOTAL_XP, u.CURRENT_LEVEL,
                           NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                           DENSE_RANK() OVER (ORDER BY u.TOTAL_XP DESC, u.USER_ID ASC) AS RANK_POS
                    FROM LMS_USERS u
                    LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
                    LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
                    WHERE u.ROLE = 'STUDENT' AND u.STATUS = 'ACTIVE'
                )
                WHERE ROWNUM <= 50
                """
            )
        return Response({"mode": mode, "leaderboard": rows})


class VerifyCertificatePublicView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, verification_id: str):
        cert = oracle_db.query_one(
            """
            SELECT c.VERIFICATION_ID, c.FINAL_SCORE, c.ISSUED_AT, NVL(c.STATUS, 'ACTIVE') AS STATUS,
                   c.REVOKE_REASON, u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE,
                   cr.TITLE AS COURSE_TITLE, cr.DIFFICULTY
            FROM LMS_CERTIFICATES c
            JOIN LMS_USERS u ON u.USER_ID = c.USER_ID
            JOIN LMS_COURSES cr ON cr.COURSE_ID = c.COURSE_ID
            WHERE UPPER(c.VERIFICATION_ID) = UPPER(:vid)
            """,
            {"vid": verification_id.strip()},
        )
        if not cert:
            return Response({"valid": False, "error": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND)
        if cert["status"] == "REVOKED":
            return Response({"valid": False, "revoked": True, "error": f"Certificate revoked: {cert.get('revoke_reason') or 'Policy violation'}", "certificate": cert})
        return Response({"valid": True, "certificate": cert})


class ContactUsView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "contact"

    def post(self, request):
        name = sanitize_plain_text(request.data.get("name", ""), 120)
        email = str(request.data.get("email", "")).strip().lower()[:180]
        message = sanitize_plain_text(request.data.get("message", ""), 3000)
        if not all([name, email, message]) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            return Response({"error": "Valid name, email, and message are required."}, status=status.HTTP_400_BAD_REQUEST)
        uid = request.user.user_id if getattr(request.user, "is_authenticated", False) else None
        oracle_db.execute(
            """
            INSERT INTO LMS_SUPPORT_REPORTS (USER_ID, REPORTER_NAME, REPORTER_EMAIL, CATEGORY, SUBJECT, DESCRIPTION, STATUS)
            VALUES (:usr_id, :rn, :re, 'SUPPORT', :sbj, :descr, 'OPEN')
            """,
            {"usr_id": uid, "rn": name, "re": email, "sbj": f"Support Request from {name}", "descr": message},
        )
        return Response({"message": "Thank you for contacting LMS Support. Your ticket was logged and our team will respond shortly."})
