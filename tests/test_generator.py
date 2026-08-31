"""
Tests generator_node's logic in isolation — no real file I/O, no graph.

generate_clip() is mocked so this verifies generator_node calls it
correctly and assembles state["clips"] in order, independent of whatever
video_provider actually does underneath (a stub today, a real API later).
"""

from src.nodes.generator import generator_node


def test_generator_node_builds_clips_in_order(monkeypatch):
    calls = []

    def fake_generate_clip(prompt, duration, scene_number, run_id):
        calls.append((prompt, duration, scene_number, run_id))
        return f"output/{run_id}/clip_{scene_number}.txt"

    # Same rule as the planner test: patch where it's used
    # (src.nodes.generator), not where it's defined (src.video_provider).
    monkeypatch.setattr("src.nodes.generator.generate_clip", fake_generate_clip)

    state = {
        "run_id": "abc123",
        "scenes": [
            {"scene": 1, "description": "intro", "duration": 10},
            {"scene": 2, "description": "middle", "duration": 10},
        ],
    }
    result = generator_node(state)

    assert result["clips"] == ["output/abc123/clip_1.txt", "output/abc123/clip_2.txt"]
    assert calls == [("intro", 10, 1, "abc123"), ("middle", 10, 2, "abc123")]


def test_generator_node_only_regenerates_failed_scenes_on_retry(monkeypatch):
    calls = []

    def fake_generate_clip(prompt, duration, scene_number, run_id):
        calls.append(scene_number)
        return f"output/{run_id}/clip_{scene_number}_v2.txt"

    monkeypatch.setattr("src.nodes.generator.generate_clip", fake_generate_clip)

    # Simulates state after a reviewer pass: scene 1 passed, scene 2 didn't.
    state = {
        "run_id": "abc123",
        "scenes": [
            {"scene": 1, "description": "intro", "duration": 10},
            {"scene": 2, "description": "middle", "duration": 10},
        ],
        "clips": ["output/abc123/clip_1.txt", "output/abc123/clip_2.txt"],
        "review_notes": [
            {"scene": 1, "passed": True},
            {"scene": 2, "passed": False},
        ],
    }
    result = generator_node(state)

    # Only scene 2 got regenerated — scene 1's original clip is untouched.
    assert calls == [2]
    assert result["clips"] == ["output/abc123/clip_1.txt", "output/abc123/clip_2_v2.txt"]
