import csv
import datetime
import io
import json
from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import require_admin_module
from .consumers import push_notification
from .gamification import award_xp_once
from .security_utils import sanitize_csv_cell


def _log_admin(admin_id: int, action: str, target_type: str, target_id: int | None, details: str) -> None:
    oracle_db.execute(
        """
        INSERT INTO LMS_ADMIN_LOGS (ADMIN_USER_ID, ACTION, TARGET_TYPE, TARGET_ID, DETAILS)
        VALUES (:aid, :act, :tt, :tid, :det)
        """,
        {
            "aid": admin_id,
            "act": action[:80],
            "tt": target_type[:40],
            "tid": target_id,
            "det": details[:950],
        },
    )


def _record_lesson_revision(lesson_id: int, editor_id: int, action: str, summary: str) -> None:
    lsn = oracle_db.query_one(
        "SELECT TITLE, IS_PUBLISHED, REVIEW_STATUS, YOUTUBE_URL FROM LMS_LESSONS WHERE LESSON_ID = :lid",
        {"lid": lesson_id},
    )
    oracle_db.execute(
        """
        INSERT INTO LMS_LESSON_REVISIONS (LESSON_ID, EDITED_BY, ACTION, SUMMARY, SNAPSHOT_JSON)
        VALUES (:lid, :eid, :act, :smr, :snp)
        """,
        {
            "lid": lesson_id,
            "eid": editor_id,
            "act": action[:30],
            "smr": summary[:500],
            "snp": json.dumps(lsn or {}),
        },
    )


class AdminOverviewView(APIView):
    """Centralized Admin KPI Overview, Analytics Graphs, and Recent Activity Feeds."""

    permission_classes = [require_admin_module("overview")]

    def get(self, request):
        counts = oracle_db.query_one(
            """
            SELECT
                (SELECT COUNT(*) FROM LMS_USERS WHERE ROLE = 'STUDENT') AS TOTAL_STUDENTS,
                (SELECT COUNT(*) FROM LMS_USERS WHERE ROLE = 'STUDENT' AND STATUS = 'ACTIVE') AS ACTIVE_STUDENTS,
                (SELECT COUNT(*) FROM LMS_COURSES) AS TOTAL_COURSES,
                (SELECT COUNT(*) FROM LMS_COURSES WHERE IS_PUBLISHED = 1) AS PUBLISHED_COURSES,
                (SELECT COUNT(*) FROM LMS_MODULES) AS TOTAL_MODULES,
                (SELECT COUNT(*) FROM LMS_LESSONS) AS TOTAL_LESSONS,
                (SELECT COUNT(*) FROM LMS_ENROLLMENTS) AS TOTAL_ENROLLMENTS,
                (SELECT COUNT(*) FROM LMS_ENROLLMENTS WHERE STATUS = 'COMPLETED') AS COMPLETED_COURSES,
                (SELECT COUNT(*) FROM LMS_ASSIGNMENTS a WHERE a.IS_PUBLISHED = 1 AND NOT EXISTS (
                    SELECT 1 FROM LMS_ASSIGNMENT_SUBS s WHERE s.ASSIGNMENT_ID = a.ASSIGNMENT_ID AND s.STATUS = 'GRADED'
                )) AS PENDING_ASSIGNMENTS,
                (SELECT COUNT(*) FROM LMS_QUESTIONS) AS TOTAL_QUESTIONS,
                (SELECT COUNT(*) FROM LMS_COMPETITIONS WHERE IS_ACTIVE = 1) AS ACTIVE_COMPETITIONS,
                (SELECT COUNT(*) FROM LMS_CERTIFICATES WHERE NVL(STATUS, 'ACTIVE') = 'ACTIVE') AS ISSUED_CERTIFICATES,
                (SELECT COUNT(*) FROM LMS_TEST_ATTEMPTS WHERE STATUS = 'COMPLETED') AS COMPLETED_TESTS,
                (SELECT COUNT(*) FROM LMS_PROJECTS WHERE IS_ACTIVE = 1) AS TOTAL_PROJECTS,
                (SELECT COUNT(*) FROM LMS_CODE_PROBLEMS WHERE IS_PUBLISHED = 1) AS TOTAL_CODE_PROBLEMS,
                (SELECT COUNT(*) FROM LMS_CODE_REVIEW_REQUESTS) AS TOTAL_PEER_REVIEWS,
                (SELECT COUNT(*) FROM LMS_INTERVIEW_SESSIONS WHERE STATUS = 'COMPLETED') AS COMPLETED_INTERVIEWS,
                (SELECT COUNT(*) FROM LMS_SUPPORT_REPORTS WHERE STATUS IN ('OPEN', 'IN_REVIEW')) AS OPEN_REPORTS,
                (SELECT COUNT(*) FROM LMS_LESSONS WHERE NVL(REVIEW_STATUS, 'APPROVED') IN ('PENDING_REVIEW', 'CHANGES_REQUESTED', 'DRAFT')) AS PENDING_QA_LESSONS
            FROM DUAL
            """
        ) or {}

        daily_engagement = oracle_db.query(
            """
            SELECT TO_CHAR(ACTIVITY_DATE, 'YYYY-MM-DD') AS ACT_DATE,
                   COUNT(*) AS ACTIVE_USERS,
                   SUM(XP_EARNED) AS TOTAL_XP
            FROM LMS_DAILY_ACTIVITY
            WHERE ACTIVITY_DATE >= TRUNC(SYSDATE) - 13
            GROUP BY ACTIVITY_DATE
            ORDER BY ACTIVITY_DATE ASC
            """
        )
        registrations_chart = oracle_db.query(
            """
            SELECT TO_CHAR(TRUNC(CREATED_AT), 'YYYY-MM-DD') AS REG_DATE, COUNT(*) AS REGISTRATIONS
            FROM LMS_USERS WHERE ROLE = 'STUDENT' AND CREATED_AT >= TRUNC(SYSDATE) - 29
            GROUP BY TRUNC(CREATED_AT) ORDER BY TRUNC(CREATED_AT) ASC
            """
        )
        enrollments_chart = oracle_db.query(
            """
            SELECT c.TITLE AS COURSE_TITLE,
                   COUNT(e.ENROLLMENT_ID) AS ENROLLMENTS,
                   SUM(CASE WHEN e.STATUS = 'COMPLETED' THEN 1 ELSE 0 END) AS COMPLETIONS
            FROM LMS_COURSES c
            LEFT JOIN LMS_ENROLLMENTS e ON e.COURSE_ID = c.COURSE_ID
            GROUP BY c.COURSE_ID, c.TITLE
            ORDER BY ENROLLMENTS DESC
            """
        )
        assessment_analytics = oracle_db.query(
            """
            SELECT DIFFICULTY, COUNT(*) AS ATTEMPTS, ROUND(AVG(SCORE_PCT), 1) AS AVG_SCORE
            FROM LMS_TEST_ATTEMPTS WHERE STATUS = 'COMPLETED'
            GROUP BY DIFFICULTY
            """
        )
        competition_analytics = oracle_db.query(
            """
            SELECT cp.TITLE, COUNT(cs.SUBMISSION_ID) AS PARTICIPANTS, ROUND(AVG(NVL(cs.SCORE, 0)), 1) AS AVG_SCORE
            FROM LMS_COMPETITIONS cp
            LEFT JOIN LMS_COMPETITION_SUBMISSIONS cs ON cs.COMPETITION_ID = cp.COMPETITION_ID
            GROUP BY cp.COMPETITION_ID, cp.TITLE
            ORDER BY PARTICIPANTS DESC
            """
        )

        recent_students = oracle_db.query(
            "SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, STATUS, CREATED_AT FROM (SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, STATUS, CREATED_AT FROM LMS_USERS WHERE ROLE = 'STUDENT' ORDER BY CREATED_AT DESC) WHERE ROWNUM <= 5"
        )
        recent_courses = oracle_db.query(
            "SELECT COURSE_ID, TITLE, DIFFICULTY, IS_PUBLISHED, CREATED_AT FROM (SELECT COURSE_ID, TITLE, DIFFICULTY, IS_PUBLISHED, CREATED_AT FROM LMS_COURSES ORDER BY CREATED_AT DESC) WHERE ROWNUM <= 5"
        )
        recent_lessons = oracle_db.query(
            "SELECT LESSON_ID, TITLE, REVIEW_STATUS, IS_PUBLISHED, UPDATED_AT FROM (SELECT LESSON_ID, TITLE, NVL(REVIEW_STATUS,'APPROVED') AS REVIEW_STATUS, IS_PUBLISHED, UPDATED_AT FROM LMS_LESSONS ORDER BY UPDATED_AT DESC) WHERE ROWNUM <= 5"
        )
        recent_tests = oracle_db.query(
            """
            SELECT ATTEMPT_ID, STUDENT_NAME, COURSE_TITLE, SCORE_PCT, SUBMITTED_AT FROM (
                SELECT ta.ATTEMPT_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME,
                       c.TITLE AS COURSE_TITLE, ta.SCORE_PCT, ta.SUBMITTED_AT
                FROM LMS_TEST_ATTEMPTS ta
                JOIN LMS_USERS u ON u.USER_ID = ta.USER_ID
                JOIN LMS_COURSES c ON c.COURSE_ID = ta.COURSE_ID
                WHERE ta.STATUS = 'COMPLETED'
                ORDER BY ta.SUBMITTED_AT DESC
            ) WHERE ROWNUM <= 5
            """
        )
        recent_projects = oracle_db.query(
            """
            SELECT PROJ_SUB_ID, STUDENT_NAME, PROJECT_TITLE, SCORE, STATUS, SUBMITTED_AT FROM (
                SELECT ps.PROJ_SUB_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME,
                       p.TITLE AS PROJECT_TITLE, ps.SCORE, ps.STATUS, ps.SUBMITTED_AT
                FROM LMS_PROJECT_SUBMISSIONS ps
                JOIN LMS_USERS u ON u.USER_ID = ps.USER_ID
                JOIN LMS_PROJECTS p ON p.PROJECT_ID = ps.PROJECT_ID
                ORDER BY ps.SUBMITTED_AT DESC
            ) WHERE ROWNUM <= 5
            """
        )
        recent_reports = oracle_db.query(
            "SELECT REPORT_ID, REPORTER_NAME, CATEGORY, SUBJECT, STATUS, CREATED_AT FROM (SELECT REPORT_ID, REPORTER_NAME, CATEGORY, SUBJECT, STATUS, CREATED_AT FROM LMS_SUPPORT_REPORTS ORDER BY CREATED_AT DESC) WHERE ROWNUM <= 5"
        )
        recent_logs = oracle_db.query(
            """
            SELECT LOG_ID, ACTION, TARGET_TYPE, TARGET_ID, DETAILS, CREATED_AT, ADMIN_NAME
            FROM (
                SELECT l.LOG_ID, l.ACTION, l.TARGET_TYPE, l.TARGET_ID, l.DETAILS, l.CREATED_AT,
                       u.FIRST_NAME || ' ' || u.LAST_NAME AS ADMIN_NAME
                FROM LMS_ADMIN_LOGS l
                JOIN LMS_USERS u ON u.USER_ID = l.ADMIN_USER_ID
                ORDER BY l.CREATED_AT DESC
            ) WHERE ROWNUM <= 12
            """
        )

        return Response(
            {
                "counts": counts,
                "daily_engagement": daily_engagement,
                "registrations_chart": registrations_chart,
                "enrollments_chart": enrollments_chart,
                "assessment_analytics": assessment_analytics,
                "competition_analytics": competition_analytics,
                "recent_students": recent_students,
                "recent_courses": recent_courses,
                "recent_lessons": recent_lessons,
                "recent_tests": recent_tests,
                "recent_projects": recent_projects,
                "recent_reports": recent_reports,
                "recent_logs": recent_logs,
            }
        )


