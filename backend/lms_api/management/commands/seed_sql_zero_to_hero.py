import json
from django.core.management.base import BaseCommand
from lms_api import oracle_db
from lms_api.management.commands.sql_course_content.mod1_2 import MODULE_1, MODULE_2
from lms_api.management.commands.sql_course_content.mod3_4 import MODULE_3, MODULE_4
from lms_api.management.commands.sql_course_content.mod5_6 import MODULE_5, MODULE_6
from lms_api.management.commands.sql_course_content.mod7_8 import MODULE_7, MODULE_8

COURSE_SLUG = "sql-database-development-zero-to-hero"
COURSE_TITLE = "SQL & Database Development – Zero to Hero"

SQL_TOPIC_MCQS = [
    ("What is Data and Database?", "EASY", "Which special 1-row system table in Oracle is used to evaluate expressions or call functions like SYSDATE?", ["DUAL", "DUMMY", "SYS_ONE", "META"], "DUAL", "DUAL is Oracle's built-in 1-row, 1-column dummy table."),
    ("What is RDBMS?", "EASY", "What do Degree and Cardinality represent in an RDBMS table?", ["Column count and Row count", "Row count and Index count", "PK count and FK count", "Disk size and RAM size"], "Column count and Row count", "Degree equals the number of attributes (columns) and Cardinality equals the number of tuples (rows)."),
    ("Types of SQL Commands", "EASY", "Which SQL command category automatically performs an implicit COMMIT in Oracle?", ["DDL (CREATE, ALTER, DROP, TRUNCATE)", "DQL (SELECT)", "DML (INSERT, UPDATE)", "TCL (SAVEPOINT)"], "DDL (CREATE, ALTER, DROP, TRUNCATE)", "All DDL commands in Oracle issue an implicit COMMIT before and after execution."),
    ("Introduction to Oracle Database", "MEDIUM", "How does Oracle treat an empty string literal '' in VARCHAR2 comparisons?", ["Identical to NULL", "As a single space", "As integer 0", "Throws ORA-00900"], "Identical to NULL", "In Oracle SQL, empty string '' behaves identically to NULL—always use IS NULL."),
    ("INSERT Command", "MEDIUM", "Which syntax inserts multiple literal rows in a single Oracle 19c/21c SQL statement?", ["INSERT ALL INTO t (...) VALUES (...) SELECT 1 FROM DUAL", "INSERT INTO t VALUES (...), (...)", "BULK INSERT VALUES (...)", "MULTI INSERT INTO t"], "INSERT ALL INTO t (...) VALUES (...) SELECT 1 FROM DUAL", "Oracle uses INSERT ALL ... SELECT 1 FROM DUAL for multi-row literal inserts."),
    ("SELECT Command", "MEDIUM", "Which logical execution order does Oracle follow when evaluating a SELECT query?", ["FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY", "SELECT -> FROM -> WHERE -> ORDER BY", "WHERE -> FROM -> SELECT -> GROUP BY", "ORDER BY -> SELECT -> FROM -> WHERE"], "FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY", "ORDER BY executes after SELECT (so aliases work there), while WHERE runs before SELECT."),
    ("WHERE Clause", "MEDIUM", "What happens when evaluating WHERE col NOT IN (1, 2, NULL) in SQL?", ["Returns ZERO rows", "Returns all rows except 1 and 2", "Returns only NULL rows", "Throws syntax error"], "Returns ZERO rows", "Because x != NULL evaluates to UNKNOWN, the entire NOT IN chain becomes UNKNOWN."),
    ("ORDER BY Clause", "MEDIUM", "Where do NULL values appear by default in Oracle when sorting ASC?", ["LAST (Oracle sorts NULLs highest)", "FIRST", "Randomly", "NULL rows are hidden"], "LAST (Oracle sorts NULLs highest)", "Oracle treats NULL as the largest value—LAST in ASC and FIRST in DESC unless NULLS FIRST/LAST is given."),
    ("Primary Key", "EASY", "How many Primary Keys can a single relational table define?", ["At most ONE (though it may be composite)", "Up to 5", "One per column", "Unlimited"], "At most ONE (though it may be composite)", "Only one Primary Key constraint is permitted per table, though it can span multiple columns."),
    ("Foreign Key", "MEDIUM", "Which Oracle error code occurs when deleting a parent row referenced by an active child Foreign Key without CASCADE?", ["ORA-02292", "ORA-00001", "ORA-01400", "ORA-00942"], "ORA-02292", "ORA-02292 indicates integrity constraint violated - child record found."),
    ("Unique Constraint", "MEDIUM", "In Oracle, can multiple rows store NULL inside a single-column UNIQUE constraint?", ["Yes, multiple NULLs are permitted", "No, only one NULL is permitted", "Throws ORA-01400", "Turns NULL into 0"], "Yes, multiple NULLs are permitted", "Because NULL != NULL in SQL, Oracle permits multiple NULLs in a single-column UNIQUE column."),
    ("CHECK Constraint", "MEDIUM", "Which expression is FORBIDDEN inside an Oracle table CHECK constraint?", ["SYSDATE or subqueries", "BETWEEN 0 AND 100", "IN ('A', 'B')", "end_date >= start_date"], "SYSDATE or subqueries", "CHECK constraints must be deterministic per row and cannot reference SYSDATE, USER, or subqueries."),
    ("TRUNCATE Command", "EASY", "Which statement accurately compares DELETE and TRUNCATE in Oracle?", ["DELETE is rollback-able DML; TRUNCATE is auto-committing DDL", "TRUNCATE supports WHERE", "DELETE resets High-Water Mark", "TRUNCATE fires row triggers"], "DELETE is rollback-able DML; TRUNCATE is auto-committing DDL", "DELETE is DML supporting WHERE and ROLLBACK; TRUNCATE is DDL clearing all rows and resetting HWM."),
    ("Aggregate Functions", "MEDIUM", "Given row scores (100, 80, NULL, NULL), what does AVG(score) return in SQL?", ["90", "45", "60", "NULL"], "90", "Aggregates other than COUNT(*) ignore NULL values cleanly: (100 + 80) / 2 = 90."),
    ("Single Row Functions", "EASY", "Which operator concatenates multiple character expressions in Oracle SQL?", ["|| (double pipe)", "+", "&", "CONCAT(a, b, c)"], "|| (double pipe)", "Oracle concatenates strings using || (CONCAT takes strictly 2 arguments)."),
    ("GROUP BY Clause", "MEDIUM", "Why does `SELECT course_id, title, COUNT(*) FROM lms_modules GROUP BY course_id` raise ORA-00979?", ["TITLE is neither aggregated nor listed in GROUP BY", "COUNT(*) cannot follow GROUP BY", "COURSE_ID cannot be PK", "Missing HAVING clause"], "TITLE is neither aggregated nor listed in GROUP BY", "Every non-aggregated column in SELECT must appear in GROUP BY."),
    ("HAVING Clause", "EASY", "Which query pattern finds duplicate email addresses in a table?", ["SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1", "SELECT email FROM users WHERE COUNT(*) > 1", "SELECT DISTINCT email FROM users", "SELECT email FROM users ORDER BY email"], "SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1", "HAVING filters grouped counts after GROUP BY runs."),
    ("Date Functions", "MEDIUM", "In Oracle, how do you strip hours, minutes, and seconds from SYSDATE to compare pure dates?", ["TRUNC(SYSDATE)", "DATEONLY(SYSDATE)", "FLOOR(SYSDATE)", "SUBSTR(SYSDATE, 1, 10)"], "TRUNC(SYSDATE)", "TRUNC(date) resets time components back to midnight 00:00:00."),
    ("INNER JOIN", "EASY", "What happens to unmatched rows in BOTH tables during an INNER JOIN?", ["They are discarded from the output", "Left unmatched rows stay with NULLs", "Right unmatched rows stay with NULLs", "Both stay with NULLs"], "They are discarded from the output", "INNER JOIN keeps strictly rows matching on both sides."),
    ("LEFT JOIN", "HARD", "Why does putting `WHERE right_tbl.status = 'ACTIVE'` after `LEFT JOIN right_tbl` defeat the LEFT JOIN?", ["It filters out the NULL-padded unmatched left rows", "Syntax error in Oracle", "Converts it to CROSS JOIN", "Duplicates left rows"], "It filters out the NULL-padded unmatched left rows", "Place right-table filters inside the ON clause when preserving unmatched left rows."),
    ("FULL OUTER JOIN", "MEDIUM", "In `A FULL OUTER JOIN B`, how do you isolate ONLY rows missing from either A or B?", ["WHERE A.id IS NULL OR B.id IS NULL", "WHERE A.id = B.id", "WHERE A.id IS NULL AND B.id IS NULL", "USING NATURAL JOIN"], "WHERE A.id IS NULL OR B.id IS NULL", "Rows missing in A have A.id IS NULL; rows missing in B have B.id IS NULL."),
    ("SELF JOIN", "MEDIUM", "When pairing rows in the same table with a SELF JOIN, which condition avoids mirror duplicates like (A,B) and (B,A)?", ["a.id < b.id", "a.id != b.id", "a.id = b.id", "a.id IS NOT NULL"], "a.id < b.id", "Strictly `<` keeps each distinct pair once and excludes self-pairing."),
    ("Correlated Subqueries", "MEDIUM", "Why is `NOT EXISTS` generally preferred over `NOT IN` when a subquery might contain NULLs?", ["NOT EXISTS is immune to NULL UNKNOWN traps and short-circuits", "NOT IN only works on numbers", "NOT EXISTS sorts automatically", "NOT IN is deprecated in Oracle"], "NOT EXISTS is immune to NULL UNKNOWN traps and short-circuits", "NOT EXISTS ignores NULLs safely and stops scanning on the first hit."),
    ("Set Operators", "EASY", "Which Set Operator combines two queries WITHOUT sorting or removing duplicates for maximum speed?", ["UNION ALL", "UNION", "INTERSECT", "MINUS"], "UNION ALL", "UNION ALL appends results directly without costly sort/hash deduplication."),
    ("Views", "MEDIUM", "What happens when a standard View is queried in Oracle?", ["Oracle executes the stored SELECT query dynamically against base tables", "Oracle reads pre-cached rows from the view", "Base table locks exclusively", "View triggers fire automatically"], "Oracle executes the stored SELECT query dynamically against base tables", "Only Materialized Views cache physical rows; standard Views evaluate dynamically."),
    ("Indexes", "HARD", "Given composite index IDX(COURSE_ID, DIFFICULTY), which filter best leverages the Leftmost Prefix?", ["WHERE COURSE_ID = 1 AND DIFFICULTY = 'EASY'", "WHERE DIFFICULTY = 'EASY'", "WHERE LOWER(DIFFICULTY) = 'easy'", "WHERE XP_REWARD > 500"], "WHERE COURSE_ID = 1 AND DIFFICULTY = 'EASY'", "The leading column COURSE_ID allows direct B-Tree range traversal."),
    ("Sequences", "MEDIUM", "What happens to a consumed `seq.NEXTVAL` number if the surrounding INSERT later executes `ROLLBACK`?", ["The sequence number is NOT rolled back (leaving a gap)", "Sequence decrements by 1", "Oracle throws ORA-08002", "Sequence resets to START WITH"], "The sequence number is NOT rolled back (leaving a gap)", "Sequences are non-transactional for lock-free concurrency; gaps after rollback are normal."),
    ("Transactions", "EASY", "When does a new transaction begin implicitly in Oracle SQL?", ["On the first executable DML statement", "Only after BEGIN TRANSACTION", "On SELECT * FROM DUAL", "When creating a Synonym"], "On the first executable DML statement", "Oracle implicitly starts a transaction at the first INSERT/UPDATE/DELETE/MERGE."),
    ("PL/SQL Blocks", "MEDIUM", "Where must `WHEN OTHERS THEN` be placed in a PL/SQL EXCEPTION block?", ["As the very last exception handler", "At the top before NO_DATA_FOUND", "Inside DECLARE", "Inside BEGIN before END;"], "As the very last exception handler", "Oracle requires WHEN OTHERS to be the final handler in EXCEPTION."),
    ("Cursors", "EASY", "In a manual PL/SQL cursor loop, where should `EXIT WHEN cur%NOTFOUND;` be placed?", ["Immediately after FETCH cur INTO ...", "At the top before FETCH", "After CLOSE cur", "Only inside EXCEPTION"], "Immediately after FETCH cur INTO ...", "Checking right after FETCH prevents processing the final row twice."),
    ("Functions", "MEDIUM", "What error occurs if a PL/SQL Function invoked inside SELECT attempts an INSERT or UPDATE?", ["ORA-14551: cannot perform a DML operation inside a query", "ORA-00942", "ORA-02290", "ORA-01403"], "ORA-14551: cannot perform a DML operation inside a query", "SQL-invoked functions must obey purity rules (no non-autonomous DML)."),
    ("Triggers", "HARD", "What triggers `ORA-04091: table is mutating` in Oracle?", ["A FOR EACH ROW trigger querying the same table being modified", "Missing PRIMARY KEY", "Forgetting COMMIT inside a trigger", "Truncating a view"], "A FOR EACH ROW trigger querying the same table being modified", "Row-level triggers cannot query their own mutating table mid-statement."),
    ("Database Design and Relationships", "MEDIUM", "Which Normal Form eliminates Transitive Dependencies (A -> B -> C) among non-key attributes?", ["3rd Normal Form (3NF)", "1st Normal Form (1NF)", "2nd Normal Form (2NF)", "Unnormalized Form"], "3rd Normal Form (3NF)", "3NF removes non-key-to-non-key transitive dependencies cleanly."),
]


