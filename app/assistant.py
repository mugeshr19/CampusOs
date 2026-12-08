
from uuid import UUID

from app.agents.master import MasterAgent
from app.request_planner import RequestPlanner
from app.schemas.task import MasterAgentResponse


class AssistantService:
    """
    Application service connecting request planning
    with Master Agent execution.
    """

    def __init__(
        self,
        planner: RequestPlanner,
        master_agent: MasterAgent,
    ):
        self.planner = planner
        self.master_agent = master_agent

    async def process_query(
        self,
        query: str,
    ) -> MasterAgentResponse:

        # 1. Convert the student query into agent tasks
        request_id, tasks = self.planner.plan(query)

        # 2. Reject queries that cannot be routed
        if not tasks:
            raise ValueError(
                "Unable to identify a suitable agent for this query"
            )

        # 3. Execute tasks concurrently
        results = await self.master_agent.execute_concurrent(tasks)

        # 4. Aggregate the agent responses
        response = self.master_agent.aggregate_results(
            request_id=request_id,
            results=results,
        )

        return response
