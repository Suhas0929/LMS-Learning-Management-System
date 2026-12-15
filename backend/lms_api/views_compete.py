import json
from django.http import HttpResponse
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
from .pdf_cert import build_certificate_pdf


class CompetitionsListView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        comps = oracle_db.query(
            """
            SELECT cp.COMPETITION_ID, cp.COURSE_ID, c.TITLE AS COURSE_TITLE,
                   cp.TITLE, cp.COMP_TYPE, cp.DIFFICULTY, cp.DESCRIPTION,
                   cp.TIME_LIMIT_MIN, cp.XP_REWARD, cp.STARTS_AT, cp.ENDS_AT,
                   sub.SUBMISSION_ID, sub.SCORE AS MY_SCORE, sub.TIME_TAKEN_SEC AS MY_TIME,
                   (SELECT COUNT(*) FROM LMS_COMPETITION_SUBMISSIONS cs WHERE cs.COMPETITION_ID = cp.COMPETITION_ID) AS PARTICIPANTS
            FROM LMS_COMPETITIONS cp
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = cp.COURSE_ID
            LEFT JOIN LMS_COMPETITION_SUBMISSIONS sub
              ON sub.COMPETITION_ID = cp.COMPETITION_ID AND sub.USER_ID = :usr_id
            WHERE cp.IS_ACTIVE = 1
            ORDER BY cp.ENDS_AT ASC
            """,
            {"usr_id": uid},
        )
        return Response({"competitions": comps})


class CompetitionDetailView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, comp_id: int):
        comp = oracle_db.query_one(
            """
            SELECT cp.COMPETITION_ID, cp.COURSE_ID, c.TITLE AS COURSE_TITLE,
                   cp.TITLE, cp.COMP_TYPE, cp.DIFFICULTY, cp.DESCRIPTION,
                   cp.TIME_LIMIT_MIN, cp.XP_REWARD, cp.QUESTIONS_JSON, cp.ENDS_AT
            FROM LMS_COMPETITIONS cp
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = cp.COURSE_ID
            WHERE cp.COMPETITION_ID = :cid AND cp.IS_ACTIVE = 1
            """,
            {"cid": comp_id},
        )
        if not comp:
            return Response({"error": "Competition not found."}, status=status.HTTP_404_NOT_FOUND)

        raw_qs = json.loads(comp.get("questions_json") or "[]")
        safe_qs = [
            {"id": q["id"], "prompt": q["prompt"], "options": q.get("options", [])}
            for q in raw_qs
        ]
        comp.pop("questions_json", None)
        comp["questions"] = safe_qs

        leaderboard = oracle_db.query(
            """
            SELECT cs.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                   cs.SCORE, cs.MAX_SCORE, cs.TIME_TAKEN_SEC, cs.XP_EARNED,
                   DENSE_RANK() OVER (ORDER BY cs.SCORE DESC, cs.TIME_TAKEN_SEC ASC) AS RANK_POS
            FROM LMS_COMPETITION_SUBMISSIONS cs
            JOIN LMS_USERS u ON u.USER_ID = cs.USER_ID
            WHERE cs.COMPETITION_ID = :cid
            """,
            {"cid": comp_id},
        )
        return Response({"competition": comp, "leaderboard": leaderboard})


