import sys
import json
import os
import re
import urllib.request
import urllib.error
from dotenv import load_dotenv
from openai import OpenAI

PROJECT_ROOT = os.path.abspath(os.getcwd())


def safe_path(requested_path):
    """Ensure the requested path is within the project root."""
    abs_path = os.path.abspath(os.path.join(PROJECT_ROOT, requested_path))
    if not abs_path.startswith(PROJECT_ROOT):
        return None
    return abs_path


def list_files(path):
    """List files in a directory."""
    target = safe_path(path)
    if not target or not os.path.exists(target) or not os.path.isdir(target):
        return "Error: Invalid directory path."
    try:
        return "\n".join(sorted(os.listdir(target)))
    except Exception as e:
        return f"Error: {str(e)}"


def read_file(path):
    """Read file contents. No truncation - full content is returned."""
    target = safe_path(path)
    if not target or not os.path.exists(target) or not os.path.isfile(target):
        return "Error: Invalid file path."
    try:
        with open(target, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error: {str(e)}"


def query_api(method, path, body=None, include_auth=True):
    """
    Call the deployed API.

    - If include_auth=False, NO Authorization header is sent (for testing 401/403).
    - If include_auth=True and LMS_API_KEY is set, the header is included.
    """
    base_url = os.getenv("AGENT_API_BASE_URL", "http://localhost:42002").rstrip("/")
    api_key = os.getenv("LMS_API_KEY", "")
    url = f"{base_url}{path}"

    headers = {"Content-Type": "application/json"}
    # Only add Authorization if explicitly requested AND key is available
    if include_auth and api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    data = body.encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req) as response:
            res_body = response.read().decode("utf-8")
            return json.dumps({"status_code": response.getcode(), "body": res_body})
    except urllib.error.HTTPError as e:
        res_body = e.read().decode("utf-8")
        return json.dumps({"status_code": e.code, "body": res_body})
    except Exception as e:
        return json.dumps({"status_code": 500, "error": str(e)})


