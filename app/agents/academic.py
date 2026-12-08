import asyncio
from datetime import datetime, timezone

from app.schemas.task import (
    AgentTask,
    AgentResult,
    AgentError,
    AgentName,
    ResultStatus,
)


class AcademicAgent:
    """
    Mock Academic Agent.

    Responsibilities:
    - Retrieve class schedules.
    - Retrieve course information.
    - Retrieve attendance information.

    Currently uses mock data.
    """

    async def execute(self, task: AgentTask) -> AgentResult:

        

        started_at = datetime.now(timezone.utc)

        # Validate the target agent
        if task.agent_name != AgentName.ACADEMIC:
            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=AgentName.ACADEMIC,
                status=ResultStatus.FAILED,
                error=AgentError(
                    code="INVALID_AGENT",
                    message="Task was not assigned to Academic Agent",
                    retryable=False,
                ),
                started_at=started_at,
            )

        # Identify the requested operation
        if task.action == "get_timetable":

            requested_date = task.input_data.get("date")

            if not requested_date:
                return AgentResult(
                    task_id=task.task_id,
                    request_id=task.request_id,
                    agent_name=AgentName.ACADEMIC,
                    status=ResultStatus.FAILED,
                    error=AgentError(
                        code="MISSING_DATE",
                        message="A date is required to retrieve the timetable",
                        retryable=False,
                    ),
                    started_at=started_at,
                )

            # Mock timetable data
            timetable = {
                "date": requested_date,
                "classes": [
                    {
                        "subject": "Data Structures",
                        "time": "09:00 AM - 10:00 AM",
                        "room": "CSE-101",
                    },
                    {
                        "subject": "Database Management",
                        "time": "11:00 AM - 12:00 PM",
                        "room": "CSE-202",
                    },
                    {
                        "subject": "Operating Systems",
                        "time": "02:00 PM - 03:00 PM",
                        "room": "CSE-105",
                    },
                ],
            }
            await asyncio.sleep(3)

            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=AgentName.ACADEMIC,
                status=ResultStatus.SUCCESS,
                data=timetable,
                started_at=started_at,
            )

        # Unsupported operation
        return AgentResult(
            task_id=task.task_id,
            request_id=task.request_id,
            agent_name=AgentName.ACADEMIC,
            status=ResultStatus.FAILED,
            error=AgentError(
                code="UNSUPPORTED_ACTION",
                message=f"Academic Agent does not support action: {task.action}",
                retryable=False,
            ),
            started_at=started_at,
        )
