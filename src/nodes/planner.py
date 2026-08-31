"""
Step 1 — Planner node.

Turns a topic (+ optional description/duration) into a short scene-by-scene
script. First node in the graph (see src/graph.py) and the only one with
real logic so far — everything else in nodes/ is still a placeholder.
"""

import json

from src.llm import call_llm
from src.state import VideoState

PROMPT_TEMPLATE = """Break this video into short scenes.

Topic: {topic}
Description: {description}
Target duration: {duration} seconds

Divide the target duration evenly across the scenes. Return ONLY a JSON list like:
[{{"scene": 1, "description": "...", "duration": ...}}, ...]"""


def planner_node(state: VideoState) -> VideoState:
    prompt = PROMPT_TEMPLATE.format(
        topic=state["topic"],
        description=state.get("description", ""),
        duration=state.get("duration", 30),
    )
    reply = call_llm(prompt)

    # NOTE: no error handling yet on purpose — an unhandled crash here is
    # more useful while we're still confirming the happy path than a
    # silently swallowed bad response. Validation + retry for malformed
    # JSON is the next planned improvement to this file.
    state["scenes"] = json.loads(reply)
    return state
