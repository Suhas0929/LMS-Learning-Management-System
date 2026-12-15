from pathlib import Path
from django.core.management.base import BaseCommand
import oracledb

from lms_api import oracle_db
from lms_api.auth_utils import hash_secret


def _split_sql_script(sql_text: str):
    """Split Oracle SQL*Plus script containing '/' trigger blocks and ';' statements."""
    statements = []
    buffer = []
    in_plsql = False

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("--") or not stripped or stripped.upper().startswith("SET "):
            continue
        if stripped == "/":
            stmt = "\n".join(buffer).strip()
            if stmt:
                statements.append(stmt)
            buffer = []
            in_plsql = False
            continue

        upper = stripped.upper()
        if upper.startswith("CREATE OR REPLACE TRIGGER") or upper.startswith("DECLARE") or upper.startswith("BEGIN"):
            in_plsql = True

        buffer.append(raw_line)
        if not in_plsql and stripped.endswith(";"):
            stmt = "\n".join(buffer).strip().rstrip(";")
            if stmt and stmt.upper() != "COMMIT":
                statements.append(stmt)
            buffer = []

    if buffer:
        stmt = "\n".join(buffer).strip().rstrip(";")
        if stmt and stmt.upper() != "COMMIT":
            statements.append(stmt)
    return statements


