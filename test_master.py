
import asyncio
import uuid
import time

from app.schemas.task import AgentName, AgentTask
from app.agents.academic import AcademicAgent
from app.agents.assignment import AssignmentAgent
from app.agents.master import MasterAgent


async def main():

    # 1. Create specialized agents
    agents = {
        AgentName.ACADEMIC: AcademicAgent(),
        AgentName.ASSIGNMENT: AssignmentAgent()
    }

    # 2. Inject agents into Master Agent
    master = MasterAgent(agents)

    # 3. Generate one request ID
    request_id = uuid.uuid4()

    # 4. Create Academic task
    academic_task = AgentTask(
        request_id=request_id,
        agent_name=AgentName.ACADEMIC,
        action="get_timetable",
        input_data={
            "date": "2026-12-03"
        },
        timeout_seconds=10.0
    )

    # 5. Create Assignment task
    assignment_task = AgentTask(
        request_id=request_id,
        agent_name=AgentName.ASSIGNMENT,
        action="get_upcoming_assignments",
        input_data={
            "limit": 5
        },
        timeout_seconds=10.0
    )

    # 6. Put both tasks into a list
    tasks = [
        academic_task,
        assignment_task
    ]

    print("Request ID:", request_id)
    print("Academic Task ID:", academic_task.task_id)
    print("Assignment Task ID:", assignment_task.task_id)

    # 7. Execute concurrently
    start = time.perf_counter()

    results = await master.execute_concurrent(tasks)

    response = master.aggregate_results(
        request_id,
        results
    )

    print("\nUnified MasterAgentResponse:")
    print(response)

    print("\nResponse Verification:")

    print("Request ID:", response.request_id)
    print("Overall Status:", response.status)
    print("Summary:", response.summary)
    print("Number of Agent Results:", len(response.results))

    print(
        "Original AgentResult preserved:",
        response.results[0] is results[0]
    )

    print("\nInspecting results inside Master Agent:")

    master.inspect_results(results)

    overall_status = master.calculate_overall_status(results)

    summary = master.build_summary(results)

    print("\nGenerated Summary:")
    print(summary)

    print("\nOverall Request Status:", overall_status)

    end = time.perf_counter()

    # 8. Display results
    print("\nConcurrent execution completed!")

    for result in results:

        print("\nAgent:", result.agent_name)
        print("Status:", result.status)
        print("Data:", result.data)

    print(f"\nTotal execution time: {end - start:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())
