"""
Saved prompts API routes.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser
from app.db.supabase import PromptRepository
from app.models.prompt import (
    SavedPrompt, PromptCreate, PromptUpdate, PromptResponse, PromptCategory
)


router = APIRouter()
prompt_repo = PromptRepository()


@router.post("", response_model=PromptResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(prompt_data: PromptCreate, current_user: CurrentUser):
    prompt_dict = {
        "id": str(uuid.uuid4()),
        "user_id": current_user.id,
        "name": prompt_data.name,
        "description": prompt_data.description,
        "category": prompt_data.category.value,
        "template": prompt_data.template,
        "variables": prompt_data.variables,
        "is_shared": prompt_data.is_shared,
        "use_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    created = await prompt_repo.create(prompt_dict)
    return PromptResponse(**created)


@router.get("", response_model=list[PromptResponse])
async def list_prompts(current_user: CurrentUser, category: Optional[PromptCategory] = None):
    prompts = await prompt_repo.get_by_user_or_shared(
        current_user.id,
        category=category.value if category else None
    )
    return [PromptResponse(**p) for p in prompts]


@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(prompt_id: str, current_user: CurrentUser):
    prompt = await prompt_repo.get_by_id(prompt_id)
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    if prompt["user_id"] != current_user.id and not prompt.get("is_shared"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return PromptResponse(**prompt)


@router.put("/{prompt_id}", response_model=PromptResponse)
async def update_prompt(prompt_id: str, prompt_data: PromptUpdate, current_user: CurrentUser):
    prompt = await prompt_repo.get_by_id(prompt_id)
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    if prompt["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    update_data = prompt_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    if "category" in update_data:
        update_data["category"] = update_data["category"].value
    updated = await prompt_repo.update(prompt_id, update_data)
    return PromptResponse(**updated)


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt(prompt_id: str, current_user: CurrentUser):
    prompt = await prompt_repo.get_by_id(prompt_id)
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    if prompt["user_id"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    await prompt_repo.delete(prompt_id)


@router.post("/{prompt_id}/use")
async def use_prompt(prompt_id: str, current_user: CurrentUser):
    prompt = await prompt_repo.get_by_id(prompt_id)
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    await prompt_repo.update(prompt_id, {"use_count": prompt.get("use_count", 0) + 1})
    return {"template": prompt["template"], "variables": prompt["variables"]}
