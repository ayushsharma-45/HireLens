"""Celery signals carry no candidate text, file names, identities or keys."""

import os
from functools import lru_cache

import runs
from celery import Celery

celery = Celery(
    "hirelens", broker=os.getenv("MATCHER_CELERY_URL", "redis://127.0.0.1:6379/0")
)
celery.conf.update(
    task_ignore_result=True,
    task_serializer="json",
    accept_content=["json"],
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"max_retries": 1},
    beat_schedule={
        "recover-expired-leases": {"task": "hirelens.drain", "schedule": 30.0},
        "feedback-expiry": {"task": "hirelens.cleanup", "schedule": 3600.0},
    },
)


@lru_cache(maxsize=1)
def store():
    return runs.Store()


@celery.task(name="hirelens.drain")
def drain():
    from app import analyze

    if store().once(analyze):
        drain.apply_async(retry=False)


@celery.task(name="hirelens.cleanup")
def cleanup():
    import learning

    learning.init(store())
    learning.purge(store())


def notify():
    if os.getenv("MATCHER_CELERY_URL"):
        try:
            drain.apply_async(retry=False)
        except Exception:
            import logging

            logging.getLogger(__name__).warning(
                "Worker notification unavailable. The periodic scan will retry."
            )
