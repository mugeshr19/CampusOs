import pytest
from pydantic import ValidationError

from app.agents.base import BaseAgent
from app.schemas.contracts import (
    AgentName,
    AgentPayload,
    AgentResult,
    AgentTask,
    Intent,
    TaskStatus,
    UserRequest,
)


def test_user_request_gets_an_id_and_rejects_empty_message():
    req = UserRequest(message="What's due this week?")
    assert len(req.request_id) == 32

    with pytest.raises(ValidationError):
        UserRequest(message="")


def test_user_request_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        UserRequest(message="hi", user_id="someone")


def test_agent_task_round_trips_through_json():
    task = AgentTask(
        request_id="req-1",
        agent=AgentName.ASSIGNMENT,
        intent=Intent.UPCOMING_ASSIGNMENTS,
        parameters={"within_days": 7},
    )
    restored = AgentTask.model_validate_json(task.model_dump_json())

    assert restored == task
    assert restored.agent is AgentName.ASSIGNMENT


def test_agent_task_rejects_unknown_agent():
    with pytest.raises(ValidationError):
        AgentTask(request_id="r", agent="weather", intent=Intent.CLASS_SCHEDULE)


def test_succeeded_result_requires_payload():
    with pytest.raises(ValidationError):
        AgentResult(task_id="t", agent=AgentName.ACADEMIC, status=TaskStatus.SUCCEEDED)


def test_failed_result_requires_error():
    with pytest.raises(ValidationError):
        AgentResult(task_id="t", agent=AgentName.ACADEMIC, status=TaskStatus.FAILED)


def test_valid_results_are_accepted():
    ok = AgentResult(
        task_id="t",
        agent=AgentName.ACADEMIC,
        status=TaskStatus.SUCCEEDED,
        payload=AgentPayload(summary="Two classes tomorrow", items=["09:00 Maths"]),
    )
    failed = AgentResult(
        task_id="t",
        agent=AgentName.ACADEMIC,
        status=TaskStatus.FAILED,
        error="database unavailable",
    )
    assert ok.succeeded is True
    assert failed.succeeded is False


def test_payload_requires_a_summary():
    with pytest.raises(ValidationError):
        AgentPayload(summary="")


def test_base_agent_cannot_be_instantiated():
    with pytest.raises(TypeError):
        BaseAgent()