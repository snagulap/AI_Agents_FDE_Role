"""
The one place in the whole project that talks to a model provider.

Every node calls call_llm() instead of importing `ollama` directly. That
means swapping local Ollama for a hosted API later (or using a different
model) is a one-file change, not a find-and-replace across every node.
"""

from ollama import chat

MODEL_NAME = "qwen2.5:7b-instruct"


def call_llm(prompt: str) -> str:
    """Send a prompt to the local model and return its text reply."""
    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"]
