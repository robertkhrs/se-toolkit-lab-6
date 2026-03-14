# Task 2 Implementation Plan

## Tool Schemas

We will define two tools using the standard OpenAI function calling schema:

1. `list_files(path: str)`: Returns a newline-separated list of files/directories.
2. `read_file(path: str)`: Returns the string content of the requested file.

## Path Security

To prevent directory traversal attacks (e.g., `../../../etc/passwd`), both tools will:

1. Resolve the absolute path of the requested directory/file using `os.path.abspath`.
2. Resolve the absolute path of the project root.
3. Check if the requested path `startswith()` the project root path. If not, the tool will return a security error message.

## Agentic Loop

The loop will be implemented in `agent.py` as follows:

1. Initialize the messages list with the System Prompt and User Question.
2. Start a `while` loop (maximum 10 iterations to prevent infinite loops).
3. Call the LLM.
4. If the LLM response includes `tool_calls`:
    - Append the assistant's message to the history.
    - Iterate over the tool calls, execute the corresponding local Python function securely.
    - Record the call in our custom `tool_calls` output array.
    - Append the tool result as a `tool` role message to the history.
5. If the LLM response does not include `tool_calls` (it's a text response):
    - Parse the response to extract the final `answer` and the `source`.
    - Output the final JSON strictly to `stdout` and `break` the loop.
