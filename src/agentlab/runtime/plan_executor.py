import json

from copy import deepcopy

from agentlab.runtime.planning import (
    Plan,
    PlanStep,
    ReplanDecision
)

from agentlab.runtime.agent import run_agent
from agentlab.runtime.gemini_llm import GeminiAdapter
from agentlab.runtime.replanner import GeminiReplanner


def initialize_state(plan: Plan) -> dict:

    return {
        "objective": plan.objective,
        "status": "RUNNING",
        "steps": {
            step.id: {
                "status": "PENDING",
                "result": None,
                "error": None
            }
            for step in plan.steps
        }
    }

def get_ready_steps(
    plan: Plan,
    state: dict
) -> list[PlanStep]:

    ready_steps = []

    for step in plan.steps:

        if state["steps"][step.id]["status"] != "PENDING":
            continue

        if all(
            state["steps"][dependency]["status"] == "COMPLETED"
            for dependency in step.depends_on
        ):
            ready_steps.append(step)

    return ready_steps

def apply_replan(
    plan: Plan,
    state: dict,
    decision: ReplanDecision
) -> tuple[Plan, dict]:

    completed_steps = [
        step
        for step in plan.steps
        if state["steps"][step.id]["status"] == "COMPLETED"
    ]

    revised_steps = (
        completed_steps + decision.remaining_steps
    )

    revised_plan = Plan.model_validate({
        "objective": plan.objective,
        "steps": [
            step.model_dump()
            for step in revised_steps
        ]
    })

    revised_state = deepcopy(state)

    revised_state["steps"] = {}

    for step in revised_plan.steps:

        if step.id in state["steps"] and (
            state["steps"][step.id]["status"] == "COMPLETED"
        ):

            revised_state["steps"][step.id] = deepcopy(
                state["steps"][step.id]
            )

        else:

            revised_state["steps"][step.id] = {
                "status": "PENDING",
                "result": None,
                "error": None
            }

    revised_state["status"] = "RUNNING"

    return revised_plan, revised_state

def execute_step(
    step: PlanStep,
    state: dict
) -> dict:

    previous_results = {
        step_id: details["result"]
        for step_id, details in state["steps"].items()
        if details["status"] == "COMPLETED"
    }

    prompt = f"""
        Overall objective:
        {state["objective"]}

        Current task:
        {step.task}

        Previous investigation results:
        {json.dumps(previous_results, indent=2)}

        Instructions:
        - Execute only the current task.
        - Use available tools when necessary.
        - Use previous results as evidence.
        - Do not invent missing information.
        - Do not execute future investigation steps.
        - Report the result of the current task.
        """

    adapter = GeminiAdapter(prompt)

    result = run_agent(adapter)

    return result

def run_step(
    step: PlanStep,
    state: dict
) -> None:

    step_state = state["steps"][step.id]

    step_state["status"] = "RUNNING"

    try:

        result = execute_step(step, state)

        step_state["result"] = result

        if result["status"] == "COMPLETED":

            step_state["status"] = "COMPLETED"

        else:

            step_state["status"] = "FAILED"
            step_state["error"] = result["status"]

    except Exception as e:

        step_state["status"] = "FAILED"
        step_state["error"] = str(e)

def execute_plan(
    plan: Plan,
    max_replans: int = 5,
    max_steps: int = 20
) -> tuple[Plan, dict]:

    state = initialize_state(plan)

    replanner = GeminiReplanner()

    state["replan_count"] = 0
    state["replan_history"] = []
    state["evidence_version"] = 0
    state["last_reviewed_version"] = -1
    state["step_attempts"] = 0

    while True:

        if all(
            details["status"] == "COMPLETED"
            for details in state["steps"].values()
        ):
            state["status"] = "COMPLETED"
            return plan, state

        ready_steps = get_ready_steps(plan, state)

        if not ready_steps:
            state["status"] = "BLOCKED"
            return plan, state

        if state["step_attempts"] >= max_steps:
                    state["status"] = "MAX_STEPS_REACHED"
                    return plan, state

        step = ready_steps[0]

        if (
            step.requires_review
            and state["evidence_version"]
            != state["last_reviewed_version"]
        ):

            if state["replan_count"] >= max_replans:
                state["status"] = "MAX_REPLANS_REACHED"
                return plan, state

            print(f"\nReviewing plan before step {step.id}")

            state["replan_count"] += 1

            try:
                decision = replanner.replan(plan, state)

                revised_plan, revised_state = apply_replan(
                    plan,
                    state,
                    decision
                )

                revised_state["replan_history"].append({
                    "evidence_version": state["evidence_version"],
                    "reviewed_step": step.id,
                    "previous_plan": plan.model_dump(),
                    "previous_step_states": deepcopy(state["steps"]),
                    "decision": decision.model_dump()
                })

                plan = revised_plan
                state = revised_state

                state["last_reviewed_version"] = (
                    state["evidence_version"]
                )

                print("Replanning reason:", decision.reason)

                continue

            except Exception as e:

                state["status"] = "REPLANNING_FAILED"
                state["replan_error"] = str(e)

                return plan, state

        print(f"\nExecuting step {step.id}")
        print(f"Task: {step.task}")

        state["step_attempts"] += 1

        run_step(step, state)

        state["evidence_version"] += 1

        print(
            "Step status:",
            state["steps"][step.id]["status"]
        )

if __name__ == "__main__":

    from pprint import pprint

    from agentlab.runtime.planner import GeminiPlanner

    from agentlab.dataops.synthesis import (
        build_investigation_context,
        generate_diagnosis
    )

    planner = GeminiPlanner()

    plan = planner.generate_plan(
    "Investigate why pipeline run_001 failed "
    "and recommend a resolution.")

    print("\nInitial plan:")
    print(plan.model_dump_json(indent=2))

    # 2. Execute plan with selective replanning

    plan, state = execute_plan(
    plan,
    max_replans=5,
    max_steps=1)

    # 3. Display final revised plan

    print("\nFinal plan:")
    print(plan.model_dump_json(indent=2))

    # 4. Build investigation context

    context = build_investigation_context(
        plan,
        state
    )

    print("\nInvestigation context:")
    print(json.dumps(context, indent=2))

    # 5. Generate final diagnosis

    diagnosis = generate_diagnosis(context)

    print("\nFinal diagnosis:")
    print(diagnosis.model_dump_json(indent=2))

    # 6. Display execution state

    print("\nFinal execution state:")
    pprint(state)

    # 7. Display execution metrics

    print("\nExecution summary:")
    print("Status:", state["status"])
    print("Step attempts:", state["step_attempts"])
    print("Replanning attempts:", state["replan_count"])
    print("Evidence version:", state["evidence_version"])
    print(
        "Last reviewed version:",
        state["last_reviewed_version"]
    )