from __future__ import annotations
from pydantic import model_validator
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid4().hex


class AgentName(str, Enum):
    """The specialized agents. The Master Agent is not listed: it orchestrates, it is not dispatched to."""

    ACADEMIC = "academic"
    ASSIGNMENT = "assignment"
    LEARNING = "learning"
    COMMUNICATION = "communication"
    PRODUCTIVITY = "productivity"


class Intent(str, Enum):
    """What a task asks an agent to do. Expanded as each agent is built."""

    CLASS_SCHEDULE = "class_schedule"
    COURSE_INFO = "course_info"
    ATTENDANCE = "attendance"
    ACADEMIC_CALENDAR = "academic_calendar"
    UPCOMING_ASSIGNMENTS = "upcoming_assignments"
    ASSIGNMENT_DETAILS = "assignment_details"
    ANNOUNCEMENTS = "announcements"
    DAILY_PLAN = "daily_plan"
    STUDY_QUESTION = "study_question"


class TaskStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class UserRequest(BaseModel):
    """A single message from the student, as received by the API."""

    model_config = ConfigDict(extra="forbid")

    request_id: str = Field(default_factory=_new_id)
    message: str = Field(min_length=1, max_length=2000)


class AgentTask(BaseModel):
    """One unit of work the Master Agent asks a specialized agent to perform."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(default_factory=_new_id)
    request_id: str
    agent: AgentName
    intent: Intent
    parameters: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=_utc_now)


class AgentPayload(BaseModel):
    """What a specialized agent returns when a task succeeds."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    items: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    """The outcome of one task. Exactly one of payload or error is set."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    agent: AgentName
    status: TaskStatus
    payload: AgentPayload | None = None
    error: str | None = None
    completed_at: datetime = Field(default_factory=_utc_now)

    @property
    def succeeded(self) -> bool:
        return self.status is TaskStatus.SUCCEEDED


    @model_validator(mode="after")
    def _check_payload_matches_status(self) -> "AgentResult":
        if self.status is TaskStatus.SUCCEEDED and self.payload is None:
            raise ValueError("a succeeded result must include a payload")
        if self.status is TaskStatus.FAILED and not self.error:
            raise ValueError("a failed result must include an error message")
        return self