class AdminStudentsView(APIView):
    """Search, filter, paginate, and export Student accounts cleanly."""

    permission_classes = [require_admin_module("students")]

    def get(self, request):
        q = str(request.query_params.get("q", "")).strip()
        status_f = str(request.query_params.get("status", "")).strip().upper()
        export_fmt = str(request.query_params.get("export", "")).strip().lower()

        where = ["u.ROLE = 'STUDENT'"]
        binds = {}
        if q:
            where.append(
                "(LOWER(u.FIRST_NAME || ' ' || u.LAST_NAME) LIKE LOWER(:q) OR LOWER(u.EMAIL) LIKE LOWER(:q) OR UPPER(u.STUDENT_CODE) LIKE UPPER(:q))"
            )
            binds["q"] = f"%{q}%"
        if status_f in ("ACTIVE", "SUSPENDED", "PENDING_OTP"):
            where.append("u.STATUS = :st")
            binds["st"] = status_f

        students = oracle_db.query(
            f"""
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.EMAIL,
                   u.MOBILE_NUMBER, u.STATUS, u.TOTAL_XP, u.CURRENT_LEVEL, u.CREATED_AT, u.LAST_LOGIN_AT,
                   NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.USER_ID = u.USER_ID) AS ENROLLED_COURSES,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.USER_ID = u.USER_ID AND e.STATUS = 'COMPLETED') AS COMPLETED_COURSES
            FROM LMS_USERS u
            LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
            WHERE {' AND '.join(where)}
            ORDER BY u.CREATED_AT DESC
            """,
            binds,
        )

        if export_fmt == "csv":
            _log_admin(request.user.user_id, "EXPORT_STUDENTS", "USER", None, f"Exported {len(students)} student rows CSV")
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["Student Code", "Name", "Email", "Mobile", "Status", "Total XP", "Level", "Streak", "Enrolled", "Completed"])
            for s in students:
                writer.writerow([
                    sanitize_csv_cell(s["student_code"]),
                    sanitize_csv_cell(f"{s['first_name']} {s['last_name']}"),
                    sanitize_csv_cell(s["email"]),
                    sanitize_csv_cell(s["mobile_number"]),
                    sanitize_csv_cell(s["status"]),
                    s["total_xp"],
                    s["current_level"],
                    s["current_streak"],
                    s["enrolled_courses"],
                    s["completed_courses"],
                ])
            resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = 'attachment; filename="lms_students_export.csv"'
            return resp

        return Response({"students": students, "total": len(students)})


