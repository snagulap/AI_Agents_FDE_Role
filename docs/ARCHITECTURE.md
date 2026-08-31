# Architecture — file map

What lives in each file, what it's responsible for, and who calls it.
Read this top to bottom and you have the whole project without opening every file.

## Call graph (Step 1 built)

```
main.py
  └── graph.py : build_graph()
        └── nodes/planner.py : planner_node()
              ├── llm.py : call_llm()   → talks to local Ollama
              └── state.py : VideoState  (the shape it reads/writes)
```

This chain is real now — `main.py` through `planner.py` all have working
code behind them. Everything under `nodes/` past `planner.py` is still
empty; each remaining step grows this chain one node longer, and
`graph.py` is the only file that changes shape when a new node gets wired in.

## Files

| File | Responsible for | Called from | Calls |
|---|---|---|---|
| `src/main.py` | Entry point. Takes a topic, runs the graph, prints the result. | You (`python -m src.main`) | `src/graph.py` |
| `src/graph.py` | Wires nodes into a LangGraph `StateGraph`. The one file that shows the pipeline's overall shape. | `src/main.py` | `src/nodes/*.py` |
| `src/state.py` | Defines `VideoState` — the dict every node reads and writes. No logic, just shape. | Every node file, `src/graph.py` | nothing |
| `src/llm.py` | The only file that imports `ollama` directly. One function, `call_llm()`, wraps every model call. | `src/nodes/planner.py` (and every future LLM-calling node) | the local Ollama server |
| `src/nodes/planner.py` | **Step 1, built.** Turns `state["topic"]`/`description`/`duration` into `state["scenes"]` via one LLM call. | `src/graph.py` | `src/llm.py` |
| `src/nodes/generator.py` | **Step 2, empty.** Will turn each scene into a video clip, filling `state["clips"]`. | `src/graph.py` (once wired) | a video-generation provider (TBD) |
| `src/nodes/reviewer.py` | **Step 3, empty.** Will check each clip against its scene description; loops back to the generator on a bad match. | `src/graph.py` (once wired) | an independent judge (vision model or heuristic) — never the generator's own model |
| `src/nodes/narrator.py` | **Step 4, empty, optional.** Will generate a voiceover line per scene into `state["narration"]`. | `src/graph.py` (once wired) | a free/local TTS tool (planned: `edge-tts`) |
| `src/nodes/assembler.py` | **Step 5, empty.** Will be plain code (not agentic) — stitches clips + narration into one file via `state["output_path"]`. | `src/graph.py` (once wired) | `moviepy` / `ffmpeg` |
| `tests/test_planner.py` | **Built.** Calls `planner_node()` directly, no graph — mocks `call_llm()` so it runs without Ollama. | You (`pytest`), CI | `src/nodes/planner.py` |

## Why it's split this way

- **One file per node** so each pipeline stage can be read, tested, and changed without touching the others. `tests/test_planner.py` calling `planner_node()` directly (no graph needed) is the payoff of this.
- **`llm.py` is the only file that knows about Ollama.** Every node calls `call_llm()`, never the `ollama` package directly. Swapping the local model for a hosted API later, or using a different model for one node, is a change in this one file.
- **`state.py` has zero logic.** It exists purely so every file agrees on what keys are available at each point in the pipeline — check it before writing a new node.
- **`graph.py` has zero business logic.** It only wires nodes together, so you can see the pipeline's whole shape without reading a single node's implementation.
- **`assembler.py` is intentionally plain code, not an LLM node.** Stitching files together is a fixed sequence with no judgment call to make — see the interview-prep doc's "when not to use an agent" question.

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
Ollama server**, so any test that calls the real local model would fail
there even though it passes locally. `tests/test_planner.py` follows the
split this called for:

- **Unit tests** — mock `call_llm()` (see the test file for exactly how —
  patched where it's *used*, in `src.nodes.planner`, not where it's
  defined) and check the node's own logic: does it parse the JSON
  correctly, does it fill the right state key. This is what runs in CI on
  every push, and is why `ci.yml`'s test step is now a plain `pytest -v`
  — the exit-code-5 workaround from the debugging log is gone, because a
  real test now exists to collect.
- **Integration tests** — call the real local model. Not written yet;
  when they exist, mark them separately (e.g. `@pytest.mark.local_only`)
  and run them manually, not in CI.

This split — mock external dependencies for CI, keep a real end-to-end
test for local/manual runs — is standard practice and comes up directly
in FDE interviews (see the Debugging section of the interview-prep doc).

## Build order (why this order)

1. **Planner** (done) — no dependency on anything else; easiest to test alone.
2. **Generator** — needs the planner's scene list as input.
3. **Reviewer** — needs real clips to review; this is what turns the pipeline into a loop (a conditional edge back to the generator).
4. **Narrator** — independent of the review loop, can be built any time after the planner.
5. **Assembler** — needs clips (and optionally narration) to exist first; always last.
