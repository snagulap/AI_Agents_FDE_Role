"""
The one place in the whole project that judges whether a clip is
acceptable. reviewer_node() calls judge_clip() instead of deciding
itself — and critically, this must never just ask the generator's own
model "is this good?" (that's the model grading its own homework). An
independent check, however simple, is the whole point.

HEURISTIC IMPLEMENTATION: video_provider.py now produces real MP4 clips
(see docs/DEBUGGING_LOG.md issue 12), which retired the old "does the
file contain the scene description as text" check — that only worked
against the earlier placeholder text stub and would crash trying to
read binary video as UTF-8. Without a real vision model, there's no way
to judge whether a clip's *content* actually matches its scene — this
checks the one thing still verifiable without one: does a real,
plausibly-sized video file exist at all. Swap for a vision-model judge
to check content, not just presence.
"""

import os

# A real few-second clip from the current backend is hundreds of KB+
# (the verified test generation was ~724KB for 3s). Anything drastically
# smaller is a failed or corrupt generation, not a real clip.
MIN_CLIP_SIZE_BYTES = 10_000


def judge_clip(clip_path: str, scene_description: str) -> bool:
    """Return True if the clip is acceptable, False if it should be retried."""
    # scene_description is unused by this heuristic (no content check
    # possible without a real vision model yet) but kept in the
    # signature — reviewer_node() calls this uniformly, and a future
    # real judge will need it.
    del scene_description

    if not os.path.exists(clip_path):
        return False

    return os.path.getsize(clip_path) >= MIN_CLIP_SIZE_BYTES
