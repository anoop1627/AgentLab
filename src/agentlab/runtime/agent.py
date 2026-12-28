from agentlab.runtime.tool_registry import execute_tool


def run_agent(
    adapter,
    max_iterations: int = 5,
    max_tool_calls: int = 10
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

        response = adapter.generate_response()

        if response["type"] == "final_answer":

            state["status"] = "COMPLETED"
            state["final_answer"] = response["content"]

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