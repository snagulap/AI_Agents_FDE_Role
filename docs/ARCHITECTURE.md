# Architecture — file map

What lives in each file, what it's responsible for, and who calls it.
Read this top to bottom and you have the whole project without opening every file.

## Call graph (all five stages built)

```
main.py
  └── graph.py : build_graph()
        └── nodes/planner.py : planner_node()
        │     ├── llm.py : call_llm()   → talks to local Ollama
        │     └── state.py : VideoState  (the shape it reads/writes)
        └── nodes/generator.py : generator_node()
        │     └── video_provider.py : generate_clip()   → REAL, a free
        │                              Hugging Face Space (needs internet)
        └── nodes/reviewer.py : reviewer_node(), should_retry()
        │     └── clip_judge.py : judge_clip()   → heuristic (file size),
        │                          not a real vision-model check yet
        └── nodes/narrator.py : narrator_node()
        │     └── narration_provider.py : generate_narration()   → REAL,
        │                                  edge-tts (free, needs internet)
        └── nodes/assembler.py : assembler_node()   → STUB, writes a
                                   manifest, not a real stitched video

should_retry() is the loop: "retry" routes back to "generator" (which
now regenerates only the scenes that failed, not the whole batch),
"done" moves on to "narrator". Capped at MAX_REVIEW_ATTEMPTS so it can't
loop forever.
```