class AdminStudentDetailView(APIView):
    """Inspect a student's complete academic, profile, test, competition, and report dossier."""

    permission_classes = [require_admin_module("students")]

    def get(self, request, user_id: int):
        student = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.EMAIL, u.MOBILE_NUMBER,
                   u.ADDRESS, u.STATUS, u.TOTAL_XP, u.CURRENT_LEVEL, u.CREATED_AT, u.LAST_LOGIN_AT,
                   p.CITY, p.EDUCATION, p.EXPERIENCE, p.SKILLS_JSON, p.PROJECTS_JSON,
                   p.GITHUB_URL, p.LINKEDIN_URL, p.LEETCODE_URL, p.PORTFOLIO_URL,
                   NVL(s.CURRENT_STREAK, 0) AS CURRENT_STREAK, NVL(s.LONGEST_STREAK, 0) AS LONGEST_STREAK
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            LEFT JOIN LMS_STREAKS s ON s.USER_ID = u.USER_ID
            WHERE u.USER_ID = :usr_id AND u.ROLE = 'STUDENT'
            """,
            {"usr_id": user_id},
        )
        if not student:
            return Response({"error": "Student not found."}, status=status.HTTP_404_NOT_FOUND)

        enrollments = oracle_db.query(
            """
            SELECT e.ENROLLMENT_ID, c.TITLE, c.DIFFICULTY, e.STATUS, e.PROGRESS_PCT, e.ENROLLED_AT, e.COMPLETED_AT
            FROM LMS_ENROLLMENTS e JOIN LMS_COURSES c ON c.COURSE_ID = e.COURSE_ID
            WHERE e.USER_ID = :usr_id ORDER BY e.ENROLLED_AT DESC
            """,
            {"usr_id": user_id},
        )
        tests = oracle_db.query(
            """
            SELECT ta.ATTEMPT_ID, c.TITLE AS COURSE_TITLE, ta.DIFFICULTY, ta.SCORE_PCT, ta.CORRECT_COUNT, ta.TOTAL_QUESTIONS, ta.SUBMITTED_AT
            FROM LMS_TEST_ATTEMPTS ta JOIN LMS_COURSES c ON c.COURSE_ID = ta.COURSE_ID
            WHERE ta.USER_ID = :usr_id ORDER BY ta.STARTED_AT DESC
            """,
            {"usr_id": user_id},
        )
        competitions = oracle_db.query(
            """
            SELECT cs.SUBMISSION_ID, cp.TITLE, cs.SCORE, cs.MAX_SCORE, cs.TIME_TAKEN_SEC, cs.SUBMITTED_AT
            FROM LMS_COMPETITION_SUBMISSIONS cs JOIN LMS_COMPETITIONS cp ON cp.COMPETITION_ID = cs.COMPETITION_ID
            WHERE cs.USER_ID = :usr_id ORDER BY cs.SUBMITTED_AT DESC
            """,
            {"usr_id": user_id},
        )
        projects = oracle_db.query(
            """
            SELECT ps.PROJ_SUB_ID, p.TITLE, ps.REPO_URL, ps.SCORE, ps.STATUS, ps.SUBMITTED_AT
            FROM LMS_PROJECT_SUBMISSIONS ps JOIN LMS_PROJECTS p ON p.PROJECT_ID = ps.PROJECT_ID
            WHERE ps.USER_ID = :usr_id
            """,
            {"usr_id": user_id},
        )
        reports = oracle_db.query(
            "SELECT REPORT_ID, CATEGORY, SUBJECT, STATUS, CREATED_AT FROM LMS_SUPPORT_REPORTS WHERE USER_ID = :usr_id ORDER BY CREATED_AT DESC",
            {"usr_id": user_id},
        )
        return Response(
            {
                "student": student,
                "enrollments": enrollments,
                "tests": tests,
                "competitions": competitions,
                "projects": projects,
                "reports": reports,
            }
        )


class AdminStudentStatusView(APIView):
    permission_classes = [require_admin_module("students")]

    def patch(self, request, user_id: int):
        new_status = str(request.data.get("status", "")).upper()
        if new_status not in ("ACTIVE", "SUSPENDED"):
            return Response({"error": "Status must be ACTIVE or SUSPENDED."}, status=status.HTTP_400_BAD_REQUEST)

        oracle_db.execute(
            "UPDATE LMS_USERS SET STATUS = :st, UPDATED_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id AND ROLE = 'STUDENT'",
            {"st": new_status, "usr_id": user_id},
        )
        _log_admin(request.user.user_id, f"SET_STUDENT_{new_status}", "USER", user_id, f"Changed student status to {new_status}")
        return Response({"message": f"Student status updated to {new_status}."})


class AdminCategoriesView(APIView):
    """Manage Course Categories (Create, Edit, Delete)."""

    permission_classes = [require_admin_module("courses")]

    def get(self, request):
        rows = oracle_db.query("SELECT * FROM LMS_CATEGORIES ORDER BY CATEGORY_ID ASC")
        return Response({"categories": rows})

    def post(self, request):
        d = request.data or {}
        name = str(d.get("name", "")).strip()
        slug = str(d.get("slug", name.lower().replace(" ", "-"))).strip()
        descr = str(d.get("description", "")).strip()
        if not name:
            return Response({"error": "Category name is required."}, status=status.HTTP_400_BAD_REQUEST)
        cid = oracle_db.execute_returning_id(
            "INSERT INTO LMS_CATEGORIES (NAME, SLUG, ICON_NAME, DESCRIPTION) VALUES (:n, :s, :ic, :ds) RETURNING CATEGORY_ID INTO :out_id",
            {"n": name, "s": slug, "ic": str(d.get("icon_name", "BookOpen")), "ds": descr},
        )
        _log_admin(request.user.user_id, "CREATE_CATEGORY", "CATEGORY", cid, f"Created category {name}")
        return Response({"category_id": cid, "message": "Category created."}, status=status.HTTP_201_CREATED)

    def delete(self, request, cat_id: int):
        oracle_db.execute("DELETE FROM LMS_CATEGORIES WHERE CATEGORY_ID = :cid", {"cid": cat_id})
        _log_admin(request.user.user_id, "DELETE_CATEGORY", "CATEGORY", cat_id, "Deleted category")
        return Response({"message": "Category deleted."})


class AdminCoursesView(APIView):
    permission_classes = [require_admin_module("courses")]

    def get(self, request):
        courses = oracle_db.query(
            """
            SELECT c.*, cat.NAME AS CATEGORY_NAME,
                   (SELECT COUNT(*) FROM LMS_MODULES m WHERE m.COURSE_ID = c.COURSE_ID) AS MODULE_COUNT,
                   (SELECT COUNT(*) FROM LMS_LESSONS l WHERE l.COURSE_ID = c.COURSE_ID) AS LESSON_COUNT,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.COURSE_ID = c.COURSE_ID) AS ENROLLMENT_COUNT
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            ORDER BY c.COURSE_ID DESC
            """
        )
        categories = oracle_db.query("SELECT * FROM LMS_CATEGORIES ORDER BY CATEGORY_ID ASC")
        return Response({"courses": courses, "categories": categories})

    def post(self, request):
        d = request.data or {}
        title = str(d.get("title", "")).strip()
        raw_slug = str(d.get("slug") or title).strip().lower().replace(" ", "-")
        slug = "".join(ch for ch in raw_slug if ch.isalnum() or ch == "-")[:140]
        short_desc = str(d.get("short_desc") or d.get("subtitle") or d.get("description") or "").strip()[:300]
        full_desc = str(d.get("full_desc") or d.get("description") or short_desc).strip()
        if not title or not slug or not short_desc:
            return Response({"error": "Title and description are required."}, status=status.HTTP_400_BAD_REQUEST)

        cid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_COURSES
                (CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL,
                 DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, PREREQUISITES, LEARNING_OUTCOMES,
                 SKILLS_GAINED, TOOLS_TECH, IS_PUBLISHED, IS_FEATURED, IS_FREE, CREATED_BY)
            VALUES
                (:cat_id, :title, :slug, :sdesc, :fdesc, :thumb, :diff, :hrs, :xp,
                 :pre, :outc, :skl, :tls, :pub, :feat, 1, :usr_id)
            RETURNING COURSE_ID INTO :out_id
            """,
            {
                "cat_id": int(d.get("category_id", 1)),
                "title": title,
                "slug": slug,
                "sdesc": short_desc,
                "fdesc": full_desc,
                "thumb": str(d.get("thumbnail_url", "")),
                "diff": str(d.get("difficulty", "BEGINNER")).upper(),
                "hrs": int(d.get("estimated_hours") or d.get("duration_hours") or 10),
                "xp": int(d.get("xp_reward", 500)),
                "pre": str(d.get("prerequisites", "")),
                "outc": str(d.get("learning_outcomes", "")),
                "skl": str(d.get("skills_gained", "")),
                "tls": str(d.get("tools_tech", "")),
                "pub": int(d.get("is_published", 1)),
                "feat": int(d.get("is_featured", 0)),
                "usr_id": request.user.user_id,
            },
        )
        _log_admin(request.user.user_id, "CREATE_COURSE", "COURSE", cid, f"Created course {title}")
        return Response({"course_id": cid, "message": "Course created."}, status=status.HTTP_201_CREATED)


