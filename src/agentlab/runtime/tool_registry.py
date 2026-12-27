
from agentlab.tools.log_reader import read_logs
from agentlab.tools.schema_inspector import inspect_schema
from agentlab.tools.run_status import status
from agentlab.runtime.argument_validator import validate_arguments

tools = {
    "read_logs": read_logs,
    "inspect_schema": inspect_schema,
    "status": status
}

def execute_tool(response: dict) -> dict:

    tool_name = response["name"]
    arguments = response["arguments"]

    if tool_name not in tools:
        return {
            "success": False,
            "data": None,
            "error": f"Tool '{tool_name}' not found"
        }

    tool_function = tools[tool_name]

    # Validate arguments before execution
    validation_error = validate_arguments(
        tool_function, arguments
    )

    if validation_error is not None:
        return {
            "success": False,
            "data": None,
            "error": validation_error
        }

    # Execute only after successful validation
    try:
        result = tool_function(**arguments)
        return result

    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": f"Tool execution failed: {str(e)}"
        }

# if __name__ == "__main__":
#     response = {
#     "type": "tool_call",
#     "name": "delete_table",
#     "arguments": {
#         "run_id": "run_001"
#     }
# }

if __name__ == "__main__":

    test_arguments = [
        {"run_id": "run_002"},
        {"run_id": "run_999"},
        {},
        {"run_id": 123},
        {"run_id": "run_002", "limit": 50}
    ]

    for arguments in test_arguments:

        response = {
            "type": "tool_call",
            "name": "read_logs",
            "arguments": arguments
        }

        print("Arguments:", arguments)
        print("Result:", execute_tool(response))
        print()
        def failing_tool(run_id: str) -> dict:
            raise ConnectionError("Airflow server unavailable")


        tools["failing_tool"] = failing_tool

        response = {
            "type": "tool_call",
            "name": "failing_tool",
            "arguments": {"run_id": "run_002"}
        }

        print(execute_tool(response))