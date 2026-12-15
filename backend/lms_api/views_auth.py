import datetime
import logging
import re
import secrets
from typing import Optional

import oracledb
import requests
from django.conf import settings
from django.core.mail import send_mail
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import (
    IsAuthenticatedLMS,
    generate_otp_code,
    generate_student_code,
    get_role_permissions,
    hash_secret,
    sign_jwt,
    verify_secret,
)
from .security_utils import sanitize_plain_text, validate_password_strength

logger = logging.getLogger(__name__)


def _find_user_by_identifier(identifier: str) -> Optional[dict]:
    ident = identifier.strip()
    return oracle_db.query_one(
        """
        SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, MOBILE_NUMBER,
               ADDRESS, PASSWORD_HASH, ROLE, ADMIN_ROLE, STATUS, IS_VERIFIED, TOTAL_XP, CURRENT_LEVEL
        FROM LMS_USERS
        WHERE LOWER(EMAIL) = LOWER(:ident)
           OR MOBILE_NUMBER = :ident
           OR UPPER(STUDENT_CODE) = UPPER(:ident)
        """,
        {"ident": ident},
    )


def _create_and_store_otp(identifier: str, purpose: str) -> str:
    otp = generate_otp_code()
    otp_hash = hash_secret(otp)
    expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=10)
    oracle_db.execute(
        """
        UPDATE LMS_OTP_CODES
        SET IS_USED = 1
        WHERE LOWER(IDENTIFIER) = LOWER(:ident) AND PURPOSE = :purpose AND IS_USED = 0
        """,
        {"ident": identifier, "purpose": purpose},
    )
    oracle_db.execute(
        """
        INSERT INTO LMS_OTP_CODES (IDENTIFIER, PURPOSE, OTP_HASH, EXPIRES_AT)
        VALUES (:ident, :purpose, :otp_hash, :expires_at)
        """,
        {
            "ident": identifier,
            "purpose": purpose,
            "otp_hash": otp_hash,
            "expires_at": expires_at.replace(tzinfo=None),
        },
    )
    return otp


def _dispatch_otp_email(email: str, otp: str, purpose: str) -> Optional[str]:
    """Dispatch OTP via configured email backend; only expose dev_otp_preview in DEBUG mode."""
    subject = (
        "LMS – Verify Your Email Address"
        if purpose == "REGISTER"
        else "LMS – Password Reset Verification Code"
    )
    body = (
        f"Your LMS – Learning Management System verification code is: {otp}\n\n"
        "This code expires in 10 minutes. Do not share it with anyone."
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
    except Exception as exc:
        logger.warning("Email OTP dispatch failed for %s: %s", email, exc)
    if getattr(settings, "DEBUG", False) and not getattr(settings, "EMAIL_HOST", ""):
        return otp
    return None


def _verify_stored_otp(identifier: str, purpose: str, otp_plain: str) -> tuple[bool, str]:
    row = oracle_db.query_one(
        """
        SELECT OTP_ID, OTP_HASH, ATTEMPTS, EXPIRES_AT
        FROM (
            SELECT OTP_ID, OTP_HASH, ATTEMPTS, EXPIRES_AT
            FROM LMS_OTP_CODES
            WHERE LOWER(IDENTIFIER) = LOWER(:ident)
              AND PURPOSE = :purpose
              AND IS_USED = 0
            ORDER BY CREATED_AT DESC
        )
        WHERE ROWNUM = 1
        """,
        {"ident": identifier, "purpose": purpose},
    )
    if not row:
        return False, "No active OTP found. Please request a new OTP."
    if int(row["attempts"]) >= 5:
        return False, "Maximum OTP attempts exceeded. Request a new OTP."

    expires_raw = row["expires_at"]
    expires_dt = (
        datetime.datetime.fromisoformat(expires_raw)
        if isinstance(expires_raw, str)
        else expires_raw
    )
    if expires_dt < datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None):
        return False, "OTP has expired. Please request a new OTP."

    if not verify_secret(otp_plain.strip(), row["otp_hash"]):
        oracle_db.execute(
            "UPDATE LMS_OTP_CODES SET ATTEMPTS = ATTEMPTS + 1 WHERE OTP_ID = :otp_id",
            {"otp_id": row["otp_id"]},
        )
        return False, "Invalid OTP code."

    oracle_db.execute(
        "UPDATE LMS_OTP_CODES SET IS_USED = 1 WHERE OTP_ID = :otp_id",
        {"otp_id": row["otp_id"]},
    )
    return True, "OK"