class AdminCourseDetailView(APIView):
    permission_classes = [require_admin_module("courses")]

    def put(self, request, course_id: int):
        d = dict(request.data or {})
        if "description" in d and "full_desc" not in d:
            d["full_desc"] = d["description"]
        if "subtitle" in d and "short_desc" not in d and d["subtitle"]:
            d["short_desc"] = str(d["subtitle"])[:300]
        elif "description" in d and "short_desc" not in d:
            d["short_desc"] = str(d["description"])[:300]
        if "duration_hours" in d and "estimated_hours" not in d:
            d["estimated_hours"] = d["duration_hours"]
        field_map = {
            "category_id": "CATEGORY_ID",
            "title": "TITLE",
            "short_desc": "SHORT_DESC",
            "full_desc": "FULL_DESC",
            "difficulty": "DIFFICULTY",
            "estimated_hours": "ESTIMATED_HOURS",
            "xp_reward": "XP_REWARD",
            "prerequisites": "PREREQUISITES",
            "learning_outcomes": "LEARNING_OUTCOMES",
            "skills_gained": "SKILLS_GAINED",
            "tools_tech": "TOOLS_TECH",
            "is_published": "IS_PUBLISHED",
            "is_featured": "IS_FEATURED",
        }
        clauses = []
        binds = {"cid": course_id}
        for k, col in field_map.items():
            if k in d and d[k] is not None:
                clauses.append(f"{col} = :{k}")
                binds[k] = d[k]
        if clauses:
            clauses.append("UPDATED_AT = CURRENT_TIMESTAMP")
            oracle_db.execute(f"UPDATE LMS_COURSES SET {', '.join(clauses)} WHERE COURSE_ID = :cid", binds)
        _log_admin(request.user.user_id, "UPDATE_COURSE", "COURSE", course_id, "Updated course metadata/publish status")
        return Response({"message": "Course updated."})

    def delete(self, request, course_id: int):
        oracle_db.execute("DELETE FROM LMS_COURSES WHERE COURSE_ID = :cid", {"cid": course_id})
        _log_admin(request.user.user_id, "DELETE_COURSE", "COURSE", course_id, "Deleted course")
        return Response({"message": "Course deleted."})


