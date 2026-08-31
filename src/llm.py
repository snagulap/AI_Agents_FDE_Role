"""
The one place in the whole project that talks to a model provider.

Every node calls call_llm() instead of importing `ollama` directly. That
means swapping local Ollama for a hosted API later (or using a different
model) is a one-file change, not a find-and-replace across every node.
"""

from ollama import chat

MODEL_NAME = "qwen2.5:7b-instruct"

# Hard ceiling on generated tokens. Without this, a model that doesn't
# stop cleanly can run for minutes of CPU-only inference before anyone
# notices — this is what turns "rambling" into "stops after ~500 tokens,"
# no matter what. If real responses start getting cut off before valid
# JSON completes, raise this — it's a deliberate guess, not tuned yet.
MAX_OUTPUT_TOKENS = 500


def call_llm(prompt: str) -> str:
    """Send a prompt to the local model and return its text reply."""
    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        options={"num_predict": MAX_OUTPUT_TOKENS},
    )
    return response["message"]["content"]
