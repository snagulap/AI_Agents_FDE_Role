"""
Step 4 — Narrator node.

Generates a voiceover audio file per scene into state["narration"], one
path per scene, same order as state["scenes"]. Independent of the review
loop — narration doesn't need to pass any check to be included, unlike
clips.
"""

from src.narration_provider import generate_narration
from src.state import VideoState


def narrator_node(state: VideoState) -> VideoState:
    run_id = state["run_id"]
    state["narration"] = [
        generate_narration(text=scene["description"], scene_number=scene["scene"], run_id=run_id)
        for scene in state["scenes"]
    ]
    return state