def _build_auth_user_payload(user: dict, profile: Optional[dict] = None) -> dict:
    prof = profile or {}
    role = user["role"]
    arole = (user.get("admin_role") or "SUPER_ADMIN") if role == "ADMIN" else "NONE"
    aperms = get_role_permissions(arole) if role == "ADMIN" else []
    return {
        "user_id": user["user_id"],
        "student_code": user["student_code"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "email": user["email"],
        "role": role,
        "admin_role": arole,
        "admin_permissions": aperms,
        "total_xp": user.get("total_xp", 0),
        "current_level": user.get("current_level", 1),
        "avatar_url": prof.get("avatar_url"),
        "theme_pref": prof.get("theme_pref", "LIGHT"),
    }


class AuthConfigView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "google_client_id": getattr(settings, "GOOGLE_CLIENT_ID", ""),
                "email_otp_enabled": True,
            }
        )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    def post(self, request):
        data = request.data or {}
        full_name = sanitize_plain_text(data.get("full_name", ""), 160)
        first_name = sanitize_plain_text(data.get("first_name", ""), 80)
        last_name = sanitize_plain_text(data.get("last_name", ""), 80)

        if full_name and not first_name:
            parts = [p for p in full_name.split() if p]
            first_name = parts[0][:80] if parts else ""
            last_name = (" ".join(parts[1:]) if len(parts) > 1 else "Learner")[:80]

        mobile = sanitize_plain_text(data.get("mobile_number", ""), 20)
        email = str(data.get("email", "")).strip().lower()[:160]
        address = sanitize_plain_text(data.get("address", ""), 300)
        password = str(data.get("password", ""))
        confirm_password = data.get("confirm_password")

        if not all([first_name, mobile, email, password]):
            return Response(
                {"error": "Full name, email address, mobile number, and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            return Response({"error": "Please enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
        if not re.match(r"^\+?[0-9\s-]{10,16}$", mobile):
            return Response(
                {"error": "Please enter a valid 10-15 digit mobile number."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        pwd_err = validate_password_strength(password)
        if pwd_err:
            return Response({"error": pwd_err}, status=status.HTTP_400_BAD_REQUEST)
        if confirm_password is not None and str(confirm_password) != password:
            return Response(
                {"error": "Passwords do not match."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing = oracle_db.query_one(
            """
            SELECT USER_ID FROM LMS_USERS
            WHERE LOWER(EMAIL) = LOWER(:email) OR MOBILE_NUMBER = :mobile
            """,
            {"email": email, "mobile": mobile},
        )
        if existing:
            return Response(
                {"error": "An account with this email address or mobile number already exists."},
                status=status.HTTP_409_CONFLICT,
            )

        # Public registration always enforces STUDENT role
        student_code = generate_student_code()
        pwd_hash = hash_secret(password)

        try:
            with oracle_db.transaction() as conn:
                with conn.cursor() as cur:
                    out_uid = cur.var(oracledb.NUMBER)
                    cur.execute(
                        """
                        INSERT INTO LMS_USERS
                            (STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, MOBILE_NUMBER, ADDRESS,
                             PASSWORD_HASH, ROLE, STATUS, IS_VERIFIED, TOTAL_XP, CURRENT_LEVEL)
                        VALUES
                            (:student_code, :first_name, :last_name, :email, :mobile, :address,
                             :pwd_hash, 'STUDENT', 'PENDING_OTP', 0, 0, 1)
                        RETURNING USER_ID INTO :out_uid
                        """,
                        {
                            "student_code": student_code,
                            "first_name": first_name[:80],
                            "last_name": (last_name or "Learner")[:80],
                            "email": email,
                            "mobile": mobile,
                            "address": address,
                            "pwd_hash": pwd_hash,
                            "out_uid": out_uid,
                        },
                    )
                    user_id = int(out_uid.getvalue()[0])
                    cur.execute(
                        """
                        INSERT INTO LMS_USER_PROFILES (USER_ID, PROFILE_VIS, THEME_PREF)
                        VALUES (:usr_id, 'PRIVATE', 'LIGHT')
                        """,
                        {"usr_id": user_id},
                    )
                    cur.execute(
                        """
                        INSERT INTO LMS_STREAKS (USER_ID, CURRENT_STREAK, LONGEST_STREAK)
                        VALUES (:usr_id, 0, 0)
                        """,
                        {"usr_id": user_id},
                    )

            otp = _create_and_store_otp(email, "REGISTER")
            preview = _dispatch_otp_email(email, otp, "REGISTER")
            resp = {
                "message": "Registration initiated. Check your email for the 6-digit OTP to verify your account.",
                "student_code": student_code,
                "email": email,
            }
            if preview:
                resp["dev_otp_preview"] = preview
            return Response(resp, status=status.HTTP_201_CREATED)
        except Exception as exc:
            logger.exception("Registration database failure: %s", exc)
            return Response({"error": "Registration could not be completed. Please try again."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VerifyOtpView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        identifier = str(request.data.get("identifier", "")).strip()
        otp = str(request.data.get("otp", "")).strip()
        if not identifier or not otp:
            return Response({"error": "Email/ID and 6-digit OTP are required."}, status=status.HTTP_400_BAD_REQUEST)

        user = _find_user_by_identifier(identifier)
        if not user:
            return Response({"error": "Invalid verification code or account."}, status=status.HTTP_400_BAD_REQUEST)

        ok, msg = _verify_stored_otp(user["email"], "REGISTER", otp)
        if not ok:
            return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)

        oracle_db.execute(
            """
            UPDATE LMS_USERS
            SET IS_VERIFIED = 1, STATUS = 'ACTIVE', UPDATED_AT = CURRENT_TIMESTAMP
            WHERE USER_ID = :user_id
            """,
            {"user_id": user["user_id"]},
        )
        token = sign_jwt(int(user["user_id"]), user["student_code"], user["role"])
        return Response(
            {
                "message": "Email verified successfully! Welcome to LMS.",
                "token": token,
                "user": _build_auth_user_payload(user),
            }
        )


class ResendOtpView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        identifier = str(request.data.get("identifier", "")).strip()
        purpose = str(request.data.get("purpose", "REGISTER")).upper()
        if purpose not in ("REGISTER", "RESET_PASSWORD"):
            purpose = "REGISTER"

        user = _find_user_by_identifier(identifier)
        if not user:
            return Response(
                {"message": "If an account matches that identifier, a verification OTP has been dispatched."}
            )

        otp = _create_and_store_otp(user["email"], purpose)
        preview = _dispatch_otp_email(user["email"], otp, purpose)
        resp = {
            "message": "A new verification OTP has been sent (valid for 10 minutes).",
            "email": user["email"],
        }
        if preview:
            resp["dev_otp_preview"] = preview
        return Response(resp)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        identifier = str(request.data.get("identifier", "")).strip()
        password = str(request.data.get("password", ""))
        remember_me = bool(request.data.get("remember_me", False))

        if not identifier or not password:
            return Response(
                {"error": "Email address / username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = _find_user_by_identifier(identifier)
        if not user or not verify_secret(password, user["password_hash"]):
            if user and user.get("role") == "ADMIN":
                ip_addr = str(request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or "")[:60]
                ua = str(request.META.get("HTTP_USER_AGENT", ""))[:240]
                oracle_db.execute(
                    "INSERT INTO LMS_ADMIN_LOGINS (USER_ID, ADMIN_ROLE, IP_ADDRESS, USER_AGENT, STATUS) VALUES (:usr_id, :arole, :ip, :ua, 'FAILED')",
                    {"usr_id": user["user_id"], "arole": user.get("admin_role") or "SUPER_ADMIN", "ip": ip_addr, "ua": ua},
                )
            return Response(
                {"error": "Invalid email/username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user["status"] == "SUSPENDED":
            return Response(
                {"error": "Account suspended. Contact LMS Support."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if user["status"] == "PENDING_OTP" or int(user["is_verified"]) == 0:
            otp = _create_and_store_otp(user["email"], "REGISTER")
            preview = _dispatch_otp_email(user["email"], otp, "REGISTER")
            payload = {
                "error": "Email OTP verification is required before signing in. A fresh code has been sent.",
                "requires_otp": True,
                "email": user["email"],
            }
            if preview:
                payload["dev_otp_preview"] = preview
            return Response(payload, status=status.HTTP_403_FORBIDDEN)

        oracle_db.execute(
            "UPDATE LMS_USERS SET LAST_LOGIN_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
            {"usr_id": user["user_id"]},
        )
        oracle_db.execute(
            "UPDATE LMS_USER_PROFILES SET IS_ONLINE = 1, LAST_SEEN_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
            {"usr_id": user["user_id"]},
        )
        if user["role"] == "ADMIN":
            ip_addr = str(request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or "")[:60]
            ua = str(request.META.get("HTTP_USER_AGENT", ""))[:240]
            oracle_db.execute(
                """
                INSERT INTO LMS_ADMIN_LOGINS (USER_ID, ADMIN_ROLE, IP_ADDRESS, USER_AGENT, STATUS)
                VALUES (:usr_id, :arole, :ip, :ua, 'SUCCESS')
                """,
                {"usr_id": user["user_id"], "arole": user.get("admin_role") or "SUPER_ADMIN", "ip": ip_addr, "ua": ua},
            )

        # Remember Me -> 30 days (720h); standard session -> 24h
        ttl_hours = 720 if remember_me else 24
        token = sign_jwt(int(user["user_id"]), user["student_code"], user["role"], expires_hours=ttl_hours)
        profile = oracle_db.query_one(
            "SELECT AVATAR_URL, THEME_PREF, PROFILE_VIS FROM LMS_USER_PROFILES WHERE USER_ID = :usr_id",
            {"usr_id": user["user_id"]},
        ) or {}

        return Response(
            {
                "token": token,
                "remember_me": remember_me,
                "user": _build_auth_user_payload(user, profile),
            }
        )


class GoogleLoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        credential = str(request.data.get("credential", "")).strip()
        remember_me = bool(request.data.get("remember_me", True))

        if not credential:
            return Response(
                {"error": "Google credential token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        google_client_id = getattr(settings, "GOOGLE_CLIENT_ID", "").strip()
        if not google_client_id:
            return Response(
                {
                    "error": "Google Login is not configured on the server yet. Set GOOGLE_CLIENT_ID in backend/.env.",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Verify Google ID Token server-side with Google tokeninfo endpoint
        try:
            verify_resp = requests.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": credential},
                timeout=8,
            )
            if verify_resp.status_code != 200:
                return Response(
                    {"error": "Invalid or expired Google sign-in token."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            info = verify_resp.json()
        except Exception as exc:
            logger.warning("Google token verification error: %s", exc)
            return Response(
                {"error": "Unable to verify Google sign-in token right now."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if info.get("aud") != google_client_id:
            return Response(
                {"error": "Google token audience mismatch."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if str(info.get("email_verified", "")).lower() != "true":
            return Response(
                {"error": "Your Google email address is not verified."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        email = str(info.get("email", "")).strip().lower()
        first_name = str(info.get("given_name", "") or "Google").strip()[:80]
        last_name = str(info.get("family_name", "") or "Learner").strip()[:80]
        picture = str(info.get("picture", "")).strip()[:500] or None
        google_sub = str(info.get("sub", secrets.token_hex(6)))

        if not email:
            return Response({"error": "Google account did not return an email address."}, status=status.HTTP_400_BAD_REQUEST)

        user = oracle_db.query_one(
            """
            SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, ROLE, STATUS,
                   IS_VERIFIED, TOTAL_XP, CURRENT_LEVEL
            FROM LMS_USERS
            WHERE LOWER(EMAIL) = LOWER(:email)
            """,
            {"email": email},
        )

        if user:
            if user["status"] == "SUSPENDED":
                return Response(
                    {"error": "Account suspended. Contact LMS Support."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if user["status"] == "PENDING_OTP" or int(user["is_verified"]) == 0:
                oracle_db.execute(
                    "UPDATE LMS_USERS SET IS_VERIFIED = 1, STATUS = 'ACTIVE', UPDATED_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
                    {"usr_id": user["user_id"]},
                )
            oracle_db.execute(
                "UPDATE LMS_USERS SET LAST_LOGIN_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
                {"usr_id": user["user_id"]},
            )
            oracle_db.execute(
                """
                UPDATE LMS_USER_PROFILES
                SET IS_ONLINE = 1,
                    LAST_SEEN_AT = CURRENT_TIMESTAMP,
                    AVATAR_URL = COALESCE(AVATAR_URL, :pic)
                WHERE USER_ID = :usr_id
                """,
                {"pic": picture, "usr_id": user["user_id"]},
            )
            profile = oracle_db.query_one(
                "SELECT AVATAR_URL, THEME_PREF FROM LMS_USER_PROFILES WHERE USER_ID = :usr_id",
                {"usr_id": user["user_id"]},
            ) or {}
        else:
            student_code = generate_student_code()
            synthetic_mobile = f"G-{google_sub[:18]}"
            random_pwd_hash = hash_secret(secrets.token_urlsafe(32))

            with oracle_db.transaction() as conn:
                with conn.cursor() as cur:
                    out_uid = cur.var(oracledb.NUMBER)
                    cur.execute(
                        """
                        INSERT INTO LMS_USERS
                            (STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, MOBILE_NUMBER,
                             PASSWORD_HASH, ROLE, STATUS, IS_VERIFIED, TOTAL_XP, CURRENT_LEVEL, LAST_LOGIN_AT)
                        VALUES
                            (:student_code, :first_name, :last_name, :email, :mobile,
                             :pwd_hash, 'STUDENT', 'ACTIVE', 1, 0, 1, CURRENT_TIMESTAMP)
                        RETURNING USER_ID INTO :out_uid
                        """,
                        {
                            "student_code": student_code,
                            "first_name": first_name,
                            "last_name": last_name,
                            "email": email,
                            "mobile": synthetic_mobile,
                            "pwd_hash": random_pwd_hash,
                            "out_uid": out_uid,
                        },
                    )
                    new_uid = int(out_uid.getvalue()[0])
                    cur.execute(
                        """
                        INSERT INTO LMS_USER_PROFILES (USER_ID, AVATAR_URL, PROFILE_VIS, THEME_PREF, IS_ONLINE)
                        VALUES (:usr_id, :pic, 'PRIVATE', 'LIGHT', 1)
                        """,
                        {"usr_id": new_uid, "pic": picture},
                    )
                    cur.execute(
                        "INSERT INTO LMS_STREAKS (USER_ID, CURRENT_STREAK, LONGEST_STREAK) VALUES (:usr_id, 0, 0)",
                        {"usr_id": new_uid},
                    )

            user = {
                "user_id": new_uid,
                "student_code": student_code,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "role": "STUDENT",
                "total_xp": 0,
                "current_level": 1,
            }
            profile = {"avatar_url": picture, "theme_pref": "LIGHT"}

        token = sign_jwt(
            int(user["user_id"]),
            user["student_code"],
            user["role"],
            expires_hours=720 if remember_me else 24,
        )
        return Response({"token": token, "user": _build_auth_user_payload(user, profile)})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        identifier = str(request.data.get("identifier", "")).strip()
        if not identifier:
            return Response({"error": "Email address, username, or mobile is required."}, status=status.HTTP_400_BAD_REQUEST)

        user = _find_user_by_identifier(identifier)
        if not user:
            return Response(
                {"message": "If a matching account exists, a password reset OTP has been dispatched."}
            )

        otp = _create_and_store_otp(user["email"], "RESET_PASSWORD")
        preview = _dispatch_otp_email(user["email"], otp, "RESET_PASSWORD")
        resp = {
            "message": "Password reset OTP sent to your email (valid for 10 minutes).",
            "email": user["email"],
        }
        if preview:
            resp["dev_otp_preview"] = preview
        return Response(resp)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        identifier = str(request.data.get("identifier", "")).strip()
        otp = str(request.data.get("otp", "")).strip()
        new_password = str(request.data.get("new_password", ""))
        confirm_password = request.data.get("confirm_password")

        if not all([identifier, otp, new_password]):
            return Response(
                {"error": "Identifier, 6-digit OTP, and a new password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        pwd_err = validate_password_strength(new_password)
        if pwd_err:
            return Response({"error": pwd_err}, status=status.HTTP_400_BAD_REQUEST)
        if confirm_password is not None and str(confirm_password) != new_password:
            return Response({"error": "Passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)

        user = _find_user_by_identifier(identifier)
        if not user:
            return Response({"error": "Invalid verification code or account."}, status=status.HTTP_400_BAD_REQUEST)

        ok, msg = _verify_stored_otp(user["email"], "RESET_PASSWORD", otp)
        if not ok:
            return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)

        oracle_db.execute(
            """
            UPDATE LMS_USERS
            SET PASSWORD_HASH = :pwd_hash, UPDATED_AT = CURRENT_TIMESTAMP
            WHERE USER_ID = :usr_id
            """,
            {"pwd_hash": hash_secret(new_password), "usr_id": user["user_id"]},
        )
        return Response({"message": "Password reset successful. You may now sign in."})


class MeView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        user = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.EMAIL,
                   u.MOBILE_NUMBER, u.ADDRESS, u.ROLE, u.ADMIN_ROLE, u.STATUS, u.TOTAL_XP, u.CURRENT_LEVEL,
                   p.AVATAR_URL, p.ABOUT_BIO, p.CITY, p.EDUCATION, p.EXPERIENCE,
                   p.SKILLS_JSON, p.PROJECTS_JSON, p.RESUME_URL, p.GITHUB_URL,
                   p.HACKERRANK_URL, p.LEETCODE_URL, p.LINKEDIN_URL, p.PORTFOLIO_URL,
                   p.PROFILE_VIS, p.FRIEND_REQ_POL, p.FRIEND_LIST_VIS, p.MSG_POLICY,
                   p.SHOW_ONLINE, p.SHARED_FIELDS, p.THEME_PREF
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE u.USER_ID = :usr_id
            """,
            {"usr_id": uid},
        )
        if user and user["role"] == "ADMIN":
            arole = user.get("admin_role") or "SUPER_ADMIN"
            user["admin_role"] = arole
            user["admin_permissions"] = get_role_permissions(arole)
        elif user:
            user["admin_role"] = "NONE"
            user["admin_permissions"] = []
        return Response({"user": user})


class LogoutView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request):
        oracle_db.execute(
            "UPDATE LMS_USER_PROFILES SET IS_ONLINE = 0, LAST_SEEN_AT = CURRENT_TIMESTAMP WHERE USER_ID = :usr_id",
            {"usr_id": request.user.user_id},
        )
        return Response({"message": "Signed out cleanly."})
