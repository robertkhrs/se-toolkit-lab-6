import subprocess
import json


def test_agent_returns_valid_json():
    question = "What is 2+2?"

    # Run the agent as a subprocess
    result = subprocess.run(
        ["uv", "run", "agent.py", question], capture_output=True, text=True
    )

    # Check that it exited successfully
    assert result.returncode == 0, f"Agent failed with stderr: {result.stderr}"

    # Check that stdout is valid JSON
    try:
        output = json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        assert False, f"Output is not valid JSON. Raw output: '{result.stdout}'"

    # Verify required fields
    assert "answer" in output, "Missing 'answer' field in JSON"
    assert "tool_calls" in output, "Missing 'tool_calls' field in JSON"
    assert isinstance(output["tool_calls"], list), "'tool_calls' must be a list"
    assert len(output["tool_calls"]) == 0, "'tool_calls' must be empty for Task 1"


def test_agent_system_framework():
    question = "What framework does the backend use?"
    result = subprocess.run(
        ["uv", "run", "agent.py", question], capture_output=True, text=True
    )

    assert result.returncode == 0, f"Agent failed: {result.stderr}"
    output = json.loads(result.stdout.strip())

    tool_names = [tc["tool"] for tc in output.get("tool_calls", [])]
    assert "read_file" in tool_names, (
        "Expected read_file to be used for finding the framework"
    )


def test_agent_system_db_items():
    question = "How many items are in the database?"
    result = subprocess.run(
        ["uv", "run", "agent.py", question], capture_output=True, text=True
    )

    assert result.returncode == 0, f"Agent failed: {result.stderr}"
    output = json.loads(result.stdout.strip())

    tool_names = [tc["tool"] for tc in output.get("tool_calls", [])]
    assert "query_api" in tool_names, (
        "Expected query_api to be used for checking database items"
    )
