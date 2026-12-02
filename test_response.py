
from uuid import uuid4

from app.schemas.task import (
    AgentName,
    AgentResult,
    ResultStatus,
    MasterAgentResponse
)


def main():

    # One request shared by both agents
    request_id = uuid4()

    # Academic Agent result
    academic_result = AgentResult(
        task_id=uuid4(),
        request_id=request_id,
        agent_name=AgentName.ACADEMIC,
        status=ResultStatus.SUCCESS,
        data={
            "date": "2026-12-03",
            "classes": [
                {
                    "subject": "Data Structures",
                    "time": "09:00 AM - 10:00 AM"
                }
            ]
        }
    )

    # Assignment Agent result
    assignment_result = AgentResult(
        task_id=uuid4(),
        request_id=request_id,
        agent_name=AgentName.ASSIGNMENT,
        status=ResultStatus.SUCCESS,
        data={
            "assignments": [
                {
                    "title": "CPU Scheduling",
                    "due_date": "2026-12-05"
                }
            ],
            "total": 1
        }
    )

    # Create unified response
    response = MasterAgentResponse(
        request_id=request_id,
        status=ResultStatus.SUCCESS,
        results=[
            academic_result,
            assignment_result
        ],
        summary={}
    )

    # Inspect the aggregated response
    print("Unified Response Created!")
    print("--------------------------------")

    print("Request ID:", response.request_id)
    print("Overall Status:", response.status)

    print("\nIndividual Agent Results:")

    for result in response.results:

        print("\nAgent:", result.agent_name)
        print("Status:", result.status)
        print("Data:", result.data)

    # Verify nested Pydantic objects
    print("\nType Verification:")

    print(type(response))
    print(type(response.results))

    print(type(response.results[0]))
    print(type(response.results[1]))

    print(
        "First result is AgentResult:",
        isinstance(response.results[0], AgentResult)
    )

    print(
        "Second result is AgentResult:",
        isinstance(response.results[1], AgentResult)
    )


if __name__ == "__main__":
    main()
