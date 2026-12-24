
from agentlab.tools.log_reader import read_logs

tools = {
    "read_logs": read_logs
}

def execute_tool(response: dict):
    tool_name = response["name"]
    arguments = response["arguments"]

    if tool_name in tools:
        tool_function = tools[tool_name]
        result = tool_function(**arguments)
        return result
    else:
        return f"Tool '{tool_name}' not found"

if __name__ == "__main__":
    response = {
    "type": "tool_call",
    "name": "delete_table",
    "arguments": {
        "run_id": "run_001"
    }
}

    print(execute_tool(response))