from agentlab.tools.log_reader import read_logs


def test_valid_run_id():

    result = read_logs("run_002")

    assert result["success"] is True

    assert result["error"] is None

    assert "revenue" in result["data"]

def test_invalid_run_id():

    result = read_logs("run_999")

    assert result["success"] is False

    assert result["data"] is None

    assert result["error"] == "Run ID not found"