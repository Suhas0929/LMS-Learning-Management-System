import json
from django.core.management.base import BaseCommand
from lms_api import oracle_db


class Command(BaseCommand):
    help = "Safely upgrade Oracle LMS schema for Enterprise Admin RBAC, Content QA, Moderation, Cert Templates & Logs."

    def handle(self, *args, **options):
        oracle_db.init_oracle_client()
        pool = oracle_db.get_pool()

        with pool.acquire() as conn:
            with conn.cursor() as cur:

                def ensure_col(tname: str, col: str, ddl: str):
                    cur.execute(
                        "SELECT COUNT(*) FROM user_tab_columns WHERE table_name = :t AND column_name = :c",
                        {"t": tname, "c": col},
                    )
                    if cur.fetchone()[0] == 0:
                        cur.execute(f"ALTER TABLE {tname} ADD ({col} {ddl})")

                def ensure_table(tname: str, create_sql: str, seq_name: str = "", seq_start: int = 1, trg_sql: str = "", indexes=None):
                    cur.execute("SELECT COUNT(*) FROM user_tables WHERE table_name = :t", {"t": tname})
                    if cur.fetchone()[0] == 0:
                        cur.execute(create_sql)
                        if seq_name:
                            cur.execute(f"CREATE SEQUENCE {seq_name} START WITH {seq_start} INCREMENT BY 1 NOCACHE")
                        if trg_sql:
                            cur.execute(trg_sql)
                        for idx_sql in (indexes or []):
                            cur.execute(idx_sql)

                # 1. Extend existing tables cleanly without data loss
                ensure_col("LMS_USERS", "ADMIN_ROLE", "VARCHAR2(30) DEFAULT 'SUPER_ADMIN'")
                ensure_col("LMS_LESSONS", "REVIEW_STATUS", "VARCHAR2(24) DEFAULT 'APPROVED' NOT NULL")
                ensure_col("LMS_LESSONS", "REVIEW_NOTES", "VARCHAR2(1000)")
                ensure_col("LMS_LESSONS", "REVIEWED_BY", "NUMBER(10)")
                ensure_col("LMS_LESSONS", "REVIEWED_AT", "TIMESTAMP")

                ensure_col("LMS_CERTIFICATES", "STATUS", "VARCHAR2(16) DEFAULT 'ACTIVE' NOT NULL")
                ensure_col("LMS_CERTIFICATES", "REVOKE_REASON", "VARCHAR2(400)")
                ensure_col("LMS_CERTIFICATES", "REVOKED_BY", "NUMBER(10)")
                ensure_col("LMS_CERTIFICATES", "REVOKED_AT", "TIMESTAMP")

                ensure_col("LMS_CODE_PROBLEMS", "TIME_LIMIT_MS", "NUMBER(6) DEFAULT 3000 NOT NULL")
                ensure_col("LMS_CODE_PROBLEMS", "MEMORY_LIMIT_MB", "NUMBER(5) DEFAULT 256 NOT NULL")
                ensure_col("LMS_CODE_PROBLEMS", "ALLOWED_LANGUAGES", "VARCHAR2(200) DEFAULT 'python,javascript,java,c,cpp,sql,html,css'")
                ensure_col("LMS_CODE_PROBLEMS", "REPORT_COUNT", "NUMBER(4) DEFAULT 0 NOT NULL")

                # 2. Admin Roles & Permission Matrix
                ensure_table(
                    "LMS_ADMIN_ROLE_PERMS",
                    """
                    CREATE TABLE LMS_ADMIN_ROLE_PERMS (
                        ROLE_KEY         VARCHAR2(30) PRIMARY KEY,
                        ROLE_NAME        VARCHAR2(80) NOT NULL,
                        DESCRIPTION      VARCHAR2(300),
                        PERMISSIONS_JSON CLOB NOT NULL,
                        UPDATED_AT       TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
                    )
                    """,
                )

                # 3. Lesson Revision & QA History
                ensure_table(
                    "LMS_LESSON_REVISIONS",
                    """
                    CREATE TABLE LMS_LESSON_REVISIONS (
                        REV_ID        NUMBER(10) PRIMARY KEY,
                        LESSON_ID     NUMBER(10) NOT NULL,
                        EDITED_BY     NUMBER(10),
                        ACTION        VARCHAR2(30) NOT NULL,
                        SUMMARY       VARCHAR2(500),
                        SNAPSHOT_JSON CLOB,
                        CREATED_AT    TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_LR_LSN FOREIGN KEY (LESSON_ID) REFERENCES LMS_LESSONS(LESSON_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_LR_USR FOREIGN KEY (EDITED_BY) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_LSN_REVS",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_LSN_REVS_BI
                    BEFORE INSERT ON LMS_LESSON_REVISIONS FOR EACH ROW
                    BEGIN
                        IF :NEW.REV_ID IS NULL THEN
                            SELECT SEQ_LMS_LSN_REVS.NEXTVAL INTO :NEW.REV_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_LR_LSN ON LMS_LESSON_REVISIONS(LESSON_ID, CREATED_AT)"],
                )

                # 4. Support Tickets, Complaints & Content Reports
                ensure_table(
                    "LMS_SUPPORT_REPORTS",
                    """
                    CREATE TABLE LMS_SUPPORT_REPORTS (
                        REPORT_ID       NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10),
                        REPORTER_NAME   VARCHAR2(120) NOT NULL,
                        REPORTER_EMAIL  VARCHAR2(180),
                        CATEGORY        VARCHAR2(30) DEFAULT 'SUPPORT' NOT NULL,
                        TARGET_TYPE     VARCHAR2(30),
                        TARGET_ID       NUMBER(10),
                        SUBJECT         VARCHAR2(200) NOT NULL,
                        DESCRIPTION     CLOB NOT NULL,
                        STATUS          VARCHAR2(20) DEFAULT 'OPEN' NOT NULL,
                        RESOLUTION_NOTE VARCHAR2(600),
                        HANDLED_BY      NUMBER(10),
                        CREATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        RESOLVED_AT     TIMESTAMP,
                        CONSTRAINT FK_LMS_SR_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL,
                        CONSTRAINT FK_LMS_SR_HND FOREIGN KEY (HANDLED_BY) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_SUPP_RPTS",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_SUPP_RPTS_BI
                    BEFORE INSERT ON LMS_SUPPORT_REPORTS FOR EACH ROW
                    BEGIN
                        IF :NEW.REPORT_ID IS NULL THEN
                            SELECT SEQ_LMS_SUPP_RPTS.NEXTVAL INTO :NEW.REPORT_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 5. Admin Login History
                ensure_table(
                    "LMS_ADMIN_LOGINS",
                    """
                    CREATE TABLE LMS_ADMIN_LOGINS (
                        LOGIN_ID    NUMBER(10) PRIMARY KEY,
                        USER_ID     NUMBER(10) NOT NULL,
                        ADMIN_ROLE  VARCHAR2(30),
                        IP_ADDRESS  VARCHAR2(60),
                        USER_AGENT  VARCHAR2(240),
                        STATUS      VARCHAR2(20) DEFAULT 'SUCCESS' NOT NULL,
                        CREATED_AT  TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_AL_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_ADM_LOGINS",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_ADM_LOGINS_BI
                    BEFORE INSERT ON LMS_ADMIN_LOGINS FOR EACH ROW
                    BEGIN
                        IF :NEW.LOGIN_ID IS NULL THEN
                            SELECT SEQ_LMS_ADM_LOGINS.NEXTVAL INTO :NEW.LOGIN_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 6. Career Development & Interview/Aptitude/Resume Resources
                ensure_table(
                    "LMS_CAREER_RESOURCES",
                    """
                    CREATE TABLE LMS_CAREER_RESOURCES (
                        RES_ID       NUMBER(10) PRIMARY KEY,
                        CATEGORY     VARCHAR2(30) NOT NULL,
                        TITLE        VARCHAR2(180) NOT NULL,
                        CONTENT      CLOB NOT NULL,
                        RESOURCE_URL VARCHAR2(400),
                        CREATED_BY   NUMBER(10),
                        CREATED_AT   TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_CR_USR FOREIGN KEY (CREATED_BY) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_CAREER_RES",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CAREER_RES_BI
                    BEFORE INSERT ON LMS_CAREER_RESOURCES FOR EACH ROW
                    BEGIN
                        IF :NEW.RES_ID IS NULL THEN
                            SELECT SEQ_LMS_CAREER_RES.NEXTVAL INTO :NEW.RES_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 7. Certificate Templates & Rules
                ensure_table(
                    "LMS_CERT_TEMPLATES",
                    """
                    CREATE TABLE LMS_CERT_TEMPLATES (
                        TEMPLATE_ID         NUMBER(10) PRIMARY KEY,
                        NAME                VARCHAR2(120) NOT NULL,
                        ORG_NAME            VARCHAR2(160) DEFAULT 'LMS – Learning Management System' NOT NULL,
                        PRIMARY_COLOR       VARCHAR2(20) DEFAULT '#2563EB' NOT NULL,
                        MIN_SCORE_PCT       NUMBER(5,2) DEFAULT 70 NOT NULL,
                        REQUIRE_LESSONS_PCT NUMBER(5,2) DEFAULT 100 NOT NULL,
                        FOOTER_NOTE         VARCHAR2(300) DEFAULT 'Learn. Practice. Achieve. Verified Free Digital Credential.',
                        IS_DEFAULT          NUMBER(1) DEFAULT 1 NOT NULL,
                        UPDATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
                    )
                    """,
                    "SEQ_LMS_CERT_TPL",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CERT_TPL_BI
                    BEFORE INSERT ON LMS_CERT_TEMPLATES FOR EACH ROW
                    BEGIN
                        IF :NEW.TEMPLATE_ID IS NULL THEN
                            SELECT SEQ_LMS_CERT_TPL.NEXTVAL INTO :NEW.TEMPLATE_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                conn.commit()

        # --------------------------------------------------------------------
        # Seed 7 RBAC Admin Roles, Default Cert Template, Career Resources & Sample Reports
        # --------------------------------------------------------------------
        roles = [
            ("SUPER_ADMIN", "Super Admin", "Complete unrestricted platform control including RBAC, admin accounts, and security settings.",
             ["overview", "courses", "lessons", "quality", "students", "assessments", "coding", "competitions", "projects", "community", "career", "smart", "certificates", "notifications", "reports", "security"]),
            ("COURSE_ADMIN", "Course Admin", "Manages courses, categories, modules, lessons, and content quality publishing.",
             ["overview", "courses", "lessons", "quality"]),
            ("ASSESSMENT_ADMIN", "Assessment Admin", "Manages question banks, assessments, assignments, and student performance.",
             ["overview", "assessments", "reports"]),
            ("COMPETITION_ADMIN", "Competition Admin", "Creates competitions, manages schedules, participants, and leaderboards.",
             ["overview", "competitions", "reports"]),
            ("PROJECT_ADMIN", "Project Admin", "Creates real-world projects, reviews GitHub submissions, and gives project feedback.",
             ["overview", "projects", "reports"]),
            ("COMMUNITY_MOD", "Community Moderator", "Monitors discussions, reported comments, complaints, and moderates abusive accounts.",
             ["overview", "community", "students"]),
            ("SUPPORT_ADMIN", "Support Admin", "Handles student support tickets, complaints, account activations, and notifications.",
             ["overview", "students", "community", "notifications"]),
        ]
        for rkey, rname, desc, perms in roles:
            ex = oracle_db.query_one("SELECT ROLE_KEY FROM LMS_ADMIN_ROLE_PERMS WHERE ROLE_KEY = :rk", {"rk": rkey})
            if not ex:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_ADMIN_ROLE_PERMS (ROLE_KEY, ROLE_NAME, DESCRIPTION, PERMISSIONS_JSON)
                    VALUES (:rk, :rn, :descr, :pj)
                    """,
                    {"rk": rkey, "rn": rname, "descr": desc, "pj": json.dumps(perms)},
                )

        # Ensure existing main admin is SUPER_ADMIN
        oracle_db.execute("UPDATE LMS_USERS SET ADMIN_ROLE = 'SUPER_ADMIN' WHERE ROLE = 'ADMIN' AND ADMIN_ROLE IS NULL")

        # Seed default settings keys for auth/maintenance/community if missing
        extra_settings = [
            ("MAINTENANCE_MODE", "false", "Put student portal into maintenance notice mode (true/false)"),
            ("BACKUP_STATUS", "Healthy - Last Verified Oracle Export Ready", "Latest backup status banner"),
            ("ALLOW_GOOGLE_LOGIN", "true", "Enable Google OAuth Sign-In button"),
            ("REQUIRE_EMAIL_OTP", "true", "Require Email OTP verification on registration"),
            ("COMMUNITY_GUIDELINES", "Be respectful, share constructive code feedback, avoid spam or plagiarism.", "LMS Community & Peer Review Guidelines"),
        ]
        for k, v, d in extra_settings:
            if not oracle_db.query_one("SELECT SETTING_KEY FROM LMS_SETTINGS WHERE SETTING_KEY = :k", {"k": k}):
                oracle_db.execute(
                    "INSERT INTO LMS_SETTINGS (SETTING_KEY, SETTING_VALUE, DESCRIPTION) VALUES (:k, :v, :d)",
                    {"k": k, "v": v, "d": d},
                )

        # Seed default Certificate Template
        if not oracle_db.query_one("SELECT TEMPLATE_ID FROM LMS_CERT_TEMPLATES"):
            oracle_db.execute(
                """
                INSERT INTO LMS_CERT_TEMPLATES (NAME, ORG_NAME, PRIMARY_COLOR, MIN_SCORE_PCT, REQUIRE_LESSONS_PCT, IS_DEFAULT)
                VALUES ('Classic LMS Blue-Gold', 'LMS – Learning Management System', '#2563EB', 70, 100, 1)
                """
            )

        # Seed Career Resources
        if not oracle_db.query_one("SELECT RES_ID FROM LMS_CAREER_RESOURCES"):
            career_seeds = [
                ("INTERVIEW_HR", "STAR Method Behavioral Guide", "Structure answers cleanly as Situation, Task, Action, and measurable Result for engineering HR interviews.", "https://www.themuse.com/advice/star-interview-method"),
                ("APTITUDE", "Quantitative & Logical Reasoning Drills", "Practice time/work ratios, probability, SQL optimization puzzles, and Big-O complexity estimation.", ""),
                ("RESUME", "ATS-Friendly Software Engineer Resume Checklist", "Use 1-page clean hierarchy, list LMS Certificate Verification IDs, quantify throughput/latency wins, and link GitHub.", ""),
            ]
            for cat, title, cont, url in career_seeds:
                oracle_db.execute(
                    "INSERT INTO LMS_CAREER_RESOURCES (CATEGORY, TITLE, CONTENT, RESOURCE_URL) VALUES (:c, :t, :cnt, :u)",
                    {"c": cat, "t": title, "cnt": cont, "u": url},
                )

        # Seed 1 initial Support / Report sample for moderation queue
        if not oracle_db.query_one("SELECT REPORT_ID FROM LMS_SUPPORT_REPORTS"):
            oracle_db.execute(
                """
                INSERT INTO LMS_SUPPORT_REPORTS (USER_ID, REPORTER_NAME, REPORTER_EMAIL, CATEGORY, TARGET_TYPE, TARGET_ID, SUBJECT, DESCRIPTION, STATUS)
                VALUES (2, 'Arjun Sharma', 'arjun@lms.edu', 'SUPPORT', 'COURSE', 1,
                        'Question about Certificate PDF Font', 'Certificate downloaded fast and looks sharp—checking verification ID format.', 'OPEN')
                """
            )

        self.stdout.write(self.style.SUCCESS("Enterprise Admin RBAC & Management Oracle schema applied!"))