class AdminModulesView(APIView):
    permission_classes = [require_admin_module("lessons")]

    def get(self, request, course_id: int):
        modules = oracle_db.query(
            "SELECT * FROM LMS_MODULES WHERE COURSE_ID = :cid ORDER BY MODULE_ORDER ASC",
            {"cid": course_id},
        )
        lessons = oracle_db.query(
            "SELECT * FROM LMS_LESSONS WHERE COURSE_ID = :cid ORDER BY LESSON_ORDER ASC",
            {"cid": course_id},
        )
        return Response({"modules": modules, "lessons": lessons})

    def post(self, request, course_id: int):
        d = request.data or {}
        mid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_MODULES (COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE)
            VALUES (:cid, :title, :descr, :ord, :stg)
            RETURNING MODULE_ID INTO :out_id
            """,
            {
                "cid": course_id,
                "title": str(d.get("title", "")).strip(),
                "descr": str(d.get("description", "")).strip(),
                "ord": int(d.get("module_order", 1)),
                "stg": str(d.get("level_stage", "BEGINNER")).upper(),
            },
        )
        _log_admin(request.user.user_id, "CREATE_MODULE", "MODULE", mid, f"Added module to course {course_id}")
        return Response({"module_id": mid, "message": "Module created."}, status=status.HTTP_201_CREATED)


class AdminModuleDetailView(APIView):
    permission_classes = [require_admin_module("lessons")]

    def put(self, request, module_id: int):
        d = request.data or {}
        oracle_db.execute(
            "UPDATE LMS_MODULES SET TITLE = COALESCE(:t, TITLE), DESCRIPTION = COALESCE(:ds, DESCRIPTION), LEVEL_STAGE = COALESCE(:st, LEVEL_STAGE) WHERE MODULE_ID = :mid",
            {"t": d.get("title"), "ds": d.get("description"), "st": d.get("level_stage"), "mid": module_id},
        )
        _log_admin(request.user.user_id, "UPDATE_MODULE", "MODULE", module_id, "Updated module")
        return Response({"message": "Module updated."})

    def delete(self, request, module_id: int):
        oracle_db.execute("DELETE FROM LMS_MODULES WHERE MODULE_ID = :mid", {"mid": module_id})
        _log_admin(request.user.user_id, "DELETE_MODULE", "MODULE", module_id, "Deleted module")
        return Response({"message": "Module deleted."})


class AdminLessonsView(APIView):
    permission_classes = [require_admin_module("lessons")]

    def get(self, request, lesson_id: int):
        lsn = oracle_db.query_one("SELECT * FROM LMS_LESSONS WHERE LESSON_ID = :lid", {"lid": lesson_id})
        if not lsn:
            return Response({"error": "Lesson not found."}, status=status.HTTP_404_NOT_FOUND)
        revs = oracle_db.query(
            """
            SELECT r.REV_ID, r.ACTION, r.SUMMARY, r.CREATED_AT, u.FIRST_NAME || ' ' || u.LAST_NAME AS EDITOR_NAME
            FROM LMS_LESSON_REVISIONS r
            LEFT JOIN LMS_USERS u ON u.USER_ID = r.EDITED_BY
            WHERE r.LESSON_ID = :lid
            ORDER BY r.CREATED_AT DESC
            """,
            {"lid": lesson_id},
        )
        return Response({"lesson": lsn, "revisions": revs})

    def post(self, request):
        d = request.data or {}
        rev_status = str(d.get("review_status", "APPROVED" if int(d.get("is_published", 1)) == 1 else "DRAFT")).upper()
        lid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_LESSONS
                (MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
                 DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT,
                 TYPES_TXT, EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS,
                 INTERVIEW_QS, YOUTUBE_URL, EXT_RESOURCES, PRACTICE_EX, FULL_SECTIONS_JSON,
                 RELATED_TOPICS, IS_PUBLISHED, REVIEW_STATUS)
            VALUES
                (:mid, :cid, :title, :ord, :dur, :xp,
                 :def_t, :exp_t, :feat_t, :adv_t, :dis_t,
                 :typ_t, :ex_t, :code, :outp, :imp,
                 :iqs, :yt, :extr, :prex, :fsj, :rel, :pub, :rst)
            RETURNING LESSON_ID INTO :out_id
            """,
            {
                "mid": int(d["module_id"]),
                "cid": int(d["course_id"]),
                "title": str(d["title"]).strip(),
                "ord": int(d.get("lesson_order", 1)),
                "dur": int(d.get("duration_min", 15)),
                "xp": int(d.get("xp_reward", 30)),
                "def_t": d.get("definition_txt", ""),
                "exp_t": d.get("explanation_txt", ""),
                "feat_t": d.get("features_txt", ""),
                "adv_t": d.get("advantages_txt", ""),
                "dis_t": d.get("disadv_txt", ""),
                "typ_t": d.get("types_txt", ""),
                "ex_t": d.get("examples_txt", ""),
                "code": d.get("code_snippet", ""),
                "outp": d.get("expected_output", ""),
                "imp": d.get("important_pts", ""),
                "iqs": d.get("interview_qs", ""),
                "yt": d.get("youtube_url", ""),
                "extr": d.get("ext_resources", ""),
                "prex": d.get("practice_ex", ""),
                "fsj": d.get("full_sections_json", ""),
                "rel": d.get("related_topics", ""),
                "pub": int(d.get("is_published", 1)),
                "rst": rev_status,
            },
        )
        _record_lesson_revision(lid, request.user.user_id, "CREATED", f"Created topic '{d['title']}'")
        _log_admin(request.user.user_id, "CREATE_LESSON", "LESSON", lid, f"Created structured lesson {d['title']}")
        return Response({"lesson_id": lid, "message": "Structured lesson notes saved."}, status=status.HTTP_201_CREATED)

    def put(self, request, lesson_id: int):
        d = request.data or {}
        field_map = {
            "title": "TITLE",
            "lesson_order": "LESSON_ORDER",
            "definition_txt": "DEFINITION_TXT",
            "explanation_txt": "EXPLANATION_TXT",
            "features_txt": "FEATURES_TXT",
            "advantages_txt": "ADVANTAGES_TXT",
            "disadv_txt": "DISADV_TXT",
            "types_txt": "TYPES_TXT",
            "examples_txt": "EXAMPLES_TXT",
            "code_snippet": "CODE_SNIPPET",
            "expected_output": "EXPECTED_OUTPUT",
            "important_pts": "IMPORTANT_PTS",
            "interview_qs": "INTERVIEW_QS",
            "youtube_url": "YOUTUBE_URL",
            "practice_ex": "PRACTICE_EX",
            "full_sections_json": "FULL_SECTIONS_JSON",
            "is_published": "IS_PUBLISHED",
            "review_status": "REVIEW_STATUS",
        }
        clauses = []
        binds = {"lid": lesson_id}
        for key, col in field_map.items():
            if key in d and d[key] is not None:
                clauses.append(f"{col} = :{key}")
                binds[key] = d[key]
        if clauses:
            clauses.append("UPDATED_AT = CURRENT_TIMESTAMP")
            oracle_db.execute(
                f"UPDATE LMS_LESSONS SET {', '.join(clauses)} WHERE LESSON_ID = :lid",
                binds,
            )
        _record_lesson_revision(lesson_id, request.user.user_id, "UPDATED", f"Updated fields: {', '.join(k for k in d.keys() if k in field_map)}")
        _log_admin(request.user.user_id, "EDIT_LESSON", "LESSON", lesson_id, "Updated lesson theory notes")
        return Response({"message": "Lesson updated."})

    def delete(self, request, lesson_id: int):
        oracle_db.execute("DELETE FROM LMS_LESSONS WHERE LESSON_ID = :lid", {"lid": lesson_id})
        _log_admin(request.user.user_id, "DELETE_LESSON", "LESSON", lesson_id, "Deleted lesson")
        return Response({"message": "Lesson deleted."})


class AdminReorderContentView(APIView):
    permission_classes = [require_admin_module("lessons")]

    def put(self, request, course_id: int):
        d = request.data or {}
        kind = str(d.get("kind", "lesson")).lower()
        ordered_ids = d.get("ordered_ids", []) or []
        for idx, item_id in enumerate(ordered_ids, start=1):
            if kind == "module":
                oracle_db.execute(
                    "UPDATE LMS_MODULES SET MODULE_ORDER = :ord WHERE MODULE_ID = :mid AND COURSE_ID = :cid",
                    {"ord": idx, "mid": int(item_id), "cid": course_id},
                )
            else:
                oracle_db.execute(
                    "UPDATE LMS_LESSONS SET LESSON_ORDER = :ord WHERE LESSON_ID = :lid AND COURSE_ID = :cid",
                    {"ord": idx, "lid": int(item_id), "cid": course_id},
                )
        _log_admin(request.user.user_id, "REORDER_CONTENT", kind.upper(), course_id, f"Reordered {len(ordered_ids)} items")
        return Response({"message": f"{kind.title()} order updated."})


