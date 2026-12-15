import datetime
import json
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import oracle_db


DIFF_RANK = {"BEGINNER": 1, "EASY": 1, "INTERMEDIATE": 2, "MEDIUM": 2, "ADVANCED": 3, "HARD": 3, "INDUSTRY_READY": 4}


def recommend_courses_ml(
    query_text: str,
    courses: List[Dict[str, Any]],
    completed_ids: Optional[set] = None,
    skill_level: str = "BEGINNER",
) -> List[Dict[str, Any]]:
    """
    Use scikit-learn TF-IDF + cosine similarity to score and rank LMS courses
    against the student's career goal, skills, and interests.
    """
    if not courses:
        return []
    completed_ids = completed_ids or set()
    docs = [
        " ".join(
            [
                str(c.get("title") or ""),
                str(c.get("category_name") or ""),
                str(c.get("difficulty") or ""),
                str(c.get("skills_gained") or ""),
                str(c.get("tools_tech") or ""),
                str(c.get("short_desc") or ""),
            ]
        )
        for c in courses
    ]

    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([query_text or "python sql react backend"] + docs)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    except Exception:
        sims = np.zeros(len(courses), dtype=float)

    target_diff = DIFF_RANK.get(skill_level.upper(), 1)
    ranked = []
    for idx, c in enumerate(courses):
        cid = int(c["course_id"])
        sim_score = float(sims[idx])
        c_diff = DIFF_RANK.get(str(c.get("difficulty") or "BEGINNER").upper(), 1)
        level_bonus = max(0.0, 0.25 - 0.08 * abs(c_diff - target_diff))
        done_penalty = -0.35 if cid in completed_ids else 0.0
        final_score = round(max(0.05, min(0.99, sim_score + level_bonus + done_penalty)) * 100, 1)
        item = dict(c)
        item["ml_match_score"] = final_score
        ranked.append(item)

    ranked.sort(key=lambda x: (-x["ml_match_score"], DIFF_RANK.get(str(x.get("difficulty", "BEGINNER")), 1)))
    return ranked


