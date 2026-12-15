from django.core.management.base import BaseCommand
import oracledb
from lms_api import oracle_db


class Command(BaseCommand):
    help = "Safely upgrade existing Oracle LMS schema for Course Management enhancements without data loss."

    def handle(self, *args, **options):
        oracle_db.init_oracle_client()
        pool = oracle_db.get_pool()

        with pool.acquire() as conn:
            with conn.cursor() as cur:
                # 1. Add missing columns to LMS_COURSES
                course_cols = {
                    "INSTRUCTOR_NAME": "VARCHAR2(120) DEFAULT 'LMS Academic Team'",
                    "INSTRUCTOR_ROLE": "VARCHAR2(160) DEFAULT 'Senior Engineering Mentor'",
                    "PREREQUISITES": "VARCHAR2(500)",
                    "SKILLS_GAINED": "VARCHAR2(600)",
                    "LEARNING_OUTCOMES": "CLOB",
                    "TOOLS_TECH": "VARCHAR2(500)",
                    "REAL_PROJECTS": "CLOB",
                    "IS_TRENDING": "NUMBER(1) DEFAULT 0 NOT NULL",
                    "IS_FREE": "NUMBER(1) DEFAULT 1 NOT NULL",
                    "NEXT_COURSE_ID": "NUMBER(10)",
                }
                for col, ddl in course_cols.items():
                    cur.execute(
                        "SELECT COUNT(*) FROM user_tab_columns WHERE table_name = 'LMS_COURSES' AND column_name = :c",
                        {"c": col},
                    )
                    if cur.fetchone()[0] == 0:
                        cur.execute(f"ALTER TABLE LMS_COURSES ADD ({col} {ddl})")

                # Expand DIFFICULTY check constraint to include INDUSTRY_READY
                cur.execute(
                    "SELECT COUNT(*) FROM user_constraints WHERE table_name = 'LMS_COURSES' AND constraint_name = 'CK_LMS_CRS_DIFF'"
                )
                if cur.fetchone()[0] > 0:
                    cur.execute("ALTER TABLE LMS_COURSES DROP CONSTRAINT CK_LMS_CRS_DIFF")
                cur.execute(
                    "ALTER TABLE LMS_COURSES ADD CONSTRAINT CK_LMS_CRS_DIFF CHECK (DIFFICULTY IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'INDUSTRY_READY'))"
                )

                # 2. Add missing columns to LMS_LESSONS
                lesson_cols = {
                    "EXT_RESOURCES": "CLOB",
                    "PRACTICE_EX": "CLOB",
                }
                for col, ddl in lesson_cols.items():
                    cur.execute(
                        "SELECT COUNT(*) FROM user_tab_columns WHERE table_name = 'LMS_LESSONS' AND column_name = :c",
                        {"c": col},
                    )
                    if cur.fetchone()[0] == 0:
                        cur.execute(f"ALTER TABLE LMS_LESSONS ADD ({col} {ddl})")

                # 3. Create new tables if absent
                def ensure_table(tname: str, create_sql: str, seq_name: str, seq_start: int, trg_sql: str):
                    cur.execute("SELECT COUNT(*) FROM user_tables WHERE table_name = :t", {"t": tname})
                    if cur.fetchone()[0] == 0:
                        cur.execute(create_sql)
                        cur.execute(f"CREATE SEQUENCE {seq_name} START WITH {seq_start} INCREMENT BY 1 NOCACHE")
                        cur.execute(trg_sql)

                ensure_table(
                    "LMS_WISHLIST",
                    """
                    CREATE TABLE LMS_WISHLIST (
                        WISHLIST_ID NUMBER(10) PRIMARY KEY,
                        USER_ID NUMBER(10) NOT NULL,
                        COURSE_ID NUMBER(10) NOT NULL,
                        CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_WSH_UC UNIQUE (USER_ID, COURSE_ID),
                        CONSTRAINT FK_LMS_WSH_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_WSH_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_WISHLIST",
                    1,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_WISHLIST_BI
                    BEFORE INSERT ON LMS_WISHLIST FOR EACH ROW
                    BEGIN
                        IF :NEW.WISHLIST_ID IS NULL THEN
                            SELECT SEQ_LMS_WISHLIST.NEXTVAL INTO :NEW.WISHLIST_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_COURSE_REVIEWS",
                    """
                    CREATE TABLE LMS_COURSE_REVIEWS (
                        REVIEW_ID NUMBER(10) PRIMARY KEY,
                        COURSE_ID NUMBER(10) NOT NULL,
                        USER_ID NUMBER(10) NOT NULL,
                        RATING NUMBER(1) NOT NULL,
                        FEEDBACK_TAG VARCHAR2(60),
                        REVIEW_TEXT VARCHAR2(1000),
                        CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_REV_CU UNIQUE (COURSE_ID, USER_ID),
                        CONSTRAINT FK_LMS_REV_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_REV_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT CK_LMS_REV_RAT CHECK (RATING BETWEEN 1 AND 5)
                    )
                    """,
                    "SEQ_LMS_REVIEWS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_REVIEWS_BI
                    BEFORE INSERT ON LMS_COURSE_REVIEWS FOR EACH ROW
                    BEGIN
                        IF :NEW.REVIEW_ID IS NULL THEN
                            SELECT SEQ_LMS_REVIEWS.NEXTVAL INTO :NEW.REVIEW_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_COURSE_DISCUSSIONS",
                    """
                    CREATE TABLE LMS_COURSE_DISCUSSIONS (
                        DISCUSSION_ID NUMBER(10) PRIMARY KEY,
                        COURSE_ID NUMBER(10) NOT NULL,
                        USER_ID NUMBER(10) NOT NULL,
                        PARENT_ID NUMBER(10),
                        TITLE VARCHAR2(200),
                        BODY CLOB NOT NULL,
                        CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_DSC_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_DSC_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_DSC_PAR FOREIGN KEY (PARENT_ID) REFERENCES LMS_COURSE_DISCUSSIONS(DISCUSSION_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_DISCUSSIONS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_DISCUSSIONS_BI
                    BEFORE INSERT ON LMS_COURSE_DISCUSSIONS FOR EACH ROW
                    BEGIN
                        IF :NEW.DISCUSSION_ID IS NULL THEN
                            SELECT SEQ_LMS_DISCUSSIONS.NEXTVAL INTO :NEW.DISCUSSION_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_LEARNING_GOALS",
                    """
                    CREATE TABLE LMS_LEARNING_GOALS (
                        GOAL_ID NUMBER(10) PRIMARY KEY,
                        USER_ID NUMBER(10) NOT NULL,
                        COURSE_ID NUMBER(10),
                        WEEKLY_HOURS NUMBER(3) DEFAULT 6 NOT NULL,
                        TARGET_DATE DATE,
                        INTEREST_TAGS VARCHAR2(500),
                        UPDATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_GL_U UNIQUE (USER_ID),
                        CONSTRAINT FK_LMS_GL_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_GL_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_GOALS",
                    1,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_GOALS_BI
                    BEFORE INSERT ON LMS_LEARNING_GOALS FOR EACH ROW
                    BEGIN
                        IF :NEW.GOAL_ID IS NULL THEN
                            SELECT SEQ_LMS_GOALS.NEXTVAL INTO :NEW.GOAL_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 4. Enrich Courses 1-4 metadata + add Course 5 (INDUSTRY_READY)
                enrichments = [
                    (
                        1,
                        "Dr. Ananya Rao",
                        "Principal Python Architect",
                        "None — starts from absolute zero",
                        "Python, OOP, Data Structures, File Handling, Decorators",
                        "Write clean production Python code|Design object-oriented modules|Solve algorithmic interview tasks|Build CLI & automation tools",
                        "Python 3.12, VS Code, Pytest, JSON/CSV",
                        '[{"title":"CLI Expense & Streak Tracker","level":"Mini Project","desc":"Build a JSON-backed CLI tracker using functions, file I/O, and classes."},{"title":"Automated Log Analyzer","level":"Real-World Project","desc":"Parse server logs using generators and dictionaries to surface error summaries."}]',
                        1,
                        4,
                    ),
                    (
                        2,
                        "Vikram Menon",
                        "Staff Frontend Engineer",
                        "Basic HTML/CSS and JavaScript fundamentals",
                        "React, TypeScript, Tailwind CSS, REST APIs, State Management",
                        "Build type-safe React components|Integrate Django REST APIs cleanly|Create responsive dark/light dashboards|Optimize rendering performance",
                        "React 18, TypeScript, Vite, Tailwind CSS, Axios",
                        '[{"title":"Interactive Course Explorer UI","level":"Mini Project","desc":"Filterable, responsive catalog with saved bookmarks and preview modal."},{"title":"Full-Stack LMS Analytics Dashboard","level":"Real-World Project","desc":"Three-column dashboard with charts, calendars, and real-time state."}]',
                        1,
                        5,
                    ),
                    (
                        3,
                        "Suresh Kulkarni",
                        "Oracle Database Specialist",
                        "Basic familiarity with tables or spreadsheets",
                        "Oracle SQL, Normalization, Joins, Analytic Functions, Indexing",
                        "Design normalized relational schemas|Write fast bind-variable SQL queries|Master DENSE_RANK and window analytics|Optimize queries using B-tree indexes",
                        "Oracle Database 21c, SQL*Plus, SQL Developer, Python oracledb",
                        '[{"title":"Student Leaderboard Analytic Engine","level":"Mini Project","desc":"Compute global and weekly tie-aware rankings using DENSE_RANK()."},{"title":"Normalized LMS Schema & Trigger Suite","level":"Real-World Project","desc":"Design 20+ relational tables with sequences, triggers, and constraints."}]',
                        1,
                        5,
                    ),
                    (
                        4,
                        "Priya Deshmukh",
                        "Competitive Programming Coach",
                        "Python or any programming basics",
                        "Algorithms, Big-O, Two Pointers, Sliding Window, BFS/DFS, DP",
                        "Analyze time & space complexity|Solve array & sliding window problems|Implement graph traversals (BFS/DFS)|Tackle technical coding interviews",
                        "Python, Visual Algo Traces, Complexity Benchmarks",
                        '[{"title":"Friend Network Path Finder","level":"Mini Project","desc":"Implement BFS shortest connection distance across student social graphs."},{"title":"Sliding Window Telemetry Aggregator","level":"Real-World Project","desc":"Compute O(n) rolling metrics over high-throughput activity streams."}]',
                        0,
                        5,
                    ),
                ]
                for cid, iname, irole, prereq, skills, outcomes, tools, proj, trending, nxt in enrichments:
                    cur.execute(
                        """
                        UPDATE LMS_COURSES
                        SET INSTRUCTOR_NAME = :iname,
                            INSTRUCTOR_ROLE = :irole,
                            PREREQUISITES = :prereq,
                            SKILLS_GAINED = :skills,
                            LEARNING_OUTCOMES = :outcomes,
                            TOOLS_TECH = :tools,
                            REAL_PROJECTS = :proj,
                            IS_TRENDING = :trnd,
                            IS_FREE = 1,
                            NEXT_COURSE_ID = :nxt,
                            UPDATED_AT = CURRENT_TIMESTAMP
                        WHERE COURSE_ID = :cid
                        """,
                        {
                            "iname": iname, "irole": irole, "prereq": prereq,
                            "skills": skills, "outcomes": outcomes, "tools": tools,
                            "proj": proj, "trnd": trending, "nxt": nxt, "cid": cid,
                        },
                    )

                # Course 5: Industry-Ready
                cur.execute("SELECT COUNT(*) FROM LMS_COURSES WHERE COURSE_ID = 5")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        """
                        INSERT INTO LMS_COURSES (
                            COURSE_ID, CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL,
                            DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, INSTRUCTOR_NAME, INSTRUCTOR_ROLE,
                            PREREQUISITES, SKILLS_GAINED, LEARNING_OUTCOMES, TOOLS_TECH, REAL_PROJECTS,
                            IS_PUBLISHED, IS_FEATURED, IS_TRENDING, IS_FREE
                        ) VALUES (
                            5, 1, 'System Design & Production Django + Oracle', 'system-design-django-oracle',
                            'Architect scalable REST APIs, caching, JWT security, and Oracle connection pooling for industry deployments.',
                            'Bridge the gap from coding exercises to production engineering: design resilient Django REST APIs, Oracle connection pools, rate limiting, and horizontal scaling patterns.',
                            'https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=800&q=80',
                            'INDUSTRY_READY', 30, 1800, 'Karthik Subramanian', 'Staff Systems Architect',
                            'Python Programming & Oracle SQL Fundamentals',
                            'System Design, Django REST, Caching, Oracle Pooling, Security Architecture',
                            'Design high-availability REST backends|Configure Oracle connection pooling|Implement JWT, throttling, and RBAC|Prepare for senior system design interviews',
                            'Python, Django, DRF, OracleDB, Redis Patterns',
                            '[{"title":"Rate-Limited Auth Gateway","level":"Mini Project","desc":"Build JWT + OTP throttling middleware protecting API endpoints."},{"title":"Production LMS Architecture Blueprint","level":"Real-World Project","desc":"End-to-end scalable architecture connecting React, DRF, and Oracle."}]',
                            1, 1, 1, 1
                        )
                        """
                    )
                    cur.execute(
                        "INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (17, 5, 'Module 1: Production API Architecture', 'Stateless JWT auth, connection pooling, and rate limiting.', 1, 'ADVANCED')"
                    )
                    cur.execute(
                        """
                        INSERT INTO LMS_LESSONS (
                            LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
                            DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
                            EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS,
                            YOUTUBE_URL, EXT_RESOURCES, PRACTICE_EX, RELATED_TOPICS, IS_PUBLISHED
                        ) VALUES (
                            17, 17, 5, 'Oracle Connection Pooling & API Scalability', 1, 30, 75,
                            'Connection pooling maintains a warm cache of reusable Oracle Database connections across concurrent API requests.',
                            'Opening a fresh TCP + Oracle session per HTTP request adds 30–100ms overhead. Pooling with python-oracledb keeps min/max connections ready so Django REST views respond in single-digit milliseconds.',
                            'Pool min/max sizing, thread safety, automatic health pings, bind-variable cursor caching.',
                            '10x higher request throughput and protection against database connection exhaustion.',
                            'Oversized pools on small database instances can exhaust Oracle PROCESSES parameter.',
                            'Session Pools, Thread-Safe Connection Pools, Read Replicas.',
                            'Inspecting active Oracle pool configuration in Python.',
                            'pool_cfg = {"min": 2, "max": 10, "increment": 1}\nprint("Pool capacity:", pool_cfg["max"], "connections")',
                            'Pool capacity: 10 connections',
                            '- Always release connections via context managers (with pool.acquire() as conn).\n- Use bind variables for soft parsing.',
                            'Q1: Why is connection pooling vital in Django + Oracle?\nA: Avoids repeated handshake overhead and caps concurrent DB sessions.',
                            'https://www.youtube.com/watch?v=xpDnVSmNFX0',
                            'https://python-oracledb.readthedocs.io/|https://www.django-rest-framework.org/',
                            'Write a Python snippet computing optimal pool size for 4 workers with 3 threads each and print the total.',
                            'Connection Pooling, Horizontal Scaling, Caching', 1
                        )
                        """
                    )

                # Enrich existing lessons with external resources & practice exercises
                cur.execute(
                    """
                    UPDATE LMS_LESSONS
                    SET EXT_RESOURCES = NVL(EXT_RESOURCES, 'https://docs.python.org/3/|https://realpython.com/'),
                        PRACTICE_EX = NVL(PRACTICE_EX, 'Modify the lesson code example and print a custom formatted summary for your LMS Student ID.')
                    """
                )

                # Seed sample Reviews & Forum Discussions if empty
                cur.execute("SELECT COUNT(*) FROM LMS_COURSE_REVIEWS")
                if cur.fetchone()[0] == 0:
                    cur.execute("SELECT USER_ID FROM LMS_USERS WHERE EMAIL = 'meera@lms.edu'")
                    meera = cur.fetchone()
                    cur.execute("SELECT USER_ID FROM LMS_USERS WHERE EMAIL = 'rohan@lms.edu'")
                    rohan = cur.fetchone()
                    if meera:
                        cur.execute(
                            "INSERT INTO LMS_COURSE_REVIEWS (COURSE_ID, USER_ID, RATING, FEEDBACK_TAG, REVIEW_TEXT) VALUES (1, :u, 5, 'Clear Theory Notes', 'Best structured beginner-to-advanced Python curriculum with helpful interview Q&As!')",
                            {"u": meera[0]},
                        )
                        cur.execute(
                            "INSERT INTO LMS_COURSE_REVIEWS (COURSE_ID, USER_ID, RATING, FEEDBACK_TAG, REVIEW_TEXT) VALUES (3, :u, 5, 'Practical SQL Labs', 'Oracle analytic functions and sequences explained clearly.')",
                            {"u": meera[0]},
                        )
                        cur.execute(
                            "INSERT INTO LMS_COURSE_DISCUSSIONS (COURSE_ID, USER_ID, TITLE, BODY) VALUES (1, :u, 'Best way to practice Module 7 Dictionaries?', 'Try building a frequency counter for student XP events using dict.get()!')",
                            {"u": meera[0]},
                        )
                    if rohan:
                        cur.execute(
                            "INSERT INTO LMS_COURSE_REVIEWS (COURSE_ID, USER_ID, RATING, FEEDBACK_TAG, REVIEW_TEXT) VALUES (1, :u, 4, 'Great Code Examples', 'Clean examples and expected outputs helped me pass the medium test.')",
                            {"u": rohan[0]},
                        )
                        cur.execute(
                            "INSERT INTO LMS_COURSE_REVIEWS (COURSE_ID, USER_ID, RATING, FEEDBACK_TAG, REVIEW_TEXT) VALUES (2, :u, 5, 'Industry Relevant', 'TypeScript + React hooks section translates straight to real apps.')",
                            {"u": rohan[0]},
                        )

                conn.commit()
                self.stdout.write(self.style.SUCCESS("Course Management Oracle schema & data upgraded!"))
