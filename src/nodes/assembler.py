"""
Step 5 — Assembler node.

Combines state["clips"] and state["narration"] into one final output,
written to state["output_path"]. Deliberately plain code, not an LLM
node — there's no judgment call to make here, just fixed steps.

STUB IMPLEMENTATION: clips are still placeholder text files, since
video_provider.py hasn't been swapped for a real backend — real video
stitching (moviepy combining actual video + audio) wouldn't produce
anything meaningful yet. This writes a manifest instead, proving the
ordering/wiring is correct now, so swapping in real moviepy logic later
is the only thing that should need to change in this file.
"""

import os

from src.state import VideoState

OUTPUT_DIR = "output"


def assembler_node(state: VideoState) -> VideoState:
    run_dir = os.path.join(OUTPUT_DIR, state["run_id"])
    path = os.path.join(run_dir, "manifest.txt")

    lines = ["Final assembly manifest (stub — real video stitching pending a real backend):", ""]
    for scene, clip_path, narration_path in zip(
        state["scenes"], state["clips"], state["narration"], strict=True
    ):
        lines.append(
            f"Scene {scene['scene']} ({scene['duration']}s): {clip_path} + {narration_path}"
        )

    os.makedirs(run_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    state["output_path"] = path
    return state
