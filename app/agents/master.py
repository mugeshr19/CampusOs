
import asyncio

from app.schemas.task import AgentName, AgentTask, AgentResult , ResultStatus
from app.agents.protocol import Agent


class MasterAgent:

    def __init__(self, agents: dict[AgentName, Agent]):
        """
        Initialize Master Agent with registered specialized agents.
        """

        self.agents = agents

    async def delegate_task(self, task: AgentTask) -> AgentResult:
        """
        Select the appropriate agent and delegate one task.
        """

        agent = self.agents.get(task.agent_name)

        if agent is None:
            raise ValueError(
                f"No agent registered for {task.agent_name}"
            )

        result = await agent.execute(task)

        return result

    async def execute_concurrent(
        self,
        tasks: list[AgentTask]
    ) -> list[AgentResult]:
        """
        Execute multiple agent tasks concurrently.
        """

        results = await asyncio.gather(
            *[
                self.delegate_task(task)
                for task in tasks
            ]
        )

        return results


    def inspect_results(
        self,
        results: list[AgentResult]
    ):
        """
        Inspect results returned by specialized agents.
        """

        for result in results:

            print("\nAgent:", result.agent_name)

            print("Status:", result.status)

            print("Data:", result.data)

    
    def calculate_overall_status(
        self,
        results: list[AgentResult]
    ) -> ResultStatus:

        if not results:
            return ResultStatus.FAILED

        statuses = [result.status for result in results]

        if all(status == ResultStatus.SUCCESS for status in statuses):
            return ResultStatus.SUCCESS

        if all(status == ResultStatus.FAILED for status in statuses):
            return ResultStatus.FAILED

        return ResultStatus.PARTIAL   
