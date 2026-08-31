"""
Tests reviewer_node and should_retry in isolation — no graph.

judge_clip() is mocked for reviewer_node, same discipline as every other
node test. should_retry() needs no mocking at all — it's a plain
state -> str function, which is exactly the point of keeping routing
logic separate from the node itself.
"""

from src.nodes.reviewer import MAX_REVIEW_ATTEMPTS, reviewer_node, should_retry


def test_reviewer_node_records_pass_fail_per_scene(monkeypatch):
    # Judge says scene 1's clip passes, scene 2's fails.
    monkeypatch.setattr(
        "src.nodes.reviewer.judge_clip",
        lambda clip_path, description: "clip_1" in clip_path,
    )

    state = {
        "scenes": [
            {"scene": 1, "description": "intro"},
            {"scene": 2, "description": "outro"},
        ],
        "clips": ["output/clip_1.txt", "output/clip_2.txt"],
    }
    result = reviewer_node(state)

    assert result["review_attempts"] == 1
    assert result["review_notes"] == [
        {"scene": 1, "passed": True},
        {"scene": 2, "passed": False},
    ]


def test_should_retry_when_a_clip_failed_and_budget_remains():
    state = {"review_notes": [{"scene": 1, "passed": False}], "review_attempts": 1}
    assert should_retry(state) == "retry"


def test_should_retry_returns_done_when_everything_passed():
    state = {"review_notes": [{"scene": 1, "passed": True}], "review_attempts": 1}
    assert should_retry(state) == "done"


def test_should_retry_stops_once_attempt_budget_is_exhausted():
    # The actual safety valve: even with a failing clip, no more retries
    # once the cap is hit — this is what makes the loop unable to run forever.
    state = {
        "review_notes": [{"scene": 1, "passed": False}],
        "review_attempts": MAX_REVIEW_ATTEMPTS,
    }
    assert should_retry(state) == "done"
