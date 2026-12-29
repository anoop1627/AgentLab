
from pydantic import BaseModel, ConfigDict, Field


class Diagnosis(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    root_cause: str = Field(min_length=1)

    affected_table: str | None

    confidence: float = Field(ge=0, le=1)

    evidence: list[str] = Field(min_length=1)

    recommended_action: str = Field(min_length=1)
