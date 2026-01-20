"""
Saved prompt models for template management.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class PromptCategory(str, Enum):
    """Categories for saved prompts."""
    SEARCH = "search"
    ANALYZE = "analyze"
    SUMMARIZE = "summarize"
    REPORT = "report"
    REVIEW = "review"
    DRAFT = "draft"
    COMPARE = "compare"
    EXTRACT = "extract"
    OTHER = "other"


class PromptBase(BaseModel):
    """Base prompt model."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: PromptCategory = PromptCategory.OTHER
    template: str = Field(..., min_length=1)
    variables: list[str] = Field(default_factory=list)  # Placeholders like {{client_name}}
    is_shared: bool = False  # Share with team


class PromptCreate(PromptBase):
    """Model for creating a saved prompt."""
    pass


class PromptUpdate(BaseModel):
    """Model for updating a saved prompt."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[PromptCategory] = None
    template: Optional[str] = None
    variables: Optional[list[str]] = None
    is_shared: Optional[bool] = None


class SavedPrompt(PromptBase):
    """Full saved prompt model."""
    id: str
    user_id: str
    use_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PromptResponse(BaseModel):
    """Saved prompt response model."""
    id: str
    name: str
    description: Optional[str]
    category: PromptCategory
    template: str
    variables: list[str]
    is_shared: bool
    use_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class PromptExecute(BaseModel):
    """Model for executing a prompt with variable substitution."""
    prompt_id: str
    variable_values: dict[str, str] = Field(default_factory=dict)
