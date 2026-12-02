import asyncio
from datetime import datetime, timezone

from app.schemas.task import (
    AgentTask,
    AgentResult,
    AgentError,
    AgentName,
    ResultStatus,
)


class AssignmentAgent:
    """
    Mock Assignment Agent.

    Responsibilities:
    - Retrieve upcoming assignments.
    - Track pending submissions.
    - Track completed assignments.

    Currently uses mock data.
    """

    async def execute(self, task: AgentTask) -> AgentResult:

        started_at = datetime.now(timezone.utc)

        # Validate the target agent
        if task.agent_name != AgentName.ASSIGNMENT:
            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=AgentName.ASSIGNMENT,
                status=ResultStatus.FAILED,
                error=AgentError(
                    code="INVALID_AGENT",
                    message="Task was not assigned to Assignment Agent",
                    retryable=False,
                ),
                started_at=started_at,
            )

        if task.action == "get_upcoming_assignments":

            limit = task.input_data.get("limit", 5)

            if (
                isinstance(limit, bool)
                or not isinstance(limit, int)
                or not 1 <= limit <= 10
            ):
                return AgentResult(
                    task_id=task.task_id,
                    request_id=task.request_id,
                    agent_name=AgentName.ASSIGNMENT,
                    status=ResultStatus.FAILED,
                    error=AgentError(
                        code="INVALID_LIMIT",
                        message="Limit must be an integer between 1 and 10",
                        retryable=False,
                    ),
                    started_at=started_at,
                )

            # Mock assignment data
            assignments = [
                {
                    "subject": "Operating Systems",
                    "title": "CPU Scheduling",
                    "due_date": "2026-12-05",
                    "status": "pending",
                },
                {
                    "subject": "Database Management",
                    "title": "SQL Joins and Queries",
                    "due_date": "2026-12-07",
                    "status": "pending",
                },
                {
                    "subject": "Computer Networks",
                    "title": "TCP/IP Analysis",
                    "due_date": "2026-12-10",
                    "status": "pending",
                },
            ]
            await asyncio.sleep(2)

            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=AgentName.ASSIGNMENT,
                status=ResultStatus.SUCCESS,
                data={
                    "assignments": assignments[:limit],
                    "total": len(assignments[:limit]),
                },
                started_at=started_at,
            )

        return AgentResult(
            task_id=task.task_id,
            request_id=task.request_id,
            agent_name=AgentName.ASSIGNMENT,
            status=ResultStatus.FAILED,
            error=AgentError(
                code="UNSUPPORTED_ACTION",
                message=f"Assignment Agent does not support action: {task.action}",
                retryable=False,
            ),
            started_at=started_at,
        )
