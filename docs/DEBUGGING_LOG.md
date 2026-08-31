# Debugging Log

Real issues hit while scaffolding this project, its CI pipeline, and getting the planner running against a real local model — what broke, why, and what actually fixed it. Kept as a record and as interview material.

A styled version of issues 01–04 is published at: https://claude.ai/code/artifact/34256749-0e1c-492b-97ca-78e4cbf511dd — issues 05–13 below are newer and only live in this file for now.

---

## 01 — Stale Git credentials blocking a repo clone
**Category:** Authentication & Credentials

**Problem:** `git clone` on a private GitHub repo failed immediately:
`Invalid username or token. Password authentication is not supported for Git operations.`

**Root cause:** Git Credential Manager was installed and configured correctly, but had a stale/invalid cached credential for `github.com` and tried reusing it instead of prompting fresh. GitHub also no longer accepts plain password auth for git operations at all — the visible half of the error.

**Fix:** Commands to clear the cached credential (`cmdkey /list`, `git credential-manager github logout`) were both blocked by the environment's own permission system — broad credential inspection/mutation is restricted from automation, correctly. Handed back as manual steps instead: clear the entry in Windows Credential Manager, or clone once using a scoped Personal Access Token.

**Interview angle:** The instructive part isn't the fix — it's stopping when a tool refuses a credential operation instead of routing around it. Auth boundaries exist on purpose.

---

## 02 — `ruff` "not recognized" in PowerShell
**Category:** Environment & Tooling

**Problem:** `ruff check .` failed with `CommandNotFoundException`.

**Root cause:** Not a PATH problem — `ruff` was never installed. No virtual environment existed yet, and `requirements-dev.txt` had never been run locally, even though CI installs it on every job.

**Fix:**
```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```
Verified with `python -m ruff --version` — that form works regardless of whether the venv's `Scripts` folder is on PATH, useful for confirming the install succeeded independent of the PATH/activation question.

**Interview angle:** "Works in CI but not locally" is almost always an environment-parity gap — run the exact install step CI runs, locally, rather than debug the symptom in isolation.

---

## 03 — CI red on an empty test suite — twice
**Category:** CI/CD Pipeline Design

**Problem:** The `test` job failed on every push with `collected 0 items` / `exit code 5`, even though nothing was actually broken — `tests/` was still empty by design.

**Root cause:** Pytest's own convention: exit code 5 means "zero tests collected," distinct from a test failing. GitHub Actions fails a step on any non-zero exit, with no built-in distinction.

**Attempt 1 — looked right, wasn't:**
```bash
pytest -v
code=$?
if [ $code -ne 0 ] && [ $code -ne 5 ]; then exit $code; fi
```
Pushed, checked the log — identical failure. GitHub Actions runs `run:` blocks under `bash -e`: the script aborts *immediately* when `pytest -v` returns non-zero. `code=$?` on the next line never executes.

**Attempt 2 — verified before pushing:**
```bash
pytest -v || code=$?
code=${code:-0}
if [ "$code" -ne 0 ] && [ "$code" -ne 5 ]; then exit "$code"; fi
```
A failure inside an `||` clause is exactly what `-e` does *not* treat as fatal. Tested standalone first — a two-line local script under `bash -e`, one fake function returning 5 (should pass), one returning 1 (should still fail) — both behaved correctly before this went near GitHub again.

**Interview angle:** The gap between "a fix that reads correctly" and "a fix that's verified." Attempt 1 was reasonable shell code that ran inside a shell mode making it unreachable. Attempt 2 only shipped after reproducing both paths locally.

---

## 04 — Malformed SVG tag caught before publishing
**Category:** Code Review & Self-QA

**Problem:** A hand-authored inline SVG diagram had one shape close incorrectly: `<circle ...></></circle>` — a stray empty closing tag left in from an edit.

**Root cause:** Manual authoring error in hand-written markup, no linter in the loop for that file.

**Fix:** Caught on a self-review pass before publishing — corrected to a clean self-closing `<circle ... />`, confirmed surrounding markup was well-formed, then shipped.

**Interview angle:** Same instinct as issue 03's second attempt, applied somewhere smaller: read your own output before it ships, don't assume it's right because it was just written.

---

## 05 — Accidental paste corrupted the live prompt template
**Category:** Code Review & Self-QA

**Problem:** `PROMPT_TEMPLATE` in `planner.py` had a large block of chat explanation text pasted directly inside the string, wrapped in `'''...'''`, sitting in the middle of what should have been a clean prompt.

**Root cause:** Copy-paste accident — explanatory prose from the walkthrough ended up inside the code file instead of staying outside it.