class CompetitionSubmitView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, comp_id: int):
        uid = request.user.user_id
        answers_map = request.data.get("answers", {})
        time_taken_sec = max(1, int(request.data.get("time_taken_sec", 60)))

        existing = oracle_db.query_one(
            "SELECT SUBMISSION_ID FROM LMS_COMPETITION_SUBMISSIONS WHERE COMPETITION_ID = :cid AND USER_ID = :usr_id",
            {"cid": comp_id, "usr_id": uid},
        )
        if existing:
            return Response({"error": "You have already submitted an entry for this competition."}, status=status.HTTP_409_CONFLICT)

        comp = oracle_db.query_one(
            "SELECT COMPETITION_ID, TITLE, XP_REWARD, QUESTIONS_JSON FROM LMS_COMPETITIONS WHERE COMPETITION_ID = :cid AND IS_ACTIVE = 1",
            {"cid": comp_id},
        )
        if not comp:
            return Response({"error": "Competition not found."}, status=status.HTTP_404_NOT_FOUND)

        questions = json.loads(comp.get("questions_json") or "[]")
        correct = 0
        for q in questions:
            qid = str(q["id"])
            given = str(answers_map.get(qid, "")).strip().lower()
            expected = str(q.get("answer", "")).strip().lower()
            if given and given == expected:
                correct += 1

        total_q = max(1, len(questions))
        score_pct = round((correct / total_q) * 100.0, 2)
        xp_earned = max(25, round((score_pct / 100.0) * int(comp["xp_reward"])))

        oracle_db.execute(
            """
            INSERT INTO LMS_COMPETITION_SUBMISSIONS
                (COMPETITION_ID, USER_ID, ANSWERS_JSON, SCORE, MAX_SCORE, TIME_TAKEN_SEC, XP_EARNED)
            VALUES
                (:cid, :usr_id, :ans, :scr, 100, :tt, :xp)
            """,
            {
                "cid": comp_id,
                "usr_id": uid,
                "ans": json.dumps(answers_map),
                "scr": score_pct,
                "tt": time_taken_sec,
                "xp": xp_earned,
            },
        )

        awarded = award_xp_once(
            user_id=uid,
            event_key=f"COMP_{comp_id}",
            source_type="COMPETITION",
            source_id=comp_id,
            xp_amount=xp_earned,
            description=f"Competed in {comp['title']} ({score_pct}%)",
        )
        final_xp = xp_earned if awarded else 0
        streak_info = record_qualifying_activity(uid, "COMPETITION", final_xp)
        new_achievements = check_and_grant_achievements(uid)

        return Response(
            {
                "message": "Competition entry evaluated on server!",
                "score": score_pct,
                "correct": correct,
                "total": len(questions),
                "xp_gained": final_xp,
                "streak": streak_info,
                "new_achievements": new_achievements,
            }
        )


class AchievementsListView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        items = oracle_db.query(
            """
            SELECT a.ACHIEVEMENT_ID, a.CODE, a.TITLE, a.DESCRIPTION,
                   a.BADGE_ICON, a.BADGE_COLOR, a.XP_BONUS,
                   ua.AWARDED_AT,
                   CASE WHEN ua.USER_ACH_ID IS NOT NULL THEN 1 ELSE 0 END AS UNLOCKED
            FROM LMS_ACHIEVEMENTS a
            LEFT JOIN LMS_USER_ACHIEVEMENTS ua
              ON ua.ACHIEVEMENT_ID = a.ACHIEVEMENT_ID AND ua.USER_ID = :usr_id
            ORDER BY UNLOCKED DESC, a.ACHIEVEMENT_ID ASC
            """,
            {"usr_id": uid},
        )
        return Response({"achievements": items})


class CertificatesListView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        certs = oracle_db.query(
            """
            SELECT c.CERTIFICATE_ID, c.COURSE_ID, c.VERIFICATION_ID, c.FINAL_SCORE, c.ISSUED_AT,
                   cr.TITLE AS COURSE_TITLE, cr.DIFFICULTY,
                   u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE
            FROM LMS_CERTIFICATES c
            JOIN LMS_COURSES cr ON cr.COURSE_ID = c.COURSE_ID
            JOIN LMS_USERS u ON u.USER_ID = c.USER_ID
            WHERE c.USER_ID = :usr_id
            ORDER BY c.ISSUED_AT DESC
            """,
            {"usr_id": uid},
        )
        return Response({"certificates": certs})


class CertificatePdfDownloadView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, cert_id: int):
        cert = oracle_db.query_one(
            """
            SELECT c.CERTIFICATE_ID, c.USER_ID, c.VERIFICATION_ID, c.FINAL_SCORE, c.ISSUED_AT,
                   NVL(c.STATUS, 'ACTIVE') AS STATUS,
                   cr.TITLE AS COURSE_TITLE, u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE
            FROM LMS_CERTIFICATES c
            JOIN LMS_COURSES cr ON cr.COURSE_ID = c.COURSE_ID
            JOIN LMS_USERS u ON u.USER_ID = c.USER_ID
            WHERE c.CERTIFICATE_ID = :cid
            """,
            {"cid": cert_id},
        )
        if not cert:
            return Response({"error": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND)
        if int(cert["user_id"]) != request.user.user_id and request.user.role != "ADMIN":
            return Response({"error": "You are not authorized to download this certificate."}, status=status.HTTP_403_FORBIDDEN)
        if cert["status"] == "REVOKED" and request.user.role != "ADMIN":
            return Response({"error": "This certificate has been revoked."}, status=status.HTTP_403_FORBIDDEN)

        pdf_bytes = build_certificate_pdf(
            student_name=f"{cert['first_name']} {cert['last_name']}",
            student_code=cert["student_code"],
            course_title=cert["course_title"],
            final_score=float(cert["final_score"]),
            issued_date=str(cert["issued_at"]),
            verification_id=cert["verification_id"],
        )
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="LMS-Certificate-{cert["verification_id"]}.pdf"'
        return response
