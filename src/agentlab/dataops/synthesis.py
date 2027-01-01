from agentlab.runtime.planning import Plan
import json

from google.genai import types

from agentlab.runtime.gemini_llm import client
from agentlab.runtime.planner import get_gemini_schema
from agentlab.dataops.contracts import Diagnosis


def build_investigation_context(
    plan: Plan,
    state: dict
) -> dict:

    context = {
        "objective": plan.objective,
        "execution_status": state["status"],
        "investigation_steps": []
    }

    for step in plan.steps:

        step_state = state["steps"][step.id]

        result = step_state["result"] or {}

        context["investigation_steps"].append({
            "step_id": step.id,
            "task": step.task,
            "status": step_state["status"],
            "findings": result.get("final_answer"),
            "tools_used": result.get("executed_tools", []),
            "errors": result.get("errors", []),
            "execution_error": step_state["error"]
        })

    return context

def generate_diagnosis(context: dict) -> Diagnosis:

    prompt = f"""
        You are a data pipeline incident investigator.

        Investigation context:
        {json.dumps(context, indent=2)}

        Generate a final diagnosis using the investigation
        findings provided above.

        Rules:
        - Base your conclusions only on available evidence.
        - Do not invent missing investigation results.
        - Consider failed and incomplete investigation steps.
        - If evidence is insufficient, explicitly state that
        the root cause cannot be confirmed.
        - Do not assume differently named columns have
        equivalent business meanings.
        - Recommend safe and appropriate next actions.
        - Return a structured diagnosis.
        """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=get_gemini_schema(Diagnosis)
        )
    )

    return Diagnosis.model_validate_json(response.text)