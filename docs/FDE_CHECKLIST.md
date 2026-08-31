# FDE Checklist

Generalized Forward Deployed Engineer requirements, split into what's already done and what's still open — cross-checked against this repo. Extended with a set of skills beyond the baseline requirements that create real separation from other candidates.

A styled version of the Done/To-Do lists is published at: https://claude.ai/code/artifact/44e6e2f3-2047-4e46-a716-165324cc6d33

> **One thing that doesn't generalize:** German C1+ and DACH on-site travel were specific to the accilium posting this list was built from, not universal across FDE roles. Re-check language and travel requirements per posting rather than assuming they carry over.

---

## Already done

**Portfolio & proof**
- Public repo with real commit history (`AI_Agents_FDE_Role`) — initialized, committed, pushed, iterated on with actual fix commits
- Live, green CI/CD pipeline — lint job gating a test job, running on every push
- Architecture doc that explains reasoning, not just structure (`ARCHITECTURE.md`)
- A documented, verified debugging story — the exit-code-5 saga: wrong fix, root cause found, fix verified locally before re-shipping

**Engineering practice**
- Dependency hygiene — `requirements.txt` vs `requirements-dev.txt` split, environment parity understood after the ruff incident
- Linting/formatting standard in place — ruff + `pyproject.toml`, enforced in CI

**Consulting & process**
- Scoped an ambiguous brief yourself — "build a video creator agent" → a concrete, staged architecture, with no spec handed to you

## Still to do

**Agentic AI**
- Hands-on agent-harness design — LangGraph state graph, node-per-file structure, shared state contract (`VideoState`)
- Working grasp of the Thought → Action → Observation loop, mapped onto a real pipeline's retry/review step, not just definitionally

**Portfolio & proof**
- [ ] At least one node with real, running code — `planner.py`, end to end, producing a real scene list from a real topic. **Highest priority on this whole list.**
- [ ] A rehearsed two-minute walkthrough — explain the project to a non-technical listener without losing them

**Agentic AI**
- [ ] An MCP server, built once — zero exposure so far; one tool, one server, is enough
- [ ] Agent Skills, studied and authored directly — used implicitly every session, never built one on purpose
- [ ] Deliberate context-engineering practice — beyond the one small example in `VideoState`

**Analytical AI**
- [ ] One classical ML / data-science project — the single stack category with nothing behind it

**Consulting & soft skills**
- [ ] Live presentation/facilitation practice — explaining a trade-off out loud, under questioning

**Market-specific — check per role**
- [ ] Confirm language and travel requirements per posting, not assumed from one

---

## Skills that create separation

Everything above gets you *qualified*. These are less commonly asked for outright, but disproportionately move the needle in an actual FDE loop, because almost no junior candidate has them — and this specific posting's "deep understanding of how model behavior affects enterprise outcomes" line is really asking for several of these implicitly.

### 1. Building evals, not just agents
Almost every candidate can demo an agent working once, on a happy path. Very few can show *how they know it works reliably* — a small eval set (a list of inputs with expected properties in the output) that runs automatically and reports a pass rate. This is the single most concrete way to answer "how do you know your agent is any good?" with evidence instead of a vibe.
**Start with:** 5–10 example topics for your planner, an assertion per one (right number of scenes, valid JSON, on-topic), run as a script.

### 2. Building and demoing live, on the spot
The actual differentiator behind the "forward deployed" half of the title. Anyone can ship code written alone over weeks. Being able to open the editor in front of a client, make a real change, and show it working in minutes is a distinct, practiced skill — and it's what the job actually is day to day.
**Start with:** pick one small feature and practice building it start-to-finish while narrating out loud, timed, before you ever have to do it live.

### 3. Cost and latency reasoning for production AI
Enterprise clients care about unit economics, not just capability. Being able to say "this call costs ~$X per 1,000 requests, here's the cheaper model/shorter-context version that gets 90% of the quality" is a business-technical skill most engineers never develop, because side projects don't force you to.
**Start with:** for one node in this pipeline, estimate token cost per run at your target model, then find one change that cuts it without breaking correctness.

### 4. Agent observability / tracing
Local debugging (what this project has done so far) doesn't scale to a deployed system you can't step through live. Knowing a tracing tool (LangSmith, Langfuse, or plain OpenTelemetry) well enough to diagnose *why* a specific production run went wrong from its trace alone is a distinctly more senior skill than reproducing bugs locally.
**Start with:** wire one of these into the graph once it's running, then deliberately break something and practice diagnosing it from the trace instead of the code.

### 5. Enterprise security/compliance basics for AI
accilium's clients are automotive, energy, infrastructure — regulated industries. Baseline fluency in PII handling, prompt-injection awareness, and audit logging for AI systems is rarely asked for explicitly in a posting, but its absence is exactly the kind of gap that fails a client's security review after you've already been staffed.
**Start with:** read up on prompt injection specifically (it's the most agent-relevant one) and be able to describe one concrete mitigation you'd add to a tool-calling agent.

### 6. Writing the business case, not just the code
The best technical solution loses to a worse one with a clearer one-page pitch, constantly, in consulting. Being able to translate "I built an agent that does X" into "this saves the client N hours/week, here's the rollout plan" is a distinct writing skill from documentation.
**Start with:** write one page for `video-agent` as if pitching it to a non-technical client stakeholder — problem, solution, cost, timeline, risk.

---

*Compiled from the FDE Checklist and Readiness Tracker artifacts, extended with skills chosen for hire-ability leverage rather than baseline requirement coverage.*
