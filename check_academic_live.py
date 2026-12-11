import asyncio
from datetime import date

from app.agents.academic.agent import AcademicAgent
from app.data.factory import create_data_source
from app.llm.ollama_client import OllamaClient
from app.schemas.contracts import AgentName, AgentTask, Intent


async def main() -> None:
    source = create_data_source()
    await source.connect()
    llm = OllamaClient()
    agent = AcademicAgent(source, llm)

    questions = [
        AgentTask(request_id="live", agent=AgentName.ACADEMIC,
                  intent=Intent.CLASS_SCHEDULE, parameters={"day": "tomorrow"}),
        AgentTask(request_id="live", agent=AgentName.ACADEMIC,
                  intent=Intent.ATTENDANCE, parameters={}),
        AgentTask(request_id="live", agent=AgentName.ACADEMIC,
                  intent=Intent.ACADEMIC_CALENDAR, parameters={}),
    ]

    try:
        for task in questions:
            print(f"\n=== {task.intent.value} ===")
            payload = await agent.handle(task)
            print("Summary:", payload.summary)
            for item in payload.items:
                print("  -", item)
    finally:
        await llm.aclose()
        await source.close()


asyncio.run(main())