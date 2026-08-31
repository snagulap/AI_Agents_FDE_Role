"""
Tests planner_node's logic in isolation — no real model call, no graph.

call_llm() is mocked so this runs instantly and deterministically in CI,
which has no Ollama server available. See docs/ARCHITECTURE.md's Testing
& CI section for the mock-vs-integration split this follows.
"""

from src.nodes.planner import planner_node


def test_planner_node_parses_scenes(monkeypatch):
    fake_reply = '[{"scene": 1, "description": "intro", "duration": 15}]'
    # Patched where it's *used* (src.nodes.planner), not where it's defined
    # (src.llm) — planner.py's `from src.llm import call_llm` created its
    # own local reference, which is the one that needs replacing.
    monkeypatch.setattr("src.nodes.planner.call_llm", lambda prompt: fake_reply)

    state = {"topic": "how coffee is made", "description": "", "duration": 15}
    result = planner_node(state)

    assert "scenes" in result
    assert result["scenes"] == [{"scene": 1, "description": "intro", "duration": 15}]
