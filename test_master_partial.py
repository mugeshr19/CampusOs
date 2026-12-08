
import asyncio
import uuid

from app.schemas.task import AgentName, AgentTask, ResultStatus
from app.agents.master import MasterAgent


class SuccessfulAgent:

    async def execute(self, task: AgentTask):

        from app.schemas.task import AgentResult

        return AgentResult(
            task_id=task.task_id,
            request_id=task.request_id,
            agent_name=task.agent_name,
            status=ResultStatus.SUCCESS,
            data={
                "timetable": ["Data Structures", "Operating Systems"]
            }
        )


class FailingAgent:

    async def execute(self, task: AgentTask):
        raise RuntimeError("Simulated assignment database failure")


def test_partial_success():

    # 1. Register both agents
    agents = {
        AgentName.ACADEMIC: SuccessfulAgent(),
        AgentName.ASSIGNMENT: FailingAgent()
    }

    master = MasterAgent(agents)

    # 2. Generate one shared request ID
    request_id = uuid.uuid4()

    # 3. Create Academic task
    academic_task = AgentTask(
        request_id=request_id,
        agent_name=AgentName.ACADEMIC,
        action="get_timetable"
    )

    # 4. Create Assignment task
    assignment_task = AgentTask(
        request_id=request_id,
        agent_name=AgentName.ASSIGNMENT,
        action="get_upcoming_assignments"
    )

    # 5. Execute both tasks concurrently
    results = asyncio.run(
        master.execute_concurrent([
            academic_task,
            assignment_task
        ])
    )

    # 6. Aggregate the results
    response = master.aggregate_results(
        request_id,
        results
    )

    # 7. Verify individual agent results
    assert len(response.results) == 2

    assert response.results[0].status == ResultStatus.SUCCESS
    assert response.results[1].status == ResultStatus.FAILED

    # 8. Verify overall status
    assert response.status == ResultStatus.PARTIAL

    # 9. Verify only successful data is included
    assert "timetable" in response.summary
    assert "assignments" not in response.summary

    # 10. Verify request ID preservation
    assert response.request_id == request_id

    print("Partial success test passed!")
