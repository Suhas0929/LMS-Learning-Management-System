import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "lms_backend.settings")
import django

django.setup()

from lms_api.auth_utils import (
    decode_jwt,
    generate_otp_code,
    generate_student_code,
    generate_verification_id,
    hash_secret,
    sign_jwt,
    verify_secret,
)
from lms_api.gamification import compute_level
from lms_api.management.commands.init_lms_db import _split_sql_script
from lms_api.ml_engine import recommend_courses_ml
from lms_api.pdf_cert import build_certificate_pdf
from lms_api.sandbox_runner import execute_sandboxed_code, run_test_cases


class LMSCoreTests(unittest.TestCase):
    def test_password_and_otp_hashing(self):
        hashed = hash_secret("Student@123")
        self.assertNotEqual(hashed, "Student@123")
        self.assertTrue(verify_secret("Student@123", hashed))
        self.assertFalse(verify_secret("WrongPass", hashed))

        otp = generate_otp_code()
        self.assertEqual(len(otp), 6)
        self.assertTrue(otp.isdigit())

    def test_jwt_and_identifiers(self):
        code = generate_student_code()
        self.assertTrue(code.startswith("LMS-"))
        vid = generate_verification_id()
        self.assertTrue(vid.startswith("LMS-CERT-"))

        token = sign_jwt(42, code, "STUDENT")
        payload = decode_jwt(token)
        self.assertEqual(payload["user_id"], 42)
        self.assertEqual(payload["student_code"], code)
        self.assertEqual(payload["role"], "STUDENT")

    def test_level_progression(self):
        self.assertEqual(compute_level(0), 1)
        self.assertEqual(compute_level(499), 1)
        self.assertEqual(compute_level(500), 2)
        self.assertEqual(compute_level(1450), 3)

    def test_sandbox_runner_and_security_guard(self):
        res_ok = execute_sandboxed_code("python", "nums = [2, 4, 2, 5, 6, 4, 7]\nprint(sum(x*x for x in set(nums) if x % 2 == 0))")
        self.assertEqual(res_ok["stdout"], "56")
        self.assertEqual(res_ok["stderr"], "")

        res_blocked = execute_sandboxed_code("python", "import os\nprint(os.listdir('.'))")
        self.assertIn("Security guard", res_blocked["stderr"])

    def test_pdf_certificate_generation(self):
        pdf = build_certificate_pdf(
            student_name="Arjun Sharma",
            student_code="LMS-2026-10001",
            course_title="Python Programming: Zero to Industry",
            final_score=96.5,
            issued_date="2026-12-12",
            verification_id="LMS-CERT-2026-AB12CD34",
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 1000)

    def test_oracle_sql_scripts_and_identifiers(self):
        root = Path(__file__).resolve().parents[2]
        schema = (root / "database" / "schema.sql").read_text(encoding="utf-8")
        seed = (root / "database" / "seed.sql").read_text(encoding="utf-8")
        self.assertNotIn("K360_", schema)
        self.assertNotIn("K360_", seed)
        self.assertIn("LMS_USERS", schema)

        stmts = _split_sql_script(schema)
        self.assertGreater(len(stmts), 50)

    def test_ml_recommender_and_multi_lang_sandbox(self):
        courses = [
            {"course_id": 1, "title": "Python Backend", "difficulty": "BEGINNER", "skills_gained": "Python, Django", "category_name": "Backend"},
            {"course_id": 2, "title": "Frontend UI", "difficulty": "INTERMEDIATE", "skills_gained": "React, CSS", "category_name": "Frontend"},
        ]
        ranked = recommend_courses_ml("Python Django Backend", courses)
        self.assertEqual(ranked[0]["course_id"], 1)

        graded = run_test_cases(
            "python",
            "a, b = map(int, input().split())\nprint(a + b)",
            [{"input": "3 4", "expected": "7"}, {"input": "10 5", "expected": "15"}],
        )
        self.assertEqual(graded["passed"], 2)

        js_res = execute_sandboxed_code("javascript", "console.log(2 + 3);")
        self.assertEqual(js_res["stdout"], "5")

        sql_blocked = execute_sandboxed_code("sql", "DROP TABLE LMS_USERS;")
        self.assertIn("read-only SELECT", sql_blocked["stderr"])

    def test_admin_rbac_permissions_enforced(self):
        from types import SimpleNamespace
        from lms_api.auth_utils import LMSUserPrincipal, require_admin_module

        super_admin = LMSUserPrincipal({"user_id": 1, "student_code": "ADM-01", "first_name": "Super", "last_name": "Admin", "email": "admin@lms.edu", "role": "ADMIN", "status": "ACTIVE", "admin_role": "SUPER_ADMIN", "admin_permissions": ["overview"]})
        course_admin = LMSUserPrincipal({"user_id": 2, "student_code": "ADM-02", "first_name": "Course", "last_name": "Admin", "email": "c@lms.edu", "role": "ADMIN", "status": "ACTIVE", "admin_role": "COURSE_ADMIN", "admin_permissions": ["overview", "courses", "lessons", "quality"]})
        student = LMSUserPrincipal({"user_id": 3, "student_code": "LMS-01", "first_name": "Stu", "last_name": "Dent", "email": "s@lms.edu", "role": "STUDENT", "status": "ACTIVE"})

        perm_courses = require_admin_module("courses")()
        perm_security = require_admin_module("security")()

        self.assertTrue(perm_courses.has_permission(SimpleNamespace(user=super_admin), None))
        self.assertTrue(perm_security.has_permission(SimpleNamespace(user=super_admin), None))

        self.assertTrue(perm_courses.has_permission(SimpleNamespace(user=course_admin), None))
        self.assertFalse(perm_security.has_permission(SimpleNamespace(user=course_admin), None))

        self.assertFalse(perm_courses.has_permission(SimpleNamespace(user=student), None))
        self.assertFalse(perm_security.has_permission(SimpleNamespace(user=student), None))

    def test_security_audit_hardening(self):
        from django.conf import settings
        from lms_api.security_utils import (
            sanitize_csv_cell,
            sanitize_http_url,
            sanitize_plain_text,
            validate_password_strength,
        )
        from lms_api.views_compete import CertificatePdfDownloadView
        from lms_api.auth_utils import IsAuthenticatedLMS

        self.assertFalse(settings.DEBUG)
        self.assertNotIn("*", settings.ALLOWED_HOSTS)
        self.assertIn(IsAuthenticatedLMS, CertificatePdfDownloadView.permission_classes)

        # XSS URL protection
        with self.assertRaises(ValueError):
            sanitize_http_url("javascript:alert(1)")
        with self.assertRaises(ValueError):
            sanitize_http_url("data:text/html,<script>alert(1)</script>")
        self.assertEqual(sanitize_http_url("https://github.com/user/repo"), "https://github.com/user/repo")

        # XSS text & CSV formula injection protection
        cleaned = sanitize_plain_text('<script>alert(1)</script>Hello onerror=alert(1)')
        self.assertNotIn("<script>", cleaned.lower())
        self.assertNotIn("onerror=", cleaned.lower())
        self.assertEqual(sanitize_csv_cell("=CMD('calc')"), "'=CMD('calc')")

        # Password strength
        self.assertIsNotNone(validate_password_strength("weakpass"))
        self.assertIsNone(validate_password_strength("StrongPass123"))

        # Sandbox escape vectors blocked
        py_bypass = execute_sandboxed_code("python", "from os import listdir\nprint(listdir('.'))")
        self.assertIn("Security guard", py_bypass["stderr"])
        py_dunder = execute_sandboxed_code("python", "print(().__class__.__bases__[0].__subclasses__())")
        self.assertIn("Security guard", py_dunder["stderr"])
        sql_comment_bypass = execute_sandboxed_code("sql", "/* hi */ SELECT * FROM LMS_ADMIN_LOGINS")
        self.assertIn("Security guard", sql_comment_bypass["stderr"])


if __name__ == "__main__":
    unittest.main()
