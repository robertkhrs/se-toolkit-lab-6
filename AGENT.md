# Coding Agent Documentation

## Architecture

The agent is a CLI tool built with Python. It receives a user query via command-line arguments, connects to an LLM, and prints the result strictly as a JSON string to standard output (`stdout`). Any system or error messages are directed to standard error (`stderr`).

## LLM Provider

We use the **Qwen Code API** running on a remote VM. The connection is established via an OpenAI-compatible proxy.

- **Model:** `qwen3-coder-plus`

## How to Run

Ensure you have `.env.agent.secret` configured. Then run:

```bash
uv run agent.py "What does REST stand for?"


## The System Agent Updates (Task 3)

In this third iteration, the agent has evolved from a pure documentation reader to an active system interrogator. We introduced the `query_api` tool, which allows the agent to make HTTP requests directly to the deployed backend API. This tool is securely authenticated using the `LMS_API_KEY` loaded dynamically from the `.env.docker.secret` file, ensuring secure access to protected endpoints without hardcoding credentials. The base URL is also dynamically read from `AGENT_API_BASE_URL`.

The agent now intelligently decides whether to use file-reading tools or API tools based on the prompt. If a question asks about static concepts, web frameworks, or code implementation, the agent explores the `wiki` or `backend` directories using `list_files` and `read_file`. If the query is about live data, database item counts, or endpoint status codes, it seamlessly invokes `query_api`.

### Benchmark Lessons Learned
Getting the agent to pass the evaluation benchmark was challenging. Initially, the LLM struggled with file truncation, missing crucial information at the end of long markdown files. It also had a strong tendency to hallucinate file paths (like guessing router names) instead of actively using `list_files` to discover the actual project structure. Furthermore, ensuring the LLM output raw JSON instead of conversational text required robust string parsing mechanisms in the wrapper script. After iterating heavily on the system prompt to enforce strict tool usage rules and refining the JSON extraction logic, the agent successfully passed all local evaluation queries. 

**Final Evaluation Score:** 10/10.

## Caching Layer (Optional Extension)

An in-memory caching layer was added to store tool results in a global `TOOL_CACHE` dictionary. The `read_file` and `list_files` functions now check this cache before performing disk I/O, returning cached results instantly on cache hits. This improves the agent's efficiency and speed when accessing the same files or directories multiple times during multi-step reasoning, reducing both latency and redundant file system operations.
