# Advanced Agent Features Plan

## Selected Extension

**Caching layer**

## Justification

During complex investigations, the LLM might attempt to read the same file or list the same directory multiple times. By implementing an in-memory caching layer for the `read_file` and `list_files` tools, we can:

1. Decrease latency by returning instant results for repeated calls.
2. Reduce redundant disk I/O operations.
3. Improve overall agent reliability during multi-step reasoning.

## Implementation Details

1. Introduce a global dictionary `TOOL_CACHE = {}` in `agent.py`.
2. Modify `read_file` and `list_files` to check this cache using the requested path as the key.
3. If a cache miss occurs, perform the actual OS operation, store the result in `TOOL_CACHE`, and return it.
4. Write a unit test using `unittest.mock.patch` to verify that reading the same file twice only triggers one actual file system read.
