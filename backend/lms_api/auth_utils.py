import datetime
import json
import logging
import secrets
from typing import List, Optional, Tuple

import bcrypt
import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from . import oracle_db


class LMSUserPrincipal:
    """Lightweight authenticated user principal attached to DRF request.user."""

    def __init__(self, row: dict):
        self.user_id: int = int(row["user_id"])
        self.id: int = self.user_id
        self.pk: int = self.user_id
        self.student_code: str = row["student_code"]
        self.first_name: str = row["first_name"]
        self.last_name: str = row["last_name"]
        self.email: str = row["email"]
        self.role: str = row["role"]
        self.admin_role: str = row.get("admin_role") or ("SUPER_ADMIN" if self.role == "ADMIN" else "NONE")
        self.admin_permissions: List[str] = row.get("admin_permissions") or []
        self.status: str = row["status"]
        self.is_authenticated: bool = True
        self.is_anonymous: bool = False

    @property
    def is_admin(self) -> bool:
        return self.role == "ADMIN"


def get_role_permissions(admin_role: str) -> List[str]:
    if not admin_role or admin_role == "NONE":
        return []
    row = oracle_db.query_one(
        "SELECT PERMISSIONS_JSON FROM LMS_ADMIN_ROLE_PERMS WHERE ROLE_KEY = :rk",
        {"rk": admin_role},
    )
    if not row or not row.get("permissions_json"):
        return ["overview"] if admin_role != "SUPER_ADMIN" else [
            "overview", "courses", "lessons", "quality", "students", "assessments",
            "coding", "competitions", "projects", "community", "career", "smart",
            "certificates", "notifications", "reports", "security",
        ]
    try:
        return json.loads(row["permissions_json"])
    except Exception:
        return ["overview"]


def hash_secret(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_secret(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def generate_otp_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def generate_student_code() -> str:
    year = datetime.datetime.now(datetime.timezone.utc).year
    suffix = secrets.randbelow(90000) + 10000
    return f"LMS-{year}-{suffix}"


def generate_verification_id() -> str:
    year = datetime.datetime.now(datetime.timezone.utc).year
    token = secrets.token_hex(4).upper()
    return f"LMS-CERT-{year}-{token}"


def sign_jwt(
    user_id: int, student_code: str, role: str, expires_hours: Optional[int] = None
) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    ttl = expires_hours if expires_hours is not None else settings.JWT_EXPIRES_HOURS
    exp = now + datetime.timedelta(hours=ttl)
    payload = {
        "user_id": user_id,
        "student_code": student_code,
        "role": role,
        "iat": now,
        "exp": exp,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_jwt(token: str) -> dict:
    return jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=["HS256"],
        options={"require": ["exp", "iat", "user_id"]},
    )


class LMSJWTAuthentication(BaseAuthentication):
    """DRF Authentication checking Bearer JWT against Oracle LMS_USERS."""

    def authenticate(self, request) -> Optional[Tuple[LMSUserPrincipal, str]]:
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth_header.startswith("Bearer "):
            return None

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return None

        try:
            payload = decode_jwt(token)
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("Authentication token has expired.")
        except jwt.InvalidTokenError:
            raise AuthenticationFailed("Invalid authentication token.")

        user_id = payload.get("user_id")
        if not user_id:
            raise AuthenticationFailed("Invalid token payload.")

        try:
            user_row = oracle_db.query_one(
                """
                SELECT USER_ID, STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, ROLE, ADMIN_ROLE, STATUS
                FROM LMS_USERS
                WHERE USER_ID = :user_id
                """,
                {"user_id": int(user_id)},
            )
        except Exception as exc:
            logging.getLogger(__name__).warning("Oracle auth check error: %s", exc)
            raise AuthenticationFailed("Authentication verification temporarily unavailable.")

        if not user_row:
            raise AuthenticationFailed("User account not found.")
        if user_row["status"] == "SUSPENDED":
            raise AuthenticationFailed("Your account has been suspended by an administrator.")
        if user_row["status"] != "ACTIVE":
            raise AuthenticationFailed("Account verification is pending.")

        if user_row["role"] == "ADMIN":
            arole = user_row.get("admin_role") or "SUPER_ADMIN"
            user_row["admin_role"] = arole
            user_row["admin_permissions"] = get_role_permissions(arole)
        else:
            user_row["admin_role"] = "NONE"
            user_row["admin_permissions"] = []

        return LMSUserPrincipal(user_row), token


class IsAuthenticatedLMS(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and getattr(request.user, "is_authenticated", False))


class IsAdminLMS(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and getattr(request.user, "role", "") == "ADMIN"
        )


def require_admin_module(module_key: str):
    """Build a DRF permission class verifying the Admin holds the required RBAC module."""

    class _ModulePerm(IsAdminLMS):
        def has_permission(self, request, view) -> bool:
            if not super().has_permission(request, view):
                return False
            if getattr(request.user, "admin_role", "") == "SUPER_ADMIN":
                return True
            return module_key in getattr(request.user, "admin_permissions", [])

    _ModulePerm.__name__ = f"IsAdmin_{module_key}"
    return _ModulePerm
