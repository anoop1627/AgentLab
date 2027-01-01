import json

from google.genai import types

from agentlab.runtime.planning import Plan, ReplanDecision
from agentlab.runtime.gemini_llm import client
from agentlab.runtime.planner import (
    get_available_tools,
    get_gemini_schema
)


class GeminiReplanner:

    def replan(
        self,
        plan: Plan,
        state: dict
    ) -> ReplanDecision:

        available_tools = get_available_tools()

        prompt = f"""
            You are an investigation replanner.

            Original objective:
            {plan.objective}

            Current plan:
            {plan.model_dump_json(indent=2)}

            Execution state:
            {json.dumps(state, indent=2)}

            Available tools:
            {json.dumps(available_tools, indent=2)}

            Review the remaining investigation tasks using
            the evidence collected so far.

            Rules:
            - Do not modify or repeat completed steps.
            - Return only the remaining investigation steps.
            - Retain steps that are still necessary.
            - Remove steps that are no longer relevant.
            - Add new steps only when necessary.
            - Use only available tool capabilities.
            - Do not invent missing information.
            - Dependencies may reference completed steps
            or other proposed remaining steps.
            - Do not reuse IDs belonging to completed steps.
            - Avoid circular dependencies.
            - If no further investigation is necessary or
            possible, return an empty remaining_steps list.
            - Explain the reason for your decision.
            - Return structured JSON.
            - Distinguish the immediate error from the
            underlying root cause.
            - Do not remove a verification step merely
            because the logs describe an error.
            - Retain investigation steps that can independently
            verify important findings.
            - Do not terminate the investigation if available
            tools can resolve material uncertainty.
            - Minimize unnecessary tool calls without
            compromising diagnostic reliability.
            """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=get_gemini_schema(
                    ReplanDecision
                )
            )
        )

        return ReplanDecision.model_validate_json(
            response.text
        )

if __name__ == "__main__":

    from pydantic import ValidationError

    from agentlab.runtime.planner import GeminiPlanner
    from agentlab.runtime.planning import ReplanDecision

    from agentlab.runtime.plan_executor import (
        initialize_state,
        get_ready_steps,
        run_step,
        apply_replan
    )

    # 1. Generate initial plan

    planner = GeminiPlanner()

    plan = planner.generate_plan(
        "Investigate why pipeline run_002 failed "
        "and recommend a resolution."
    )

    print("Original plan:")
    print(plan.model_dump_json(indent=2))

    state = initialize_state(plan)

    # 2. Execute up to two eligible investigation steps

    for _ in range(2):

        ready_steps = get_ready_steps(plan, state)

        if not ready_steps:
            break

        step = ready_steps[0]

        print(f"\nExecuting step {step.id}")
        print(step.task)

        run_step(step, state)

        if state["steps"][step.id]["status"] != "COMPLETED":
            break

    print("\nExecution state:")
    print(json.dumps(state, indent=2))

    # 3. Generate replanning decision

    replanner = GeminiReplanner()

    decision = replanner.replan(plan, state)

    print("\nReplanning decision:")
    print(decision.model_dump_json(indent=2))

    # 4. Apply revised plan

    revised_plan, revised_state = apply_replan(
        plan,
        state,
        decision
    )

    print("\nRevised plan:")
    print(revised_plan.model_dump_json(indent=2))

    print("\nRevised execution state:")
    print(json.dumps(revised_state, indent=2))

    print("\nNext ready steps:")

    for step in get_ready_steps(
        revised_plan,
        revised_state
    ):
        print(step.id, step.task)

    # 5. Test invalid replanning decisions

    completed_ids = [
        step_id
        for step_id, details in state["steps"].items()
        if details["status"] == "COMPLETED"
    ]

    if not completed_ids:
        raise RuntimeError(
            "At least one completed step is required "
            "for the overwrite test."
        )

    completed_id = completed_ids[0]

    invalid_decisions = {
        "Overwrite completed step": {
            "reason": "Repeat completed investigation",
            "remaining_steps": [
                {
                    "id": completed_id,
                    "task": "Replace completed task",
                    "depends_on": []
                }
            ]
        },

        "Nonexistent dependency": {
            "reason": "Add another investigation task",
            "remaining_steps": [
                {
                    "id": 99,
                    "task": "Investigate further",
                    "depends_on": [100]
                }
            ]
        },

        "Circular dependency": {
            "reason": "Add dependent investigation tasks",
            "remaining_steps": [
                {
                    "id": 98,
                    "task": "Task A",
                    "depends_on": [99]
                },
                {
                    "id": 99,
                    "task": "Task B",
                    "depends_on": [98]
                }
            ]
        }
    }

    # 6. Execute validation tests

    print("\n--- INVALID REPLAN TESTS ---")

    for name, raw_decision in invalid_decisions.items():

        print(f"\nTest: {name}")

        try:

            invalid_decision = ReplanDecision.model_validate(
                raw_decision
            )

            apply_replan(
                plan,
                state,
                invalid_decision
            )

            print("FAIL: Invalid revision accepted")

        except ValidationError as e:

            print("PASS: Invalid revision rejected")
            print(e.errors()[0]["msg"])