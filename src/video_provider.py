"""
The one place in the whole project that knows how a video clip actually
gets made. generator.py calls generate_clip() instead of talking to a
backend directly — same swappable-provider pattern as llm.py.

REAL BACKEND: a free public Hugging Face Space (ZeroGPU), called via
gradio_client. Free, but with real reliability trade-offs a paid API
doesn't have — no SLA. Two other free Spaces were tried and found
broken/unsuitable before this one verified working with a real
generation call (see docs/DEBUGGING_LOG.md issue 12).

Because this is a best-effort free service, a failed Space call is
treated as "generation failed," not a crash: no file gets written, so
judge_clip() correctly marks the clip as failed via its existence check,
and the review/retry loop already built for bad output handles a failed
generation the exact same way — no second error-handling path needed.

Set the HF_TOKEN environment variable (a free Hugging Face account +
read token) before running for a higher ZeroGPU quota than anonymous
access gets — anonymous quota was directly observed running out
mid-session (see docs/DEBUGGING_LOG.md issue 13).
"""

import os
import shutil

from gradio_client import Client

OUTPUT_DIR = "output"
SPACE_ID = "hugging-apps/minimax-h3-flashgen-4step"

# Clamp requested scene duration into a range verified working (tested at
# 3s) rather than trusting the Space's full advertised slider range.
MIN_DURATION = 2.0
MAX_DURATION = 8.0

_client = None


def _get_client() -> Client:
    # Created once, reused — connecting to a Space has real overhead
    # (fetching its API schema), no reason to pay that cost per clip.
    #
    # hf_token=None (the default, when HF_TOKEN isn't set) means
    # anonymous access — works, but shares a much smaller free ZeroGPU
    # quota than an authenticated request gets. Directly observed running
    # out mid-session (see docs/DEBUGGING_LOG.md issue 13); setting
    # HF_TOKEN in the environment before running raises that quota.
    global _client
    if _client is None:
        _client = Client(SPACE_ID, hf_token=os.environ.get("HF_TOKEN"))
    return _client


def generate_clip(prompt: str, duration: float, scene_number: int, run_id: str) -> str:
    """Generate a real video clip via a free Hugging Face Space. Returns a file path.

    On failure, returns a path where no file actually exists rather than
    raising — see module docstring for why.
    """
    clamped_duration = max(MIN_DURATION, min(duration, MAX_DURATION))
    run_dir = os.path.join(OUTPUT_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, f"clip_{scene_number}.mp4")

    try:
        client = _get_client()
        temp_path, _info, _ = client.predict(
            prompt=prompt,
            image_path=None,
            last_image_path=None,
            canvas="960x544 · 16:9 fast",
            duration=clamped_duration,
            seed=42,
            enhance_prompt=False,
            api_name="/generate",
        )
        shutil.copy(temp_path, path)
    except Exception as e:  # noqa: BLE001 — intentional: any failure here
        # means "treat this clip as failed," not "crash the pipeline."
        print(f"[video_provider] generation failed for scene {scene_number}: {e}")

    return path
