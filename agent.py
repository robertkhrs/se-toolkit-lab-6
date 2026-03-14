import sys
import json
import os
from dotenv import load_dotenv
from openai import OpenAI

# 1. Define project root for security
PROJECT_ROOT = os.path.abspath(os.getcwd())


def safe_path(requested_path):
    """Resolves path and prevents directory traversal (e.g., '../../')."""
    abs_path = os.path.abspath(os.path.join(PROJECT_ROOT, requested_path))
    if not abs_path.startswith(PROJECT_ROOT):
        return None
    return abs_path


def list_files(path):
    target = safe_path(path)
    if not target or not os.path.exists(target) or not os.path.isdir(target):
        return "Error: Invalid or unauthorized directory path."
    try:
        return "\n".join(os.listdir(target))
    except Exception as e:
        return f"Error: {str(e)}"


def read_file(path):
    target = safe_path(path)
    if not target or not os.path.exists(target) or not os.path.isfile(target):
        return "Error: Invalid or unauthorized file path."
    try:
        with open(target, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error: {str(e)}"


def main():
    if len(sys.argv) < 2:
        print("Error: Please provide a question.", file=sys.stderr)
        sys.exit(1)

    question = sys.argv[1]

    load_dotenv(".env.agent.secret")
    api_key = os.getenv("LLM_API_KEY")
    api_base = os.getenv("LLM_API_BASE")
    model = os.getenv("LLM_MODEL")

    client = OpenAI(api_key=api_key, base_url=api_base)

    # 2. Define tool schemas for the LLM
    tools = [
        {
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "List files and directories at a given path.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Relative directory path from project root (e.g., 'wiki')",
                        }
                    },
                    "required": ["path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a file from the project repository.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Relative file path from project root (e.g., 'wiki/git-workflow.md')",
                        }
                    },
                    "required": ["path"],
                },
            },
        },
    ]

    system_prompt = (
        "You are a documentation agent. You have access to the project's files.\n"
        "Use `list_files` to discover files in the `wiki` directory and `read_file` to read their contents to answer questions.\n"
        "When you are ready to answer, you MUST respond with a raw JSON object containing EXACTLY two keys: "
        "'answer' (a concise response) and 'source' (the relative file path and section anchor, e.g., 'wiki/git-workflow.md#section').\n"
        "DO NOT use markdown code blocks. Return ONLY the raw JSON string."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    tool_calls_record = []

    # 3. Agentic Loop (max 10 iterations)
    for _ in range(10):
        try:
            response = client.chat.completions.create(
                model=model, messages=messages, tools=tools, timeout=55.0
            )
        except Exception as e:
            print(f"LLM Call Error: {str(e)}", file=sys.stderr)
            sys.exit(1)

        msg = response.choices[0].message

        # If the LLM decides to call a tool
        if msg.tool_calls:
            messages.append(msg.model_dump(exclude_none=True))

            for tc in msg.tool_calls:
                fn_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except:
                    args = {}

                # Execute the tool
                if fn_name == "list_files":
                    result_text = list_files(args.get("path", "."))
                elif fn_name == "read_file":
                    result_text = read_file(args.get("path", ""))
                else:
                    result_text = "Error: Unknown function."

                tool_calls_record.append(
                    {
                        "tool": fn_name,
                        "args": args,
                        "result": result_text[
                            :1000
                        ],  # Truncate for output record to avoid massive console logs
                    }
                )

                # Feed result back to the LLM
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": fn_name,
                        "content": result_text,
                    }
                )
        else:
            # If no tool calls, this is the final answer
            content = msg.content.strip()

            # Clean up markdown if LLM misbehaves (using string multiplication to avoid breaking markdown parsers)
            if content.startswith("`" * 3 + "json"):
                content = content[7:]
            if content.startswith("`" * 3):
                content = content[3:]
            if content.endswith("`" * 3):
                content = content[:-3]
            content = content.strip()

            try:
                final_data = json.loads(content)
            except Exception as e:
                print(
                    f"Warning: Could not parse LLM output as JSON. Raw output: {content}",
                    file=sys.stderr,
                )
                final_data = {"answer": content, "source": "Unknown"}

            output = {
                "answer": final_data.get("answer", ""),
                "source": final_data.get("source", ""),
                "tool_calls": tool_calls_record,
            }

            print(json.dumps(output))
            sys.exit(0)

    print("Error: Reached maximum number of tool calls (10).", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
