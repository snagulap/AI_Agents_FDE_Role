"""
The one place in the whole project that knows how narration audio gets
made. narrator_node() calls generate_narration() instead of talking to a
TTS backend directly — same swappable-provider pattern as llm.py and
video_provider.py.

Backend: edge-tts — free, no API key. Unlike everything else in this
pipeline, it needs internet access (it talks to Microsoft Edge's
read-aloud service). Verified working in this environment before being
wired in here, rather than assumed.
"""

import asyncio
import os

import edge_tts

OUTPUT_DIR = "output"
VOICE = "en-US-AriaNeural"


async def _synthesize(text: str, path: str) -> None:
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(path)


def generate_narration(text: str, scene_number: int, run_id: str) -> str:
    """Generate a voiceover audio file for one scene's text. Returns a file path."""
    run_dir = os.path.join(OUTPUT_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, f"narration_{scene_number}.mp3")

    # edge_tts is async-only; this node and everything calling it are
    # synchronous, so asyncio.run() bridges the two — starts an event
    # loop, runs _synthesize() to completion, returns a plain value.
    asyncio.run(_synthesize(text, path))

    return path