class Command(BaseCommand):
    help = "Initialize Oracle schema, curriculum seed data, and demo Student/Admin users for LMS."

    def handle(self, *args, **options):
        root_dir = Path(__file__).resolve().parents[4]
        schema_path = root_dir / "database" / "schema.sql"
        seed_path = root_dir / "database" / "seed.sql"

        oracle_db.init_oracle_client()
        pool = oracle_db.get_pool()

        with pool.acquire() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM user_tables WHERE table_name = 'LMS_USERS'"
                )
                exists = cur.fetchone()[0] > 0

                if not exists:
                    self.stdout.write("Creating LMS Oracle tables, sequences, and triggers...")
                    for stmt in _split_sql_script(schema_path.read_text(encoding="utf-8")):
                        cur.execute(stmt)
                    conn.commit()
                    self.stdout.write(self.style.SUCCESS("Schema created."))
                else:
                    self.stdout.write("LMS schema already exists; skipping DDL.")

                cur.execute("SELECT COUNT(*) FROM LMS_COURSES")
                if cur.fetchone()[0] == 0:
                    self.stdout.write("Seeding LMS courses, lessons, tests, and achievements...")
                    for stmt in _split_sql_script(seed_path.read_text(encoding="utf-8")):
                        cur.execute(stmt)
                    conn.commit()
                    self.stdout.write(self.style.SUCCESS("Seed data inserted."))

                # Seed demo accounts with bcrypt hashes if not present
                demo_users = [
                    ("LMS-2026-10001", "Arjun", "Sharma", "arjun@lms.edu", "9876543210", "Bengaluru, India", "Student@123", "STUDENT", 1450, 3, 6, 9),
                    ("LMS-2026-10002", "Meera", "Nair", "meera@lms.edu", "9876543211", "Kochi, India", "Student@123", "STUDENT", 1820, 4, 9, 12),
                    ("LMS-2026-10003", "Rohan", "Verma", "rohan@lms.edu", "9876543212", "Pune, India", "Student@123", "STUDENT", 1120, 3, 4, 7),
                    ("LMS-2026-00001", "LMS", "Administrator", "admin@lms.edu", "9000000001", "LMS HQ", "Admin@123", "ADMIN", 0, 1, 0, 0),
                ]

                for code, fn, ln, email, mob, addr, pwd, role, xp, lvl, c_streak, l_streak in demo_users:
                    cur.execute("SELECT USER_ID FROM LMS_USERS WHERE EMAIL = :e", {"e": email})
                    row = cur.fetchone()
                    if row:
                        continue

                    out_uid = cur.var(oracledb.NUMBER)
                    cur.execute(
                        """
                        INSERT INTO LMS_USERS
                            (STUDENT_CODE, FIRST_NAME, LAST_NAME, EMAIL, MOBILE_NUMBER, ADDRESS,
                             PASSWORD_HASH, ROLE, STATUS, IS_VERIFIED, TOTAL_XP, CURRENT_LEVEL)
                        VALUES
                            (:code, :fn, :ln, :email, :mob, :addr, :ph, :role, 'ACTIVE', 1, :xp, :lvl)
                        RETURNING USER_ID INTO :out_uid
                        """,
                        {
                            "code": code, "fn": fn, "ln": ln, "email": email, "mob": mob,
                            "addr": addr, "ph": hash_secret(pwd), "role": role,
                            "xp": xp, "lvl": lvl, "out_uid": out_uid,
                        },
                    )
                    uid = int(out_uid.getvalue()[0])
                    cur.execute(
                        """
                        INSERT INTO LMS_USER_PROFILES (USER_ID, ABOUT_BIO, CITY, PROFILE_VIS)
                        VALUES (:usr_id, :bio, :city, 'PUBLIC')
                        """,
                        {
                            "usr_id": uid,
                            "bio": "Passionate learner on LMS – Learning Management System.",
                            "city": addr,
                        },
                    )
                    cur.execute(
                        """
                        INSERT INTO LMS_STREAKS (USER_ID, CURRENT_STREAK, LONGEST_STREAK, LAST_ACT_DATE)
                        VALUES (:usr_id, :cs, :ls, CASE WHEN :cs > 0 THEN TRUNC(SYSDATE) - 1 ELSE NULL END)
                        """,
                        {"usr_id": uid, "cs": c_streak, "ls": l_streak},
                    )

                    if role == "STUDENT" and xp > 0:
                        cur.execute(
                            """
                            INSERT INTO LMS_XP_EVENTS (USER_ID, EVENT_KEY, SOURCE_TYPE, XP_AMOUNT, DESCRIPTION)
                            VALUES (:usr_id, 'INIT_SEED_XP', 'SEED', :xp, 'Initial learning milestone XP')
                            """,
                            {"usr_id": uid, "xp": xp},
                        )
                        # Enroll Arjun & peers in Python course
                        cur.execute(
                            """
                            INSERT INTO LMS_ENROLLMENTS (USER_ID, COURSE_ID, STATUS, PROGRESS_PCT, CURRENT_MOD_ID, CURRENT_LSN_ID)
                            VALUES (:usr_id, 1, 'ONGOING', 20, 3, 3)
                            """,
                            {"usr_id": uid},
                        )
                        cur.execute(
                            "INSERT INTO LMS_LESSON_PROGRESS (USER_ID, COURSE_ID, LESSON_ID, IS_COMPLETED, COMPLETED_AT) VALUES (:usr_id, 1, 1, 1, CURRENT_TIMESTAMP)",
                            {"usr_id": uid},
                        )
                        cur.execute(
                            "INSERT INTO LMS_LESSON_PROGRESS (USER_ID, COURSE_ID, LESSON_ID, IS_COMPLETED, COMPLETED_AT) VALUES (:usr_id, 1, 2, 1, CURRENT_TIMESTAMP)",
                            {"usr_id": uid},
                        )
                        for offset in range(1, min(c_streak + 1, 6)):
                            cur.execute(
                                """
                                INSERT INTO LMS_DAILY_ACTIVITY (USER_ID, ACTIVITY_DATE, ACTIVITY_TYPE, XP_EARNED)
                                VALUES (:usr_id, TRUNC(SYSDATE) - :off, 'LESSON_COMPLETED', 65)
                                """,
                                {"usr_id": uid, "off": offset},
                            )

                conn.commit()
                self.stdout.write(self.style.SUCCESS("LMS demo users and baseline data verified!"))