**Fix:** Caught by reading the full file before making further edits, rather than trusting the diff summary alone. The pasted block was doubly wrong: semantically, the model would have received a paragraph about Python string formatting instead of a clean prompt; technically, the pasted text contained bare `{ }` characters that `.format()` would try to parse as substitution placeholders — likely raising a `KeyError`/`ValueError` the next time the node ran, before the model was ever even called. Restored to the clean template.

**Interview angle:** A second, higher-stakes instance of issue 04's lesson. That one was a cosmetic diagram bug; this one would have caused a real runtime crash on the very next run. Reading your own file before trusting it isn't a one-time habit — it's the thing that catches both the small mistake and the expensive one.

---

## 06 — JSONDecodeError with zero visibility into what the model actually said
**Category:** Model Reliability

**Problem:** The first live run against the real model crashed inside `planner_node`: `json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)`.

**Root cause:** `json.loads(reply)` was called with no error handling and no logging of `reply` itself. Local 7B instruct models are noticeably less reliable than large hosted ones at following a strict "return ONLY JSON" instruction — likely culprits are a markdown code fence around the JSON or a sentence before it — but there was no way to know which, because the failure gave no insight into what the model had actually returned.

**Fix:** Wrapped the parse in `try/except json.JSONDecodeError`, re-raising as a `ValueError` that includes the raw reply via `repr()` (`f"...{reply!r}"`), chained with `from e` to preserve the original traceback. This doesn't fix the model's unreliability yet — it makes the *next* failure diagnosable instead of opaque, which has to come before deciding on a real fix.

