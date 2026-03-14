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
