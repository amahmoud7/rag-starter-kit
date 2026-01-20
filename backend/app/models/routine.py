"""
Routine models for automated query scheduling.
"""

from datetime import datetime, time
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ScheduleType(str, Enum):
    """Type of schedule for routines."""
    INTERVAL = "interval"  # Run every X hours/minutes
    DAILY = "daily"  # Run daily at specific time
    WEEKLY = "weekly"  # Run weekly on specific day
    MONTHLY = "monthly"  # Run monthly on specific day
    CRON = "cron"  # Custom cron expression


class RoutineStatus(str, Enum):
    """Execution status of a routine."""
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"
    RUNNING = "running"


class RoutineBase(BaseModel):
    """Base routine model."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    query: str = Field(..., min_length=1)
    is_active: bool = True
    
    # Scheduling
    schedule_type: ScheduleType = ScheduleType.DAILY
    schedule_interval_hours: Optional[int] = None  # For INTERVAL type
    schedule_time: Optional[time] = None  # Time of day for DAILY/WEEKLY/MONTHLY
    schedule_day_of_week: Optional[int] = None  # 0=Monday, 6=Sunday
    schedule_day_of_month: Optional[int] = None  # 1-31
    schedule_cron: Optional[str] = None  # For CRON type
    timezone: str = "America/New_York"
    
    # Notification settings
    notify_on_results: bool = True
    notify_email: Optional[str] = None
    min_results_to_notify: int = 1


class RoutineCreate(RoutineBase):
    """Model for creating a routine."""
    template_id: Optional[str] = None  # Create from template


class RoutineUpdate(BaseModel):
    """Model for updating a routine."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    query: Optional[str] = None
    is_active: Optional[bool] = None
    schedule_type: Optional[ScheduleType] = None
    schedule_interval_hours: Optional[int] = None
    schedule_time: Optional[time] = None
    schedule_day_of_week: Optional[int] = None
    schedule_day_of_month: Optional[int] = None
    schedule_cron: Optional[str] = None
    timezone: Optional[str] = None
    notify_on_results: Optional[bool] = None
    notify_email: Optional[str] = None
    min_results_to_notify: Optional[int] = None


class Routine(RoutineBase):
    """Full routine model."""
    id: str
    user_id: str
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    run_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RoutineResponse(BaseModel):
    """Routine response model."""
    id: str
    name: str
    description: Optional[str]
    query: str
    is_active: bool
    schedule_type: ScheduleType
    schedule_time: Optional[time]
    schedule_day_of_week: Optional[int]
    timezone: str
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    run_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class RoutineExecution(BaseModel):
    """Record of a routine execution."""
    id: str
    routine_id: str
    executed_at: datetime
    status: RoutineStatus
    result_count: int = 0
    result_data: dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None

    class Config:
        from_attributes = True


class RoutineTemplate(BaseModel):
    """Pre-built routine template."""
    id: str
    name: str
    description: Optional[str]
    category: str
    query_template: str
    default_schedule_type: ScheduleType
    default_schedule_time: Optional[time]
    is_system: bool = False

    class Config:
        from_attributes = True
