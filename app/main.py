
from fastapi import FastAPI, HTTPException

from app.agents.academic import AcademicAgent
from app.agents.assignment import AssignmentAgent
from app.agents.master import MasterAgent

from app.assistant import AssistantService
from app.request_planner import RequestPlanner

from app.schemas.request import AssistantQueryRequest
from app.schemas.task import MasterAgentResponse, AgentName


# --------------------------------------------------
# 1. Initialize specialized agents
# --------------------------------------------------

academic_agent = AcademicAgent()
assignment_agent = AssignmentAgent()


# --------------------------------------------------
# 2. Register agents with Master Agent
# --------------------------------------------------

agents = {
    AgentName.ACADEMIC: academic_agent,
    AgentName.ASSIGNMENT: assignment_agent,
}

master_agent = MasterAgent(agents)


# --------------------------------------------------
# 3. Initialize request planner
# --------------------------------------------------

request_planner = RequestPlanner()


# --------------------------------------------------
# 4. Initialize application service
# --------------------------------------------------

assistant_service = AssistantService(
    planner=request_planner,
    master_agent=master_agent,
)


# --------------------------------------------------
# 5. Initialize FastAPI
# --------------------------------------------------

app = FastAPI(
    title="CampusOS API",
    description="Autonomous Multi-Agent Academic Intelligence Platform",
    version="0.1.0",
)


# --------------------------------------------------
# 6. Assistant endpoint
# --------------------------------------------------

@app.post(
    "/assistant/query",
    response_model=MasterAgentResponse,
)
async def process_assistant_query(
    request: AssistantQueryRequest,
):

    try:
        response = await assistant_service.process_query(
            request.query
        )

        return response

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        )
