from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator
from sqlmodel import Field, SQLModel


class TaskStatus(str, Enum):
    TODO = "ToDo"
    IN_PROGRESS = "InProgress"
    DONE = "Done"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: str = ""
    status: str = TaskStatus.TODO.value
    priority: str = TaskPriority.MEDIUM.value
    assignee: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: Optional[str] = ""
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee: Optional[str] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value: object) -> str:
        """Validate and normalize a task title.

        Args:
            value (object): The raw title value supplied for the field.

        Returns:
            str: The stripped, non-empty title.

        Raises:
            ValueError: If `value` is None, empty after stripping, or
                longer than 200 characters.
            TypeError: If `value` is not a string.
        """
        if value is None:
            raise ValueError("title is required")
        if not isinstance(value, str):
            raise TypeError("title must be a string")

        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("title cannot be empty")
        if len(cleaned_value) > 200:
            raise ValueError("title must be 200 characters or fewer")
        return cleaned_value

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: object) -> str:
        """Validate and normalize a task description.

        Args:
            value (object): The raw description value supplied for the
                field, or None.

        Returns:
            str: `value` unchanged, or "" if `value` is None.

        Raises:
            TypeError: If `value` is not None and not a string.
        """
        if value is None:
            return ""
        if not isinstance(value, str):
            raise TypeError("description must be a string")
        return value


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee: Optional[str] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, value: object) -> Optional[str]:
        """Validate and normalize an optional task title update.

        Args:
            value (object): The raw title value supplied for the field, or
                None if the title is not being updated.

        Returns:
            Optional[str]: None if `value` is None, otherwise the
                stripped, non-empty title.

        Raises:
            ValueError: If `value` is explicitly None, empty after
                stripping, or longer than 200 characters.
            TypeError: If `value` is not None and not a string.
        """
        if value is None:
            raise ValueError("title cannot be null")
        if not isinstance(value, str):
            raise TypeError("title must be a string")

        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("title cannot be empty")
        if len(cleaned_value) > 200:
            raise ValueError("title must be 200 characters or fewer")
        return cleaned_value

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: object) -> str:
        """Validate and normalize an optional task description update.

        Args:
            value (object): The raw description value supplied for the
                field, or None if the description is not being updated.

        Returns:
            str: `value` unchanged, or "" if `value` is explicitly None.

        Raises:
            TypeError: If `value` is not None and not a string.
        """
        if value is None:
            return ""
        if not isinstance(value, str):
            raise TypeError("description must be a string")
        return value

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, value: object) -> object:
        """Reject an explicit null status update.

        Args:
            value (object): The raw status value supplied for the field, or
                None if the status is not being updated.

        Returns:
            object: `value` unchanged, for normal enum coercion.

        Raises:
            ValueError: If `value` is explicitly None.
        """
        if value is None:
            raise ValueError("status cannot be null")
        return value

    @field_validator("priority", mode="before")
    @classmethod
    def validate_priority(cls, value: object) -> object:
        """Reject an explicit null priority update.

        Args:
            value (object): The raw priority value supplied for the field,
                or None if the priority is not being updated.

        Returns:
            object: `value` unchanged, for normal enum coercion.

        Raises:
            ValueError: If `value` is explicitly None.
        """
        if value is None:
            raise ValueError("priority cannot be null")
        return value


class TaskResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    assignee: Optional[str]
    created_at: datetime
    updated_at: datetime
    comment_count: int


class Comment(SQLModel, table=True):
    __tablename__ = "comments"

    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id", index=True)
    text: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text", mode="before")
    @classmethod
    def validate_text(cls, value: object) -> str:
        """Validate a comment's text content.

        Args:
            value (object): The raw comment text supplied for the field.

        Returns:
            str: The validated comment text, unchanged.

        Raises:
            TypeError: If `value` is not a string.
            ValueError: If `value` is blank after stripping, or longer
                than MAX_COMMENT_LENGTH characters (raised by
                validate_comment_text).
        """
        if not isinstance(value, str):
            raise TypeError("text must be a string")

        # Deferred import: business_rules imports TaskStatus from this module,
        # so importing at module level here would be circular.
        from app.business_rules import validate_comment_text

        validate_comment_text(value)
        return value


class CommentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    task_id: str
    text: str
    created_at: datetime
