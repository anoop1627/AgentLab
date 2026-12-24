def mock_llm(user_message: str) -> dict:
    result = {
    "type": "tool_call",
    "name": "read_logs",
    "arguments": {
        "run_id": "run_001"
    }
}
    return result

if __name__ == "__main__":
    print(mock_llm("Investigate run_001"))