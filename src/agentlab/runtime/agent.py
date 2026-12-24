from agentlab.runtime.mock_llm import mock_llm
from agentlab.runtime.tool_registry import execute_tool

def run_agent(user_message: str):
    # 1. Pass the user message to mock_llm
    model_response = mock_llm(user_message)
    # 2. Pass the model response to execute_tool
    result = execute_tool(model_response)

    # 3. Return the result
    return result

if __name__ == "__main__":
    print(run_agent("Investigate run_001"))