
from pydantic import BaseModel, ConfigDict, Field


class AssistantQueryRequest(BaseModel):
    """
    HTTP request contract for student queries.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    query: str = Field(
        min_length=1,
        max_length=2000,
        description="Natural-language academic query from a student"
    )
