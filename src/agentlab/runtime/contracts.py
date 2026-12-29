from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from typing import Any, Literal, Annotated


class ToolCall(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    name: str = Field(min_length=1)
    arguments: dict[str, Any]
    id: str | None

class ToolCallResponse(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    type: Literal["tool_call"]
    tool_calls: list[ToolCall] = Field(min_length=1)


class FinalAnswerResponse(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    type: Literal["final_answer"]
    content: str = Field(min_length=1)

ModelResponse = Annotated[
    ToolCallResponse | FinalAnswerResponse,
    Field(discriminator="type")
]

response_validator = TypeAdapter(ModelResponse)

if __name__ == "__main__":

    response = {
        "type": "final_answer",
        "content": "Pipeline failed due to a missing column."
    }

    validated = response_validator.validate_python(response)

    print(validated)
    print(type(validated))
    print(validated.model_dump())