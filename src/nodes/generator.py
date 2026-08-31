"""
Step 2 — Generator node.

Turns each scene in state["scenes"] into a clip, filling state["clips"]
with one file path per scene, in the same order.

On a retry (state already has review_notes from a previous reviewer
pass), only the clips that actually failed review get regenerated —
clips that already passed are left alone. This mattered less while clips
were free stub files, but is the difference between "retry costs one API
call" and "retry costs N API calls" once a real, paid video backend is
wired in.
"""

from src.state import VideoState
from src.video_provider import generate_clip


def _make_clip(scene: dict, run_id: str) -> str:
    return generate_clip(
        prompt=scene["description"],
        duration=scene["duration"],
        scene_number=scene["scene"],
        run_id=run_id,
    )


def generator_node(state: VideoState) -> VideoState:
    review_notes = state.get("review_notes")
    run_id = state["run_id"]

    if review_notes is None:
        # First pass: nothing to compare against yet, generate everything.
        state["clips"] = [_make_clip(scene, run_id) for scene in state["scenes"]]
        return state

    # Retry pass: keep existing clips, regenerate only the failed scenes.
    failed_scenes = {note["scene"] for note in review_notes if not note["passed"]}
    clips = list(state["clips"])
    for i, scene in enumerate(state["scenes"]):
        if scene["scene"] in failed_scenes:
            clips[i] = _make_clip(scene, run_id)

    state["clips"] = clips
    return state
