import sys
import json
import os
from dotenv import load_dotenv
from openai import OpenAI


def main():
    # 1. Check if question is provided
    if len(sys.argv) < 2:
        print("Error: Please provide a question.", file=sys.stderr)
        sys.exit(1)

    question = sys.argv[1]

    # 2. Load credentials from .env.agent.secret
    load_dotenv(".env.agent.secret")
    api_key = os.getenv("LLM_API_KEY")
    api_base = os.getenv("LLM_API_BASE")
    model = os.getenv("LLM_MODEL")

    if not all([api_key, api_base, model]):
        print("Error: Missing LLM configuration in .env.agent.secret", file=sys.stderr)
        sys.exit(1)

    # 3. Initialize OpenAI client pointing to Qwen proxy
    client = OpenAI(api_key=api_key, base_url=api_base)

    # 4. Call the LLM
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful and concise assistant.",
                },
                {"role": "user", "content": question},
            ],
            timeout=55.0,  # Ensure it responds within 60 seconds
        )

        answer_text = response.choices[0].message.content

        # 5. Format output as valid JSON
        result = {"answer": answer_text, "tool_calls": []}

        # Output ONLY JSON to stdout
        print(json.dumps(result))
        sys.exit(0)

    except Exception as e:
        print(f"Agent Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
