from agentlab.runtime.tool_registry import execute_tool
from pydantic import ValidationError
from agentlab.runtime.contracts import response_validator


def run_agent(
    adapter,
    max_iterations: int = 5,
    max_tool_calls: int = 10,
    output_schema=None
):

    state = {
        "iteration": 0,
        "tool_calls": 0,
        "executed_tools": [],
        "errors": [],
        "status": "RUNNING",
        "final_answer": None
    }

    for step in range(max_iterations):

        state["iteration"] += 1

        raw_response = adapter.generate_response()

        try:
            validated_response = response_validator.validate_python(
                raw_response
            )

            response = validated_response.model_dump()

        except ValidationError as e:

            state["errors"].append({
                "iteration": state["iteration"],
                "error": str(e)
            })

            state["status"] = "INVALID_MODEL_RESPONSE"

            return state

        
        if response["type"] == "final_answer":

            content = response["content"]

            if output_schema is not None:

                try:
                    validated_output = (
                        output_schema.model_validate_json(content)
                    )

                    state["final_answer"] = (
                        validated_output.model_dump()
                    )

                except ValidationError as e:

                    state["errors"].append({
                        "iteration": state["iteration"],
                        "error": str(e)
                    })

                    state["status"] = "INVALID_FINAL_OUTPUT"

                    return state

            else:
                state["final_answer"] = content

            state["status"] = "COMPLETED"

            return state


        if response["type"] == "tool_call":

            tool_results = []

            for tool_call in response["tool_calls"]:

                if state["tool_calls"] >= max_tool_calls:
                    state["status"] = "MAX_TOOL_CALLS_REACHED"
                    return state

                state["tool_calls"] += 1

                state["executed_tools"].append(
                    tool_call["name"]
                )

                result = execute_tool(tool_call)

                if not result["success"]:

                    state["errors"].append({
                        "iteration": state["iteration"],
                        "tool": tool_call["name"],
                        "arguments": tool_call["arguments"],
                        "error": result["error"]
                    })

                tool_results.append({
                    "name": tool_call["name"],
                    "id": tool_call["id"],
                    "result": result
                })

            adapter.add_tool_results(tool_results)

    state["status"] = "MAX_ITERATIONS_REACHED"

    return state