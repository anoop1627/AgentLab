import os
from dotenv import load_dotenv
from google import genai
from agentlab.runtime.tool_registry import execute_tool

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

from google.genai import types

read_logs_schema = types.FunctionDeclaration(
    name="read_logs",
    description="Retrieve execution logs for a pipeline run",
    parameters={
        "type": "OBJECT",
        "properties": {
            "run_id": {
                "type": "STRING",
                "description": "Unique pipeline run identifier"
            }
        },
        "required": ["run_id"]
    }
)
inspect_schema_declaration = types.FunctionDeclaration(
    name="inspect_schema",
    description="Retrieve column names and data types for a table",
    parameters={
        "type": "OBJECT",
        "properties": {
            "table_name": {
                "type": "STRING",
                "description": "Name of the table to inspect"
            }
        },
        "required": ["table_name"]
    }
)

status_declaration = types.FunctionDeclaration(
    name="status",
    description="Retrieve the status of a pipeline run",
    parameters={
        "type": "OBJECT",
        "properties": {
            "run_id": {
                "type": "STRING",
                "description": "Unique pipeline run identifier"
            }
        },
        "required": ["run_id"]
    }
)

gemini_tools = types.Tool(
    function_declarations=[read_logs_schema, inspect_schema_declaration, status_declaration]
)

def call_gemini(prompt: str, max_iterations: int = 5, max_tool_calls: int = 10) -> dict:

    state = {
        "iteration": 0,
        "tool_calls": 0,
        "executed_tools": [],
        "errors": [],
        "status": "RUNNING",
        "final_answer": None
    }

    messages = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=prompt)
            ]
        )
    ]

    config = types.GenerateContentConfig(
        tools=[gemini_tools],
        automatic_function_calling=(
            types.AutomaticFunctionCallingConfig(
                disable=True
            )
        )
    )

    for step in range(max_iterations):

        print(f"\nIteration: {step + 1}")
        state["iteration"] += 1

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=messages,
            config=config
        )

        if not response.function_calls:
            state["status"] = "COMPLETED"
            state["final_answer"] = response.text

            return state

        # Preserve the original model message
        messages.append(
            response.candidates[0].content
        )

        tool_response_parts = []

        for function_call in response.function_calls:

            if state["tool_calls"] >= max_tool_calls:
                state["status"] = "MAX_TOOL_CALLS_REACHED"
                return state

            state["tool_calls"] += 1
            state["executed_tools"].append(function_call.name)
        
            tool_request = {
                "type": "tool_call",
                "name": function_call.name,
                "arguments": function_call.args
            }

            print("Tool request:", tool_request)

            result = execute_tool(tool_request)

            print("Tool result:", result)
            
            if not result["success"]:
                state["errors"].append({
                "iteration": state["iteration"],
                "tool": function_call.name,
                "arguments": function_call.args,
                "error": result["error"]
                })

            function_response = (
                types.Part.from_function_response(
                    name=function_call.name,
                    response={"result": result},
                    id=function_call.id
                )
            )

            tool_response_parts.append(
                function_response
            )

        messages.append(
            types.Content(
                role="user",
                parts=tool_response_parts
            )
        )

    state["status"] = "MAX_ITERATIONS_REACHED"

    return state


if __name__ == "__main__":

    # result = call_gemini(
    #     "Investigate pipeline run_002. "
    #     "Check its status, logs and affected table schema."
    # )

    # print(result)
    result = call_gemini(
    "Investigate run_002. Check its status, logs and affected table schema.",
    max_iterations=1
    )
    print(result)