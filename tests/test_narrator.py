"""
Tests narrator_node's logic in isolation — no real network call, no graph.

generate_narration() is mocked — same discipline as every other node
test, and doubly important here since the real implementation needs
internet access, which CI shouldn't depend on either.
"""

from src.nodes.narrator import narrator_node


def test_narrator_node_builds_narration_in_order(monkeypatch):
    calls = []

    def fake_generate_narration(text, scene_number, run_id):
        calls.append((text, scene_number, run_id))
        return f"output/{run_id}/narration_{scene_number}.mp3"

    monkeypatch.setattr("src.nodes.narrator.generate_narration", fake_generate_narration)

    state = {
        "run_id": "abc123",
        "scenes": [
            {"scene": 1, "description": "intro"},
            {"scene": 2, "description": "outro"},
        ],
    }
    result = narrator_node(state)

    assert result["narration"] == [
        "output/abc123/narration_1.mp3",
        "output/abc123/narration_2.mp3",
    ]
    assert calls == [("intro", 1, "abc123"), ("outro", 2, "abc123")]
