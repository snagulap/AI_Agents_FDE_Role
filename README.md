# AI_Agents_FDE_Role

A text-to-video creation agent, built as a LangGraph pipeline: **Plan → Generate → Review → Narrate → Assemble**.
Built incrementally, one node at a time, with CI enforcing style and tests on every push.
See `docs/ARCHITECTURE.md` for what each file does and how the pieces connect.

## Status

All node files are empty scaffolding — nothing is implemented yet.

- [ ] Step 1 — Planner node (topic → scene list) — `src/nodes/planner.py`
- [ ] Step 2 — Generator node (scene → video clip)
- [ ] Step 3 — Reviewer node (does the clip match the scene? retry if not)
- [ ] Step 4 — Narrator node (optional TTS voiceover)
- [ ] Step 5 — Assembler node (stitch everything into one file)

## Setup

1. Install [Ollama](https://ollama.com) and pull the local model:
   ```
   ollama pull qwen2.5:7b-instruct
   ```
2. Create a virtual environment and install dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements-dev.txt
   ```
   (`requirements-dev.txt` pulls in `requirements.txt` plus `ruff` for linting — use the dev file unless you're deploying, not developing.)
3. Run it:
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

No paid APIs, runs on CPU-only hardware. See `docs/ARCHITECTURE.md` for the reasoning behind each choice.
