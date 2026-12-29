
from agentlab.runtime.agent import run_agent


class MockAdapter:

    def __init__(self):
        self.iteration = 0
        self.tool_results = []

    def generate_response(self):

        self.iteration += 1

        if self.iteration == 1:

            return {
                "type": "tool_call",
                "tool_calls": [
                    {
                        "name": "read_logs",
                        "arguments": {
                            "run_id": "run_002"
                        },
                        "id": "call_001"
                    }
                ]
            }

        return {
            "type": "final_answer",
            "content": "Mock investigation completed."
        }

    def add_tool_results(self, tool_results):

        self.tool_results.extend(tool_results)

class InvalidMockAdapter(MockAdapter):

    def generate_response(self):

        return {
            "type": "tool_call",
            "tool_calls": [
                {
                    "name": "read_logs",
                    "arguments": {
                        "run_id": "run_002"
                    }
                }
            ]
        }

class InvalidDiagnosisAdapter(MockAdapter):

    def generate_response(self):

        return {
            "type": "final_answer",
            "content": """
            {
                "root_cause": "Missing column",
                "affected_table": "orders",
                "confidence": 1.5,
                "evidence": ["Column not found"],
                "recommended_action": "Investigate schema"
            }
            """
        }


if __name__ == "__main__":

    from agentlab.dataops.contracts import Diagnosis

    invalid_diagnosis = run_agent(
        InvalidDiagnosisAdapter(),
        output_schema=Diagnosis
    )

    print("\nInvalid diagnosis test:")
    print(invalid_diagnosis)