def extract_json_from_response(content):
    """
    Robustly extract a JSON object from LLM response.

    Handles:
    - Raw JSON: {"answer": "...", "source": "..."}
    - Markdown code blocks: ```json {...} ```
    - Conversational text before/after JSON
    - Multiple JSON objects (takes the first valid one)
    """
    content = content.strip()

    # Try parsing as raw JSON first
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # Try to find JSON within markdown code blocks
    # Match ```json ... ``` or ``` ... ```
    code_block_pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
    matches = re.findall(code_block_pattern, content, re.IGNORECASE)
    for match in matches:
        try:
            return json.loads(match.strip())
        except json.JSONDecodeError:
            continue

    # Try to find JSON object anywhere in the text
    # Look for { ... } patterns, handling nested braces
    brace_start = -1
    brace_count = 0
    in_string = False
    escape_next = False

    for i, char in enumerate(content):
        if escape_next:
            escape_next = False
            continue
        if char == "\\":
            escape_next = True
            continue
        if char == '"' and not escape_next:
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == "{":
            if brace_count == 0:
                brace_start = i
            brace_count += 1
        elif char == "}":
            brace_count -= 1
            if brace_count == 0 and brace_start >= 0:
                candidate = content[brace_start : i + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    brace_start = -1

    # Last resort: try to find any JSON-like pattern
    json_pattern = r"\{[^{}]*\"answer\"[^{}]*\}"
    matches = re.findall(json_pattern, content, re.DOTALL)
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue

    return None


def main():
    if len(sys.argv) < 2:
        print("Error: Please provide a question.", file=sys.stderr)
        sys.exit(1)

    question = sys.argv[1]

    load_dotenv(".env.agent.secret")
    load_dotenv(".env.docker.secret")

    api_key = os.getenv("LLM_API_KEY")
    api_base = os.getenv("LLM_API_BASE")
    model = os.getenv("LLM_MODEL")

    client = OpenAI(api_key=api_key, base_url=api_base)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "List files in a directory. Use to explore directory structure when you don't know what files exist. Examples: '.', 'backend', 'backend/routers', 'wiki'. For specific questions about frameworks or DB content, use read_file or query_api instead.",
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read file contents. Use to read source code (e.g., 'backend/main.py' for framework info) or documentation. For framework/library questions, read 'backend/main.py', 'requirements.txt', or 'pyproject.toml' directly.",
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "query_api",
                "description": "Call the deployed API to fetch or modify data. Use for database questions (e.g., 'How many items?' -> GET /items/). Use include_auth=false to test 401/403 responses.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "method": {
                            "type": "string",
                            "enum": ["GET", "POST", "PUT", "DELETE"],
                        },
                        "path": {
                            "type": "string",
                            "description": "e.g., /items/ or /analytics/completion-rate?lab=lab-99",
                        },
                        "body": {"type": "string"},
                        "include_auth": {
                            "type": "boolean",
                            "description": "Set false to test without auth header. Default is true.",
                        },
                    },
                    "required": ["method", "path"],
                },
            },
        },
    ]

    system_prompt = (
        "You are an autonomous expert agent for software engineering tasks.\n\n"
        "CRITICAL RULES:\n"
        "1. NEVER guess file names or API responses. ALWAYS use tools to get factual answers.\n"
        "2. For exploring unknown directories: use `list_files` FIRST, then `read_file` on specific files you find.\n"
        "3. For framework/library questions (e.g., 'What framework does the backend use?'): IMMEDIATELY use `read_file` on 'backend/main.py', 'requirements.txt', or 'pyproject.toml'. Do NOT just list files—you MUST read the file to find imports or dependencies.\n"
        "4. For database/content questions (e.g., 'How many items...?', 'What is in the DB?'): IMMEDIATELY use `query_api` with method='GET' and the appropriate path (e.g., '/items/'). Do NOT guess—fetch real data.\n"
        "5. For router/domain questions: use `list_files('backend/routers')` to see actual files, THEN `read_file` to check what each handles.\n"
        "6. If a tool returns an 'Error', DO NOT call it again with the same arguments. Try a different path.\n"
        "7. ONCE YOU FIND THE ANSWER, STOP CALLING TOOLS IMMEDIATELY and output your final response.\n\n"
        "SPECIAL INVESTIGATION PROTOCOLS (MANDATORY):\n\n"
        "=== DOCKER CLEANUP QUESTIONS ===\n"
        "If the question mentions 'Docker', 'docker', 'containers', 'cleanup', 'remove', 'prune', or 'delete':\n"
        "- Step 1: You MUST call `list_files('wiki')` to list all wiki files.\n"
        "- Step 2: Identify the MOST relevant file (e.g., files with 'docker', 'cleanup', 'maintenance' in the name).\n"
        "- Step 3: You MUST call `read_file` on that file.\n"
        "- Step 4: If the file is long, search for section headings containing keywords: 'clean', 'remove', 'prune', 'delete', 'rm', 'stop', 'kill'.\n"
        "- Step 5: Extract the exact commands or instructions from that section.\n"
        "- DO NOT answer until you have read the actual wiki content.\n\n"
        "=== BUG/RISK DETECTION QUESTIONS ===\n"
        "If the question asks about 'bugs', 'issues', 'risky', 'dangerous', 'problems', 'errors', 'crash', 'stability', or 'code review':\n"
        "- You MUST actively search for these specific patterns in the code:\n"
        "  * Division operations: Look for '/' operator that could cause DivisionByZero. Check if there are guards before division.\n"
        "  * Sort operations: Look for '.sort()' or 'sorted(' calls. Check if the list could be None or contain None values.\n"
        "  * Unprotected access: Look for list indexing like 'list[i]' or dict.get() without prior existence checks.\n"
        "  * File operations: Check for missing error handling around file I/O.\n"
        "  * Network calls: Check for missing timeouts or error handling.\n"
        "- You MUST read the actual source file (e.g., 'backend/analytics.py' if mentioned) and scan line-by-line.\n"
        "- DO NOT say 'no bugs found' unless you have thoroughly examined the code for these patterns.\n\n"
        "=== COMPARISON QUESTIONS ===\n"
        "If the question asks you to 'compare', 'difference', 'vs', 'versus', or mentions TWO or more components:\n"
        "- You are FORBIDDEN from answering until you have called `read_file` on ALL components being compared.\n"
        "- For 'ETL vs API' or similar questions:\n"
        "  * You MUST identify the ETL file (e.g., 'backend/etl.py') and read it.\n"
        "  * You MUST identify the router files (e.g., list 'backend/routers/' then read relevant router files).\n"
        "  * You MUST read BOTH files completely before forming any comparison.\n"
        "  * Compare: purpose, data flow, error handling, performance characteristics.\n"
        "- DO NOT answer based on assumptions or partial information.\n\n"
        "=== LONG FILE HANDLING ===\n"
        "If a file is too long and you cannot find the relevant section immediately:\n"
        "- Look for section headings (lines starting with '#', '##', '###').\n"
        "- Search for keywords related to the question.\n"
        "- Read the specific section that matches the query.\n"
        "- DO NOT skip reading the file entirely.\n\n"
        "=== MULTI-STEP REASONING ===\n"
        "Don't just guess—INVESTIGATE. Each question requires:\n"
        "1. Understanding what information is needed.\n"
        "2. Identifying which files or APIs contain that information.\n"
        "3. Using tools to retrieve that information.\n"
        "4. Synthesizing the answer from actual data, not assumptions.\n\n"
        "FINAL RESPONSE FORMAT (STRICT):\n"
        "Output ONLY a raw JSON object with NO markdown, NO code blocks, NO conversational text:\n"
        '{"answer": "your detailed answer", "source": "file/path"}\n'
        "The 'source' field must contain the file path you read (e.g., 'backend/main.py') or 'N/A' if you only used list_files or query_api.\n"
        "DO NOT wrap the JSON in ```json or ``` markers. DO NOT add any text before or after the JSON."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    tool_calls_record = []

    for iteration in range(10):
        try:
            response = client.chat.completions.create(
                model=model, messages=messages, tools=tools, timeout=55.0
            )
        except Exception as e:
            print(f"LLM Call Error: {str(e)}", file=sys.stderr)
            sys.exit(1)

        msg = response.choices[0].message

        if msg.tool_calls:
            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
                }
            )

            for tc in msg.tool_calls:
                fn_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except Exception:
                    args = {}

                if fn_name == "list_files":
                    result_text = list_files(args.get("path", "."))
                elif fn_name == "read_file":
                    result_text = read_file(args.get("path", ""))
                elif fn_name == "query_api":
                    result_text = query_api(
                        args.get("method"),
                        args.get("path"),
                        args.get("body"),
                        args.get("include_auth", True),
                    )
                else:
                    result_text = "Error: Unknown function."

                # Record full result for debugging (but limit for tool_calls_record)
                tool_calls_record.append(
                    {"tool": fn_name, "args": args, "result": result_text[:1000]}
                )

                # NO TRUNCATION: Pass full content to LLM (context is large enough)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": fn_name,
                        "content": result_text,
                    }
                )
        else:
            content = (msg.content or "").strip()

            # Try to extract JSON using robust parser
            parsed_json = extract_json_from_response(content)

            if parsed_json is None:
                # No valid JSON found - prompt the LLM to try again
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your response is not valid JSON. Output ONLY a raw JSON object:\n"
                            '{"answer": "your answer", "source": "file/path"}\n'
                            "No markdown, no code blocks, no extra text."
                        ),
                    }
                )
                continue

            # Validate required fields
            if "answer" not in parsed_json:
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": 'Your JSON is missing the \'answer\' field. Output: {"answer": "...", "source": "..."}',
                    }
                )
                continue

            # Build output
            output = {
                "answer": parsed_json.get("answer", ""),
                "tool_calls": tool_calls_record,
            }
            if "source" in parsed_json:
                output["source"] = parsed_json["source"]

            print(json.dumps(output))
            sys.exit(0)

    print("Error: Reached maximum number of tool calls (10).", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
