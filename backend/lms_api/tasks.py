import logging
from celery import shared_task
from django.conf import settings

from . import oracle_db
from .consumers import push_notification
from .ml_engine import compute_skill_profile_and_gaps

logger = logging.getLogger(__name__)


@shared_task(name="lms_api.tasks.recompute_student_skills")
def task_recompute_student_skills(user_id: int, career_role: str = ""):
    try:
        return compute_skill_profile_and_gaps(user_id, career_role or None)
    except Exception as exc:
        logger.warning("Skill recompute failed for user %s: %s", user_id, exc)
        return None


@shared_task(name="lms_api.tasks.schedule_revision_reminders")
def task_schedule_revision_reminders(user_id: int):
    """
    Check due spaced-repetition flashcards & mistake items in Oracle and emit
    a revision reminder notification if items are due now.
    """
    due = oracle_db.query_one(
        """
        SELECT COUNT(*) AS CNT
        FROM LMS_REVISION_QUEUE
        WHERE USER_ID = :usr_id AND STATUS = 'DUE' AND NEXT_REVIEW_AT <= CURRENT_TIMESTAMP
        """,
        {"usr_id": user_id},
    ) or {"cnt": 0}
    cnt = int(due.get("cnt") or 0)
    if cnt > 0:
        recent = oracle_db.query_one(
            """
            SELECT NOTIF_ID FROM LMS_NOTIFICATIONS
            WHERE USER_ID = :usr_id AND NOTIF_TYPE = 'REVISION' AND TRUNC(CREATED_AT) = TRUNC(SYSDATE)
            """,
            {"usr_id": user_id},
        )
        if not recent:
            push_notification(
                user_id=user_id,
                notif_type="REVISION",
                title="Smart Revision Due",
                message=f"You have {cnt} spaced-repetition card(s) or mistake drill(s) ready to review today.",
                link_url="/smart-learning?tab=revision",
            )
    return cnt


def dispatch_task(celery_task, *args, **kwargs):
    """
    Enqueue a Celery task via Redis when USE_REDIS is active; otherwise run eagerly
    so background task execution never blocks or crashes when Redis is stopped locally.
    """
    if getattr(settings, "USE_REDIS", False) and not getattr(settings, "CELERY_TASK_ALWAYS_EAGER", True):
        return celery_task.delay(*args, **kwargs)
    return celery_task.apply(args=args, kwargs=kwargs).get()
