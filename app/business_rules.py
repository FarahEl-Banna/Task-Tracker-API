from fastapi import HTTPException, status

from app.models import TaskStatus


VALID_TRANSITIONS: frozenset[tuple[TaskStatus, TaskStatus]] = frozenset({
    (TaskStatus.TODO, TaskStatus.IN_PROGRESS),
    (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
    (TaskStatus.DONE, TaskStatus.IN_PROGRESS),
    (TaskStatus.TODO, TaskStatus.TODO),
    (TaskStatus.IN_PROGRESS, TaskStatus.IN_PROGRESS),
    (TaskStatus.DONE, TaskStatus.DONE),
})


def validate_status_transition(current: TaskStatus, new: TaskStatus) -> None:
    """Validate that a task status transition is allowed.

    Args:
        current (TaskStatus): The task's current status before the update.
        new (TaskStatus): The status being requested for the task.

    Returns:
        None: Nothing is returned when the transition is valid.

    Raises:
        HTTPException: 422 Unprocessable Entity if the (current, new) pair
            is not present in VALID_TRANSITIONS.
    """
    if (current, new) not in VALID_TRANSITIONS:
        allowed = sorted({f"{f.value}->{t.value}" for f, t in VALID_TRANSITIONS})
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status transition from {current.value} to {new.value}. Allowed transitions: {allowed}",
        )


MAX_COMMENT_LENGTH = 1000


def validate_comment_text(text: str) -> None:
    """Validate that comment text is non-blank and within the length limit.

    Args:
        text (str): The raw comment text to validate.

    Returns:
        None: Nothing is returned when the text is valid.

    Raises:
        ValueError: If `text` is blank after stripping whitespace, or is
            longer than MAX_COMMENT_LENGTH characters.
    """
    if not text.strip():
        raise ValueError("comment text cannot be blank")
    if len(text) > MAX_COMMENT_LENGTH:
        raise ValueError(f"comment text must be {MAX_COMMENT_LENGTH} characters or fewer")
