from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.contracts import AgentName, AgentPayload, AgentTask


class BaseAgent(ABC):
    """
    The contract every specialized agent implements.

    The Master Agent depends only on this interface. An agent signals failure
    by raising an exception; the Master Agent turns that into a failed AgentResult.
    """

    name: AgentName

    @abstractmethod
    async def handle(self, task: AgentTask) -> AgentPayload:
        """Execute one task and return its payload."""