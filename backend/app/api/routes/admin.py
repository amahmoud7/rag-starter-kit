"""
Admin API routes for system management.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, status, BackgroundTasks

from app.api.deps import AdminUser, CurrentUser
from app.db.supabase import UserRepository
from app.services.storage.s3 import s3_storage
from app.services.storage.local import local_storage
from app.models.user import UserResponse, UserUpdate
from app.core.permissions import UserRole
from app.config import settings


router = APIRouter()
user_repo = UserRepository()


@router.get("/users", response_model=list[UserResponse])
async def list_users(current_user: AdminUser, limit: int = 100, offset: int = 0):
    users = await user_repo.get_all(limit=limit, offset=offset)
    return [UserResponse(**u) for u in users]


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, user_data: UserUpdate, current_user: AdminUser):
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    update_data = user_data.model_dump(exclude_unset=True)
    if "role" in update_data:
        update_data["role"] = update_data["role"].value
    updated = await user_repo.update(user_id, update_data)
    return UserResponse(**updated)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: str, current_user: AdminUser):
    if user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await user_repo.delete(user_id)


@router.post("/backup")
async def create_backup(background_tasks: BackgroundTasks, current_user: AdminUser):
    background_tasks.add_task(s3_storage.create_backup, settings.local_storage_path)
    return {"message": "Backup started", "status": "in_progress"}


@router.get("/backups")
async def list_backups(current_user: AdminUser):
    backups = await s3_storage.list_backups()
    return {"backups": backups}


@router.post("/restore")
async def restore_backup(backup_name: str, current_user: AdminUser):
    backups = await s3_storage.list_backups()
    backup = next((b for b in backups if b["name"] == backup_name), None)
    if not backup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found")
    count = await s3_storage.restore_backup(backup["prefix"], settings.local_storage_path)
    return {"message": f"Restored {count} files", "backup": backup_name}


@router.get("/stats")
async def get_system_stats(current_user: AdminUser):
    storage_stats = await local_storage.get_storage_stats()
    user_count = await user_repo.count()
    return {
        "users": user_count,
        "storage": storage_stats
    }
