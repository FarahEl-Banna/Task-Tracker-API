"""
Task Tracker API - Module 1 skeleton.

This is an intentionally minimal FastAPI application skeleton. Per
ADR-001 (docs/adr/001-storage-layer.md), the storage layer uses
SQLite + SQLModel with a local database file. This file wires up the
FastAPI app instance and a health check endpoint.
"""

from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app import storage
from app.business_rules import validate_status_transition
from app.models import (
    CommentCreate,
    CommentResponse,
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)
from app.storage import get_engine, init_db

app = FastAPI(
    title="Task Tracker API",
    description="Module 1 learning project: a minimal task tracking REST API.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhostt:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5173",
        "null",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=False,
)


@app.on_event("startup")
def startup_event() -> None:
    """Initialize the SQLite schema when the application starts.

    Returns:
        None

    Raises:
        None
    """
    init_db(engine=get_engine())


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskCreate) -> TaskResponse:
    """Create a new task.

    Args:
        payload (TaskCreate): The task data from the request body (title,
            description, status, priority, assignee).

    Returns:
        TaskResponse: The newly created task, HTTP 201.

    Raises:
        HTTPException: 422 Unprocessable Entity if `payload` fails
            TaskCreate validation (e.g. missing/blank/oversized title, or
            an unknown field).

    Example:
        >>> response = client.post("/tasks", json={"title": "Write tests"})
        >>> response.status_code
        201
        >>> response.json()["title"]
        'Write tests'
    """
    return storage.add_task(payload)


@app.get("/tasks", response_model=list[TaskResponse], tags=["tasks"])
def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
    assignee: str | None = None,
) -> list[TaskResponse]:
    """List tasks, optionally filtered by status, priority, assignee, and search text.

    Args:
        status (TaskStatus | None): Query param. If given, only return
            tasks with this status.
        priority (TaskPriority | None): Query param. If given, only
            return tasks with this priority.
        search (str | None): Query param. If given and non-blank, only
            return tasks whose title or description contains this text.
        assignee (str | None): Query param. If given, only return tasks
            with this assignee.

    Returns:
        list[TaskResponse]: Matching tasks ordered by creation time.

    Raises:
        HTTPException: 422 Unprocessable Entity if `status` or `priority`
            is supplied but is not a valid TaskStatus/TaskPriority value.

    Example:
        >>> response = client.get("/tasks", params={"status": "ToDo"})
        >>> response.status_code
        200
        >>> isinstance(response.json(), list)
        True
    """
    return storage.get_all_tasks(status=status, priority=priority, search=search, assignee=assignee)


@app.get("/tasks/assignees", response_model=list[str], tags=["tasks"])
def list_assignees() -> list[str]:
    """List the distinct assignee names across all tasks.

    Returns:
        list[str]: Sorted list of unique, non-empty assignee names.

    Raises:
        None

    Example:
        >>> response = client.get("/tasks/assignees")
        >>> response.status_code
        200
        >>> isinstance(response.json(), list)
        True
    """
    return storage.get_distinct_assignees()


@app.get("/tasks/{task_id}", response_model=TaskResponse, tags=["tasks"])
def get_task(task_id: str) -> TaskResponse:
    """Get a single task by id.

    Args:
        task_id (str): The id of the task to retrieve, from the URL path.

    Returns:
        TaskResponse: The matching task.

    Raises:
        HTTPException: 404 Not Found if no task with `task_id` exists.

    Example:
        >>> response = client.get("/tasks/1")
        >>> response.status_code
        200
        >>> response.json()["id"]
        '1'
    """
    task = storage.get_task_by_id(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return task


@app.patch("/tasks/{task_id}", response_model=TaskResponse, tags=["tasks"])
def update_task(task_id: str, payload: TaskUpdate) -> TaskResponse:
    """Partially update a task.

    Only fields explicitly present in `payload` are changed. If `status`
    is present, the transition from the task's current status is
    validated before anything is updated.

    Args:
        task_id (str): The id of the task to update, from the URL path.
        payload (TaskUpdate): The fields to update.

    Returns:
        TaskResponse: The updated task.

    Raises:
        HTTPException: 404 Not Found if no task with `task_id` exists.
        HTTPException: 422 Unprocessable Entity if `payload` fails
            TaskUpdate validation, or if `payload.status` is present and
            is not a valid transition from the task's current status.

    Example:
        >>> response = client.patch("/tasks/1", json={"status": "InProgress"})
        >>> response.status_code
        200
        >>> response.json()["status"]
        'InProgress'
    """
    if payload.status is not None:
        existing_task = storage.get_task_by_id(task_id)
        if existing_task is None:
            raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
        validate_status_transition(existing_task.status, payload.status)

    task = storage.update_task(task_id, payload)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: str) -> None:
    """Delete a task by id.

    Args:
        task_id (str): The id of the task to delete, from the URL path.

    Returns:
        None: Returns no content, HTTP 204.

    Raises:
        HTTPException: 404 Not Found if no task with `task_id` exists.

    Example:
        >>> response = client.delete("/tasks/1")
        >>> response.status_code
        204
    """
    if not storage.delete_task(task_id):
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")


@app.post(
    "/tasks/{task_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["comments"],
)
def add_comment_to_task(task_id: str, payload: CommentCreate) -> CommentResponse:
    """Add a comment to a task.

    Args:
        task_id (str): The id of the task to comment on, from the URL path.
        payload (CommentCreate): The comment data from the request body.

    Returns:
        CommentResponse: The newly created comment, HTTP 201.

    Raises:
        HTTPException: 404 Not Found if no task with `task_id` exists.
        HTTPException: 422 Unprocessable Entity if `payload` fails
            CommentCreate validation (e.g. blank or oversized text).

    Example:
        >>> response = client.post("/tasks/1/comments", json={"text": "Looks good"})
        >>> response.status_code
        201
        >>> response.json()["text"]
        'Looks good'
    """
    comment = storage.add_comment(task_id, payload)
    if comment is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return comment


@app.get("/tasks/{task_id}/comments", response_model=list[CommentResponse], tags=["comments"])
def list_comments_for_task(task_id: str) -> list[CommentResponse]:
    """List all comments for a task, ordered by creation time.

    Args:
        task_id (str): The id of the task whose comments to list, from
            the URL path.

    Returns:
        list[CommentResponse]: The task's comments.

    Raises:
        HTTPException: 404 Not Found if no task with `task_id` exists.

    Example:
        >>> response = client.get("/tasks/1/comments")
        >>> response.status_code
        200
        >>> isinstance(response.json(), list)
        True
    """
    comments = storage.get_comments_for_task(task_id)
    if comments is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return comments


@app.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["comments"])
def delete_comment(comment_id: str) -> None:
    """Delete a comment by id.

    Args:
        comment_id (str): The id of the comment to delete, from the URL path.

    Returns:
        None: Returns no content, HTTP 204.

    Raises:
        HTTPException: 404 Not Found if no comment with `comment_id` exists.

    Example:
        >>> response = client.delete("/comments/1")
        >>> response.status_code
        204
    """
    if not storage.delete_comment(comment_id):
        raise HTTPException(status_code=404, detail=f"Comment with id {comment_id} not found")


@app.get("/health")
def health_check() -> dict:
    """Report basic liveness status for the API.

    Returns:
        dict: A JSON body with a `status` flag ("ok") and the current
            UTC `timestamp` in ISO 8601 format.

    Raises:
        None

    Example:
        >>> response = client.get("/health")
        >>> response.status_code
        200
        >>> response.json()["status"]
        'ok'
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
