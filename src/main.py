"""
Entry point. Run with:  python -m src.main

Builds the graph, feeds it a starting topic/description/duration, prints
what comes out. This file should stay this small — it never contains
pipeline logic itself, only wiring the graph to a real input/output.
"""

import os
import uuid

from src.graph import build_graph


def main():
    app = build_graph()

    topic = input("Video topic: ").strip() or "why the sky is blue"
    description = input("Description (optional): ").strip()
    duration_input = input("Target duration in seconds (default 30): ").strip()
    duration = float(duration_input) if duration_input else 30.0

    # Each run gets its own output subfolder. Without this, two runs —
    # even just running main.py twice in a row, no concurrency needed —
    # silently overwrite each other's clips/narration/manifest, since
    # every provider used the same fixed filenames in one shared folder.
    run_id = uuid.uuid4().hex[:8]

    result = app.invoke(
        {
            "topic": topic,
            "description": description,
            "duration": duration,
            "run_id": run_id,
        }
    )

    print("\nScenes:")
    for scene in result["scenes"]:
        print(f"  {scene}")

    # generate_clip() returns the *intended* path even when generation
    # failed (see video_provider.py) — no file gets written on failure,
    # so this is the difference between a real clip and a silent gap.
    print("\nClips:")
    for clip_path in result["clips"]:
        status = "OK" if os.path.exists(clip_path) else "MISSING"
        print(f"  [{status}] {clip_path}")

    passed = sum(1 for note in result["review_notes"] if note["passed"])
    total = len(result["review_notes"])
    print(f"\nReview: {passed}/{total} passed after {result['review_attempts']} attempt(s)")

    print("\nNarration:")
    for narration_path in result["narration"]:
        print(f"  {narration_path}")

    print(f"\nOutput: {result['output_path']}")

    if passed < total:
        print(
            f"\n*** {total - passed}/{total} clip(s) failed to generate — see "
            "'[MISSING]' above and any '[video_provider] generation failed' "
            "lines earlier in this output for why. Common cause: free "
            "Hugging Face quota exhausted — see README.md's Setup step on "
            "HF_TOKEN. ***"
        )


if __name__ == "__main__":
    main()
