
from datetime import datetime, timedelta
from uuid import uuid4

from app.schemas.task import AgentName, AgentTask


class RequestPlanner:
    """
    Converts student queries into structured agent tasks.

    Currently uses rule-based intent detection.
    Later, this can be replaced with an LLM-based planner.
    """

    def plan(self, query: str) -> tuple:

        normalized_query = " ".join(query.lower().split())

        request_id = uuid4()

        tasks = []

        # Identify Academic Agent requirement
        academic_keywords = [
            "timetable",
            "class schedule",
            "class schedules",
            "classes",
            "lecture",
            "lectures",
            "academic schedule",
        ]

        requires_academic = any(
            keyword in normalized_query
            for keyword in academic_keywords
        )

        # Identify Assignment Agent requirement
        assignment_keywords = [
            "assignment",
            "assignments",
            "deadline",
            "deadlines",
            "homework",
            "submission",
            "submissions",
        ]

        requires_assignment = any(
            keyword in normalized_query
            for keyword in assignment_keywords
        )

        # Create Academic Agent task
        if requires_academic:

            requested_date = datetime.now().astimezone().date()

            if "tomorrow" in normalized_query:
                requested_date += timedelta(days=1)

            tasks.append(
                AgentTask(
                    request_id=request_id,
                    agent_name=AgentName.ACADEMIC,
                    action="get_timetable",
                    input_data={
                        "date": requested_date.isoformat()
                    },
                )
            )

        # Create Assignment Agent task
        if requires_assignment:

            tasks.append(
                AgentTask(
                    request_id=request_id,
                    agent_name=AgentName.ASSIGNMENT,
                    action="get_upcoming_assignments",
                    input_data={
                        "limit": 5
                    },
                )
            )

        return request_id, tasks
