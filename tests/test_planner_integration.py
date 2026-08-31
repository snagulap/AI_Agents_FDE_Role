"""
Integration test for planner_node — calls the REAL local model, no
mocking at all. This is the tier docs/ARCHITECTURE.md described from the
start and never had a test for until now.

Not run in CI (see ci.yml's `-m "not local_only"`) — there's no Ollama
server on a GitHub-hosted runner. Run manually:
    pytest -m local_only -v
Expect this to take a while: CPU-only inference for a real generation,
not a mocked instant return.
"""

import pytest

from src.nodes.planner import planner_node


@pytest.mark.local_only
def test_planner_node_produces_three_valid_scenes_from_the_real_model():
    state = {
        "topic": "how a rainbow forms",
        "description": "a short, simple explanation for kids",
        "duration": 15.0,
    }

    result = planner_node(state)

    assert len(result["scenes"]) == 3
    for scene in result["scenes"]:
        assert isinstance(scene["scene"], int)
        assert isinstance(scene["description"], str) and scene["description"]
        assert isinstance(scene["duration"], (int, float))
