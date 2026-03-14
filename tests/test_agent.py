import subprocess
import json
from unittest.mock import mock_open, patch

# Import agent module functions for unit testing
import sys
sys.path.insert(0, '..')
from agent import read_file, list_files, TOOL_CACHE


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


def test_caching_layer():
    """Test that read_file caches results and only reads from disk once."""
    # Clear cache before test
    TOOL_CACHE.clear()
    
    test_path = "test_file.txt"
    test_content = "Hello, World!"
    
    # Mock the builtins.open function
    mock_file = mock_open(read_data=test_content)
    
    with patch("builtins.open", mock_file):
        with patch("os.path.exists", return_value=True):
            with patch("os.path.isfile", return_value=True):
                # First call - should read from disk
                result1 = read_file(test_path)
                
                # Second call - should return cached result
                result2 = read_file(test_path)
                
                # Third call - should also return cached result
                result3 = read_file(test_path)
    
    # Verify all results are the same
    assert result1 == test_content
    assert result2 == test_content
    assert result3 == test_content
    
    # Verify open() was only called once (cache hit on subsequent calls)
    assert mock_file.call_count == 1, f"Expected open() to be called once, but was called {mock_file.call_count} times"
    
    # Verify cache contains the result
    assert test_path in TOOL_CACHE
    assert TOOL_CACHE[test_path] == test_content


def test_list_files_caching():
    """Test that list_files caches results and only reads from disk once."""
    # Clear cache before test
    TOOL_CACHE.clear()
    
    test_path = "test_dir"
    test_files = ["file1.py", "file2.py", "README.md"]
    
    # Mock os.listdir
    with patch("os.listdir", return_value=test_files) as mock_listdir:
        with patch("os.path.exists", return_value=True):
            with patch("os.path.isdir", return_value=True):
                # First call - should read from disk
                result1 = list_files(test_path)
                
                # Second call - should return cached result
                result2 = list_files(test_path)
                
                # Third call - should also return cached result
                result3 = list_files(test_path)
    
    # Verify all results are the same (sorted)
    expected = "\n".join(sorted(test_files))
    assert result1 == expected
    assert result2 == expected
    assert result3 == expected
    
    # Verify listdir() was only called once (cache hit on subsequent calls)
    assert mock_listdir.call_count == 1, f"Expected listdir() to be called once, but was called {mock_listdir.call_count} times"
    
    # Verify cache contains the result
    assert test_path in TOOL_CACHE
    assert TOOL_CACHE[test_path] == expected