class Command(BaseCommand):
    help = "Create and seed the complete 'SQL & Database Development – Zero to Hero' 8-module, 61-topic Oracle course."

    def handle(self, *args, **options):
        oracle_db.init_oracle_client()
        pool = oracle_db.get_pool()

        # 1. Ensure FULL_SECTIONS_JSON column exists on LMS_LESSONS
        with pool.acquire() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM user_tab_columns WHERE table_name = 'LMS_LESSONS' AND column_name = 'FULL_SECTIONS_JSON'"
                )
                if cur.fetchone()[0] == 0:
                    cur.execute("ALTER TABLE LMS_LESSONS ADD (FULL_SECTIONS_JSON CLOB)")
                    conn.commit()

        # 2. Ensure 'Databases' category exists
        cat = oracle_db.query_one("SELECT CATEGORY_ID FROM LMS_CATEGORIES WHERE LOWER(NAME) = 'databases'")
        if not cat:
            cat_id = oracle_db.execute_returning_id(
                "INSERT INTO LMS_CATEGORIES (NAME, SLUG, ICON_NAME, DESCRIPTION) VALUES ('Databases', 'databases', 'Database', 'Oracle SQL, PL/SQL, and Relational Modeling') RETURNING CATEGORY_ID INTO :out_id",
                {},
            )
        else:
            cat_id = cat["category_id"]

        # 3. Create or update Course
        existing_course = oracle_db.query_one("SELECT COURSE_ID FROM LMS_COURSES WHERE SLUG = :s", {"s": COURSE_SLUG})
        course_payload = {
            "cat_id": cat_id,
            "title": COURSE_TITLE,
            "slug": COURSE_SLUG,
            "sdesc": "Complete 8-module, 61-topic Oracle SQL & PL/SQL mastery—every concept taught from zero to hero with syntax, sample data, outputs, exercises, and interview Q&A.",
            "fdesc": "Learn Database Fundamentals, SQL CRUD, Constraints, Functions, Joins, Subqueries, Views, Indexes, Sequences, Transactions, full PL/SQL Programming, and 4 Real-World Database Projects in Oracle SQL—100% free.",
            "thumb": "https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&fit=crop&w=900&q=80",
            "diff": "BEGINNER",
            "hrs": 45,
            "xp": 1200,
            "instr": "Prof. Karthik Rao",
            "irole": "Principal Oracle Database Architect",
            "prereq": "None — Starts from absolute zero (no prior coding or SQL needed).",
            "skills": "Oracle SQL, Relational Modeling (1NF-3NF), Constraints, Joins & Subqueries, Views & Indexes, ACID Transactions, PL/SQL Procedures & Triggers, Capstone Schema Design",
            "outcomes": "Design 3NF relational Oracle databases|Write complex Joins, Subqueries, Aggregates, and Window analytics|Automate business rules using PL/SQL Procedures, Functions, Cursors & Triggers|Build 4 portfolio-grade SQL databases",
            "tools": "Oracle Database 21c XE, Oracle SQL, PL/SQL, SQL*Plus, Python oracledb, EXPLAIN PLAN",
            "projects": json.dumps([
                {"title": "Student Management Database", "desc": "Normalized M:N enrollment & transcript schema with GPA analytics."},
                {"title": "Employee & Payroll System", "desc": "Self-referencing manager hierarchy & per-dept DENSE_RANK analytics."},
                {"title": "Library Circulation & Fines DB", "desc": "Physical book copy tracking & date-math fine engine."},
                {"title": "E-Commerce Orders & Capstone", "desc": "Atomic stock guard, snapshot unit prices, Views & PL/SQL procedure API."},
            ]),
        }

        if existing_course:
            course_id = existing_course["course_id"]
            oracle_db.execute(
                """
                UPDATE LMS_COURSES
                SET CATEGORY_ID = :cat_id, TITLE = :title, SHORT_DESC = :sdesc, FULL_DESC = :fdesc,
                    THUMBNAIL_URL = :thumb, DIFFICULTY = :diff, ESTIMATED_HOURS = :hrs, XP_REWARD = :xp,
                    IS_PUBLISHED = 1, IS_FEATURED = 1, IS_TRENDING = 1, IS_FREE = 1,
                    INSTRUCTOR_NAME = :instr, INSTRUCTOR_ROLE = :irole, PREREQUISITES = :prereq,
                    SKILLS_GAINED = :skills, LEARNING_OUTCOMES = :outcomes, TOOLS_TECH = :tools, REAL_PROJECTS = :projects,
                    UPDATED_AT = CURRENT_TIMESTAMP
                WHERE COURSE_ID = :cid
                """,
                {**{k: v for k, v in course_payload.items() if k != "slug"}, "cid": course_id},
            )
        else:
            course_id = oracle_db.execute_returning_id(
                """
                INSERT INTO LMS_COURSES
                    (CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL, DIFFICULTY,
                     ESTIMATED_HOURS, XP_REWARD, IS_PUBLISHED, IS_FEATURED, IS_TRENDING, IS_FREE,
                     INSTRUCTOR_NAME, INSTRUCTOR_ROLE, PREREQUISITES, SKILLS_GAINED, LEARNING_OUTCOMES,
                     TOOLS_TECH, REAL_PROJECTS)
                VALUES
                    (:cat_id, :title, :slug, :sdesc, :fdesc, :thumb, :diff,
                     :hrs, :xp, 1, 1, 1, 1,
                     :instr, :irole, :prereq, :skills, :outcomes, :tools, :projects)
                RETURNING COURSE_ID INTO :out_id
                """,
                course_payload,
            )

        # 4. Seed all 8 Modules and all 61 Topics idempotently
        modules = [MODULE_1, MODULE_2, MODULE_3, MODULE_4, MODULE_5, MODULE_6, MODULE_7, MODULE_8]
        total_topics = 0

        for m_idx, mod in enumerate(modules, start=1):
            ex_mod = oracle_db.query_one(
                "SELECT MODULE_ID FROM LMS_MODULES WHERE COURSE_ID = :cid AND MODULE_ORDER = :mord",
                {"cid": course_id, "mord": m_idx},
            )
            if ex_mod:
                mod_id = ex_mod["module_id"]
                oracle_db.execute(
                    "UPDATE LMS_MODULES SET TITLE = :t, DESCRIPTION = :d, LEVEL_STAGE = :st WHERE MODULE_ID = :mid",
                    {"t": mod["title"], "d": mod["description"], "st": mod["level_stage"], "mid": mod_id},
                )
            else:
                mod_id = oracle_db.execute_returning_id(
                    """
                    INSERT INTO LMS_MODULES (COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE)
                    VALUES (:cid, :t, :d, :mord, :st)
                    RETURNING MODULE_ID INTO :out_id
                    """,
                    {"cid": course_id, "t": mod["title"], "d": mod["description"], "mord": m_idx, "st": mod["level_stage"]},
                )

            for l_idx, tp in enumerate(mod["topics"], start=1):
                total_topics += 1
                full_obj = {"topic_title": tp["title"], **tp}
                full_json = json.dumps(full_obj, ensure_ascii=False)
                expl_combined = f"Learning Objectives:\n{tp['learning_objectives']}\n\nIntroduction:\n{tp['introduction']}\n\nDetailed Theory:\n{tp['detailed_theory']}\n\nKey Concepts:\n{tp['key_concepts']}\n\nTopic Summary:\n{tp['topic_summary']}"
                adv_combined = tp["advantages_and_disadvantages"]
                examples_combined = f"Syntax:\n{tp['syntax']}\n\nSyntax Explanation:\n{tp['syntax_explanation']}\n\nSample Data:\n{tp['sample_tables_and_data']}\n\nExamples:\n{tp['practical_examples']}\n\nStep-by-Step:\n{tp['step_by_step_explanation']}"

                lesson_binds = {
                    "mid": mod_id,
                    "cid": course_id,
                    "title": tp["title"],
                    "lord": l_idx,
                    "dur": 20,
                    "xp": 30,
                    "def_t": tp["definition"],
                    "exp_t": expl_combined,
                    "feat_t": tp["features_and_types"],
                    "adv_t": adv_combined,
                    "dis_t": tp["common_mistakes"],
                    "typ_t": tp["real_world_applications"],
                    "ex_t": examples_combined,
                    "code": tp["practical_examples"],
                    "outp": tp["expected_output"],
                    "imp": tp["important_points"],
                    "iqs": tp["interview_qa"],
                    "prex": tp["practice_exercises"],
                    "fsj": full_json,
                    "yt": mod["youtube"],
                    "extr": "https://docs.oracle.com/en/database/oracle/oracle-database/21/sqlrf/",
                    "rel": mod["title"],
                }

                ex_lsn = oracle_db.query_one(
                    "SELECT LESSON_ID FROM LMS_LESSONS WHERE MODULE_ID = :mid AND LESSON_ORDER = :lord",
                    {"mid": mod_id, "lord": l_idx},
                )
                if ex_lsn:
                    oracle_db.execute(
                        """
                        UPDATE LMS_LESSONS
                        SET TITLE = :title, DURATION_MIN = :dur, XP_REWARD = :xp,
                            DEFINITION_TXT = :def_t, EXPLANATION_TXT = :exp_t, FEATURES_TXT = :feat_t,
                            ADVANTAGES_TXT = :adv_t, DISADV_TXT = :dis_t, TYPES_TXT = :typ_t,
                            EXAMPLES_TXT = :ex_t, CODE_SNIPPET = :code, EXPECTED_OUTPUT = :outp,
                            IMPORTANT_PTS = :imp, INTERVIEW_QS = :iqs, PRACTICE_EX = :prex,
                            FULL_SECTIONS_JSON = :fsj, YOUTUBE_URL = :yt, EXT_RESOURCES = :extr,
                            RELATED_TOPICS = :rel, IS_PUBLISHED = 1, UPDATED_AT = CURRENT_TIMESTAMP
                        WHERE LESSON_ID = :lid
                        """,
                        {**{k: v for k, v in lesson_binds.items() if k not in ("mid", "cid", "lord")}, "lid": ex_lsn["lesson_id"]},
                    )
                else:
                    oracle_db.execute(
                        """
                        INSERT INTO LMS_LESSONS
                            (MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
                             DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT,
                             TYPES_TXT, EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS,
                             INTERVIEW_QS, PRACTICE_EX, FULL_SECTIONS_JSON, YOUTUBE_URL, EXT_RESOURCES,
                             RELATED_TOPICS, IS_PUBLISHED)
                        VALUES
                            (:mid, :cid, :title, :lord, :dur, :xp,
                             :def_t, :exp_t, :feat_t, :adv_t, :dis_t,
                             :typ_t, :ex_t, :code, :outp, :imp,
                             :iqs, :prex, :fsj, :yt, :extr, :rel, 1)
                        """,
                        lesson_binds,
                    )

        # 5. Seed Topic-Wise MCQs for the new course
        q_added = 0
        for topic_tag, diff, prompt, opts, corr, expl in SQL_TOPIC_MCQS:
            exists_q = oracle_db.query_one(
                "SELECT QUESTION_ID FROM LMS_QUESTIONS WHERE COURSE_ID = :cid AND DBMS_LOB.SUBSTR(PROMPT_TEXT, 300, 1) = :pr",
                {"cid": course_id, "pr": prompt[:300]},
            )
            if not exists_q:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_QUESTIONS
                        (COURSE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT,
                         OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE, IS_ACTIVE)
                    VALUES (:cid, :tp, 'MCQ', :df, :pr, :opt, :cor, :exp, 20, 1)
                    """,
                    {
                        "cid": course_id,
                        "tp": topic_tag[:80],
                        "df": diff,
                        "pr": prompt,
                        "opt": json.dumps(opts),
                        "cor": corr,
                        "exp": expl,
                    },
                )
                q_added += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Course '{COURSE_TITLE}' (COURSE_ID={course_id}) seeded cleanly with {len(modules)} modules, {total_topics} full 20-section topics, and {q_added} new MCQs!"
            )
        )
