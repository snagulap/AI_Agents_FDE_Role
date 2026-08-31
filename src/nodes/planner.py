"""
Step 1 — Planner node.

Turns a topic (+ optional description/duration) into a short scene-by-scene
script. First node in the graph (see src/graph.py) and the only one with
real logic so far — everything else in nodes/ is still a placeholder.
"""

import json

from src.llm import call_llm
from src.state import VideoState

PROMPT_TEMPLATE = """Break this video into exactly 3 short scenes.

Topic: {topic}
Description: {description}
Target duration: {duration} seconds

Divide the target duration evenly across the 3 scenes. Return ONLY a JSON list like:
[{{"scene": 1, "description": "...", "duration": ...}}, ...]"""


def planner_node(state: VideoState) -> VideoState:
    prompt = PROMPT_TEMPLATE.format(
        topic=state["topic"],
        description=state.get("description", ""),
        duration=state.get("duration", 30),
    )
    reply = call_llm(prompt)

    try:
        state["scenes"] = json.loads(reply)
    except json.JSONDecodeError as e:
        # Surfaces exactly what the model said instead of a bare crash —
        # local instruct models sometimes wrap JSON in markdown fences or
        # add a sentence before it. Seeing the raw reply is step one
        # before deciding how to handle it (strip fences? retry? both?).
        raise ValueError(f"Model did not return valid JSON. Raw reply was:\n{reply!r}") from e

    return state
