import json
from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS
from .gamification import award_xp_once, record_qualifying_activity
from .ml_engine import schedule_spaced_repetition, update_adaptive_topic
from .pdf_cert import build_lesson_notes_pdf
from .sandbox_runner import execute_sandboxed_code


class UnenrollCourseView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def delete(self, request, course_id: int):
        uid = request.user.user_id
        enr = oracle_db.query_one(
            "SELECT ENROLLMENT_ID, STATUS FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if not enr:
            return Response({"error": "You are not enrolled in this course."}, status=status.HTTP_404_NOT_FOUND)
        if enr["status"] == "COMPLETED":
            return Response(
                {"error": "Completed courses remain permanently in your achievements & transcript."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        oracle_db.execute(
            "DELETE FROM LMS_ENROLLMENTS WHERE ENROLLMENT_ID = :eid",
            {"eid": enr["enrollment_id"]},
        )
        return Response({"message": "Unenrolled from course cleanly."})


class ToggleWishlistView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, course_id: int):
        uid = request.user.user_id
        existing = oracle_db.query_one(
            "SELECT WISHLIST_ID FROM LMS_WISHLIST WHERE USER_ID = :usr_id AND COURSE_ID = :cid",
            {"usr_id": uid, "cid": course_id},
        )
        if existing:
            oracle_db.execute("DELETE FROM LMS_WISHLIST WHERE WISHLIST_ID = :wid", {"wid": existing["wishlist_id"]})
            return Response({"wishlisted": False, "message": "Removed from wishlist."})

        oracle_db.execute(
            "INSERT INTO LMS_WISHLIST (USER_ID, COURSE_ID) VALUES (:usr_id, :cid)",
            {"usr_id": uid, "cid": course_id},
        )
        return Response({"wishlisted": True, "message": "Added to your free wishlist!"})


class LearningGoalsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        goal = oracle_db.query_one(
            "SELECT GOAL_ID, COURSE_ID, WEEKLY_HOURS, TARGET_DATE, INTEREST_TAGS, UPDATED_AT FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id",
            {"usr_id": request.user.user_id},
        )
        return Response({"goal": goal})

    def post(self, request):
        uid = request.user.user_id
        d = request.data or {}
        weekly_hours = max(1, min(60, int(d.get("weekly_hours", 6))))
        interest_tags = str(d.get("interest_tags", "")).strip()[:500]
        course_id = d.get("course_id") or None

        existing = oracle_db.query_one(
            "SELECT GOAL_ID FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id",
            {"usr_id": uid},
        )
        if existing:
            oracle_db.execute(
                """
                UPDATE LMS_LEARNING_GOALS
                SET WEEKLY_HOURS = :wh, INTEREST_TAGS = :tags, COURSE_ID = :cid, UPDATED_AT = CURRENT_TIMESTAMP
                WHERE USER_ID = :usr_id
                """,
                {"wh": weekly_hours, "tags": interest_tags, "cid": course_id, "usr_id": uid},
            )
        else:
            oracle_db.execute(
                """
                INSERT INTO LMS_LEARNING_GOALS (USER_ID, COURSE_ID, WEEKLY_HOURS, INTEREST_TAGS)
                VALUES (:usr_id, :cid, :wh, :tags)
                """,
                {"usr_id": uid, "cid": course_id, "wh": weekly_hours, "tags": interest_tags},
            )
        return Response({"message": "Learning goals & interests saved! Recommendations updated."})


class CourseRecommendationsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        prof = oracle_db.query_one(
            "SELECT SKILLS_JSON FROM LMS_USER_PROFILES WHERE USER_ID = :usr_id", {"usr_id": uid}
        ) or {}
        goal = oracle_db.query_one(
            "SELECT INTEREST_TAGS, WEEKLY_HOURS FROM LMS_LEARNING_GOALS WHERE USER_ID = :usr_id", {"usr_id": uid}
        ) or {}

        skill_tokens = {s.strip().lower() for s in str(prof.get("skills_json") or "").split(",") if s.strip()}
        interest_tokens = {s.strip().lower() for s in str(goal.get("interest_tags") or "").split(",") if s.strip()}

        enrollments = oracle_db.query(
            "SELECT COURSE_ID, STATUS, PROGRESS_PCT FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id",
            {"usr_id": uid},
        )
        enrolled_map = {int(e["course_id"]): e for e in enrollments}
        completed_ids = {cid for cid, e in enrolled_map.items() if e["status"] == "COMPLETED"}

        all_courses = oracle_db.query(
            """
            SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.SHORT_DESC, c.THUMBNAIL_URL,
                   c.DIFFICULTY, c.ESTIMATED_HOURS, c.XP_REWARD, c.SKILLS_GAINED,
                   c.INSTRUCTOR_NAME, c.NEXT_COURSE_ID, c.IS_TRENDING,
                   cat.NAME AS CATEGORY_NAME,
                   (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.COURSE_ID = c.COURSE_ID) AS ENROLLED_COUNT,
                   NVL((SELECT ROUND(AVG(r.RATING), 1) FROM LMS_COURSE_REVIEWS r WHERE r.COURSE_ID = c.COURSE_ID), 4.8) AS AVG_RATING
            FROM LMS_COURSES c
            JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
            WHERE c.IS_PUBLISHED = 1
            ORDER BY c.COURSE_ID ASC
            """
        )

        # Suggested next IDs from completed courses
        next_target_ids = {
            int(c["next_course_id"])
            for c in all_courses
            if int(c["course_id"]) in completed_ids and c.get("next_course_id")
        }

        personalized = []
        skill_based = []
        interest_based = []
        based_on_completed = []

        for c in all_courses:
            cid = int(c["course_id"])
            text_blob = f"{c['title']} {c.get('skills_gained', '')} {c['category_name']}".lower()
            skill_hits = sum(1 for tok in skill_tokens if tok in text_blob)
            interest_hits = sum(1 for tok in interest_tokens if tok in text_blob)
            is_next = cid in next_target_ids

            c_copy = dict(c)
            reasons = []
            if is_next:
                reasons.append("Recommended next step after your completed course")
                based_on_completed.append(c_copy)
            if interest_hits > 0:
                reasons.append("Matches your learning interests")
                interest_based.append(c_copy)
            if skill_hits > 0:
                reasons.append("Builds on your listed skills")
                skill_based.append(c_copy)
            if not reasons:
                reasons.append("Popular 100% free career track")

            c_copy["match_reasons"] = reasons
            c_copy["score"] = (skill_hits * 3) + (interest_hits * 4) + (5 if is_next else 0) + (0 if cid in enrolled_map else 2)
            if cid not in completed_ids:
                personalized.append(c_copy)

        personalized.sort(key=lambda x: (-x["score"], -float(x["avg_rating"])))
        popular = sorted(all_courses, key=lambda x: (-int(x["enrolled_count"]), -float(x["avg_rating"])))

        # Step-by-step Learning Path ordered Beginner -> Intermediate -> Advanced -> Industry-Ready
        stage_order = {"BEGINNER": 1, "INTERMEDIATE": 2, "ADVANCED": 3, "INDUSTRY_READY": 4}
        learning_path = []
        for idx, c in enumerate(sorted(all_courses, key=lambda x: (stage_order.get(x["difficulty"], 9), x["course_id"])), start=1):
            cid = int(c["course_id"])
            enr = enrolled_map.get(cid)
            learning_path.append(
                {
                    "step": idx,
                    "course_id": cid,
                    "title": c["title"],
                    "slug": c["slug"],
                    "difficulty": c["difficulty"],
                    "estimated_hours": c["estimated_hours"],
                    "xp_reward": c["xp_reward"],
                    "skills_gained": c.get("skills_gained"),
                    "status": enr["status"] if enr else ("NEXT_SUGGESTED" if cid in next_target_ids else "AVAILABLE"),
                    "progress_pct": enr["progress_pct"] if enr else 0,
                }
            )

        return Response(
            {
                "personalized": personalized[:4],
                "skill_based": skill_based[:4],
                "interest_based": interest_based[:4],
                "based_on_completed": based_on_completed[:4],
                "popular": popular[:4],
                "learning_path": learning_path,
                "user_interests": goal.get("interest_tags") or "",
                "weekly_hours": goal.get("weekly_hours") or 6,
            }
        )


class CourseReviewsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, course_id: int):
        rows = oracle_db.query(
            """
            SELECT r.REVIEW_ID, r.RATING, r.FEEDBACK_TAG, r.REVIEW_TEXT, r.CREATED_AT,
                   u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE
            FROM LMS_COURSE_REVIEWS r
            JOIN LMS_USERS u ON u.USER_ID = r.USER_ID
            WHERE r.COURSE_ID = :cid
            ORDER BY r.CREATED_AT DESC
            """,
            {"cid": course_id},
        )
        return Response({"reviews": rows})

    def post(self, request, course_id: int):
        uid = request.user.user_id
        rating = int(request.data.get("rating", 5))
        feedback_tag = str(request.data.get("feedback_tag", "Helpful Notes")).strip()[:60]
        review_text = str(request.data.get("review_text", "")).strip()[:1000]

        if rating < 1 or rating > 5:
            return Response({"error": "Rating must be between 1 and 5 stars."}, status=status.HTTP_400_BAD_REQUEST)

        existing = oracle_db.query_one(
            "SELECT REVIEW_ID FROM LMS_COURSE_REVIEWS WHERE COURSE_ID = :cid AND USER_ID = :usr_id",
            {"cid": course_id, "usr_id": uid},
        )
        if existing:
            oracle_db.execute(
                """
                UPDATE LMS_COURSE_REVIEWS
                SET RATING = :rat, FEEDBACK_TAG = :tag, REVIEW_TEXT = :txt, CREATED_AT = CURRENT_TIMESTAMP
                WHERE REVIEW_ID = :rid
                """,
                {"rat": rating, "tag": feedback_tag, "txt": review_text, "rid": existing["review_id"]},
            )
        else:
            oracle_db.execute(
                """
                INSERT INTO LMS_COURSE_REVIEWS (COURSE_ID, USER_ID, RATING, FEEDBACK_TAG, REVIEW_TEXT)
                VALUES (:cid, :usr_id, :rat, :tag, :txt)
                """,
                {"cid": course_id, "usr_id": uid, "rat": rating, "tag": feedback_tag, "txt": review_text},
            )
        return Response({"message": "Thank you! Your course rating and review were saved."})


class CourseDiscussionsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, course_id: int):
        rows = oracle_db.query(
            """
            SELECT d.DISCUSSION_ID, d.COURSE_ID, d.USER_ID, d.PARENT_ID, d.TITLE, d.BODY, d.CREATED_AT,
                   u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE, u.ROLE
            FROM LMS_COURSE_DISCUSSIONS d
            JOIN LMS_USERS u ON u.USER_ID = d.USER_ID
            WHERE d.COURSE_ID = :cid
            ORDER BY d.CREATED_AT ASC
            """,
            {"cid": course_id},
        )
        threads = [r for r in rows if not r.get("parent_id")]
        for t in threads:
            t["replies"] = [r for r in rows if r.get("parent_id") == t["discussion_id"]]
        threads.reverse()
        return Response({"discussions": threads})

    def post(self, request, course_id: int):
        uid = request.user.user_id
        title = str(request.data.get("title", "")).strip()[:200] or None
        body = str(request.data.get("body", "")).strip()
        parent_id = request.data.get("parent_id") or None

        if not body:
            return Response({"error": "Discussion message cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
        if not parent_id and not title:
            return Response({"error": "Please provide a question title."}, status=status.HTTP_400_BAD_REQUEST)

        oracle_db.execute(
            """
            INSERT INTO LMS_COURSE_DISCUSSIONS (COURSE_ID, USER_ID, PARENT_ID, TITLE, BODY)
            VALUES (:cid, :usr_id, :pid, :title, :body)
            """,
            {"cid": course_id, "usr_id": uid, "pid": parent_id, "title": title, "body": body},
        )
        return Response({"message": "Posted to course forum!"}, status=status.HTTP_201_CREATED)


class LessonNotesPdfDownloadView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, lesson_id: int):
        lesson = oracle_db.query_one(
            """
            SELECT l.*, c.TITLE AS COURSE_TITLE
            FROM LMS_LESSONS l
            JOIN LMS_COURSES c ON c.COURSE_ID = l.COURSE_ID
            WHERE l.LESSON_ID = :lid AND l.IS_PUBLISHED = 1
            """,
            {"lid": lesson_id},
        )
        if not lesson:
            return Response({"error": "Lesson not found."}, status=status.HTTP_404_NOT_FOUND)

        pdf_bytes = build_lesson_notes_pdf(lesson, lesson["course_title"])
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="LMS-Lesson-{lesson_id}-Notes.pdf"'
        return resp


class LessonSourceDownloadView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, lesson_id: int):
        lesson = oracle_db.query_one(
            """
            SELECT l.LESSON_ID, l.TITLE, l.CODE_SNIPPET, l.EXPECTED_OUTPUT, l.PRACTICE_EX,
                   c.SLUG AS COURSE_SLUG
            FROM LMS_LESSONS l
            JOIN LMS_COURSES c ON c.COURSE_ID = l.COURSE_ID
            WHERE l.LESSON_ID = :lid AND l.IS_PUBLISHED = 1
            """,
            {"lid": lesson_id},
        )
        if not lesson:
            return Response({"error": "Lesson not found."}, status=status.HTTP_404_NOT_FOUND)

        slug = str(lesson.get("course_slug") or "")
        ext = "sql" if "sql" in slug else ("tsx" if "react" in slug else "py")
        comment = "--" if ext == "sql" else ("//" if ext == "tsx" else "#")

        content = (
            f"{comment} LMS – Learning Management System | Practice & Source File\n"
            f"{comment} Lesson: {lesson['title']}\n"
            f"{comment} Practice Task: {lesson.get('practice_ex') or 'Run and modify the example below.'}\n\n"
            f"{lesson.get('code_snippet') or ''}\n\n"
            f"{comment} Expected Output:\n"
            + "\n".join(f"{comment} {line}" for line in str(lesson.get("expected_output") or "").splitlines())
            + "\n"
        )
        resp = HttpResponse(content.encode("utf-8"), content_type="text/plain; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="lms-lesson-{lesson_id}.{ext}"'
        return resp


class LessonPracticeRunView(APIView):
    permission_classes = [IsAuthenticatedLMS]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "sandbox"

    def post(self, request, lesson_id: int):
        code = str(request.data.get("code", ""))
        lang = str(request.data.get("language", "")).strip().lower()
        if not lang:
            row = oracle_db.query_one(
                """
                SELECT c.SLUG
                FROM LMS_LESSONS l
                JOIN LMS_COURSES c ON c.COURSE_ID = l.COURSE_ID
                WHERE l.LESSON_ID = :lid
                """,
                {"lid": lesson_id},
            )
            slug = str((row or {}).get("slug") or "")
            lang = "sql" if "sql" in slug else "python"
        result = execute_sandboxed_code(lang, code)
        return Response(result)


class LessonTopicMcqsView(APIView):
    """Fetch and evaluate topic-wise MCQs directly from the lesson learning workspace."""

    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, lesson_id: int):
        lesson = oracle_db.query_one(
            "SELECT LESSON_ID, COURSE_ID, TITLE FROM LMS_LESSONS WHERE LESSON_ID = :lid",
            {"lid": lesson_id},
        )
        if not lesson:
            return Response({"error": "Lesson not found."}, status=status.HTTP_404_NOT_FOUND)

        mcqs = oracle_db.query(
            """
            SELECT QUESTION_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
            FROM (
                SELECT QUESTION_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM LMS_QUESTIONS
                WHERE COURSE_ID = :cid AND IS_ACTIVE = 1
                  AND (LOWER(NVL(TOPIC_TAG, '')) LIKE LOWER(:tp) OR LOWER(:ttl) LIKE '%' || LOWER(NVL(TOPIC_TAG, '~~~')) || '%')
                ORDER BY QUESTION_ID ASC
            ) WHERE ROWNUM <= 5
            """,
            {"cid": lesson["course_id"], "tp": f"%{lesson['title'][:40]}%", "ttl": lesson["title"]},
        )
        if not mcqs:
            mcqs = oracle_db.query(
                """
                SELECT QUESTION_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                FROM (
                    SELECT QUESTION_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, XP_VALUE
                    FROM LMS_QUESTIONS
                    WHERE COURSE_ID = :cid AND IS_ACTIVE = 1
                    ORDER BY DBMS_RANDOM.VALUE
                ) WHERE ROWNUM <= 3
                """,
                {"cid": lesson["course_id"]},
            )
        for q in mcqs:
            try:
                q["options"] = json.loads(q.get("options_json") or "[]")
            except Exception:
                q["options"] = []
            q.pop("options_json", None)
        return Response({"mcqs": mcqs})

    def post(self, request, lesson_id: int):
        uid = request.user.user_id
        d = request.data or {}
        qid = int(d.get("question_id", 0))
        ans = str(d.get("answer", "")).strip()
        q = oracle_db.query_one(
            "SELECT QUESTION_ID, TOPIC_TAG, CORRECT_ANSWER, EXPLANATION, XP_VALUE FROM LMS_QUESTIONS WHERE QUESTION_ID = :qid",
            {"qid": qid},
        )
        if not q:
            return Response({"error": "Question not found."}, status=status.HTTP_404_NOT_FOUND)

        is_correct = ans.lower() == str(q["correct_answer"]).strip().lower()
        topic = q.get("topic_tag") or "SQL"
        update_adaptive_topic(uid, topic, is_correct)
        xp_gained = 0
        if is_correct:
            if award_xp_once(uid, f"LSN_MCQ_{lesson_id}_{qid}", "QUIZ", qid, 10, f"Topic MCQ mastered: {topic}"):
                xp_gained = 10
            record_qualifying_activity(uid, "TOPIC_MCQ", xp_gained)
        else:
            schedule_spaced_repetition(uid, topic, "WRONG_QUESTION", quality=1, question_id=qid)

        return Response(
            {
                "is_correct": is_correct,
                "correct_answer": q["correct_answer"],
                "explanation": q["explanation"],
                "xp_gained": xp_gained,
            }
        )
