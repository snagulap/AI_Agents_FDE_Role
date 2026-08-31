# Debugging Log

Real issues hit while scaffolding this project and its CI pipeline — what broke, why, and what actually fixed it. Kept as a record and as interview material.

A styled version of this same content is published at: https://claude.ai/code/artifact/34256749-0e1c-492b-97ca-78e4cbf511dd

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