class AdminContentQualityView(APIView):
    """Dedicated Content QA: verify completeness, YouTube links, Approve/Reject/Return lessons & track revisions."""

    permission_classes = [require_admin_module("quality")]

    def get(self, request):
        course_id = request.query_params.get("course_id")
        where = ["1=1"]
        binds = {}
        if course_id:
            where.append("l.COURSE_ID = :cid")
            binds["cid"] = int(course_id)

        rows = oracle_db.query(
            f"""
            SELECT l.LESSON_ID, l.COURSE_ID, l.TITLE, l.IS_PUBLISHED, NVL(l.REVIEW_STATUS, 'APPROVED') AS REVIEW_STATUS,
                   l.REVIEW_NOTES, l.REVIEWED_AT, l.YOUTUBE_URL, l.DEFINITION_TXT, l.EXPLANATION_TXT,
                   l.CODE_SNIPPET, l.EXPECTED_OUTPUT, l.PRACTICE_EX, l.INTERVIEW_QS, l.UPDATED_AT,
                   c.TITLE AS COURSE_TITLE, m.TITLE AS MODULE_TITLE
            FROM LMS_LESSONS l
            JOIN LMS_COURSES c ON c.COURSE_ID = l.COURSE_ID
            JOIN LMS_MODULES m ON m.MODULE_ID = l.MODULE_ID
            WHERE {' AND '.join(where)}
            ORDER BY CASE WHEN NVL(l.REVIEW_STATUS,'APPROVED') IN ('PENDING_REVIEW','CHANGES_REQUESTED','DRAFT') THEN 0 ELSE 1 END, l.UPDATED_AT DESC
            """,
            binds,
        )
        items = []
        for r in rows:
            missing = []
            if not (r.get("definition_txt") or "").strip():
                missing.append("Definition")
            if not (r.get("explanation_txt") or "").strip():
                missing.append("Explanation")
            if not (r.get("code_snippet") or "").strip():
                missing.append("Code Example")
            if not (r.get("expected_output") or "").strip():
                missing.append("Expected Output")
            if not (r.get("interview_qs") or "").strip():
                missing.append("Interview Q&A")
            yt = str(r.get("youtube_url") or "").strip()
            yt_valid = yt.startswith("https://www.youtube.com/") or yt.startswith("https://youtu.be/")
            if not yt_valid:
                missing.append("Valid YouTube Link")
            score = round(((6 - len(missing)) / 6) * 100)
            items.append({
                "lesson_id": r["lesson_id"],
                "course_id": r["course_id"],
                "course_title": r["course_title"],
                "module_title": r["module_title"],
                "title": r["title"],
                "is_published": r["is_published"],
                "review_status": r["review_status"],
                "review_notes": r.get("review_notes"),
                "youtube_url": yt,
                "yt_valid": yt_valid,
                "missing_sections": missing,
                "quality_score": score,
            })

        revisions = oracle_db.query(
            """
            SELECT REV_ID, LESSON_ID, LESSON_TITLE, ACTION, SUMMARY, EDITOR_NAME, CREATED_AT FROM (
                SELECT rv.REV_ID, rv.LESSON_ID, l.TITLE AS LESSON_TITLE, rv.ACTION, rv.SUMMARY,
                       u.FIRST_NAME || ' ' || u.LAST_NAME AS EDITOR_NAME, rv.CREATED_AT
                FROM LMS_LESSON_REVISIONS rv
                JOIN LMS_LESSONS l ON l.LESSON_ID = rv.LESSON_ID
                LEFT JOIN LMS_USERS u ON u.USER_ID = rv.EDITED_BY
                ORDER BY rv.CREATED_AT DESC
            ) WHERE ROWNUM <= 20
            """
        )
        return Response({"items": items, "revisions": revisions})

    def post(self, request):
        d = request.data or {}
        lid = int(d.get("lesson_id", 0))
        decision = str(d.get("decision", "APPROVED")).upper()
        notes = str(d.get("review_notes", "")).strip()[:1000]
        if decision not in ("APPROVED", "REJECTED", "CHANGES_REQUESTED", "PENDING_REVIEW"):
            return Response({"error": "Invalid review decision."}, status=status.HTTP_400_BAD_REQUEST)

        # Approved content can publish; rejected or returned content is immediately hidden from students!
        is_pub = 1 if (decision == "APPROVED" and bool(d.get("publish", True))) else 0
        oracle_db.execute(
            """
            UPDATE LMS_LESSONS
            SET REVIEW_STATUS = :rst, REVIEW_NOTES = :rnt, REVIEWED_BY = :rb, REVIEWED_AT = CURRENT_TIMESTAMP,
                IS_PUBLISHED = :pub, UPDATED_AT = CURRENT_TIMESTAMP
            WHERE LESSON_ID = :lid
            """,
            {"rst": decision, "rnt": notes, "rb": request.user.user_id, "pub": is_pub, "lid": lid},
        )
        _record_lesson_revision(lid, request.user.user_id, decision, notes or f"QA decision: {decision}")
        _log_admin(request.user.user_id, f"QA_{decision}", "LESSON", lid, notes or decision)
        return Response({"message": f"Lesson marked {decision} (Published={bool(is_pub)})."})


