import asyncio
import uuid

from app.schemas.task import AgentName, AgentTask, ResultStatus
from app.agents.master import MasterAgent
class SlowAgent:

    async def execute(self, task: AgentTask):
        await asyncio.sleep(2)

        return None


def test_agent_timeout():

    # 1. Register a deliberately slow agent
    agents = {
        AgentName.ACADEMIC: SlowAgent()
    }

    master = MasterAgent(agents)

    # 2. Create a task with a short timeout
    task = AgentTask(
        request_id=uuid.uuid4(),
        agent_name=AgentName.ACADEMIC,
        action="get_timetable",
        timeout_seconds=0.1
    )

    # 3. Delegate the task
    result = asyncio.run(master.delegate_task(task))

    # 4. Verify timeout handling
    assert result.status == ResultStatus.FAILED

    assert result.error is not None

    assert result.error.code == "AGENT_TIMEOUT"

    assert result.error.retryable is True

    assert result.task_id == task.task_id

    assert result.request_id == task.request_id

    print("Agent timeout test passed!")

class FailingAgent:

    async def execute(self, task: AgentTask):
        raise RuntimeError("Simulated database connection failure")


def test_agent_execution_error():

    agents = {
        AgentName.ACADEMIC: FailingAgent()
    }

    master = MasterAgent(agents)

    task = AgentTask(
        request_id=uuid.uuid4(),
        agent_name=AgentName.ACADEMIC,
        action="get_timetable"
    )

    result = asyncio.run(master.delegate_task(task))

    assert result.status == ResultStatus.FAILED
    assert result.error is not None
    assert result.error.code == "AGENT_EXECUTION_ERROR"
    assert result.error.retryable is False
    assert result.task_id == task.task_id
    assert result.request_id == task.request_id