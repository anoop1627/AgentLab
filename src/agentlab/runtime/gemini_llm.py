import os
import json
from urllib import response
from dotenv import load_dotenv
from google import genai
from agentlab.runtime.agent import run_agent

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

def normalize_json_text(text: str) -> str:

    text = text.strip()

    decoder = json.JSONDecoder()

    for index, char in enumerate(text):

        if char != "{":
            continue

        try:
            parsed, end = decoder.raw_decode(text[index:])

            if isinstance(parsed, dict):
                if not text[index + end:].strip():
                    return text[index:index + end]

        except json.JSONDecodeError:
            continue

    return text

def normalize_response(response):

    if response.function_calls:

        tool_calls = []

        for function_call in response.function_calls:

            tool_request = {
                "name": function_call.name,
                "arguments": function_call.args,
                "id": function_call.id
            }

            tool_calls.append(tool_request)

        return {
            "type": "tool_call",
            "tool_calls": tool_calls
        }

    return {
        "type": "final_answer",
        "content": response.text
    }

class GeminiAdapter:

    def __init__(self, prompt, output_schema=None):

        self.output_schema = output_schema

        if output_schema is not None:

            schema = json.dumps(
                output_schema.model_json_schema(),
                indent=2
            )

            prompt += (
                "\n\nUse the available tools to investigate "
                "the incident before answering."
                "\nWhen your investigation is complete, "
                "return only valid JSON matching this schema."
                "\nDo not include Markdown or code fences."
                f"\n\nJSON Schema:\n{schema}"
            )

        self.messages = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt)]
            )
        ]

        self.config = types.GenerateContentConfig(
            tools=[gemini_tools],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            )
        )

    def generate_response(self):

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=self.messages,
            config=self.config
        )

        self.messages.append(response.candidates[0].content)

        normalized = normalize_response(response)

        if (
            self.output_schema is not None
            and normalized["type"] == "final_answer"
            and isinstance(normalized["content"], str)
        ):
            normalized["content"] = normalize_json_text(
                normalized["content"]
            )

        return normalized

    def add_tool_results(self, tool_results):

        tool_response_parts = []

        for tool_result in tool_results:

            function_response = types.Part.from_function_response(
                name=tool_result["name"],
                response={"result": tool_result["result"]},
                id=tool_result["id"]
            )

            tool_response_parts.append(function_response)

        self.messages.append(
            types.Content(
                role="user",
                parts=tool_response_parts
            )
        )

# def call_gemini(prompt: str, max_iterations: int = 5, max_tool_calls: int = 10) -> dict:

#     state = {
#         "iteration": 0,
#         "tool_calls": 0,
#         "executed_tools": [],
#         "errors": [],
#         "status": "RUNNING",
#         "final_answer": None
#     }

#     messages = [
#         types.Content(
#             role="user",
#             parts=[
#                 types.Part.from_text(text=prompt)
#             ]
#         )
#     ]

#     config = types.GenerateContentConfig(
#         tools=[gemini_tools],
#         automatic_function_calling=(
#             types.AutomaticFunctionCallingConfig(
#                 disable=True
#             )
#         )
#     )

#     for step in range(max_iterations):

#         print(f"\nIteration: {step + 1}")
#         state["iteration"] += 1

#         response = generate_response(messages, config)

#         normalized_response = normalize_response(response)

#         print("Normalized response:", normalized_response)

#         if not response.function_calls:
#             state["status"] = "COMPLETED"
#             state["final_answer"] = response.text

#             return state

#         # Preserve the original model message
#         messages.append(
#             response.candidates[0].content
#         )

#         tool_response_parts = []

#         for function_call in response.function_calls:

#             if state["tool_calls"] >= max_tool_calls:
#                 state["status"] = "MAX_TOOL_CALLS_REACHED"
#                 return state

#             state["tool_calls"] += 1
#             state["executed_tools"].append(function_call.name)
        
#             tool_request = {
#                 "type": "tool_call",
#                 "name": function_call.name,
#                 "arguments": function_call.args
#             }

#             print("Tool request:", tool_request)

#             result = execute_tool(tool_request)

#             print("Tool result:", result)
            
#             if not result["success"]:
#                 state["errors"].append({
#                 "iteration": state["iteration"],
#                 "tool": function_call.name,
#                 "arguments": function_call.args,
#                 "error": result["error"]
#                 })

#             function_response = (
#                 types.Part.from_function_response(
#                     name=function_call.name,
#                     response={"result": result},
#                     id=function_call.id
#                 )
#             )

#             tool_response_parts.append(
#                 function_response
#             )

#         messages.append(
#             types.Content(
#                 role="user",
#                 parts=tool_response_parts
#             )
#         )

#     state["status"] = "MAX_ITERATIONS_REACHED"

#     return state


if __name__ == "__main__":

    from agentlab.dataops.contracts import Diagnosis

    adapter = GeminiAdapter(
        prompt=(
            "Investigate pipeline run_002. Check its "
            "execution status, examine its logs and "
            "verify the schema of the affected table "
            "before recommending a solution. "
            "Do not assume that differently named "
            "columns have equivalent business meanings."
        ),
        output_schema=Diagnosis
    )

    result = run_agent(
        adapter,
        output_schema=Diagnosis
    )

    print(json.dumps(result, indent=2))