**Interview angle:** "Fix the failure to reveal information, before fixing the failure itself." You cannot reliably fix a problem you cannot see — this is the same instinct behind building an eval harness (see `FDE_CHECKLIST.md`'s "skills that create separation"), applied at the smallest possible scale: one crash, one better error message.

---

## 07 — Generation ran for 16+ minutes with no ceiling
**Category:** Model Reliability

**Problem:** A live run appeared to hang — no output for many minutes after the model call started.

**Root cause:** Verified before concluding anything, not assumed: the Ollama server log confirmed the model had genuinely loaded (`llama runner started in 10.00 seconds`), and `Get-Process` showed the Ollama process's CPU time climbing continuously across repeated checks (227s → 713s → 992s → 1318s) with memory usage matching the loaded model's size. That confirmed it wasn't frozen — it was actively generating, just with nothing telling it when to stop. `call_llm()` had no `num_predict` (max output token) setting at all.

**Fix:** Added `MAX_OUTPUT_TOKENS = 500` as a named constant and passed it via `options={"num_predict": MAX_OUTPUT_TOKENS}` in the `chat()` call — a hard ceiling on generated tokens regardless of what the model is doing.

**Interview angle:** The diagnostic method matters more than the fix here. "Is it stuck or just slow" was answered with process/log evidence, not a guess — the difference between a confident answer and reassurance. The fix itself is a standard production-AI pattern worth stating plainly in an interview: never call a model without a hard output bound, because "it usually stops on its own" is not a guarantee.

---

## 08 — ModuleNotFoundError: No module named 'langgraph' — twice
**Category:** Environment & Tooling

**Problem:** Running `python -m src.main` in a freshly opened PowerShell window failed immediately at the first import in `graph.py`: `ModuleNotFoundError: No module named 'langgraph'`.

**Root cause:** Confirmed `langgraph` genuinely was installed in `.venv` first (`.venv\Scripts\python.exe -c "import langgraph"` succeeded, and `pip list` showed it) — so this wasn't a missing-dependency problem, it was a wrong-Python problem: the terminal session was never actually running `.venv`'s Python.

**Attempt 1 — looked right, wasn't:**
```powershell
.venv\Scripts\activate
```
Suggested first, since it's the command most tutorials show. Ran with no visible error — but the failure repeated identically afterward. The actual issue: `.venv\Scripts\activate` (no extension) is ambiguous, and PowerShell's default extension resolution finds `activate.bat`, not the PowerShell-specific script. **Running a `.bat` file from PowerShell spawns a child `cmd.exe` process to execute it** — `activate.bat` sets `PATH`/`VIRTUAL_ENV` inside that child process, which then exits, taking those changes with it. The parent PowerShell session was never touched. No error, looked like it worked, silently did nothing.

**Attempt 2 — the PowerShell-specific script, explicitly:**
```powershell
.venv\Scripts\Activate.ps1
```
`.venv\Scripts\` contains three separate activation scripts — `activate` (POSIX shells), `activate.bat` (cmd.exe), `Activate.ps1` (PowerShell) — and only the exact matching one actually modifies the *current* shell's environment. The prompt visibly changing to show `(.venv)` is the real confirmation it worked, not just the absence of an error.

**Interview angle:** A second real example of "a fix that ran without error" not being the same as "a fix that worked" — same shape as issue 03's two attempts, different mechanism entirely (child-process environment isolation instead of `bash -e`). Worth stating the general pattern out loud in an interview: a command succeeding is not evidence it did what you think it did — check the actual effect (the `(.venv)` prompt prefix, in this case), not just the absence of an error.

---

## 09 — Proactive audit: two findings that hadn't broken anything yet
**Category:** Model Reliability

**Problem:** Not a crash — a deliberate full read-through of every source, test, and config file looking for problems before they caused one. Two connected findings, plus one gap in test coverage:

- `PROMPT_TEMPLATE` had quietly lost its scene-count constraint. The original design said *"exactly 3 short scenes"*; an edit while adding `description`/`duration` (issue 05's neighborhood) left it as just *"short scenes"* — no count at all.
- That interacts badly with issue 07's fix: an unconstrained scene count means the model could produce far more scenes than expected, making it *more* likely to hit the `MAX_OUTPUT_TOKENS` ceiling mid-JSON — producing the exact same `JSONDecodeError` as issue 06, but from truncation instead of formatting.
- Issue 06's fix (the `try/except` → readable `ValueError`) had zero test coverage — `test_planner_node_parses_scenes` only exercised the happy path, so nothing actually verified the error-handling code ever ran correctly.

**Root cause:** A prompt edit made for one reason (adding new fields) silently undid an unrelated constraint (scene count) — the two weren't connected in anyone's head at edit time, only visible on a deliberate re-read. The missing test was a straightforward gap: a fix was written and never followed by a test for the case it was fixing.

**Fix:** Restored the explicit `"exactly 3"` scene count in the prompt (fixes both the unpredictability and reduces truncation risk against the token cap). Added `test_planner_node_raises_readable_error_on_bad_json`, mocking a markdown-fenced reply (the exact shape issue 06 hit) and asserting `planner_node` raises `ValueError` with a matching message via `pytest.raises(ValueError, match=...)`.

**Interview angle:** Two lessons in one. First: a change made for reason A can silently break constraint B if nobody re-reads the surrounding code — worth explicitly checking "what else does this line do" when editing, not just "does this line do what I intended." Second: writing a fix for a crash and writing a *test* for that crash are two different steps — the first stops the immediate bleeding, the second is what stops it from regressing silently. Doing both, and knowing they're not the same thing, is the actual signal here.

---

## 10 — Concurrent runs silently overwrote each other's output files
**Category:** Concurrency & Data Integrity

**Problem:** A background live-run test and a manually-run terminal session ended up targeting the exact same `output/` directory with the exact same fixed filenames (`clip_1.txt`, `narration_1.mp3`, `manifest.txt`, ...). If both had reached the write stage, whichever finished last would have silently clobbered the other's files — no error, no warning, just quietly wrong data.

**Root cause:** `video_provider.py`, `narration_provider.py`, and `assembler.py` all wrote to a single shared `OUTPUT_DIR = "output"` with filenames based only on scene number, never on which *run* produced them. This isn't only a concurrency problem — running `python -m src.main` twice in a row, sequentially, with no overlap at all, already overwrites the first run's output. Concurrency just made an existing bug visible faster.

**Fix:** Caught before any actual overwrite happened — noticed the collision risk while investigating a background task, and killed the redundant background run (`TaskStop`) to protect the terminal run's output before it could be clobbered. Then fixed the real cause: added `run_id` to `VideoState`, generated once per run in `main.py` (`uuid.uuid4().hex[:8]`), threaded through every provider (`generate_clip`, `generate_narration`) and the assembler, so every run now writes to its own `output/<run_id>/` subfolder. Two runs — sequential or concurrent — can no longer collide.

**Interview angle:** The bug that matters here isn't "two things ran at once" — it's that **the code had no concept of "a run" at all**, only "a scene number." Concurrency didn't create the bug, it just made an existing design gap (no isolation between invocations) fail loudly enough to notice. Worth naming that distinction directly in an interview: reproducing a bug under load doesn't mean the bug is *about* load.

---

## 11 — A recurring pattern: new state keys kept not making it into main.py's output
**Category:** Code Review & Self-QA

**Problem:** Three separate times, a new node was added that filled a new `state` key — `state["clips"]` (Step 2), `state["narration"]` (Step 4), `state["output_path"]` (Step 5) — and `main.py` wasn't updated to print it, each time only noticed after the fact (once during the session's own audit, twice from you running it live and asking where something was).

**Root cause:** Adding a node and updating `main.py`'s output were treated as two separate steps in practice, even though they should happen together — nothing enforced the connection, so it kept getting missed under the momentum of building the next piece.

**Fix:** Fixed reactively each time it was noticed. No structural fix applied yet — a genuinely better fix would be printing `state` generically (e.g. iterating its keys) rather than naming each one explicitly in `main.py`, which would make this whole category of miss structurally impossible instead of relying on remembering. Not done here on purpose: explicit per-key printing is easier to read as sample output, and the project is still small enough that the tradeoff hasn't been worth making yet.

**Interview angle:** The individual misses aren't the interesting part — the *pattern* is. Noticing "this is the third time the same kind of thing has gone wrong" and naming it explicitly, rather than just fixing instance three and moving on, is a different and more valuable skill than debugging any single instance. It's also the moment to ask whether the fix should be structural (generic printing) rather than another one-off patch — logged here as a conscious choice not to do that yet, not an oversight.

---

## 12 — Finding a free, working text-to-video backend took four tries
**Category:** Model Reliability

**Problem:** Wanted real video generation without a paid API. The theoretical answer ("free Hugging Face Spaces with GPU access exist") turned out to need real verification, not just a search result, before it meant anything.

**What was actually tried, in order:**
1. `DeepRat/LTX-Video-ZeroGPU-Optimized` — connected fine (`gradio_client.view_api()` worked), but the generation call itself failed with an internal `AppError` on the Space's side. Retried with the Space's own default parameters instead of custom ones, to rule out a parameter mismatch — failed identically both times. The Space itself was broken, not a usage error.
2. `Lightricks/LTX-Video-Playground` — inaccessible outright: `401 Unauthorized` / `RepositoryNotFoundError`. Either gated or the search result pointing to it was stale.
3. `zai-org/CogVideoX-5B-Space` — connected and has a real `/generate` endpoint, but it requires an input image *and* video as required parameters — this specific Space isn't wired for pure text-to-video, despite the underlying model supporting it.
4. `hugging-apps/minimax-h3-flashgen-4step` — connected, `image_path`/`last_image_path` genuinely optional, real generation call succeeded: a 724KB, valid MP4 file in ~73 seconds. This is the one that got wired in.

**Root cause:** No root cause in the usual sense — this is exactly what "free, no SLA" means in practice, not in theory. Two of four candidates simply didn't work; a third worked but for a different task than advertised. This wasn't bad luck, it's the expected shape of relying on community-hosted free infrastructure.

**Fix:** `video_provider.py` now calls Space #4's real `/generate` endpoint. Because failures #1–3 were directly observed, not hypothetical, `generate_clip()` was written to treat a Space failure as "generation failed" (no file written) rather than letting an exception crash the pipeline — `judge_clip()`'s existence check then correctly fails it, and the retry loop already built for bad output (issue 09/reviewer.py) handles a failed generation the same way, with no second error-handling path needed. `clip_judge.py` also had to change: its old heuristic read clip files as UTF-8 text (fine for the old placeholder stub) and would have crashed trying to read a real binary MP4 the same way — replaced with a file-size check.

**Interview angle:** The real lesson is upstream of any of the code: **"free" and "reliable" are different axes**, and treating a search result ("Spaces exist for this") as equivalent to a verified fact ("this Space works right now") is exactly the mistake `edge-tts`'s verification step earlier was built to avoid — here it just took four attempts instead of one to find something that actually verified. The resilience built into `generate_clip()` afterward wasn't speculative engineering; it was a direct, evidence-based response to failures already witnessed in this same session, which is a much stronger thing to say in an interview than "I added error handling because it's good practice."

---

## 13 — The resilience from issue 12 got proven for real, immediately
**Category:** Model Reliability

**Problem:** The very first full live run after wiring in real video generation produced 0/3 passing clips — every generation call failed with `You have exceeded your ZeroGPU runs limit. Authenticate with a Hugging Face token for more quota.`

**Root cause:** Straightforward — the verification process in issue 12 (testing four different Spaces, several generation attempts against the one that worked) had already spent most of the free anonymous quota before the first "real" pipeline run even started. Anonymous access to a shared free GPU pool has a genuinely small quota; this was always going to happen soon, verification just made it happen immediately.

**Fix:** Confirmed the pipeline's actual behavior matched what issue 12 was built for, not just theorized: checked `output/<run_id>/` directly and found zero clip files (every attempt genuinely failed, no file written, exactly as designed), real narration files present regardless (independent of the video failure), and a manifest written referencing clip paths that don't exist — the run finished cleanly instead of crashing, with `MAX_REVIEW_ATTEMPTS` visibly capping each scene at exactly 3 attempts before moving on. Then addressed the actual quota limit: `_get_client()` now reads `HF_TOKEN` from the environment (falling back to anonymous access if unset, so nothing breaks for a run without one) — a free Hugging Face account and read token raise the quota substantially above anonymous access.

**Interview angle:** This is the rare case where a "failure" is actually the best possible outcome for a design decision — the exact failure mode issue 12's resilience work was built for showed up for real, on the first live run, and the system did precisely what it was supposed to: no crash, an honest `0/3 passed` report, a clean finish. Being able to say "I built this defensively, and here's the run where it actually mattered" is a fundamentally stronger claim than "I built this defensively, in case."
