import datetime
import json
from django.core.management.base import BaseCommand
from lms_api import oracle_db


class Command(BaseCommand):
    help = "Safely upgrade Oracle LMS schema with Smart Learning & Practical Developer Training modules (no data loss)."

    def handle(self, *args, **options):
        oracle_db.init_oracle_client()
        pool = oracle_db.get_pool()

        with pool.acquire() as conn:
            with conn.cursor() as cur:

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

                # 1. AI-Based Learning Roadmap Tables
                ensure_table(
                    "LMS_ROADMAPS",
                    """
                    CREATE TABLE LMS_ROADMAPS (
                        ROADMAP_ID      NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        CAREER_GOAL     VARCHAR2(120) NOT NULL,
                        SKILL_LEVEL     VARCHAR2(20) DEFAULT 'BEGINNER' NOT NULL,
                        INTERESTS_TEXT  VARCHAR2(500),
                        COMPLETION_PCT  NUMBER(5,2) DEFAULT 0 NOT NULL,
                        AI_RATIONALE    CLOB,
                        CREATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        UPDATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_RM_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT CK_LMS_RM_LVL CHECK (SKILL_LEVEL IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED'))
                    )
                    """,
                    "SEQ_LMS_ROADMAPS",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_ROADMAPS_BI
                    BEFORE INSERT ON LMS_ROADMAPS FOR EACH ROW
                    BEGIN
                        IF :NEW.ROADMAP_ID IS NULL THEN
                            SELECT SEQ_LMS_ROADMAPS.NEXTVAL INTO :NEW.ROADMAP_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_RM_USR ON LMS_ROADMAPS(USER_ID)"],
                )

                ensure_table(
                    "LMS_ROADMAP_STEPS",
                    """
                    CREATE TABLE LMS_ROADMAP_STEPS (
                        STEP_ID         NUMBER(10) PRIMARY KEY,
                        ROADMAP_ID      NUMBER(10) NOT NULL,
                        STEP_ORDER      NUMBER(4) NOT NULL,
                        STEP_TYPE       VARCHAR2(24) NOT NULL,
                        TITLE           VARCHAR2(200) NOT NULL,
                        DESCRIPTION     VARCHAR2(600),
                        COURSE_ID       NUMBER(10),
                        SKILL_TAG       VARCHAR2(80),
                        RESOURCE_URL    VARCHAR2(400),
                        ESTIMATED_HOURS NUMBER(5,1) DEFAULT 4 NOT NULL,
                        IS_COMPLETED    NUMBER(1) DEFAULT 0 NOT NULL,
                        COMPLETED_AT    TIMESTAMP,
                        CONSTRAINT FK_LMS_RMS_RM FOREIGN KEY (ROADMAP_ID) REFERENCES LMS_ROADMAPS(ROADMAP_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_RMS_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE SET NULL,
                        CONSTRAINT CK_LMS_RMS_CMP CHECK (IS_COMPLETED IN (0, 1))
                    )
                    """,
                    "SEQ_LMS_ROADMAP_STEPS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_ROADMAP_STEPS_BI
                    BEFORE INSERT ON LMS_ROADMAP_STEPS FOR EACH ROW
                    BEGIN
                        IF :NEW.STEP_ID IS NULL THEN
                            SELECT SEQ_LMS_ROADMAP_STEPS.NEXTVAL INTO :NEW.STEP_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_RMS_RM ON LMS_ROADMAP_STEPS(ROADMAP_ID, STEP_ORDER)"],
                )

                ensure_table(
                    "LMS_INITIAL_ASSESSMENTS",
                    """
                    CREATE TABLE LMS_INITIAL_ASSESSMENTS (
                        DIAG_ID             NUMBER(10) PRIMARY KEY,
                        USER_ID             NUMBER(10) NOT NULL,
                        CAREER_GOAL         VARCHAR2(120) NOT NULL,
                        SCORE_PCT           NUMBER(5,2) NOT NULL,
                        ASSESSED_LEVEL      VARCHAR2(20) NOT NULL,
                        SKILL_SNAPSHOT_JSON CLOB,
                        CREATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_DIAG_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_INIT_ASSESS",
                    10,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_INIT_ASSESS_BI
                    BEFORE INSERT ON LMS_INITIAL_ASSESSMENTS FOR EACH ROW
                    BEGIN
                        IF :NEW.DIAG_ID IS NULL THEN
                            SELECT SEQ_LMS_INIT_ASSESS.NEXTVAL INTO :NEW.DIAG_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 2. Skill Gap Analyzer Tables
                ensure_table(
                    "LMS_CAREER_BENCHMARKS",
                    """
                    CREATE TABLE LMS_CAREER_BENCHMARKS (
                        BENCHMARK_ID    NUMBER(10) PRIMARY KEY,
                        CAREER_ROLE     VARCHAR2(120) NOT NULL,
                        DESCRIPTION     VARCHAR2(400),
                        SKILLS_JSON     CLOB NOT NULL,
                        COURSE_IDS_JSON VARCHAR2(200),
                        CONSTRAINT UK_LMS_CB_ROLE UNIQUE (CAREER_ROLE)
                    )
                    """,
                    "SEQ_LMS_CAREER_BENCH",
                    20,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CAREER_BENCH_BI
                    BEFORE INSERT ON LMS_CAREER_BENCHMARKS FOR EACH ROW
                    BEGIN
                        IF :NEW.BENCHMARK_ID IS NULL THEN
                            SELECT SEQ_LMS_CAREER_BENCH.NEXTVAL INTO :NEW.BENCHMARK_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_SKILL_PROFILES",
                    """
                    CREATE TABLE LMS_SKILL_PROFILES (
                        SKILL_PROF_ID   NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        SKILL_NAME      VARCHAR2(80) NOT NULL,
                        CURRENT_SCORE   NUMBER(5,1) DEFAULT 0 NOT NULL,
                        TARGET_SCORE    NUMBER(5,1) DEFAULT 80 NOT NULL,
                        SOURCE_SUMMARY  VARCHAR2(200),
                        UPDATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_SP_US UNIQUE (USER_ID, SKILL_NAME),
                        CONSTRAINT FK_LMS_SP_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_SKILL_PROF",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_SKILL_PROF_BI
                    BEFORE INSERT ON LMS_SKILL_PROFILES FOR EACH ROW
                    BEGIN
                        IF :NEW.SKILL_PROF_ID IS NULL THEN
                            SELECT SEQ_LMS_SKILL_PROF.NEXTVAL INTO :NEW.SKILL_PROF_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_SKILL_HISTORY",
                    """
                    CREATE TABLE LMS_SKILL_HISTORY (
                        HISTORY_ID      NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        SKILL_NAME      VARCHAR2(80) NOT NULL,
                        SCORE_VALUE     NUMBER(5,1) NOT NULL,
                        RECORDED_AT     TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_SH_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_SKILL_HIST",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_SKILL_HIST_BI
                    BEFORE INSERT ON LMS_SKILL_HISTORY FOR EACH ROW
                    BEGIN
                        IF :NEW.HISTORY_ID IS NULL THEN
                            SELECT SEQ_LMS_SKILL_HIST.NEXTVAL INTO :NEW.HISTORY_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_SH_USR ON LMS_SKILL_HISTORY(USER_ID, RECORDED_AT)"],
                )

                # 3 & 4. Adaptive Learning & Smart Revision + Notifications
                ensure_table(
                    "LMS_ADAPTIVE_TOPIC_STATS",
                    """
                    CREATE TABLE LMS_ADAPTIVE_TOPIC_STATS (
                        STAT_ID         NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        TOPIC_TAG       VARCHAR2(80) NOT NULL,
                        CURRENT_LEVEL   VARCHAR2(20) DEFAULT 'BEGINNER' NOT NULL,
                        MASTERY_SCORE   NUMBER(5,1) DEFAULT 50 NOT NULL,
                        CORRECT_STREAK  NUMBER(4) DEFAULT 0 NOT NULL,
                        ATTEMPT_COUNT   NUMBER(6) DEFAULT 0 NOT NULL,
                        MISTAKE_COUNT   NUMBER(6) DEFAULT 0 NOT NULL,
                        LAST_PRACTICED  TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_ATS_UT UNIQUE (USER_ID, TOPIC_TAG),
                        CONSTRAINT FK_LMS_ATS_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT CK_LMS_ATS_LVL CHECK (CURRENT_LEVEL IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED'))
                    )
                    """,
                    "SEQ_LMS_ADAPTIVE_STATS",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_ADAPT_STATS_BI
                    BEFORE INSERT ON LMS_ADAPTIVE_TOPIC_STATS FOR EACH ROW
                    BEGIN
                        IF :NEW.STAT_ID IS NULL THEN
                            SELECT SEQ_LMS_ADAPTIVE_STATS.NEXTVAL INTO :NEW.STAT_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_FLASHCARDS",
                    """
                    CREATE TABLE LMS_FLASHCARDS (
                        CARD_ID         NUMBER(10) PRIMARY KEY,
                        COURSE_ID       NUMBER(10),
                        TOPIC_TAG       VARCHAR2(80) NOT NULL,
                        FRONT_TEXT      VARCHAR2(500) NOT NULL,
                        BACK_TEXT       CLOB NOT NULL,
                        DIFFICULTY      VARCHAR2(20) DEFAULT 'BEGINNER' NOT NULL,
                        CREATED_BY      NUMBER(10),
                        CREATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_FC_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE SET NULL,
                        CONSTRAINT FK_LMS_FC_USR FOREIGN KEY (CREATED_BY) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_FLASHCARDS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_FLASHCARDS_BI
                    BEFORE INSERT ON LMS_FLASHCARDS FOR EACH ROW
                    BEGIN
                        IF :NEW.CARD_ID IS NULL THEN
                            SELECT SEQ_LMS_FLASHCARDS.NEXTVAL INTO :NEW.CARD_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_REVISION_QUEUE",
                    """
                    CREATE TABLE LMS_REVISION_QUEUE (
                        REVISION_ID     NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        TOPIC_TAG       VARCHAR2(80) NOT NULL,
                        SOURCE_TYPE     VARCHAR2(24) NOT NULL,
                        QUESTION_ID     NUMBER(10),
                        CARD_ID         NUMBER(10),
                        EASE_FACTOR     NUMBER(4,2) DEFAULT 2.50 NOT NULL,
                        INTERVAL_DAYS   NUMBER(5) DEFAULT 1 NOT NULL,
                        REPETITIONS     NUMBER(4) DEFAULT 0 NOT NULL,
                        MISTAKE_COUNT   NUMBER(4) DEFAULT 1 NOT NULL,
                        NEXT_REVIEW_AT  TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        LAST_REVIEWED_AT TIMESTAMP,
                        STATUS          VARCHAR2(16) DEFAULT 'DUE' NOT NULL,
                        CONSTRAINT FK_LMS_RQ_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_RQ_Q FOREIGN KEY (QUESTION_ID) REFERENCES LMS_QUESTIONS(QUESTION_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_RQ_C FOREIGN KEY (CARD_ID) REFERENCES LMS_FLASHCARDS(CARD_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_REVISION_Q",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_REVISION_Q_BI
                    BEFORE INSERT ON LMS_REVISION_QUEUE FOR EACH ROW
                    BEGIN
                        IF :NEW.REVISION_ID IS NULL THEN
                            SELECT SEQ_LMS_REVISION_Q.NEXTVAL INTO :NEW.REVISION_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_RQ_UD ON LMS_REVISION_QUEUE(USER_ID, NEXT_REVIEW_AT)"],
                )

                ensure_table(
                    "LMS_NOTIFICATIONS",
                    """
                    CREATE TABLE LMS_NOTIFICATIONS (
                        NOTIF_ID        NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        NOTIF_TYPE      VARCHAR2(30) NOT NULL,
                        TITLE           VARCHAR2(180) NOT NULL,
                        MESSAGE         VARCHAR2(600) NOT NULL,
                        LINK_URL        VARCHAR2(300),
                        IS_READ         NUMBER(1) DEFAULT 0 NOT NULL,
                        CREATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_NTF_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT CK_LMS_NTF_RD CHECK (IS_READ IN (0, 1))
                    )
                    """,
                    "SEQ_LMS_NOTIFICATIONS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_NOTIFICATIONS_BI
                    BEFORE INSERT ON LMS_NOTIFICATIONS FOR EACH ROW
                    BEGIN
                        IF :NEW.NOTIF_ID IS NULL THEN
                            SELECT SEQ_LMS_NOTIFICATIONS.NEXTVAL INTO :NEW.NOTIF_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_NTF_UR ON LMS_NOTIFICATIONS(USER_ID, IS_READ, CREATED_AT)"],
                )

                # 5. Built-in Coding Playground
                ensure_table(
                    "LMS_CODE_PROBLEMS",
                    """
                    CREATE TABLE LMS_CODE_PROBLEMS (
                        PROBLEM_ID          NUMBER(10) PRIMARY KEY,
                        COURSE_ID           NUMBER(10),
                        LESSON_ID           NUMBER(10),
                        TITLE               VARCHAR2(180) NOT NULL,
                        SLUG                VARCHAR2(180) NOT NULL,
                        DIFFICULTY          VARCHAR2(20) DEFAULT 'EASY' NOT NULL,
                        CATEGORY            VARCHAR2(80) DEFAULT 'Algorithms' NOT NULL,
                        DESCRIPTION         CLOB NOT NULL,
                        CONSTRAINTS_TEXT    VARCHAR2(500),
                        STARTER_CODE_JSON   CLOB NOT NULL,
                        TEST_CASES_JSON     CLOB NOT NULL,
                        XP_REWARD           NUMBER(6) DEFAULT 75 NOT NULL,
                        IS_PUBLISHED        NUMBER(1) DEFAULT 1 NOT NULL,
                        CREATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_CP_SLUG UNIQUE (SLUG),
                        CONSTRAINT FK_LMS_CP_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE SET NULL,
                        CONSTRAINT FK_LMS_CP_LSN FOREIGN KEY (LESSON_ID) REFERENCES LMS_LESSONS(LESSON_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_CODE_PROBS",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CODE_PROBS_BI
                    BEFORE INSERT ON LMS_CODE_PROBLEMS FOR EACH ROW
                    BEGIN
                        IF :NEW.PROBLEM_ID IS NULL THEN
                            SELECT SEQ_LMS_CODE_PROBS.NEXTVAL INTO :NEW.PROBLEM_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_PLAYGROUND_SUBS",
                    """
                    CREATE TABLE LMS_PLAYGROUND_SUBS (
                        SUB_ID          NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        PROBLEM_ID      NUMBER(10),
                        TITLE           VARCHAR2(180),
                        LANGUAGE        VARCHAR2(24) NOT NULL,
                        CODE_TEXT       CLOB NOT NULL,
                        CUSTOM_INPUT    CLOB,
                        STDOUT_TEXT     CLOB,
                        STDERR_TEXT     CLOB,
                        PASSED_CASES    NUMBER(4) DEFAULT 0 NOT NULL,
                        TOTAL_CASES     NUMBER(4) DEFAULT 0 NOT NULL,
                        IS_SUBMITTED    NUMBER(1) DEFAULT 0 NOT NULL,
                        STATUS          VARCHAR2(24) DEFAULT 'SAVED' NOT NULL,
                        CREATED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_PGS_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_PGS_PRB FOREIGN KEY (PROBLEM_ID) REFERENCES LMS_CODE_PROBLEMS(PROBLEM_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_PLAY_SUBS",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_PLAY_SUBS_BI
                    BEFORE INSERT ON LMS_PLAYGROUND_SUBS FOR EACH ROW
                    BEGIN
                        IF :NEW.SUB_ID IS NULL THEN
                            SELECT SEQ_LMS_PLAY_SUBS.NEXTVAL INTO :NEW.SUB_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                    ["CREATE INDEX IDX_LMS_PGS_USR ON LMS_PLAYGROUND_SUBS(USER_ID, CREATED_AT)"],
                )

                # 6. Real-World Project Lab
                ensure_table(
                    "LMS_PROJECTS",
                    """
                    CREATE TABLE LMS_PROJECTS (
                        PROJECT_ID          NUMBER(10) PRIMARY KEY,
                        COURSE_ID           NUMBER(10),
                        TITLE               VARCHAR2(180) NOT NULL,
                        SLUG                VARCHAR2(180) NOT NULL,
                        CATEGORY            VARCHAR2(80) NOT NULL,
                        TECH_STACK          VARCHAR2(300) NOT NULL,
                        DIFFICULTY          VARCHAR2(24) DEFAULT 'INTERMEDIATE' NOT NULL,
                        DESCRIPTION         CLOB NOT NULL,
                        PROBLEM_STATEMENT   CLOB NOT NULL,
                        SKILLS_REQUIRED     VARCHAR2(400) NOT NULL,
                        MILESTONES_JSON     CLOB NOT NULL,
                        EVAL_CRITERIA_JSON  CLOB NOT NULL,
                        XP_REWARD           NUMBER(6) DEFAULT 300 NOT NULL,
                        ESTIMATED_HOURS     NUMBER(5) DEFAULT 12 NOT NULL,
                        IS_ACTIVE           NUMBER(1) DEFAULT 1 NOT NULL,
                        CREATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT UK_LMS_PRJ_SLUG UNIQUE (SLUG),
                        CONSTRAINT FK_LMS_PRJ_CRS FOREIGN KEY (COURSE_ID) REFERENCES LMS_COURSES(COURSE_ID) ON DELETE SET NULL
                    )
                    """,
                    "SEQ_LMS_PROJECTS",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_PROJECTS_BI
                    BEFORE INSERT ON LMS_PROJECTS FOR EACH ROW
                    BEGIN
                        IF :NEW.PROJECT_ID IS NULL THEN
                            SELECT SEQ_LMS_PROJECTS.NEXTVAL INTO :NEW.PROJECT_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_PROJECT_SUBMISSIONS",
                    """
                    CREATE TABLE LMS_PROJECT_SUBMISSIONS (
                        PROJ_SUB_ID         NUMBER(10) PRIMARY KEY,
                        PROJECT_ID          NUMBER(10) NOT NULL,
                        USER_ID             NUMBER(10) NOT NULL,
                        REPO_URL            VARCHAR2(400),
                        LIVE_URL            VARCHAR2(400),
                        DOC_TEXT            CLOB,
                        SCREENSHOT_URL      VARCHAR2(500),
                        CODE_SNIPPET        CLOB,
                        MILESTONES_DONE_JSON VARCHAR2(1000),
                        SCORE               NUMBER(5,1) DEFAULT 0 NOT NULL,
                        FEEDBACK            CLOB,
                        CRITERIA_SCORES_JSON CLOB,
                        STATUS              VARCHAR2(24) DEFAULT 'IN_PROGRESS' NOT NULL,
                        ADDED_TO_PORTFOLIO  NUMBER(1) DEFAULT 0 NOT NULL,
                        SUBMITTED_AT        TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        EVALUATED_AT        TIMESTAMP,
                        CONSTRAINT UK_LMS_PSUB_PU UNIQUE (PROJECT_ID, USER_ID),
                        CONSTRAINT FK_LMS_PSUB_PRJ FOREIGN KEY (PROJECT_ID) REFERENCES LMS_PROJECTS(PROJECT_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_PSUB_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_PROJ_SUBS",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_PROJ_SUBS_BI
                    BEFORE INSERT ON LMS_PROJECT_SUBMISSIONS FOR EACH ROW
                    BEGIN
                        IF :NEW.PROJ_SUB_ID IS NULL THEN
                            SELECT SEQ_LMS_PROJ_SUBS.NEXTVAL INTO :NEW.PROJ_SUB_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 7. Peer Code Review
                ensure_table(
                    "LMS_CODE_REVIEW_REQUESTS",
                    """
                    CREATE TABLE LMS_CODE_REVIEW_REQUESTS (
                        REVIEW_REQ_ID       NUMBER(10) PRIMARY KEY,
                        AUTHOR_ID           NUMBER(10) NOT NULL,
                        PROBLEM_ID          NUMBER(10),
                        PROJECT_ID          NUMBER(10),
                        TITLE               VARCHAR2(180) NOT NULL,
                        LANGUAGE            VARCHAR2(24) DEFAULT 'python' NOT NULL,
                        CODE_TEXT           CLOB NOT NULL,
                        DESCRIPTION         CLOB,
                        VISIBILITY          VARCHAR2(24) DEFAULT 'PEER_POOL' NOT NULL,
                        ASSIGNED_REVIEWER_ID NUMBER(10),
                        STATUS              VARCHAR2(24) DEFAULT 'OPEN' NOT NULL,
                        CREATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        UPDATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_CRR_AUT FOREIGN KEY (AUTHOR_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_CRR_REV FOREIGN KEY (ASSIGNED_REVIEWER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE SET NULL,
                        CONSTRAINT CK_LMS_CRR_VIS CHECK (VISIBILITY IN ('PEER_POOL', 'FRIENDS', 'PRIVATE_ASSIGNED')),
                        CONSTRAINT CK_LMS_CRR_ST CHECK (STATUS IN ('OPEN', 'CHANGES_REQUESTED', 'APPROVED'))
                    )
                    """,
                    "SEQ_LMS_CODE_REV_REQ",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CODE_REV_REQ_BI
                    BEFORE INSERT ON LMS_CODE_REVIEW_REQUESTS FOR EACH ROW
                    BEGIN
                        IF :NEW.REVIEW_REQ_ID IS NULL THEN
                            SELECT SEQ_LMS_CODE_REV_REQ.NEXTVAL INTO :NEW.REVIEW_REQ_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                ensure_table(
                    "LMS_CODE_REVIEW_COMMENTS",
                    """
                    CREATE TABLE LMS_CODE_REVIEW_COMMENTS (
                        COMMENT_ID          NUMBER(10) PRIMARY KEY,
                        REVIEW_REQ_ID       NUMBER(10) NOT NULL,
                        REVIEWER_ID         NUMBER(10) NOT NULL,
                        LINE_NUMBER         NUMBER(6),
                        COMMENT_TEXT        CLOB NOT NULL,
                        VERDICT             VARCHAR2(24) DEFAULT 'COMMENT' NOT NULL,
                        IS_HELPFUL          NUMBER(1) DEFAULT 0 NOT NULL,
                        CREATED_AT          TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        CONSTRAINT FK_LMS_CRC_REQ FOREIGN KEY (REVIEW_REQ_ID) REFERENCES LMS_CODE_REVIEW_REQUESTS(REVIEW_REQ_ID) ON DELETE CASCADE,
                        CONSTRAINT FK_LMS_CRC_REV FOREIGN KEY (REVIEWER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_CODE_REV_CMT",
                    100,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_CODE_REV_CMT_BI
                    BEFORE INSERT ON LMS_CODE_REVIEW_COMMENTS FOR EACH ROW
                    BEGIN
                        IF :NEW.COMMENT_ID IS NULL THEN
                            SELECT SEQ_LMS_CODE_REV_CMT.NEXTVAL INTO :NEW.COMMENT_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                # 8. Technical Interview Simulator
                ensure_table(
                    "LMS_INTERVIEW_SESSIONS",
                    """
                    CREATE TABLE LMS_INTERVIEW_SESSIONS (
                        SESSION_ID      NUMBER(10) PRIMARY KEY,
                        USER_ID         NUMBER(10) NOT NULL,
                        JOB_ROLE        VARCHAR2(120) NOT NULL,
                        DIFFICULTY      VARCHAR2(20) NOT NULL,
                        TOPICS_JSON     VARCHAR2(500),
                        DURATION_MIN    NUMBER(4) DEFAULT 20 NOT NULL,
                        QUESTIONS_JSON  CLOB NOT NULL,
                        ANSWERS_JSON    CLOB,
                        OVERALL_SCORE   NUMBER(5,1) DEFAULT 0 NOT NULL,
                        REPORT_JSON     CLOB,
                        WEAK_AREAS_JSON VARCHAR2(600),
                        STATUS          VARCHAR2(20) DEFAULT 'IN_PROGRESS' NOT NULL,
                        STARTED_AT      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        COMPLETED_AT    TIMESTAMP,
                        CONSTRAINT FK_LMS_IV_USR FOREIGN KEY (USER_ID) REFERENCES LMS_USERS(USER_ID) ON DELETE CASCADE
                    )
                    """,
                    "SEQ_LMS_INTERVIEWS",
                    50,
                    """
                    CREATE OR REPLACE TRIGGER TRG_LMS_INTERVIEWS_BI
                    BEFORE INSERT ON LMS_INTERVIEW_SESSIONS FOR EACH ROW
                    BEGIN
                        IF :NEW.SESSION_ID IS NULL THEN
                            SELECT SEQ_LMS_INTERVIEWS.NEXTVAL INTO :NEW.SESSION_ID FROM DUAL;
                        END IF;
                    END;
                    """,
                )

                conn.commit()

        # --------------------------------------------------------------------
        # Seed Initial Benchmarks, Flashcards, Problems, Projects, Peer Reviews
        # --------------------------------------------------------------------
        benchmarks = [
            (
                "Backend & Oracle Systems Engineer",
                "Build scalable APIs, relational schemas, caching pipelines, and reliable backend services.",
                json.dumps({
                    "Python": 85, "Oracle SQL": 85, "Django & REST APIs": 80,
                    "Data Structures & Algorithms": 75, "System Design": 70, "Testing & Debugging": 75,
                }),
                json.dumps([1, 3, 4, 5]),
            ),
            (
                "Full-Stack React & Django Developer",
                "Deliver end-to-end modern web applications with React, TypeScript, DRF, and Oracle SQL.",
                json.dumps({
                    "React & TypeScript": 85, "JavaScript & DOM": 80, "Python": 75,
                    "Django & REST APIs": 80, "Oracle SQL": 75, "HTML & CSS": 80,
                }),
                json.dumps([1, 2, 3, 5]),
            ),
            (
                "Software Development Engineer (DSA & Systems)",
                "Excel in algorithmic interviews, problem solving, data structures, and production coding.",
                json.dumps({
                    "Data Structures & Algorithms": 90, "Python": 85, "Java": 75,
                    "System Design": 75, "Problem Solving": 90, "Oracle SQL": 70,
                }),
                json.dumps([1, 4, 5]),
            ),
            (
                "Database & Data Platform Developer",
                "Design high-throughput Oracle schemas, analytic queries, indexing strategies, and ETL workflows.",
                json.dumps({
                    "Oracle SQL": 92, "Database Modeling": 85, "Python": 75,
                    "Query Tuning": 80, "System Design": 70,
                }),
                json.dumps([3, 1, 5]),
            ),
        ]
        for role, desc, sk_json, cids in benchmarks:
            exists = oracle_db.query_one(
                "SELECT BENCHMARK_ID FROM LMS_CAREER_BENCHMARKS WHERE CAREER_ROLE = :r", {"r": role}
            )
            if not exists:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_CAREER_BENCHMARKS (CAREER_ROLE, DESCRIPTION, SKILLS_JSON, COURSE_IDS_JSON)
                    VALUES (:r, :d, :s, :c)
                    """,
                    {"r": role, "d": desc, "s": sk_json, "c": cids},
                )

        # Flashcards for Smart Revision
        flashcards = [
            (1, "Python Basics", "What is the time complexity of looking up a key in a Python dict?", "Average O(1) via open-addressing hash table; worst-case O(n) on pathological hash collisions.", "BEGINNER"),
            (1, "Functions & Closures", "Why should mutable default arguments (e.g. def f(x=[])) be avoided in Python?", "Default arguments are evaluated once at function definition time, so mutations persist across calls. Use None instead.", "INTERMEDIATE"),
            (3, "Oracle Analytic SQL", "How do RANK() and DENSE_RANK() differ in Oracle SQL?", "RANK() leaves gaps after ties (1, 1, 3), whereas DENSE_RANK() assigns consecutive ranks without gaps (1, 1, 2).", "INTERMEDIATE"),
            (3, "Oracle Indexing", "Why should SQL bind variables (:usr_id) always be used instead of string concatenation?", "Bind variables eliminate SQL injection and allow Oracle to reuse parsed execution plans in the shared pool.", "BEGINNER"),
            (2, "React Hooks", "When does useEffect cleanup execute in React?", "Before the component unmounts AND before re-running the effect when its dependencies change.", "INTERMEDIATE"),
            (4, "Trees & Graphs", "Which graph traversal guarantees the shortest path in an unweighted graph?", "Breadth-First Search (BFS), exploring vertices level-by-level with a FIFO queue in O(V + E) time.", "INTERMEDIATE"),
            (5, "System Design", "What is the purpose of a Celery + Redis broker in a Django architecture?", "Offloading slow or periodic work (emails, ML scoring, reports) asynchronously outside the HTTP request/response cycle.", "ADVANCED"),
        ]
        for cid, topic, front, back, diff in flashcards:
            exists = oracle_db.query_one(
                "SELECT CARD_ID FROM LMS_FLASHCARDS WHERE TOPIC_TAG = :t AND FRONT_TEXT = :f",
                {"t": topic, "f": front},
            )
            if not exists:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_FLASHCARDS (COURSE_ID, TOPIC_TAG, FRONT_TEXT, BACK_TEXT, DIFFICULTY)
                    VALUES (:c, :t, :f, :b, :d)
                    """,
                    {"c": cid, "t": topic, "f": front, "b": back, "d": diff},
                )

        # Coding Playground Problems (linked to courses/lessons)
        problems = [
            (
                1, None, "Two Sum Index Finder", "two-sum-index-finder", "EASY", "Arrays & HashMaps",
                "Read an integer target on line 1 and space-separated integers on line 2. Print the two 0-based indices i < j such that nums[i] + nums[j] == target, separated by a space.",
                "2 <= n <= 10^4; solve in O(n) using a hash map.",
                json.dumps({
                    "python": "target = int(input().strip())\nnums = list(map(int, input().split()))\nseen = {}\nfor i, x in enumerate(nums):\n    if target - x in seen:\n        print(seen[target - x], i)\n        break\n    seen[x] = i\n",
                    "javascript": "const fs = require('fs');\nconst lines = fs.readFileSync(0, 'utf8').trim().split(/\\s+/);\nconst target = parseInt(lines[0], 10);\nconst nums = lines.slice(1).map(Number);\nconst seen = new Map();\nfor (let i = 0; i < nums.length; i++) {\n  const need = target - nums[i];\n  if (seen.has(need)) { console.log(seen.get(need), i); break; }\n  seen.set(nums[i], i);\n}\n",
                    "java": "import java.util.*;\npublic class Main {\n  public static void main(String[] args) {\n    Scanner sc = new Scanner(System.in);\n    int target = sc.nextInt();\n    List<Integer> nums = new ArrayList<>();\n    while (sc.hasNextInt()) nums.add(sc.nextInt());\n    Map<Integer, Integer> seen = new HashMap<>();\n    for (int i = 0; i < nums.size(); i++) {\n      int need = target - nums.get(i);\n      if (seen.containsKey(need)) { System.out.println(seen.get(need) + \" \" + i); return; }\n      seen.put(nums.get(i), i);\n    }\n  }\n}\n",
                    "c": "#include <stdio.h>\nint main() {\n  int target, nums[1000], n = 0;\n  scanf(\"%d\", &target);\n  while (scanf(\"%d\", &nums[n]) == 1) n++;\n  for (int i = 0; i < n; i++)\n    for (int j = i + 1; j < n; j++)\n      if (nums[i] + nums[j] == target) { printf(\"%d %d\\n\", i, j); return 0; }\n  return 0;\n}\n",
                    "cpp": "#include <iostream>\n#include <unordered_map>\nusing namespace std;\nint main() {\n  int target, x, i = 0;\n  cin >> target;\n  unordered_map<int, int> seen;\n  while (cin >> x) {\n    if (seen.count(target - x)) { cout << seen[target - x] << \" \" << i << endl; return 0; }\n    seen[x] = i++;\n  }\n  return 0;\n}\n",
                    "sql": "-- Try safe Oracle SELECT queries on LMS catalog:\nSELECT COURSE_ID, TITLE, DIFFICULTY, XP_REWARD FROM LMS_COURSES ORDER BY COURSE_ID;\n",
                    "html": "<div class=\"card\">\n  <h2>Two Sum Visualizer</h2>\n  <p>Edit HTML & CSS live inside LMS Playground.</p>\n</div>\n",
                    "css": "body { font-family: system-ui; padding: 16px; background: #f8fafc; }\n.card { padding: 16px; border-radius: 12px; background: #2563eb; color: #fff; }\n",
                }),
                json.dumps([
                    {"input": "9\n2 7 11 15", "expected": "0 1"},
                    {"input": "6\n3 2 4", "expected": "1 2"},
                    {"input": "10\n5 1 9 4", "expected": "1 2"},
                ]),
                75,
            ),
            (
                4, None, "Valid Balanced Brackets", "valid-balanced-brackets", "MEDIUM", "Stacks & Strings",
                "Read a bracket string containing ()[]{}. Print VALID if brackets close in the right order, otherwise INVALID.",
                "1 <= len(s) <= 5000",
                json.dumps({
                    "python": "s = input().strip()\npairs = {')': '(', ']': '[', '}': '{'}\nst = []\nok = True\nfor ch in s:\n    if ch in '([{':\n        st.append(ch)\n    elif not st or st.pop() != pairs.get(ch):\n        ok = False\n        break\nprint('VALID' if ok and not st else 'INVALID')\n",
                    "javascript": "const fs = require('fs');\nconst s = fs.readFileSync(0, 'utf8').trim();\nconst pairs = {')':'(', ']':'[', '}':'{'};\nconst st = []; let ok = true;\nfor (const c of s) {\n  if ('([{'.includes(c)) st.push(c);\n  else if (!st.length || st.pop() !== pairs[c]) { ok = false; break; }\n}\nconsole.log(ok && !st.length ? 'VALID' : 'INVALID');\n",
                    "java": "import java.util.*;\npublic class Main {\n  public static void main(String[] args) {\n    String s = new Scanner(System.in).next().trim();\n    Deque<Character> st = new ArrayDeque<>();\n    for (char c : s.toCharArray()) {\n      if (c=='('||c=='['||c=='{') st.push(c);\n      else if (st.isEmpty()) { System.out.println(\"INVALID\"); return; }\n      else { char top = st.pop(); if ((c==')'&&top!='(')||(c==']'&&top!='[')||(c=='}'&&top!='{')) { System.out.println(\"INVALID\"); return; } }\n    }\n    System.out.println(st.isEmpty() ? \"VALID\" : \"INVALID\");\n  }\n}\n",
                }),
                json.dumps([
                    {"input": "({[]})", "expected": "VALID"},
                    {"input": "([)]", "expected": "INVALID"},
                    {"input": "{[()()]}", "expected": "VALID"},
                ]),
                100,
            ),
            (
                3, None, "Fibonacci Nth Number", "fibonacci-nth-number", "EASY", "Dynamic Programming",
                "Given a non-negative integer N, print the Nth Fibonacci number where F(0)=0, F(1)=1.",
                "0 <= N <= 40",
                json.dumps({
                    "python": "n = int(input().strip())\na, b = 0, 1\nfor _ in range(n):\n    a, b = b, a + b\nprint(a)\n",
                    "javascript": "const fs = require('fs');\nconst n = parseInt(fs.readFileSync(0, 'utf8').trim(), 10);\nlet a = 0, b = 1;\nfor (let i = 0; i < n; i++) [a, b] = [b, a + b];\nconsole.log(a);\n",
                }),
                json.dumps([
                    {"input": "0", "expected": "0"},
                    {"input": "7", "expected": "13"},
                    {"input": "10", "expected": "55"},
                ]),
                60,
            ),
        ]
        for cid, lid, title, slug, diff, cat, desc, cons, sc_json, tc_json, xp in problems:
            exists = oracle_db.query_one("SELECT PROBLEM_ID FROM LMS_CODE_PROBLEMS WHERE SLUG = :s", {"s": slug})
            if not exists:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_CODE_PROBLEMS
                        (COURSE_ID, LESSON_ID, TITLE, SLUG, DIFFICULTY, CATEGORY, DESCRIPTION,
                         CONSTRAINTS_TEXT, STARTER_CODE_JSON, TEST_CASES_JSON, XP_REWARD)
                    VALUES (:c, :l, :t, :s, :d, :cat, :descr, :cons, :sc, :tc, :xp)
                    """,
                    {
                        "c": cid, "l": lid, "t": title, "s": slug, "d": diff,
                        "cat": cat, "descr": desc, "cons": cons, "sc": sc_json, "tc": tc_json, "xp": xp,
                    },
                )

        # Real-World Project Lab Seeds
        projects = [
            (
                1, "RESTful Task & Telemetry Engine", "restful-task-telemetry-engine", "Backend API",
                "Python, Django REST Framework, Oracle SQL, JWT", "INTERMEDIATE",
                "Build a production-grade REST service for tracking team engineering tasks with audit trails and analytics.",
                "Engineering teams struggle with inconsistent task status updates and unindexed reporting queries. Design an Oracle-backed DRF API with role-based permissions, bind-parameterized queries, and automated unit tests.",
                "Python, Django, REST APIs, Oracle SQL, Security",
                json.dumps([
                    {"id": "m1", "title": "Design Normalized Oracle Schema & Constraints", "done": False},
                    {"id": "m2", "title": "Implement JWT Auth & Role Permissions", "done": False},
                    {"id": "m3", "title": "Build Analytics & Reporting Endpoints", "done": False},
                    {"id": "m4", "title": "Write API Unit Tests & Architecture README", "done": False},
                ]),
                json.dumps([
                    {"criterion": "Database Normalization & Oracle SQL Quality", "max_points": 30},
                    {"criterion": "API Security, Validation & Error Handling", "max_points": 30},
                    {"criterion": "Code Modularity & Test Coverage", "max_points": 20},
                    {"criterion": "Documentation & Live Architecture Clarity", "max_points": 20},
                ]),
                350, 14,
            ),
            (
                2, "Real-Time Collaborative Learning Board", "realtime-learning-board", "Full-Stack Web",
                "React, TypeScript, Tailwind CSS, Django Channels, WebSockets", "ADVANCED",
                "Create a responsive multi-user Kanban & live note-sharing board backed by WebSockets and Oracle persistence.",
                "Remote study cohorts need instant board synchronization without polling. Build a React + TypeScript UI using Tailwind dark/light themes connected to Django Channels WebSockets.",
                "React, TypeScript, WebSockets, UI/UX, State Management",
                json.dumps([
                    {"id": "m1", "title": "Responsive Component Architecture & Light/Dark Theme", "done": False},
                    {"id": "m2", "title": "Django Channels WebSocket Broadcast Consumer", "done": False},
                    {"id": "m3", "title": "Optimistic Drag/Update & Reconnection Handling", "done": False},
                    {"id": "m4", "title": "Deployment Guide & Demo Screenshots", "done": False},
                ]),
                json.dumps([
                    {"criterion": "UI/UX Responsiveness & Theme Consistency", "max_points": 25},
                    {"criterion": "Real-Time WebSocket Reliability", "max_points": 35},
                    {"criterion": "TypeScript Safety & Clean Hooks", "max_points": 20},
                    {"criterion": "Documentation & Screenshots", "max_points": 20},
                ]),
                400, 18,
            ),
            (
                3, "Oracle Query Performance & Audit Toolkit", "oracle-query-audit-toolkit", "Database Engineering",
                "Oracle SQL, Python oracledb, Indexing, PL/SQL", "INDUSTRY_READY",
                "Build a CLI & web diagnostic tool analyzing slow SQL queries, index coverage, and schema integrity in Oracle.",
                "High-volume LMS workloads degrade when foreign keys lack indexes or queries bypass bind variables. Deliver an inspection suite that benchmarks Oracle queries and recommends optimal indexes.",
                "Oracle SQL, Query Tuning, Indexing, Python",
                json.dumps([
                    {"id": "m1", "title": "Query Plan & Execution Benchmark Collector", "done": False},
                    {"id": "m2", "title": "Missing Foreign-Key Index Detector", "done": False},
                    {"id": "m3", "title": "Automated Recommendation Report Generator", "done": False},
                ]),
                json.dumps([
                    {"criterion": "Oracle SQL Accuracy & Bind Variable Safety", "max_points": 40},
                    {"criterion": "Diagnostic Depth & Benchmarking", "max_points": 35},
                    {"criterion": "Technical Documentation", "max_points": 25},
                ]),
                450, 16,
            ),
        ]
        for cid, title, slug, cat, stack, diff, desc, ps, skills, ms, ev, xp, hrs in projects:
            exists = oracle_db.query_one("SELECT PROJECT_ID FROM LMS_PROJECTS WHERE SLUG = :s", {"s": slug})
            if not exists:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_PROJECTS
                        (COURSE_ID, TITLE, SLUG, CATEGORY, TECH_STACK, DIFFICULTY, DESCRIPTION,
                         PROBLEM_STATEMENT, SKILLS_REQUIRED, MILESTONES_JSON, EVAL_CRITERIA_JSON, XP_REWARD, ESTIMATED_HOURS)
                    VALUES (:c, :t, :s, :cat, :st, :d, :descr, :ps, :sk, :ms, :ev, :xp, :hrs)
                    """,
                    {
                        "c": cid, "t": title, "s": slug, "cat": cat, "st": stack, "d": diff,
                        "descr": desc, "ps": ps, "sk": skills, "ms": ms, "ev": ev, "xp": xp, "hrs": hrs,
                    },
                )

        # Seed 1 Peer Code Review Request & 1 Notification for demo student (user_id=2 if exists)
        student2 = oracle_db.query_one("SELECT USER_ID FROM LMS_USERS WHERE USER_ID = 2")
        student3 = oracle_db.query_one("SELECT USER_ID FROM LMS_USERS WHERE USER_ID = 3")
        if student2 and student3:
            existing_cr = oracle_db.query_one("SELECT REVIEW_REQ_ID FROM LMS_CODE_REVIEW_REQUESTS WHERE AUTHOR_ID = 3")
            if not existing_cr:
                req_id = oracle_db.execute_returning_id(
                    """
                    INSERT INTO LMS_CODE_REVIEW_REQUESTS
                        (AUTHOR_ID, TITLE, LANGUAGE, CODE_TEXT, DESCRIPTION, VISIBILITY, ASSIGNED_REVIEWER_ID, STATUS)
                    VALUES
                        (3, 'Optimize Two-Sum HashMap Solution', 'python',
                         :code, 'Looking for feedback on readability, edge cases, and Pythonic conventions.',
                         'PEER_POOL', 2, 'OPEN')
                    RETURNING REVIEW_REQ_ID INTO :out_id
                    """,
                    {
                        "code": (
                            "def two_sum(nums, target):\n"
                            "    lookup = {}\n"
                            "    for idx in range(len(nums)):\n"
                            "        diff = target - nums[idx]\n"
                            "        if diff in lookup:\n"
                            "            return [lookup[diff], idx]\n"
                            "        lookup[nums[idx]] = idx\n"
                            "    return []\n"
                        )
                    },
                )
                oracle_db.execute(
                    """
                    INSERT INTO LMS_CODE_REVIEW_COMMENTS (REVIEW_REQ_ID, REVIEWER_ID, LINE_NUMBER, COMMENT_TEXT, VERDICT)
                    VALUES (:rid, 2, 3, 'Consider using `for idx, val in enumerate(nums):` to make the loop cleaner and more Pythonic.', 'SUGGESTION')
                    """,
                    {"rid": req_id},
                )

            existing_ntf = oracle_db.query_one("SELECT NOTIF_ID FROM LMS_NOTIFICATIONS WHERE USER_ID = 2")
            if not existing_ntf:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_NOTIFICATIONS (USER_ID, NOTIF_TYPE, TITLE, MESSAGE, LINK_URL)
                    VALUES (2, 'ROADMAP', 'AI Learning Roadmap Ready',
                            'Your personalized career roadmap and skill gap analysis are live.', '/smart-learning')
                    """
                )

        self.stdout.write(self.style.SUCCESS("Smart LMS Oracle schema & seeds applied cleanly!"))
