
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# 1. Agent identification
# --------------------------------------------------

class AgentName(str, Enum):
    ACADEMIC = "academic"
    ASSIGNMENT = "assignment"


# --------------------------------------------------
# 2. Task execution status
# --------------------------------------------------

class ResultStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


# --------------------------------------------------
# 3. Structured error information
# --------------------------------------------------

class AgentError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    retryable: bool = False


# --------------------------------------------------
# 4. Task contract
# Master Agent -> Specialized Agent
# --------------------------------------------------

class AgentTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: UUID = Field(default_factory=uuid4)

    request_id: UUID

    agent_name: AgentName

    action: str = Field(min_length=1)

    input_data: dict[str, Any] = Field(default_factory=dict)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    timeout_seconds: float = Field(
        default=10.0,
        gt=0,
        le=300
    )


# --------------------------------------------------
# 5. Result contract
# Specialized Agent -> Master Agent
# --------------------------------------------------

class AgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: UUID

    request_id: UUID

    agent_name: AgentName

    status: ResultStatus

    data: dict[str, Any] = Field(default_factory=dict)

    error: AgentError | None = None

    started_at: datetime | None = None

    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

# --------------------------------------------------
# 6. Master Agent response contract
# Master Agent -> Student / API Layer
# --------------------------------------------------

class MasterAgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: UUID

    status: ResultStatus

    results: list[AgentResult]

    summary: dict[str, Any] = Field(default_factory=dict)