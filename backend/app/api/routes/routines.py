"""
Routines API routes for automated queries.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status, BackgroundTasks

from app.api.deps import CurrentUser
from app.db.supabase import RoutineRepository, RoutineExecutionRepository
from app.services.scheduler import routine_scheduler
from app.services.query.text_to_sql import text_to_sql_service
from app.models.routine import (
    Routine, RoutineCreate, RoutineUpdate, RoutineResponse,
    RoutineExecution, ScheduleType, RoutineStatus
)


router = APIRouter()
routine_repo = RoutineRepository()
execution_repo = RoutineExecutionRepository()


async def execute_routine_task(routine_id: str):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        return
    
    start_time = datetime.now(timezone.utc)
    
    try:
        result = await text_to_sql_service.query(routine["query"])
        
        execution_data = {
            "id": str(uuid.uuid4()),
            "routine_id": routine_id,
            "executed_at": start_time.isoformat(),
            "status": RoutineStatus.SUCCESS.value,
            "result_count": result.total_count,
            "result_data": {
                "columns": result.columns,
                "results": result.results[:100],
                "sql": result.sql_generated
            },
            "duration_ms": int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        }
        await execution_repo.create(execution_data)
        
        await routine_repo.update(routine_id, {
            "last_run_at": start_time.isoformat(),
            "run_count": routine.get("run_count", 0) + 1
        })
        
    except Exception as e:
        execution_data = {
            "id": str(uuid.uuid4()),
            "routine_id": routine_id,
            "executed_at": start_time.isoformat(),
            "status": RoutineStatus.FAILED.value,
            "result_count": 0,
            "error_message": str(e),
            "duration_ms": int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        }
        await execution_repo.create(execution_data)


@router.post("", response_model=RoutineResponse, status_code=status.HTTP_201_CREATED)
async def create_routine(routine_data: RoutineCreate, current_user: CurrentUser):
    routine_id = str(uuid.uuid4())
    
    routine_dict = {
        "id": routine_id,
        "user_id": current_user.id,
        "name": routine_data.name,
        "description": routine_data.description,
        "query": routine_data.query,
        "is_active": routine_data.is_active,
        "schedule_type": routine_data.schedule_type.value,
        "schedule_interval_hours": routine_data.schedule_interval_hours,
        "schedule_time": routine_data.schedule_time.isoformat() if routine_data.schedule_time else None,
        "schedule_day_of_week": routine_data.schedule_day_of_week,
        "schedule_day_of_month": routine_data.schedule_day_of_month,
        "timezone": routine_data.timezone,
        "run_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    created = await routine_repo.create(routine_dict)
    return RoutineResponse(**created)


@router.get("", response_model=list[RoutineResponse])
async def list_routines(current_user: CurrentUser):
    routines = await routine_repo.get_by_user(current_user.id)
    return [RoutineResponse(**r) for r in routines]


@router.get("/{routine_id}", response_model=RoutineResponse)
async def get_routine(routine_id: str, current_user: CurrentUser):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routine not found")
    if routine["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return RoutineResponse(**routine)


@router.put("/{routine_id}", response_model=RoutineResponse)
async def update_routine(routine_id: str, routine_data: RoutineUpdate, current_user: CurrentUser):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routine not found")
    if routine["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    update_data = routine_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated = await routine_repo.update(routine_id, update_data)
    return RoutineResponse(**updated)


@router.delete("/{routine_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_routine(routine_id: str, current_user: CurrentUser):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routine not found")
    if routine["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    routine_scheduler.unschedule_routine(routine_id)
    await routine_repo.delete(routine_id)


@router.post("/{routine_id}/run")
async def run_routine(routine_id: str, background_tasks: BackgroundTasks, current_user: CurrentUser):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routine not found")
    if routine["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    background_tasks.add_task(execute_routine_task, routine_id)
    return {"message": "Routine execution started", "routine_id": routine_id}


@router.get("/{routine_id}/history", response_model=list[RoutineExecution])
async def get_routine_history(routine_id: str, current_user: CurrentUser, limit: int = 20):
    routine = await routine_repo.get_by_id(routine_id)
    if not routine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Routine not found")
    if routine["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    history = await execution_repo.get_history(routine_id, limit=limit)
    return [RoutineExecution(**h) for h in history]