def _parse_skills_list(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    return [s.strip() for s in str(raw).split(",") if s.strip()]


def compute_skill_profile_and_gaps(user_id: int, career_role: Optional[str] = None) -> Dict[str, Any]:
    """
    Analyze student skill mastery from assessments, enrollments, coding playground,
    daily challenges, and project submissions, cluster skills with scikit-learn KMeans,
    and compute gaps vs the selected career benchmark.
    """
    benchmarks = oracle_db.query(
        "SELECT BENCHMARK_ID, CAREER_ROLE, DESCRIPTION, SKILLS_JSON, COURSE_IDS_JSON FROM LMS_CAREER_BENCHMARKS ORDER BY BENCHMARK_ID"
    )
    chosen_benchmark = None
    if career_role:
        chosen_benchmark = next((b for b in benchmarks if b["career_role"].lower() == career_role.lower()), None)
    if not chosen_benchmark and benchmarks:
        # Check saved roadmap career goal
        rm = oracle_db.query_one(
            "SELECT CAREER_GOAL FROM (SELECT CAREER_GOAL FROM LMS_ROADMAPS WHERE USER_ID = :usr_id ORDER BY UPDATED_AT DESC) WHERE ROWNUM = 1",
            {"usr_id": user_id},
        )
        if rm:
            chosen_benchmark = next((b for b in benchmarks if b["career_role"].lower() == rm["career_goal"].lower()), None)
        if not chosen_benchmark:
            chosen_benchmark = benchmarks[0]

    target_skills = json.loads(chosen_benchmark["skills_json"]) if chosen_benchmark else {
        "Python": 85, "Oracle SQL": 80, "Django & REST APIs": 80, "React & TypeScript": 75, "Data Structures & Algorithms": 75
    }

    # Gather empirical signals per skill/topic
    skill_signals: Dict[str, List[float]] = {k: [] for k in target_skills}

    # 1. Course progress -> skills_gained
    enrollments = oracle_db.query(
        """
        SELECT e.PROGRESS_PCT, e.STATUS, c.SKILLS_GAINED, c.TITLE
        FROM LMS_ENROLLMENTS e
        JOIN LMS_COURSES c ON c.COURSE_ID = e.COURSE_ID
        WHERE e.USER_ID = :usr_id
        """,
        {"usr_id": user_id},
    )
    for e in enrollments:
        pct = float(e.get("progress_pct") or 0)
        skills = _parse_skills_list(e.get("skills_gained")) or [e.get("title", "General")]
        for sk in skills:
            for target_k in list(skill_signals.keys()):
                if target_k.lower() in sk.lower() or sk.lower() in target_k.lower():
                    skill_signals[target_k].append(min(95.0, pct * 0.85 + 10.0))

    # 2. Assessments & Adaptive topic stats -> match against target skills
    test_topics = oracle_db.query(
        """
        SELECT NVL(q.TOPIC_TAG, 'General') AS TOPIC_TAG,
               AVG(tan.IS_CORRECT) * 100 AS ACC_PCT,
               COUNT(*) AS CNT
        FROM LMS_TEST_ANSWERS tan
        JOIN LMS_TEST_ATTEMPTS ta ON ta.ATTEMPT_ID = tan.ATTEMPT_ID
        JOIN LMS_QUESTIONS q ON q.QUESTION_ID = tan.QUESTION_ID
        WHERE ta.USER_ID = :usr_id AND ta.STATUS = 'COMPLETED'
        GROUP BY NVL(q.TOPIC_TAG, 'General')
        """,
        {"usr_id": user_id},
    )
    for row in test_topics:
        topic = str(row["topic_tag"])
        acc = float(row.get("acc_pct") or 0)
        matched = False
        for tk in skill_signals:
            if any(w in tk.lower() for w in topic.lower().split() if len(w) > 2):
                skill_signals[tk].append(acc)
                matched = True
        if not matched and topic not in skill_signals:
            skill_signals[topic] = [acc]

    # 3. Coding Playground submissions
    pg_stats = oracle_db.query_one(
        """
        SELECT COUNT(*) AS TOTAL_RUNS,
               SUM(CASE WHEN TOTAL_CASES > 0 AND PASSED_CASES = TOTAL_CASES THEN 1 ELSE 0 END) AS SOLVED_CNT
        FROM LMS_PLAYGROUND_SUBS
        WHERE USER_ID = :usr_id AND IS_SUBMITTED = 1
        """,
        {"usr_id": user_id},
    ) or {"total_runs": 0, "solved_cnt": 0}
    if int(pg_stats.get("total_runs") or 0) > 0:
        solve_ratio = (int(pg_stats["solved_cnt"] or 0) / int(pg_stats["total_runs"])) * 100.0
        for tk in ("Python", "Data Structures & Algorithms", "Problem Solving"):
            if tk in skill_signals:
                skill_signals[tk].append(min(98.0, solve_ratio))

    # 4. Evaluated Real-World Projects
    proj_rows = oracle_db.query(
        """
        SELECT ps.SCORE, p.SKILLS_REQUIRED
        FROM LMS_PROJECT_SUBMISSIONS ps
        JOIN LMS_PROJECTS p ON p.PROJECT_ID = ps.PROJECT_ID
        WHERE ps.USER_ID = :usr_id AND ps.STATUS = 'EVALUATED'
        """,
        {"usr_id": user_id},
    )
    for pr in proj_rows:
        sc = float(pr.get("score") or 0)
        for req_sk in _parse_skills_list(pr.get("skills_required")):
            for tk in skill_signals:
                if req_sk.lower() in tk.lower() or tk.lower() in req_sk.lower():
                    skill_signals[tk].append(sc)

    # 5. Saved skill profiles baseline (keep any diagnostic results if no other signal exists)
    existing_rows = oracle_db.query(
        "SELECT SKILL_NAME, CURRENT_SCORE FROM LMS_SKILL_PROFILES WHERE USER_ID = :usr_id",
        {"usr_id": user_id},
    )
    existing_map = {r["skill_name"]: float(r["current_score"]) for r in existing_rows}

    all_skills = []
    for sk_name, target in target_skills.items():
        vals = skill_signals.get(sk_name, [])
        if vals:
            current = round(float(np.mean(vals)), 1)
            source = f"{len(vals)} verified activity signals"
        elif sk_name in existing_map:
            current = existing_map[sk_name]
            source = "Diagnostic / baseline assessment"
        else:
            current = 20.0
            source = "Needs initial assessment or course work"

        gap = round(max(0.0, float(target) - current), 1)
        all_skills.append(
            {
                "skill_name": sk_name,
                "current_score": current,
                "target_score": float(target),
                "gap": gap,
                "source_summary": source,
            }
        )

    # scikit-learn KMeans clustering across skills into tiers when >= 3 skills
    if len(all_skills) >= 3:
        X = np.array([[s["current_score"], s["gap"]] for s in all_skills], dtype=float)
        n_clusters = min(3, len(all_skills))
        try:
            km = KMeans(n_clusters=n_clusters, n_init=5, random_state=42)
            labels = km.fit_predict(X)
            # Rank cluster centers by high score - low gap
            centers = km.cluster_centers_
            order = sorted(range(n_clusters), key=lambda c: centers[c][0] - centers[c][1])
            tier_names = ["WEAK", "DEVELOPING", "STRONG"] if n_clusters == 3 else ["WEAK", "STRONG"]
            label_to_tier = {order[i]: tier_names[min(i, len(tier_names) - 1)] for i in range(n_clusters)}
            for idx, item in enumerate(all_skills):
                item["status_tier"] = label_to_tier[int(labels[idx])]
        except Exception:
            for item in all_skills:
                item["status_tier"] = "STRONG" if item["current_score"] >= 70 else ("DEVELOPING" if item["current_score"] >= 45 else "WEAK")
    else:
        for item in all_skills:
            item["status_tier"] = "STRONG" if item["current_score"] >= 70 else ("DEVELOPING" if item["current_score"] >= 45 else "WEAK")

    # Persist into LMS_SKILL_PROFILES & daily LMS_SKILL_HISTORY snapshot
    for sk in all_skills:
        ex = oracle_db.query_one(
            "SELECT SKILL_PROF_ID FROM LMS_SKILL_PROFILES WHERE USER_ID = :usr_id AND SKILL_NAME = :sn",
            {"usr_id": user_id, "sn": sk["skill_name"]},
        )
        if ex:
            oracle_db.execute(
                """
                UPDATE LMS_SKILL_PROFILES
                SET CURRENT_SCORE = :cs, TARGET_SCORE = :ts, SOURCE_SUMMARY = :ss, UPDATED_AT = CURRENT_TIMESTAMP
                WHERE SKILL_PROF_ID = :spid
                """,
                {"cs": sk["current_score"], "ts": sk["target_score"], "ss": sk["source_summary"], "spid": ex["skill_prof_id"]},
            )
        else:
            oracle_db.execute(
                """
                INSERT INTO LMS_SKILL_PROFILES (USER_ID, SKILL_NAME, CURRENT_SCORE, TARGET_SCORE, SOURCE_SUMMARY)
                VALUES (:usr_id, :sn, :cs, :ts, :ss)
                """,
                {
                    "usr_id": user_id,
                    "sn": sk["skill_name"][:80],
                    "cs": sk["current_score"],
                    "ts": sk["target_score"],
                    "ss": sk["source_summary"][:200],
                },
            )

        hist_today = oracle_db.query_one(
            """
            SELECT HISTORY_ID FROM LMS_SKILL_HISTORY
            WHERE USER_ID = :usr_id AND SKILL_NAME = :sn AND TRUNC(RECORDED_AT) = TRUNC(SYSDATE)
            """,
            {"usr_id": user_id, "sn": sk["skill_name"]},
        )
        if not hist_today:
            oracle_db.execute(
                "INSERT INTO LMS_SKILL_HISTORY (USER_ID, SKILL_NAME, SCORE_VALUE) VALUES (:usr_id, :sn, :sv)",
                {"usr_id": user_id, "sn": sk["skill_name"][:80], "sv": sk["current_score"]},
            )

    weak_skills = [s for s in all_skills if s["gap"] > 15 or s["status_tier"] == "WEAK"]
    strong_skills = [s for s in all_skills if s["current_score"] >= 70 or s["status_tier"] == "STRONG"]

    # Recommend courses for weak skills
    courses = oracle_db.query(
        """
        SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.SKILLS_GAINED, c.TOOLS_TECH, c.SHORT_DESC,
               cat.NAME AS CATEGORY_NAME
        FROM LMS_COURSES c
        LEFT JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
        WHERE c.IS_PUBLISHED = 1
        """
    )
    weak_query = " ".join(s["skill_name"] for s in weak_skills) or (chosen_benchmark["career_role"] if chosen_benchmark else "Python")
    rec_courses = recommend_courses_ml(weak_query, courses)[:4]

    history = oracle_db.query(
        """
        SELECT SKILL_NAME, SCORE_VALUE, TO_CHAR(RECORDED_AT, 'YYYY-MM-DD') AS REC_DATE
        FROM LMS_SKILL_HISTORY
        WHERE USER_ID = :usr_id AND RECORDED_AT >= TRUNC(SYSDATE) - 30
        ORDER BY RECORDED_AT ASC
        """,
        {"usr_id": user_id},
    )

    overall_readiness = round(
        sum(min(100.0, (s["current_score"] / max(1.0, s["target_score"])) * 100.0) for s in all_skills) / max(1, len(all_skills)),
        1,
    )

    return {
        "career_role": chosen_benchmark["career_role"] if chosen_benchmark else "Backend & Oracle Systems Engineer",
        "benchmark_description": chosen_benchmark.get("description") if chosen_benchmark else "",
        "available_roles": [b["career_role"] for b in benchmarks],
        "overall_readiness_pct": overall_readiness,
        "skills": all_skills,
        "strong_skills": strong_skills,
        "weak_skills": weak_skills,
        "recommended_courses": rec_courses,
        "history": history,
    }


def generate_personalized_roadmap(
    user_id: int,
    career_goal: str,
    skill_level: str,
    interests_text: str,
    diagnostic_score: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Generate or refresh an AI-personalized step-by-step learning roadmap using
    scikit-learn course similarity + enrollment & project completion state.
    """
    level = skill_level.upper() if skill_level.upper() in ("BEGINNER", "INTERMEDIATE", "ADVANCED") else "BEGINNER"
    courses = oracle_db.query(
        """
        SELECT c.COURSE_ID, c.TITLE, c.SLUG, c.DIFFICULTY, c.ESTIMATED_HOURS,
               c.SKILLS_GAINED, c.TOOLS_TECH, c.SHORT_DESC, cat.NAME AS CATEGORY_NAME
        FROM LMS_COURSES c
        LEFT JOIN LMS_CATEGORIES cat ON cat.CATEGORY_ID = c.CATEGORY_ID
        WHERE c.IS_PUBLISHED = 1
        """
    )
    enrollments = oracle_db.query(
        "SELECT COURSE_ID, STATUS FROM LMS_ENROLLMENTS WHERE USER_ID = :usr_id",
        {"usr_id": user_id},
    )
    completed_ids = {int(e["course_id"]) for e in enrollments if e["status"] == "COMPLETED"}

    query_text = f"{career_goal} {interests_text} {level}"
    ranked_courses = recommend_courses_ml(query_text, courses, completed_ids=completed_ids, skill_level=level)
    ordered = sorted(ranked_courses[:4], key=lambda c: DIFF_RANK.get(str(c["difficulty"]).upper(), 1))

    projects = oracle_db.query(
        "SELECT PROJECT_ID, TITLE, SLUG, CATEGORY, TECH_STACK, ESTIMATED_HOURS FROM LMS_PROJECTS WHERE IS_ACTIVE = 1"
    )
    problems = oracle_db.query(
        "SELECT PROBLEM_ID, TITLE, SLUG, CATEGORY FROM LMS_CODE_PROBLEMS WHERE IS_PUBLISHED = 1"
    )

    rationale = (
        f"Generated with scikit-learn TF-IDF course matching for '{career_goal}' at {level} level, "
        f"prioritizing your interests ({interests_text or 'core software engineering'}) and ordering foundations before industry projects."
    )

    existing_rm = oracle_db.query_one(
        "SELECT ROADMAP_ID FROM LMS_ROADMAPS WHERE USER_ID = :usr_id",
        {"usr_id": user_id},
    )
    if existing_rm:
        rm_id = existing_rm["roadmap_id"]
        oracle_db.execute(
            """
            UPDATE LMS_ROADMAPS
            SET CAREER_GOAL = :cg, SKILL_LEVEL = :sl, INTERESTS_TEXT = :it,
                AI_RATIONALE = :rat, UPDATED_AT = CURRENT_TIMESTAMP
            WHERE ROADMAP_ID = :rmid
            """,
            {"cg": career_goal[:120], "sl": level, "it": interests_text[:500], "rat": rationale, "rmid": rm_id},
        )
        oracle_db.execute("DELETE FROM LMS_ROADMAP_STEPS WHERE ROADMAP_ID = :rmid", {"rmid": rm_id})
    else:
        rm_id = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_ROADMAPS (USER_ID, CAREER_GOAL, SKILL_LEVEL, INTERESTS_TEXT, AI_RATIONALE)
            VALUES (:usr_id, :cg, :sl, :it, :rat)
            RETURNING ROADMAP_ID INTO :out_id
            """,
            {"usr_id": user_id, "cg": career_goal[:120], "sl": level, "it": interests_text[:500], "rat": rationale},
        )

    steps_to_insert = []
    # Step 1: Initial assessment
    diag_done = 1 if diagnostic_score is not None else 0
    steps_to_insert.append(
        {
            "step_order": 1,
            "step_type": "ASSESSMENT",
            "title": "Initial Skill Diagnostic Baseline",
            "description": "Calibrate your starting skill baseline for AI roadmap sequencing.",
            "course_id": None,
            "skill_tag": career_goal[:60],
            "resource_url": "/smart-learning",
            "estimated_hours": 0.5,
            "is_completed": diag_done,
        }
    )

    order_num = 2
    for idx, c in enumerate(ordered):
        is_done = 1 if int(c["course_id"]) in completed_ids else 0
        steps_to_insert.append(
            {
                "step_order": order_num,
                "step_type": "COURSE",
                "title": f"Complete Course: {c['title']}",
                "description": f"AI Match {c['ml_match_score']}% • Level: {c['difficulty']} • {c.get('skills_gained') or ''}"[:580],
                "course_id": int(c["course_id"]),
                "skill_tag": (c.get("category_name") or "Core")[:80],
                "resource_url": f"/courses/{c['slug']}",
                "estimated_hours": float(c.get("estimated_hours") or 12),
                "is_completed": is_done,
            }
        )
        order_num += 1

        if idx < len(problems):
            pb = problems[idx]
            solved_pb = oracle_db.query_one(
                """
                SELECT SUB_ID FROM LMS_PLAYGROUND_SUBS
                WHERE USER_ID = :usr_id AND PROBLEM_ID = :pid AND IS_SUBMITTED = 1
                  AND TOTAL_CASES > 0 AND PASSED_CASES = TOTAL_CASES
                """,
                {"usr_id": user_id, "pid": pb["problem_id"]},
            )
            steps_to_insert.append(
                {
                    "step_order": order_num,
                    "step_type": "PRACTICE",
                    "title": f"Coding Practice: {pb['title']}",
                    "description": f"Apply concepts in Monaco Playground ({pb['category']}).",
                    "course_id": int(c["course_id"]),
                    "skill_tag": pb["category"][:80],
                    "resource_url": f"/playground?problem={pb['slug']}",
                    "estimated_hours": 1.5,
                    "is_completed": 1 if solved_pb else 0,
                }
            )
            order_num += 1

    if projects:
        prj = projects[0]
        done_prj = oracle_db.query_one(
            "SELECT PROJ_SUB_ID FROM LMS_PROJECT_SUBMISSIONS WHERE USER_ID = :usr_id AND PROJECT_ID = :pid AND STATUS = 'EVALUATED'",
            {"usr_id": user_id, "pid": prj["project_id"]},
        )
        steps_to_insert.append(
            {
                "step_order": order_num,
                "step_type": "PROJECT",
                "title": f"Real-World Capstone: {prj['title']}",
                "description": f"Build & submit a portfolio-ready project ({prj['tech_stack']}).",
                "course_id": None,
                "skill_tag": prj["category"][:80],
                "resource_url": "/projects",
                "estimated_hours": float(prj.get("estimated_hours") or 12),
                "is_completed": 1 if done_prj else 0,
            }
        )

    for st in steps_to_insert:
        oracle_db.execute(
            """
            INSERT INTO LMS_ROADMAP_STEPS
                (ROADMAP_ID, STEP_ORDER, STEP_TYPE, TITLE, DESCRIPTION, COURSE_ID,
                 SKILL_TAG, RESOURCE_URL, ESTIMATED_HOURS, IS_COMPLETED, COMPLETED_AT)
            VALUES
                (:rmid, :ord, :stp, :ttl, :descr, :cid, :sk, :url, :hrs, :cmp,
                 CASE WHEN :cmp = 1 THEN CURRENT_TIMESTAMP ELSE NULL END)
            """,
            {
                "rmid": rm_id,
                "ord": st["step_order"],
                "stp": st["step_type"],
                "ttl": st["title"][:200],
                "descr": st["description"][:600],
                "cid": st["course_id"],
                "sk": st["skill_tag"],
                "url": st["resource_url"],
                "hrs": st["estimated_hours"],
                "cmp": st["is_completed"],
            },
        )

    pct = recompute_roadmap_completion(rm_id)
    return get_user_roadmap(user_id, fallback_pct=pct)


def recompute_roadmap_completion(roadmap_id: int) -> float:
    row = oracle_db.query_one(
        """
        SELECT COUNT(*) AS TOT, SUM(CASE WHEN IS_COMPLETED = 1 THEN 1 ELSE 0 END) AS DONE
        FROM LMS_ROADMAP_STEPS WHERE ROADMAP_ID = :rmid
        """,
        {"rmid": roadmap_id},
    ) or {"tot": 0, "done": 0}
    tot = max(1, int(row["tot"] or 0))
    done = int(row["done"] or 0)
    pct = round((done / tot) * 100.0, 1)
    oracle_db.execute(
        "UPDATE LMS_ROADMAPS SET COMPLETION_PCT = :pct, UPDATED_AT = CURRENT_TIMESTAMP WHERE ROADMAP_ID = :rmid",
        {"pct": pct, "rmid": roadmap_id},
    )
    return pct


def get_user_roadmap(user_id: int, fallback_pct: Optional[float] = None) -> Dict[str, Any]:
    rm = oracle_db.query_one(
        """
        SELECT ROADMAP_ID, USER_ID, CAREER_GOAL, SKILL_LEVEL, INTERESTS_TEXT, COMPLETION_PCT, AI_RATIONALE, UPDATED_AT
        FROM LMS_ROADMAPS WHERE USER_ID = :usr_id
        """,
        {"usr_id": user_id},
    )
    if not rm:
        return {"roadmap": None, "steps": []}

    # Auto-sync COURSE steps with LMS_ENROLLMENTS completions
    steps = oracle_db.query(
        """
        SELECT s.STEP_ID, s.STEP_ORDER, s.STEP_TYPE, s.TITLE, s.DESCRIPTION, s.COURSE_ID,
               s.SKILL_TAG, s.RESOURCE_URL, s.ESTIMATED_HOURS, s.IS_COMPLETED, s.COMPLETED_AT,
               c.TITLE AS COURSE_TITLE, c.SLUG AS COURSE_SLUG,
               NVL(e.PROGRESS_PCT, 0) AS COURSE_PROGRESS
        FROM LMS_ROADMAP_STEPS s
        LEFT JOIN LMS_COURSES c ON c.COURSE_ID = s.COURSE_ID
        LEFT JOIN LMS_ENROLLMENTS e ON e.COURSE_ID = s.COURSE_ID AND e.USER_ID = :usr_id
        WHERE s.ROADMAP_ID = :rmid
        ORDER BY s.STEP_ORDER ASC
        """,
        {"usr_id": user_id, "rmid": rm["roadmap_id"]},
    )
    changed = False
    for st in steps:
        if st["step_type"] == "COURSE" and float(st.get("course_progress") or 0) >= 100 and not st["is_completed"]:
            oracle_db.execute(
                "UPDATE LMS_ROADMAP_STEPS SET IS_COMPLETED = 1, COMPLETED_AT = CURRENT_TIMESTAMP WHERE STEP_ID = :sid",
                {"sid": st["step_id"]},
            )
            st["is_completed"] = 1
            changed = True
    if changed:
        rm["completion_pct"] = recompute_roadmap_completion(rm["roadmap_id"])
    elif fallback_pct is not None:
        rm["completion_pct"] = fallback_pct

    return {"roadmap": rm, "steps": steps}


def update_adaptive_topic(user_id: int, topic_tag: str, is_correct: bool) -> Dict[str, Any]:
    """
    Adaptive difficulty progression engine:
    - Raises difficulty (BEGINNER -> INTERMEDIATE -> ADVANCED) on consistent accuracy.
    - Recommends basic revision & lowers difficulty when struggling.
    """
    topic = (topic_tag or "General").strip()[:80]
    stat = oracle_db.query_one(
        "SELECT * FROM LMS_ADAPTIVE_TOPIC_STATS WHERE USER_ID = :usr_id AND TOPIC_TAG = :tp",
        {"usr_id": user_id, "tp": topic},
    )
    if not stat:
        level = "BEGINNER"
        mastery = 65.0 if is_correct else 35.0
        streak = 1 if is_correct else 0
        attempts = 1
        mistakes = 0 if is_correct else 1
        oracle_db.execute(
            """
            INSERT INTO LMS_ADAPTIVE_TOPIC_STATS
                (USER_ID, TOPIC_TAG, CURRENT_LEVEL, MASTERY_SCORE, CORRECT_STREAK, ATTEMPT_COUNT, MISTAKE_COUNT)
            VALUES (:usr_id, :tp, :lvl, :ms, :st, :att, :mis)
            """,
            {"usr_id": user_id, "tp": topic, "lvl": level, "ms": mastery, "st": streak, "att": attempts, "mis": mistakes},
        )
    else:
        level = stat["current_level"]
        mastery = float(stat["mastery_score"])
        streak = int(stat["correct_streak"])
        attempts = int(stat["attempt_count"]) + 1
        mistakes = int(stat["mistake_count"]) + (0 if is_correct else 1)

        if is_correct:
            streak += 1
            mastery = min(100.0, round(mastery * 0.75 + 25.0, 1))
            if streak >= 2 and mastery >= 72 and level == "BEGINNER":
                level = "INTERMEDIATE"
            elif streak >= 3 and mastery >= 85 and level == "INTERMEDIATE":
                level = "ADVANCED"
        else:
            streak = 0
            mastery = max(10.0, round(mastery * 0.75, 1))
            if mastery < 45 and level == "ADVANCED":
                level = "INTERMEDIATE"
            elif mastery < 35 and level == "INTERMEDIATE":
                level = "BEGINNER"

        oracle_db.execute(
            """
            UPDATE LMS_ADAPTIVE_TOPIC_STATS
            SET CURRENT_LEVEL = :lvl, MASTERY_SCORE = :ms, CORRECT_STREAK = :st,
                ATTEMPT_COUNT = :att, MISTAKE_COUNT = :mis, LAST_PRACTICED = CURRENT_TIMESTAMP
            WHERE STAT_ID = :sid
            """,
            {"lvl": level, "ms": mastery, "st": streak, "att": attempts, "mis": mistakes, "sid": stat["stat_id"]},
        )

    return {
        "topic_tag": topic,
        "current_level": level,
        "mastery_score": mastery,
        "correct_streak": streak,
        "needs_revision": mastery < 55.0,
    }


def schedule_spaced_repetition(
    user_id: int,
    topic_tag: str,
    source_type: str,
    quality: int,
    question_id: Optional[int] = None,
    card_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    SM-2 Spaced Repetition Scheduler persisted in Oracle LMS_REVISION_QUEUE.
    quality: 0..5 (0-2 = incorrect/hard -> reset interval to 1 day; 3-5 = remembered).
    """
    q = max(0, min(5, int(quality)))
    if question_id:
        existing = oracle_db.query_one(
            "SELECT * FROM LMS_REVISION_QUEUE WHERE USER_ID = :usr_id AND QUESTION_ID = :qid",
            {"usr_id": user_id, "qid": question_id},
        )
    elif card_id:
        existing = oracle_db.query_one(
            "SELECT * FROM LMS_REVISION_QUEUE WHERE USER_ID = :usr_id AND CARD_ID = :cid",
            {"usr_id": user_id, "cid": card_id},
        )
    else:
        existing = None

    if existing:
        ef = float(existing["ease_factor"])
        interval = int(existing["interval_days"])
        reps = int(existing["repetitions"])
        mistakes = int(existing["mistake_count"])
    else:
        ef = 2.5
        interval = 1
        reps = 0
        mistakes = 0

    if q < 3:
        reps = 0
        interval = 1
        mistakes += 1
        status_str = "DUE"
        next_dt = datetime.datetime.utcnow() + datetime.timedelta(hours=12 if q <= 1 else 24)
    else:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = max(2, round(interval * ef))
        reps += 1
        ef = max(1.3, round(ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)), 2))
        status_str = "MASTERED" if reps >= 3 and q >= 4 else "DUE"
        next_dt = datetime.datetime.utcnow() + datetime.timedelta(days=interval)

    if existing:
        oracle_db.execute(
            """
            UPDATE LMS_REVISION_QUEUE
            SET EASE_FACTOR = :ef, INTERVAL_DAYS = :iv, REPETITIONS = :rp,
                MISTAKE_COUNT = :mc, NEXT_REVIEW_AT = :nra, LAST_REVIEWED_AT = CURRENT_TIMESTAMP,
                STATUS = :st
            WHERE REVISION_ID = :rid
            """,
            {
                "ef": ef, "iv": interval, "rp": reps, "mc": mistakes,
                "nra": next_dt, "st": status_str, "rid": existing["revision_id"],
            },
        )
        rid = existing["revision_id"]
    else:
        rid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_REVISION_QUEUE
                (USER_ID, TOPIC_TAG, SOURCE_TYPE, QUESTION_ID, CARD_ID, EASE_FACTOR,
                 INTERVAL_DAYS, REPETITIONS, MISTAKE_COUNT, NEXT_REVIEW_AT, STATUS)
            VALUES
                (:usr_id, :tp, :src, :qid, :cid, :ef, :iv, :rp, :mc, :nra, :st)
            RETURNING REVISION_ID INTO :out_id
            """,
            {
                "usr_id": user_id,
                "tp": (topic_tag or "General")[:80],
                "src": source_type[:24],
                "qid": question_id,
                "cid": card_id,
                "ef": ef,
                "iv": interval,
                "rp": reps,
                "mc": max(1 if q < 3 else 0, mistakes),
                "nra": next_dt,
                "st": status_str,
            },
        )

    return {
        "revision_id": rid,
        "ease_factor": ef,
        "interval_days": interval,
        "repetitions": reps,
        "status": status_str,
        "next_review_at": next_dt.isoformat(),
    }
