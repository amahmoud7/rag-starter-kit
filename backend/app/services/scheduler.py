"""
Scheduler service for routine automation.
"""

from datetime import datetime, timedelta
from typing import Callable, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

import logging

from app.config import settings
from app.models.routine import ScheduleType

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def init_scheduler() -> None:
    """Initialize the scheduler."""
    global _scheduler

    _scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)
    _scheduler.start()
    logger.info("Scheduler initialized with timezone: %s", settings.scheduler_timezone)


async def shutdown_scheduler() -> None:
    """Shutdown the scheduler."""
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler shutdown complete")


def get_scheduler() -> AsyncIOScheduler:
    """Get the scheduler instance."""
    if _scheduler is None:
        raise RuntimeError("Scheduler not initialized")
    return _scheduler


class RoutineScheduler:
    """Manages scheduled routine execution."""
    
    def schedule_routine(
        self,
        routine_id: str,
        schedule_type: ScheduleType,
        callback: Callable,
        schedule_time: str | None = None,
        schedule_day_of_week: int | None = None,
        schedule_day_of_month: int | None = None,
        schedule_interval_hours: int | None = None,
        schedule_cron: str | None = None,
        timezone: str | None = None
    ) -> str:
        """
        Schedule a routine for execution.
        
        Returns:
            Job ID for the scheduled routine
        """
        scheduler = get_scheduler()
        tz = timezone or settings.scheduler_timezone
        
        trigger = self._create_trigger(
            schedule_type=schedule_type,
            schedule_time=schedule_time,
            schedule_day_of_week=schedule_day_of_week,
            schedule_day_of_month=schedule_day_of_month,
            schedule_interval_hours=schedule_interval_hours,
            schedule_cron=schedule_cron,
            timezone=tz
        )
        
        job = scheduler.add_job(
            callback,
            trigger=trigger,
            id=f"routine_{routine_id}",
            replace_existing=True,
            kwargs={"routine_id": routine_id}
        )
        
        return job.id
    
    def _create_trigger(
        self,
        schedule_type: ScheduleType,
        schedule_time: str | None,
        schedule_day_of_week: int | None,
        schedule_day_of_month: int | None,
        schedule_interval_hours: int | None,
        schedule_cron: str | None,
        timezone: str
    ):
        """Create appropriate trigger based on schedule type."""
        if schedule_type == ScheduleType.INTERVAL:
            hours = schedule_interval_hours or 24
            return IntervalTrigger(hours=hours, timezone=timezone)
        
        hour, minute = 9, 0
        if schedule_time:
            parts = schedule_time.split(":")
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
        
        if schedule_type == ScheduleType.DAILY:
            return CronTrigger(hour=hour, minute=minute, timezone=timezone)
        
        elif schedule_type == ScheduleType.WEEKLY:
            day = schedule_day_of_week if schedule_day_of_week is not None else 0
            return CronTrigger(
                day_of_week=day,
                hour=hour,
                minute=minute,
                timezone=timezone
            )
        
        elif schedule_type == ScheduleType.MONTHLY:
            day = schedule_day_of_month if schedule_day_of_month is not None else 1
            return CronTrigger(
                day=day,
                hour=hour,
                minute=minute,
                timezone=timezone
            )
        
        elif schedule_type == ScheduleType.CRON:
            if schedule_cron:
                parts = schedule_cron.split()
                return CronTrigger(
                    minute=parts[0] if len(parts) > 0 else "*",
                    hour=parts[1] if len(parts) > 1 else "*",
                    day=parts[2] if len(parts) > 2 else "*",
                    month=parts[3] if len(parts) > 3 else "*",
                    day_of_week=parts[4] if len(parts) > 4 else "*",
                    timezone=timezone
                )
            return CronTrigger(hour=hour, minute=minute, timezone=timezone)
        
        return CronTrigger(hour=hour, minute=minute, timezone=timezone)
    
    def unschedule_routine(self, routine_id: str) -> bool:
        """Remove a routine from the schedule."""
        scheduler = get_scheduler()
        job_id = f"routine_{routine_id}"
        
        job = scheduler.get_job(job_id)
        if job:
            scheduler.remove_job(job_id)
            return True
        return False
    
    def get_next_run(self, routine_id: str) -> datetime | None:
        """Get the next scheduled run time for a routine."""
        scheduler = get_scheduler()
        job = scheduler.get_job(f"routine_{routine_id}")
        
        if job and job.next_run_time:
            return job.next_run_time
        return None
    
    def list_scheduled_jobs(self) -> list[dict[str, Any]]:
        """List all scheduled jobs."""
        scheduler = get_scheduler()
        jobs = []
        
        for job in scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None
            })
        
        return jobs


routine_scheduler = RoutineScheduler()