class AdminQuestionsView(APIView):
    permission_classes = [require_admin_module("assessments")]

    def get(self, request):
        questions = oracle_db.query(
            """
            SELECT q.*, c.TITLE AS COURSE_TITLE
            FROM LMS_QUESTIONS q
            JOIN LMS_COURSES c ON c.COURSE_ID = q.COURSE_ID
            ORDER BY q.QUESTION_ID DESC
            """
        )
        attempts = oracle_db.query(
            """
            SELECT ATTEMPT_ID, STUDENT_NAME, STUDENT_CODE, COURSE_TITLE, DIFFICULTY, SCORE_PCT, CORRECT_COUNT, TOTAL_QUESTIONS, SUBMITTED_AT FROM (
                SELECT ta.ATTEMPT_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE,
                       c.TITLE AS COURSE_TITLE, ta.DIFFICULTY, ta.SCORE_PCT, ta.CORRECT_COUNT, ta.TOTAL_QUESTIONS, ta.SUBMITTED_AT
                FROM LMS_TEST_ATTEMPTS ta
                JOIN LMS_USERS u ON u.USER_ID = ta.USER_ID
                JOIN LMS_COURSES c ON c.COURSE_ID = ta.COURSE_ID
                WHERE ta.STATUS = 'COMPLETED'
                ORDER BY ta.SUBMITTED_AT DESC
            ) WHERE ROWNUM <= 30
            """
        )
        return Response({"questions": questions, "attempts": attempts})

    def post(self, request):
        d = request.data or {}
        options = d.get("options")
        options_json = json.dumps(options) if isinstance(options, list) else d.get("options_json")
        qid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_QUESTIONS
                (COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY,
                 PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
            VALUES
                (:cid, :mid, :tag, :qtype, :diff, :prompt, :code, :opts, :ans, :exp, :xp)
            RETURNING QUESTION_ID INTO :out_id
            """,
            {
                "cid": int(d["course_id"]),
                "mid": d.get("module_id") or None,
                "tag": str(d.get("topic_tag", "General")),
                "qtype": str(d.get("question_type", "MCQ")).upper(),
                "diff": str(d.get("difficulty", "EASY")).upper(),
                "prompt": str(d["prompt_text"]),
                "code": d.get("code_snippet") or None,
                "opts": options_json,
                "ans": str(d["correct_answer"]),
                "exp": str(d.get("explanation", "")),
                "xp": int(d.get("xp_value", 20)),
            },
        )
        _log_admin(request.user.user_id, "CREATE_QUESTION", "QUESTION", qid, "Added question to bank")
        return Response({"question_id": qid, "message": "Question added to bank."}, status=status.HTTP_201_CREATED)

    def put(self, request, question_id: int):
        d = request.data or {}
        options = d.get("options")
        options_json = json.dumps(options) if isinstance(options, list) else d.get("options_json")
        field_map = {
            "topic_tag": "TOPIC_TAG",
            "difficulty": "DIFFICULTY",
            "question_type": "QUESTION_TYPE",
            "prompt_text": "PROMPT_TEXT",
            "correct_answer": "CORRECT_ANSWER",
            "explanation": "EXPLANATION",
            "is_active": "IS_ACTIVE",
        }
        clauses = []
        binds = {"qid": question_id}
        for key, col in field_map.items():
            if key in d and d[key] is not None:
                clauses.append(f"{col} = :{key}")
                binds[key] = d[key]
        if options_json is not None:
            clauses.append("OPTIONS_JSON = :opt")
            binds["opt"] = options_json
        if clauses:
            oracle_db.execute(
                f"UPDATE LMS_QUESTIONS SET {', '.join(clauses)} WHERE QUESTION_ID = :qid",
                binds,
            )
        _log_admin(request.user.user_id, "UPDATE_QUESTION", "QUESTION", question_id, "Updated question")
        return Response({"message": "Question updated."})

    def delete(self, request, question_id: int):
        oracle_db.execute("DELETE FROM LMS_QUESTIONS WHERE QUESTION_ID = :qid", {"qid": question_id})
        _log_admin(request.user.user_id, "DELETE_QUESTION", "QUESTION", question_id, "Deleted question")
        return Response({"message": "Question deleted."})


class AdminAssignmentsManageView(APIView):
    """Assessment Admin: create/edit/delete assignments, view test attempts & grade submissions."""

    permission_classes = [require_admin_module("assessments")]

    def get(self, request):
        assignments = oracle_db.query(
            "SELECT a.*, c.TITLE AS COURSE_TITLE FROM LMS_ASSIGNMENTS a JOIN LMS_COURSES c ON c.COURSE_ID = a.COURSE_ID ORDER BY a.ASSIGNMENT_ID DESC"
        )
        submissions = oracle_db.query(
            """
            SELECT s.*, a.TITLE AS ASSIGNMENT_TITLE, a.XP_REWARD, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE
            FROM LMS_ASSIGNMENT_SUBS s
            JOIN LMS_ASSIGNMENTS a ON a.ASSIGNMENT_ID = s.ASSIGNMENT_ID
            JOIN LMS_USERS u ON u.USER_ID = s.USER_ID
            ORDER BY s.SUBMITTED_AT DESC
            """
        )
        attempts = oracle_db.query(
            """
            SELECT ATTEMPT_ID, USER_ID, STUDENT_NAME, STUDENT_CODE, COURSE_TITLE, DIFFICULTY, SCORE_PCT, CORRECT_COUNT, TOTAL_QUESTIONS, SUBMITTED_AT FROM (
                SELECT ta.ATTEMPT_ID, ta.USER_ID, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME,
                       u.STUDENT_CODE, c.TITLE AS COURSE_TITLE, ta.DIFFICULTY, ta.SCORE_PCT,
                       ta.CORRECT_COUNT, ta.TOTAL_QUESTIONS, ta.SUBMITTED_AT
                FROM LMS_TEST_ATTEMPTS ta
                JOIN LMS_USERS u ON u.USER_ID = ta.USER_ID
                JOIN LMS_COURSES c ON c.COURSE_ID = ta.COURSE_ID
                WHERE ta.STATUS = 'COMPLETED'
                ORDER BY ta.SUBMITTED_AT DESC
            ) WHERE ROWNUM <= 50
            """
        )
        return Response({"assignments": assignments, "submissions": submissions, "test_attempts": attempts})

    def post(self, request):
        d = request.data or {}
        aid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_ASSIGNMENTS (COURSE_ID, MODULE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE, IS_PUBLISHED)
            VALUES (:cid, :mid, :title, :descr, :diff, :xp, TRUNC(SYSDATE) + :days, :pub)
            RETURNING ASSIGNMENT_ID INTO :out_id
            """,
            {
                "cid": int(d["course_id"]),
                "mid": d.get("module_id") or None,
                "title": str(d["title"]).strip(),
                "descr": str(d.get("description", "")).strip(),
                "diff": str(d.get("difficulty", "MEDIUM")).upper(),
                "xp": int(d.get("xp_reward", 100)),
                "days": int(d.get("due_days", 14)),
                "pub": int(d.get("is_published", 1)),
            },
        )
        _log_admin(request.user.user_id, "CREATE_ASSIGNMENT", "ASSIGNMENT", aid, str(d["title"]))
        return Response({"assignment_id": aid, "message": "Assignment created."}, status=status.HTTP_201_CREATED)

    def put(self, request, assignment_id: int = None):
        d = request.data or {}
        if d.get("action") == "grade_submission" or d.get("submission_id"):
            sub_id = int(d["submission_id"])
            score = int(d.get("score", 85))
            feedback = str(d.get("feedback", "")).strip()
            st = str(d.get("status", "GRADED")).upper()
            oracle_db.execute(
                "UPDATE LMS_ASSIGNMENT_SUBS SET SCORE = :sc, FEEDBACK = :fb, STATUS = :st WHERE SUBMISSION_ID = :sid",
                {"sc": score, "fb": feedback[:950], "st": st, "sid": sub_id},
            )
            sub = oracle_db.query_one(
                """
                SELECT s.USER_ID, s.ASSIGNMENT_ID, a.TITLE, a.XP_REWARD
                FROM LMS_ASSIGNMENT_SUBS s JOIN LMS_ASSIGNMENTS a ON a.ASSIGNMENT_ID = s.ASSIGNMENT_ID
                WHERE s.SUBMISSION_ID = :sid
                """,
                {"sid": sub_id},
            )
            if sub:
                if st == "GRADED":
                    award_xp_once(sub["user_id"], f"ASSIGN_GRADE_{sub['assignment_id']}", "ASSIGNMENT", sub["assignment_id"], int(sub["xp_reward"]), f"Assignment graded: {sub['title']}")
                push_notification(sub["user_id"], "ASSIGNMENT", "Assignment Graded", f"{sub['title']}: {score}/100 ({st})", "/assignments")
            _log_admin(request.user.user_id, "GRADE_ASSIGNMENT", "ASSIGNMENT_SUB", sub_id, f"Score {score}/100 ({st})")
            return Response({"message": "Assignment submission graded & student notified."})

        if not assignment_id:
            return Response({"error": "assignment_id required."}, status=status.HTTP_400_BAD_REQUEST)
        field_map = {
            "title": "TITLE", "description": "DESCRIPTION", "difficulty": "DIFFICULTY",
            "xp_reward": "XP_REWARD", "is_published": "IS_PUBLISHED",
        }
        clauses, binds = [], {"aid": assignment_id}
        for k, col in field_map.items():
            if k in d and d[k] is not None:
                clauses.append(f"{col} = :{k}")
                binds[k] = d[k]
        if clauses:
            oracle_db.execute(f"UPDATE LMS_ASSIGNMENTS SET {', '.join(clauses)} WHERE ASSIGNMENT_ID = :aid", binds)
        _log_admin(request.user.user_id, "UPDATE_ASSIGNMENT", "ASSIGNMENT", assignment_id, "Updated assignment")
        return Response({"message": "Assignment updated."})

    def delete(self, request, assignment_id: int):
        oracle_db.execute("DELETE FROM LMS_ASSIGNMENTS WHERE ASSIGNMENT_ID = :aid", {"aid": assignment_id})
        _log_admin(request.user.user_id, "DELETE_ASSIGNMENT", "ASSIGNMENT", assignment_id, "Deleted assignment")
        return Response({"message": "Assignment deleted."})


