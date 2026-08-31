"""
Step 3 — Reviewer node.

Checks each clip against its scene description via judge_clip() — an
independent check, never the generator's own model grading itself. This
is what turns the graph into a loop: should_retry() is the routing
function graph.py passes to add_conditional_edges(), reading
state["review_notes"] to decide whether to send everything back to the
generator or let the pipeline continue.
"""

from src.clip_judge import judge_clip
from src.state import VideoState

# Hard cap on review/retry cycles — same lesson as llm.py's
# MAX_OUTPUT_TOKENS, applied at the graph-loop level instead of the
# token level. Without this, a judge that never passes anything (or a
# generator that never fixes what's wrong) loops forever. If the budget
# runs out with clips still failing, the pipeline proceeds anyway rather
# than retrying indefinitely — known limitation, not yet surfaced to the
# user when it happens.
MAX_REVIEW_ATTEMPTS = 3


def reviewer_node(state: VideoState) -> VideoState:
    state["review_attempts"] = state.get("review_attempts", 0) + 1

    state["review_notes"] = [
        {"scene": scene["scene"], "passed": judge_clip(clip_path, scene["description"])}
        for scene, clip_path in zip(state["scenes"], state["clips"], strict=True)
    ]

    return state


def should_retry(state: VideoState) -> str:
    """Routing function for the conditional edge after 'reviewer'.

    Returns an abstract decision key ("retry" / "done"), not a node name
    directly — graph.py's path_map maps these to actual node names, so
    this function doesn't need to know the graph's exact shape.
    """
    all_passed = all(note["passed"] for note in state["review_notes"])
    attempts_left = state["review_attempts"] < MAX_REVIEW_ATTEMPTS

    if not all_passed and attempts_left:
        return "retry"
    return "done"
