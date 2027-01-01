import json
import inspect

from google.genai import types

from agentlab.runtime.planning import Plan
from agentlab.runtime.gemini_llm import client
from agentlab.runtime.tool_registry import tools

def get_available_tools():

    available_tools = []

    for name, function in tools.items():

        available_tools.append({
            "name": name,
            "description": inspect.getdoc(function) or "",
            "parameters": str(inspect.signature(function))
        })

    return available_tools

def get_gemini_schema(model_class):
    schema = model_class.model_json_schema()

    def clean_schema(node):

        if isinstance(node, dict):

            node.pop("additionalProperties", None)

            for value in node.values():
                clean_schema(value)

        elif isinstance(node, list):

            for item in node:
                clean_schema(item)

    clean_schema(schema)

    return schema

class GeminiPlanner:

    def generate_plan(self, objective: str) -> Plan:

        available_tools = get_available_tools()

        prompt = f"""
            You are an investigation planner.

            Objective:
            {objective}

            Available tools:
            {json.dumps(available_tools, indent=2)}

            Generate an execution plan to achieve the objective.

            Rules:
            - Create only necessary investigation steps.
            - Use the capabilities of the available tools.
            - Do not execute any tools.
            - Assign a unique positive integer ID to each step.
            - Specify dependencies between steps.
            - Do not invent missing information.
            - Set requires_review to true when new evidence
            could make a step unnecessary or inappropriate.
            - Avoid circular dependencies.
            - Return the execution plan as structured JSON.
            """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=get_gemini_schema(Plan)
            )
        )

        return Plan.model_validate_json(response.text)

if __name__ == "__main__":

    from agentlab.runtime.planner import GeminiPlanner
    from agentlab.runtime.plan_executor import (
        initialize_state,
        get_ready_steps,
        run_step
    )
    

    planner = GeminiPlanner()

    plan = planner.generate_plan(
        "Investigate why pipeline run_002 failed "
        "and recommend a resolution."
    )

    state = initialize_state(plan)

    print("Generated plan:")
    print(plan.model_dump_json(indent=2))

    ready_steps = get_ready_steps(plan, state)
    print("\nReady steps:")

    for step in ready_steps:
        print(step.id, step.task)