# pipeline_logs = {
#     "run_001": "ERROR: orders.csv not found",
#     "run_002": "ERROR: column revenue not found",
#     "run_003": "SUCCESS: Pipeline completed"
# }

pipeline_logs = {
    "run_001": "ERROR: orders.csv not found",
    "run_002": "ERROR: Column revenue not found in orders table during transformation",
    "run_003": "SUCCESS: Pipeline completed"
}

def read_logs(run_id: str) -> str:
    result = pipeline_logs.get(run_id, "Run ID not found")
    return result


if __name__ == "__main__":
    print(read_logs("run_001"))
    print(read_logs("run_002"))
    print(read_logs("run_003"))
    print(read_logs("run_004"))