Every stage in the pipeline is wired and has real code behind it. Real
video generation is live: `video_provider.py` calls a free Hugging Face
Space, found after three other candidates failed or turned out unsuited
(see `docs/DEBUGGING_LOG.md` issue 12). What's still not fully real:
`assembler.py` (a manifest, not an actual stitched video-with-audio
file) and `clip_judge.py` (a file-size heuristic, not a real vision-model
check of whether a clip's *content* matches its scene). See "Next steps"
in `README.md` for what closes the remaining gaps.

## Files

| File | Responsible for | Called from | Calls |
|---|---|---|---|
| `src/main.py` | Entry point. Takes a topic, runs the graph, prints the result. | You (`python -m src.main`) | `src/graph.py` |
| `src/graph.py` | Wires nodes into a LangGraph `StateGraph`. The one file that shows the pipeline's overall shape. | `src/main.py` | `src/nodes/*.py` |
| `src/state.py` | Defines `VideoState` — the dict every node reads and writes. No logic, just shape. `run_id` (set once in `main.py`) flows through every provider so each run's files land in their own `output/<run_id>/` subfolder. | Every node file, `src/graph.py` | nothing |
| `src/llm.py` | The only file that imports `ollama` directly. One function, `call_llm()`, wraps every model call, with a hard `MAX_OUTPUT_TOKENS` ceiling. | `src/nodes/planner.py` (and every future LLM-calling node) | the local Ollama server |
| `src/video_provider.py` | The only file that knows how a clip actually gets made. One function, `generate_clip()` — **real backend**, a free public Hugging Face Space (`hugging-apps/minimax-h3-flashgen-4step`) called via `gradio_client`. A failed Space call returns a path where no file exists rather than raising, so the review loop handles it like any other bad clip. | `src/nodes/generator.py` | that Hugging Face Space |
| `src/clip_judge.py` | The only file that judges clip quality. One function, `judge_clip()` — a **file-size heuristic** (real clips are hundreds of KB+; anything tiny is a failed generation). Doesn't check content, since that needs a real vision model. | `src/nodes/reviewer.py` | nothing yet (a vision-model judge, to check content not just presence) |
| `src/narration_provider.py` | The only file that knows how narration audio gets made. One function, `generate_narration()` — **real backend**, `edge-tts`. The only node needing internet access. | `src/nodes/narrator.py` | Microsoft Edge's read-aloud service |
| `src/nodes/planner.py` | **Step 1, built.** Turns `state["topic"]`/`description`/`duration` into `state["scenes"]` via one LLM call. | `src/graph.py` | `src/llm.py` |
| `src/nodes/generator.py` | **Step 2, built (real backend).** Turns each scene into a real clip, filling `state["clips"]`. On retry, regenerates only scenes that failed review, not the whole batch. | `src/graph.py` | `src/video_provider.py` |
| `src/nodes/reviewer.py` | **Step 3, built.** Judges each clip, fills `state["review_notes"]`/`state["review_attempts"]`, and owns `should_retry()` — the routing function that makes this a loop. | `src/graph.py` | `src/clip_judge.py` |
| `src/nodes/narrator.py` | **Step 4, built (real backend).** Generates a voiceover file per scene into `state["narration"]`. | `src/graph.py` | `src/narration_provider.py` |
| `src/nodes/assembler.py` | **Step 5, built (stub output).** Plain code, not agentic — writes a manifest referencing every clip + narration file, into `state["output_path"]`. Now that clips are real video, this is the last piece not fully real. | `src/graph.py` | nothing yet (`moviepy`/`ffmpeg`) |
| `tests/test_planner.py` | **Built.** Calls `planner_node()` directly, no graph — mocks `call_llm()` so it runs without Ollama. | You (`pytest`), CI | `src/nodes/planner.py` |
| `tests/test_planner_integration.py` | **Built.** Calls the real model, no mocking — marked `@pytest.mark.local_only`, excluded from CI, run manually. | You (`pytest -m local_only`) | `src/nodes/planner.py` |
| `tests/test_generator.py` | **Built.** Calls `generator_node()` directly — mocks `generate_clip()`. Covers both the first-pass and retry-only-failed-scenes paths. | You (`pytest`), CI | `src/nodes/generator.py` |
| `tests/test_reviewer.py` | **Built.** Tests `reviewer_node()` (mocked judge) and `should_retry()` directly — the routing function needs no mocking at all, since it's a plain `state -> str` function. Explicitly tests the attempt-budget safety valve. | You (`pytest`), CI | `src/nodes/reviewer.py` |
| `tests/test_narrator.py` | **Built.** Calls `narrator_node()` directly — mocks `generate_narration()`, since the real one needs network access CI doesn't have either. | You (`pytest`), CI | `src/nodes/narrator.py` |
| `tests/test_assembler.py` | **Built.** Calls `assembler_node()` directly — no provider to mock (it does file I/O itself), so `OUTPUT_DIR` is patched to pytest's `tmp_path` instead. | You (`pytest`), CI | `src/nodes/assembler.py` |
| `tests/test_clip_judge.py` | **Built.** Tests the file-size heuristic directly against real files in `tmp_path` — no mocking needed, `judge_clip()` has no external dependency of its own. | You (`pytest`), CI | `src/clip_judge.py` |

## Why it's split this way

- **One file per node** so each pipeline stage can be read, tested, and changed without touching the others. `tests/test_planner.py` calling `planner_node()` directly (no graph needed) is the payoff of this.
- **`llm.py` is the only file that knows about Ollama.** Every node calls `call_llm()`, never the `ollama` package directly. Swapping the local model for a hosted API later, or using a different model for one node, is a change in this one file.
- **`state.py` has zero logic.** It exists purely so every file agrees on what keys are available at each point in the pipeline — check it before writing a new node.
- **`graph.py` has zero business logic.** It only wires nodes together, so you can see the pipeline's whole shape without reading a single node's implementation.
- **`assembler.py` is intentionally plain code, not an LLM node.** Stitching files together is a fixed sequence with no judgment call to make — see the interview-prep doc's "when not to use an agent" question.
- **Every run gets its own output subfolder** (`output/<run_id>/`), `run_id` generated once in `main.py` and threaded through every provider. Without this, two runs — even sequential ones, no concurrency needed — silently overwrite each other's clips/narration/manifest, since everything used fixed filenames in one shared folder (see `docs/DEBUGGING_LOG.md` issue 10).
- **A failed external call becomes "no file written," not a crash.** `video_provider.py` and (implicitly) `judge_clip()`'s existence check turn a broken free Space into the same "retry this clip" path already built for a merely bad clip — one failure-handling mechanism, not two.

## Testing & CI

`.github/workflows/ci.yml` runs two jobs on every push and pull request to
`main`, in clean GitHub-hosted runners — not on your machine:

1. **`lint`** — `ruff check` (style, unused imports, undefined names) and
   `ruff format --check` (formatting), installed from `requirements-dev.txt`.
   Runs first; catches cheap mistakes before anything else spins up.
2. **`test`** — `pytest`, gated behind `lint` passing (`needs: lint`), so a
   failing lint check saves a second runner from bothering to boot.

That's the actual mechanism behind "test automatically on every commit":
GitHub receives the push, spins up fresh environments, installs
dependencies, and runs checks there — not "it worked on my machine."

Rule config lives in `pyproject.toml` (`[tool.ruff]`), started deliberately
narrow (`E`, `F`, `W`, `I`) rather than every rule ruff offers — a
near-empty project fighting a maximally strict linter on commit one is
friction with no payoff. Widen it as the codebase actually grows.

Locally, before pushing: `pip install -r requirements-dev.txt`, then
`ruff check .` and `ruff format .` (the second one rewrites files; CI only
checks, never rewrites — formatting the repo is something you do and
commit, not something CI silently does for you).

One constraint that shapes how tests are written: **the CI runner has no
Ollama server, no guaranteed network access for the narrator's TTS
service, and no access to the Hugging Face Space video generation calls**,
so any test that calls a real external service would fail there even
though it passes locally. The project follows the split this called for:

- **Unit tests** — mock the external dependency (`call_llm()`,
  `generate_clip()`, `generate_narration()`) and check each node's own
  logic: does it parse
  correctly, does it fill the right state key, does it call the
  dependency with the right arguments. This is what runs in CI on every
  push, via `pytest -v -m "not local_only"` — the exit-code-5 workaround
  from the debugging log is gone, because real tests now exist to collect.
- **Integration tests** — call the real local model, no mocking. Exactly
  one exists so far: `tests/test_planner_integration.py`, marked
  `@pytest.mark.local_only` (registered in `pyproject.toml`), explicitly
  excluded from CI, run manually with `pytest -m local_only -v`. Expect
  it to take a while — real CPU-only inference, not a mocked instant return.

This split — mock external dependencies for CI, keep a real end-to-end
test for local/manual runs — is standard practice and comes up directly
in FDE interviews (see the Debugging section of the interview-prep doc).

## Build order (why this order)

1. **Planner** (done) — no dependency on anything else; easiest to test alone.
2. **Generator** (done, real backend) — needs the planner's scene list as input. Deliberately built against a free placeholder provider first, so the Reviewer/Assembler wiring could be proven out before spending anything — then genuinely swapped to a real free Hugging Face Space (four candidates tried, one worked; see `docs/DEBUGGING_LOG.md` issue 12), still without needing to change `generator.py` itself. On a review retry, only regenerates scenes that actually failed — not the whole batch.
3. **Reviewer** (done, stub judge) — needs real clips to review; this is what turns the pipeline into a loop (a conditional edge back to the generator), capped at `MAX_REVIEW_ATTEMPTS = 3` so a bad judge/generator can't retry forever — same lesson as `llm.py`'s `MAX_OUTPUT_TOKENS`, applied at the graph-loop level.
4. **Narrator** (done, real backend) — independent of the review loop; built with a real TTS backend (`edge-tts`) since, unlike video generation, free narration was actually achievable — verified working in this environment before being wired in, not assumed.
5. **Assembler** (done, stub output) — needed clips (and narration) to exist first, so it came last. Still writes a manifest rather than a real stitched file — now that clips are real video, this is the one clearly unfinished piece; the manifest already proves the ordering/wiring is correct, so swapping in real `moviepy` logic is a smaller, more isolated change than it would have been before.

**What's left, in priority order, is in `README.md`'s "Next steps"** — the
short version: swap `assembler.py`'s manifest for real `moviepy` stitching,
then build a real vision-model judge to replace `clip_judge.py`'s
file-size heuristic.
