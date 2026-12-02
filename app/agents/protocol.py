
from typing import Protocol

from app.schemas.task import AgentTask, AgentResult


class Agent(Protocol):
    """
    Common interface for all specialized agents.

    Every agent must implement an asynchronous execute()
    method that accepts AgentTask and returns AgentResult.
    """

    async def execute(self, task: AgentTask) -> AgentResult:
        ...
