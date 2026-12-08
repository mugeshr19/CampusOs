
import asyncio

from app.schemas.task import AgentName, AgentTask, AgentError, AgentResult , ResultStatus , MasterAgentResponse
from app.agents.protocol import Agent
from uuid import UUID
from datetime import datetime, timezone


class MasterAgent:

    def __init__(self, agents: dict[AgentName, Agent]):
        """
        Initialize Master Agent with registered specialized agents.
        """

        self.agents = agents

    
    
    async def delegate_task(self, task: AgentTask) -> AgentResult:
        """
        Select the appropriate agent and delegate one task.
        Handle execution exceptions and timeouts.
        """

        agent = self.agents.get(task.agent_name)

        if agent is None:
            raise ValueError(
                f"No agent registered for {task.agent_name}"
            )

        started_at = datetime.now(timezone.utc)

        try:
            result = await asyncio.wait_for(
                agent.execute(task),
                timeout=task.timeout_seconds
            )

            return result

        except asyncio.TimeoutError:

            completed_at = datetime.now(timezone.utc)

            print(
                f"Agent {task.agent_name} timed out "
                f"after {task.timeout_seconds} seconds"
            )

            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=task.agent_name,
                status=ResultStatus.FAILED,

                error=AgentError(
                    code="AGENT_TIMEOUT",
                    message=(
                        f"Agent execution exceeded "
                        f"{task.timeout_seconds} seconds"
                    ),
                    retryable=True
                ),

                started_at=started_at,
                completed_at=completed_at
            )

        except Exception as e:

            completed_at = datetime.now(timezone.utc)

            print(
                f"Agent {task.agent_name} failed: {e}"
            )

            return AgentResult(
                task_id=task.task_id,
                request_id=task.request_id,
                agent_name=task.agent_name,
                status=ResultStatus.FAILED,

                error=AgentError(
                    code="AGENT_EXECUTION_ERROR",
                    message=str(e),
                    retryable=False
                ),

                started_at=started_at,
                completed_at=completed_at
            )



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

    def build_summary(
        self,
        results: list[AgentResult]
    ) -> dict:

        summary = {}

        for result in results:

            if result.status == ResultStatus.FAILED:
                continue

            if result.agent_name == AgentName.ACADEMIC:

                summary["timetable"] = result.data

            elif result.agent_name == AgentName.ASSIGNMENT:

                summary["assignments"] = result.data

        return summary

    def aggregate_results(
        self,
        request_id: UUID,
        results: list[AgentResult]
    ) -> MasterAgentResponse:

        overall_status = self.calculate_overall_status(results)

        summary = self.build_summary(results)

        response = MasterAgentResponse(
            request_id=request_id,
            status=overall_status,
            results=results,
            summary=summary
        )

        return response