class AdminAssignmentsCompetitionsView(APIView):
    """Legacy operations endpoint preserved & RBAC-protected for assignments/competitions/announcements/certs."""

    permission_classes = [require_admin_module("overview")]

    def get(self, request):
        assignments = oracle_db.query(
            "SELECT a.*, c.TITLE AS COURSE_TITLE FROM LMS_ASSIGNMENTS a JOIN LMS_COURSES c ON c.COURSE_ID = a.COURSE_ID ORDER BY a.ASSIGNMENT_ID DESC"
        )
        submissions = oracle_db.query(
            """
            SELECT s.*, a.TITLE AS ASSIGNMENT_TITLE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE
            FROM LMS_ASSIGNMENT_SUBS s
            JOIN LMS_ASSIGNMENTS a ON a.ASSIGNMENT_ID = s.ASSIGNMENT_ID
            JOIN LMS_USERS u ON u.USER_ID = s.USER_ID
            ORDER BY s.SUBMITTED_AT DESC
            """
        )
        competitions = oracle_db.query(
            "SELECT cp.*, c.TITLE AS COURSE_TITLE FROM LMS_COMPETITIONS cp LEFT JOIN LMS_COURSES c ON c.COURSE_ID = cp.COURSE_ID ORDER BY cp.COMPETITION_ID DESC"
        )
        announcements = oracle_db.query("SELECT * FROM LMS_ANNOUNCEMENTS ORDER BY CREATED_AT DESC")
        certificates = oracle_db.query(
            """
            SELECT ct.*, cr.TITLE AS COURSE_TITLE, u.FIRST_NAME || ' ' || u.LAST_NAME AS STUDENT_NAME, u.STUDENT_CODE
            FROM LMS_CERTIFICATES ct
            JOIN LMS_COURSES cr ON cr.COURSE_ID = ct.COURSE_ID
            JOIN LMS_USERS u ON u.USER_ID = ct.USER_ID
            ORDER BY ct.ISSUED_AT DESC
            """
        )
        return Response(
            {
                "assignments": assignments,
                "submissions": submissions,
                "competitions": competitions,
                "announcements": announcements,
                "certificates": certificates,
            }
        )

    def post(self, request):
        kind = str(request.data.get("kind", "")).lower()
        d = request.data or {}
        if kind == "assignment":
            aid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_ASSIGNMENTS (COURSE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE)
                VALUES (:cid, :title, :descr, :diff, :xp, TRUNC(SYSDATE) + 14)
                RETURNING ASSIGNMENT_ID INTO :out_id
                """,
                {
                    "cid": int(d["course_id"]),
                    "title": str(d["title"]),
                    "descr": str(d["description"]),
                    "diff": str(d.get("difficulty", "MEDIUM")).upper(),
                    "xp": int(d.get("xp_reward", 100)),
                },
            )
            _log_admin(request.user.user_id, "CREATE_ASSIGNMENT", "ASSIGNMENT", aid, str(d["title"]))
            return Response({"assignment_id": aid, "message": "Assignment created."}, status=status.HTTP_201_CREATED)

        if kind == "competition":
            ends_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(days=int(d.get("duration_days", 14)))
            cid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_COMPETITIONS
                    (COURSE_ID, TITLE, COMP_TYPE, DIFFICULTY, DESCRIPTION, TIME_LIMIT_MIN, XP_REWARD, QUESTIONS_JSON, ENDS_AT)
                VALUES
                    (:cid, :title, :ctype, :diff, :descr, :tlim, :xp, :qjson, :ends)
                RETURNING COMPETITION_ID INTO :out_id
                """,
                {
                    "cid": d.get("course_id") or None,
                    "title": str(d["title"]),
                    "ctype": str(d.get("comp_type", "QUIZ")).upper(),
                    "diff": str(d.get("difficulty", "MEDIUM")).upper(),
                    "descr": str(d.get("description", "")),
                    "tlim": int(d.get("time_limit_min", 20)),
                    "xp": int(d.get("xp_reward", 250)),
                    "qjson": d.get("questions_json") or '[{"id":1,"prompt":"Sample question: 2 + 2?","options":["3","4","5"],"answer":"4"}]',
                    "ends": ends_at,
                },
            )
            _log_admin(request.user.user_id, "CREATE_COMPETITION", "COMPETITION", cid, str(d["title"]))
            return Response({"competition_id": cid, "message": "Competition created."}, status=status.HTTP_201_CREATED)

        if kind == "announcement":
            anid = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_ANNOUNCEMENTS (TITLE, CONTENT, CATEGORY, IS_PUBLIC, CREATED_BY)
                VALUES (:title, :content, :cat, 1, :usr_id)
                RETURNING ANNOUNCEMENT_ID INTO :out_id
                """,
                {
                    "title": str(d["title"]),
                    "content": str(d["content"]),
                    "cat": str(d.get("category", "GENERAL")).upper(),
                    "usr_id": request.user.user_id,
                },
            )
            _log_admin(request.user.user_id, "CREATE_ANNOUNCEMENT", "ANNOUNCEMENT", anid, str(d["title"]))
            return Response({"announcement_id": anid, "message": "Announcement published."}, status=status.HTTP_201_CREATED)

        return Response({"error": "Invalid creation kind."}, status=status.HTTP_400_BAD_REQUEST)


class AdminSettingsView(APIView):
    permission_classes = [require_admin_module("security")]

    def get(self, request):
        rows = oracle_db.query("SELECT * FROM LMS_SETTINGS ORDER BY SETTING_KEY ASC")
        return Response({"settings": rows})

    def put(self, request):
        items = request.data.get("settings", [])
        for item in items:
            oracle_db.execute(
                "UPDATE LMS_SETTINGS SET SETTING_VALUE = :val, UPDATED_AT = CURRENT_TIMESTAMP WHERE SETTING_KEY = :key",
                {"val": str(item["setting_value"]), "key": str(item["setting_key"])},
            )
        _log_admin(request.user.user_id, "UPDATE_SETTINGS", "SETTINGS", None, "Updated platform settings")
        return Response({"message": "Platform settings saved."})
