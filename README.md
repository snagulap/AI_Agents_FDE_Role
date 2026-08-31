# AI_Agents_FDE_Role

A text-to-video creation agent, built as a LangGraph pipeline: **Plan → Generate → Review → Narrate → Assemble**.
All five stages are wired and working end-to-end, generating **real video** via a free Hugging Face Space. Built incrementally, one node at a time, with CI enforcing style and tests on every push.
See `docs/ARCHITECTURE.md` for what each file does and how the pieces connect.

## Status

- [x] Step 1 — Planner node (topic/description/duration → scene list) — `src/nodes/planner.py`, unit-tested with a mocked model call **and confirmed working end-to-end against the real local model**
- [x] Step 2 — Generator node (scene → clip) — `src/nodes/generator.py`, **real backend**: a free Hugging Face Space (`hugging-apps/minimax-h3-flashgen-4step`), found after three other free candidates failed or turned out unsuited (see `docs/DEBUGGING_LOG.md` issue 12)
- [x] Step 3 — Reviewer node (does the clip match the scene? retry if not) — `src/nodes/reviewer.py`, the first node that makes this an actual loop (conditional edge back to the generator), capped at `MAX_REVIEW_ATTEMPTS = 3` so a bad judge/generator can't retry forever
- [x] Step 4 — Narrator node (voiceover per scene) — `src/nodes/narrator.py`, real backend (`edge-tts`, free, no API key) — verified working in this environment before being wired in
- [x] Step 5 — Assembler node (stitch everything into one file) — `src/nodes/assembler.py`, currently a **stub manifest** — now that clips are real video, this is the one clearly unfinished piece

## Next steps

1. **Swap the assembler's manifest for real `moviepy` stitching** — clips and narration are both real now, so this is the actual remaining gap to a finished video file. Only touches `assembler.py`.
2. **Build a real vision-model judge** — `clip_judge.py` currently only checks file size, not whether a clip's *content* actually matches its scene. The honest next step in review quality.
3. ~~Swap the stub video backend for a real one~~ — done; see Step 2 above. Free, not paid — took four attempts to find a working Space (`docs/DEBUGGING_LOG.md` issue 12), and `generate_clip()` treats a Space failure as "retry this clip," not a crash, since real flakiness was directly observed while building it.
4. ~~Regenerate only failed clips, not all of them, on a review retry~~ — done; `generator_node` now checks `review_notes` and only regenerates scenes that actually failed.
5. ~~Write the integration test tier~~ — done; `tests/test_planner_integration.py`, marked `@pytest.mark.local_only`, excluded from CI via `pytest -m "not local_only"`. Run it yourself with `pytest -m local_only -v`.
6. ~~Isolate each run's output files~~ — done; found while verifying the above (see `docs/DEBUGGING_LOG.md` issue 10). Every run now writes to its own `output/<run_id>/` subfolder instead of a shared one with fixed filenames.

## Setup

1. Install [Ollama](https://ollama.com) and pull the local model:
   ```
   ollama pull qwen2.5:7b-instruct
   ```
2. Create a virtual environment and install dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   ```
   In PowerShell, use `Activate.ps1` specifically — plain `.venv\Scripts\activate` resolves to `activate.bat`, which runs in a child `cmd.exe` process and silently fails to activate your actual shell (see `docs/DEBUGGING_LOG.md` issue 08). Watch for `(.venv)` appearing in your prompt as confirmation it worked.

   (`requirements-dev.txt` pulls in `requirements.txt` plus `ruff` for linting — use the dev file unless you're deploying, not developing.)
3. *(Recommended)* Set a free Hugging Face token for a higher video-generation quota — anonymous access shares a small free pool and can run out mid-session (see `docs/DEBUGGING_LOG.md` issue 13). [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) → New token → role Read → Generate, then in your terminal:
   ```powershell
   $env:HF_TOKEN = "hf_xxxxxxxxxxxxxxxxxxxx"
   ```
   Works fine without this too, just with a lower quota.
4. Run it:
   ```
   python -m src.main
   ```

## Before you push

CI runs lint before tests — save yourself a red check by running the same commands locally first:
```
ruff check .
ruff format .
pytest
```

## Why this stack

No paid APIs, runs on CPU-only hardware. The planner is fully offline (local Ollama model); the generator and narrator need internet access to reach their free backends, but nothing here requires an API key or a bill. See `docs/ARCHITECTURE.md` for the reasoning behind each choice.
