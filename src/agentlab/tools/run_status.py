pipeline_runs = {
    "run_001": {
        "pipeline_name": "orders_ingestion",
        "status": "FAILED",
        "failed_task": "extract",
        "retry_count": 2
    },
    "run_002": {
        "pipeline_name": "orders_transformation",
        "status": "FAILED",
        "failed_task": "transform",
        "retry_count": 0
    },
    "run_003": {
        "pipeline_name": "customers_ingestion",
        "status": "SUCCESS",
        "failed_task": None,
        "retry_count": 0
    }
}

def status(run_id: str) -> dict:
    return pipeline_runs.get(
        run_id,
        {"error": "Run ID not found"}
    )