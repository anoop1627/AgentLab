from pydantic import BaseModel, ConfigDict, Field
from pydantic import model_validator


class PlanStep(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    id: int = Field(ge=0)
    task: str = Field(min_length=1)
    depends_on: list[int]
    requires_review: bool = False


class Plan(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    objective: str = Field(min_length=1)
    steps: list[PlanStep] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dependencies(self):

        step_ids = {step.id for step in self.steps}

        # 1. Detect duplicate IDs
        if len(step_ids) != len(self.steps):
            raise ValueError("Duplicate step IDs detected")

        # 2. Validate individual dependencies
        for step in self.steps:
            for dependency in step.depends_on:

                if dependency == step.id:
                    raise ValueError(
                        f"Step {step.id} cannot depend on itself"
                    )

                if dependency not in step_ids:
                    raise ValueError(
                        f"Step {step.id} depends on "
                        f"nonexistent step {dependency}"
                    )

        # 3. Detect circular dependencies
        processed = set()
        remaining = set(step_ids)

        while remaining:

            ready = set()

            for step in self.steps:

                if step.id in remaining:

                    if all(
                        dependency in processed
                        for dependency in step.depends_on
                    ):
                        ready.add(step.id)

            if not ready:
                raise ValueError("Circular dependency detected")

            processed.update(ready)
            remaining.difference_update(ready)

        return self

class ReplanDecision(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    reason: str = Field(min_length=1)

    remaining_steps: list[PlanStep]

if __name__ == "__main__":

    # raw_plan = {
    #     "objective": "Investigate pipeline run_002",
    #     "steps": [
    #         {
    #             "id": 1,
    #             "task": "Check pipeline status",
    #             "depends_on": []
    #         },
    #         {
    #             "id": 2,
    #             "task": "Read pipeline logs",
    #             "depends_on": [1]
    #         },
    #         {
    #             "id": 3,
    #             "task": "Inspect affected table schema",
    #             "depends_on": [2],
    #             "requires_review": True
    #         }
    #     ]
    # }

    # validated_plan = Plan.model_validate(raw_plan)

    # print(validated_plan)
    # print(type(validated_plan))
    # print(validated_plan.model_dump())

    from pydantic import ValidationError

    test_cases = {
        "Valid sequential plan": [
            (1, []), (2, [1]), (3, [2])
        ],
        "Valid parallel plan": [
            (1, []), (2, []), (3, [1, 2])
        ],
        "Duplicate IDs": [
            (1, []), (1, [])
        ],
        "Nonexistent dependency": [
            (1, []), (2, [99])
        ],
        "Self-dependency": [
            (1, []), (2, [2])
        ],
        "Circular dependency": [
            (1, [3]), (2, [1]), (3, [2])
        ]
    }

    for name, steps in test_cases.items():

        raw_plan = {
            "objective": "Investigate pipeline failure",
            "steps": [
                {
                    "id": step_id,
                    "task": f"Execute step {step_id}",
                    "depends_on": dependencies
                }
                for step_id, dependencies in steps
            ]
        }

        print(f"\nTest: {name}")

        try:
            plan = Plan.model_validate(raw_plan)
            print("ACCEPTED")

        except ValidationError as e:
            print("REJECTED")
            print(e.errors()[0]["msg"])

    # Replanning contract tests

    replan_test_cases = {
        "No remaining steps": {
            "reason": "No additional relevant tools are available.",
            "remaining_steps": []
        },
        "Revised remaining steps": {
            "reason": "Schema inspection is required.",
            "remaining_steps": [
                {
                    "id": 3,
                    "task": "Inspect schema of orders table",
                    "depends_on": [2],
                    "requires_review": False
                }
            ]
        }
    }

    for name, raw_decision in replan_test_cases.items():

        print(f"\nTest: {name}")

        try:
            decision = ReplanDecision.model_validate(
                raw_decision
            )

            print("ACCEPTED")
            print(decision.model_dump_json(indent=2))

        except ValidationError as e:
            print("REJECTED")
            print(e.errors()[0]["msg"])