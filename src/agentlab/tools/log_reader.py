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

def read_logs(run_id: str) -> dict:

    if run_id in pipeline_logs:
        return {
            "success": True,
            "data": pipeline_logs[run_id],
            "error": None
        }

    else:
        return {
            "success": False,
            "data": None,
            "error": "Run ID not found"
        }


if __name__ == "__main__":
    print(read_logs("run_001"))
    print(read_logs("run_002"))
    print(read_logs("run_003"))
    print(read_logs("run_004"))