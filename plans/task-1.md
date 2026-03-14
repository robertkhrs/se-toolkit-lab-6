# Task 1 Implementation Plan

## LLM Provider and Model

- **Provider:** Qwen Code API (hosted via OpenAI-compatible proxy on VM).
- **Model:** `qwen3-coder-plus`.

## Agent Structure

1. The agent will be a Python CLI script (`agent.py`).
2. It will read the prompt from `sys.argv[1]`.
3. It will load environment variables from `.env.agent.secret`.
4. It will connect to the LLM using the `openai` Python client (configured for the Qwen proxy).
5. It will output the response as a strict JSON string with `answer` and `tool_calls` keys to `stdout`.
6. Any errors or debugging info will be printed to `stderr` to keep `stdout` clean.
