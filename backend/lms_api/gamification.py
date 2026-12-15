from typing import Dict, List, Optional

import oracledb

from . import oracle_db


def compute_level(total_xp: int) -> int:
    return max(1, (int(total_xp) // 500) + 1)


def award_xp_once(
    user_id: int,
    event_key: str,
    source_type: str,
    source_id: Optional[int],
    xp_amount: int,
    description: str,
) -> bool:
    """
    Atomically award XP once per (user_id, event_key) in Oracle DB.
    Returns True if XP was newly awarded, False if duplicate event was prevented.
    """
    if xp_amount <= 0:
        return False

    try:
        with oracle_db.transaction() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO LMS_XP_EVENTS
                        (USER_ID, EVENT_KEY, SOURCE_TYPE, SOURCE_ID, XP_AMOUNT, DESCRIPTION)
                    VALUES
                        (:user_id, :event_key, :source_type, :source_id, :xp_amount, :description)
                    """,
                    {
                        "user_id": user_id,
                        "event_key": event_key[:120],
                        "source_type": source_type[:30],
                        "source_id": source_id,
                        "xp_amount": xp_amount,
                        "description": description[:300],
                    },
                )
                cur.execute(
                    """
                    UPDATE LMS_USERS
                    SET TOTAL_XP = TOTAL_XP + :xp_amount,
                        CURRENT_LEVEL = FLOOR((TOTAL_XP + :xp_amount) / 500) + 1,
                        UPDATED_AT = CURRENT_TIMESTAMP
                    WHERE USER_ID = :user_id
                    """,
                    {"xp_amount": xp_amount, "user_id": user_id},
                )
        return True
    except oracledb.IntegrityError as exc:
        # ORA-00001: unique constraint (UK_LMS_XP_UKEY) violated -> duplicate XP blocked
        if "ORA-00001" in str(exc):
            return False
        raise


def record_qualifying_activity(
    user_id: int, activity_type: str, xp_earned: int = 0
) -> Dict[str, int]:
    """
    Strict daily streak system:
    - Records at most ONE qualifying activity row per user per server date (TRUNC(SYSDATE)).
    - Updates CURRENT_STREAK and LONGEST_STREAK without duplicate daily increments.
    """
    with oracle_db.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ACTIVITY_ID
                FROM LMS_DAILY_ACTIVITY
                WHERE USER_ID = :user_id AND ACTIVITY_DATE = TRUNC(SYSDATE)
                """,
                {"user_id": user_id},
            )
            existing_today = cur.fetchone()

            if existing_today:
                cur.execute(
                    """
                    UPDATE LMS_DAILY_ACTIVITY
                    SET XP_EARNED = XP_EARNED + :xp_earned
                    WHERE USER_ID = :user_id AND ACTIVITY_DATE = TRUNC(SYSDATE)
                    """,
                    {"user_id": user_id, "xp_earned": max(0, xp_earned)},
                )
            else:
                cur.execute(
                    """
                    INSERT INTO LMS_DAILY_ACTIVITY (USER_ID, ACTIVITY_DATE, ACTIVITY_TYPE, XP_EARNED)
                    VALUES (:user_id, TRUNC(SYSDATE), :activity_type, :xp_earned)
                    """,
                    {
                        "user_id": user_id,
                        "activity_type": activity_type[:30],
                        "xp_earned": max(0, xp_earned),
                    },
                )

            cur.execute(
                """
                SELECT CURRENT_STREAK, LONGEST_STREAK,
                       CASE
                         WHEN LAST_ACT_DATE IS NULL THEN 'NONE'
                         WHEN LAST_ACT_DATE = TRUNC(SYSDATE) THEN 'TODAY'
                         WHEN LAST_ACT_DATE = TRUNC(SYSDATE) - 1 THEN 'YESTERDAY'
                         ELSE 'OLDER'
                       END AS DAY_REL
                FROM LMS_STREAKS
                WHERE USER_ID = :user_id
                """,
                {"user_id": user_id},
            )
            streak_row = cur.fetchone()

            if not streak_row:
                cur_streak = 1
                longest = 1
                cur.execute(
                    """
                    INSERT INTO LMS_STREAKS (USER_ID, CURRENT_STREAK, LONGEST_STREAK, LAST_ACT_DATE)
                    VALUES (:user_id, 1, 1, TRUNC(SYSDATE))
                    """,
                    {"user_id": user_id},
                )
            else:
                prev_cur, prev_long, day_rel = int(streak_row[0]), int(streak_row[1]), streak_row[2]
                if day_rel == "TODAY":
                    cur_streak = prev_cur
                    longest = prev_long
                elif day_rel == "YESTERDAY":
                    cur_streak = prev_cur + 1
                    longest = max(prev_long, cur_streak)
                else:
                    cur_streak = 1
                    longest = max(prev_long, 1)

                if day_rel != "TODAY":
                    cur.execute(
                        """
                        UPDATE LMS_STREAKS
                        SET CURRENT_STREAK = :cur_streak,
                            LONGEST_STREAK = :longest,
                            LAST_ACT_DATE = TRUNC(SYSDATE),
                            UPDATED_AT = CURRENT_TIMESTAMP
                        WHERE USER_ID = :user_id
                        """,
                        {
                            "cur_streak": cur_streak,
                            "longest": longest,
                            "user_id": user_id,
                        },
                    )

    return {"current_streak": cur_streak, "longest_streak": longest}


def check_and_grant_achievements(user_id: int) -> List[Dict]:
    """Evaluate all LMS achievement criteria from Oracle DB and unlock newly qualified badges."""
    stats = oracle_db.query_one(
        """
        SELECT
            u.TOTAL_XP,
            NVL((SELECT MAX(LONGEST_STREAK) FROM LMS_STREAKS s WHERE s.USER_ID = u.USER_ID), 0) AS MAX_STREAK,
            (SELECT COUNT(*) FROM LMS_LESSON_PROGRESS lp WHERE lp.USER_ID = u.USER_ID AND lp.IS_COMPLETED = 1) AS LESSONS_CNT,
            (SELECT COUNT(*) FROM LMS_ENROLLMENTS e WHERE e.USER_ID = u.USER_ID AND e.STATUS = 'COMPLETED') AS COURSES_CNT,
            (SELECT COUNT(*) FROM LMS_TEST_ATTEMPTS ta WHERE ta.USER_ID = u.USER_ID AND ta.STATUS = 'COMPLETED' AND ta.SCORE_PCT >= 80) AS HIGH_TESTS,
            (SELECT COUNT(*) FROM LMS_COMPETITION_SUBMISSIONS cs WHERE cs.USER_ID = u.USER_ID) AS COMPS_CNT
        FROM LMS_USERS u
        WHERE u.USER_ID = :user_id
        """,
        {"user_id": user_id},
    )
    if not stats:
        return []

    unearned = oracle_db.query(
        """
        SELECT a.ACHIEVEMENT_ID, a.CODE, a.TITLE, a.DESCRIPTION, a.BADGE_ICON,
               a.BADGE_COLOR, a.XP_BONUS, a.CRITERIA_TYPE, a.CRITERIA_VALUE
        FROM LMS_ACHIEVEMENTS a
        WHERE NOT EXISTS (
            SELECT 1 FROM LMS_USER_ACHIEVEMENTS ua
            WHERE ua.USER_ID = :user_id AND ua.ACHIEVEMENT_ID = a.ACHIEVEMENT_ID
        )
        """,
        {"user_id": user_id},
    )

    newly_unlocked: List[Dict] = []
    for ach in unearned:
        ctype = ach["criteria_type"]
        cval = int(ach["criteria_value"])
        qualified = False

        if ctype == "LESSONS_COMPLETED" and int(stats["lessons_cnt"]) >= cval:
            qualified = True
        elif ctype == "STREAK_DAYS" and int(stats["max_streak"]) >= cval:
            qualified = True
        elif ctype == "TOTAL_XP" and int(stats["total_xp"]) >= cval:
            qualified = True
        elif ctype == "TEST_SCORE_80" and int(stats["high_tests"]) >= cval:
            qualified = True
        elif ctype == "COURSES_COMPLETED" and int(stats["courses_cnt"]) >= cval:
            qualified = True
        elif ctype == "COMPETITIONS_JOINED" and int(stats["comps_cnt"]) >= cval:
            qualified = True

        if qualified:
            try:
                oracle_db.execute(
                    """
                    INSERT INTO LMS_USER_ACHIEVEMENTS (USER_ID, ACHIEVEMENT_ID)
                    VALUES (:user_id, :ach_id)
                    """,
                    {"user_id": user_id, "ach_id": ach["achievement_id"]},
                )
                award_xp_once(
                    user_id=user_id,
                    event_key=f"ACH_{ach['code']}",
                    source_type="ACHIEVEMENT",
                    source_id=int(ach["achievement_id"]),
                    xp_amount=int(ach["xp_bonus"]),
                    description=f"Unlocked badge: {ach['title']}",
                )
                newly_unlocked.append(ach)
            except oracledb.IntegrityError:
                pass

    return newly_unlocked
