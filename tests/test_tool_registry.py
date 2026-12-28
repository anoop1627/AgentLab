from agentlab.runtime.tool_registry import execute_tool


def test_valid_tool_call():

    response = {
        "name": "read_logs",
        "arguments": {"run_id": "run_002"}
    }

    result = execute_tool(response)

    assert result["success"] is True
    assert result["error"] is None
    assert "revenue" in result["data"]


def test_unknown_tool():

    response = {
        "name": "delete_table",
        "arguments": {"table_name": "orders"}
    }

    result = execute_tool(response)

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"] == "Tool 'delete_table' not found"


def test_missing_argument():

    response = {
        "name": "read_logs",
        "arguments": {}
    }

    result = execute_tool(response)

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"] == "Missing required argument: run_id"


def test_invalid_argument_type():

    response = {
        "name": "read_logs",
        "arguments": {"run_id": 123}
    }

    result = execute_tool(response)

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"] == "Invalid type for 'run_id': expected str, received int"


def test_unexpected_argument():

    response = {
        "name": "read_logs",
        "arguments": {
            "run_id": "run_002",
            "limit": 50
        }
    }

    result = execute_tool(response)

    assert result["success"] is False
    assert result["data"] is None
    assert result["error"] == "Unexpected argument: limit"