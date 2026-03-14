# Task 3 Implementation Plan

## The `query_api` Tool

We will implement a new tool called `query_api` using the `httpx` or standard `urllib` library.

- **Parameters:** `method` (str), `path` (str), `body` (str, optional).
- **Authentication:** It will read `LMS_API_KEY` from the environment (`.env.docker.secret`) and inject it into the `Authorization: Bearer` or `X-API-Key` header (depending on backend requirements, standardizing on Bearer for now).
- **Endpoint:** It will read `AGENT_API_BASE_URL` from the environment, defaulting to `http://localhost:42002` if not set.
- **Output:** It will return a JSON string containing the HTTP `status_code` and the response `body`.

## System Prompt Strategy

The system prompt will be significantly expanded to teach the LLM how to route questions:

1. If the question is about concepts, rules, or guides -> use `read_file` on the `wiki/`.
2. If the question is about code implementation or frameworks -> use `read_file` on the source code directories (e.g., `src/`, `backend/`).
3. If the question is about current database state, item counts, or endpoint behavior -> use `query_api`.
4. If a query fails, use `read_file` to find the source code of that endpoint and diagnose the bug.

## Benchmark Strategy

1. Implement the tool and basic prompt.
2. Run `uv run run_eval.py`.
3. Record initial score here.
4. Iterate on the system prompt and tool descriptions until reaching 10/10.

### Initial Benchmark Score

*Pending first run...*
