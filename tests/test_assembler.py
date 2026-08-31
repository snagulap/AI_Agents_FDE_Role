"""
Tests assembler_node's logic in isolation — no graph.

assembler_node does real file I/O directly (there's no swappable
provider to mock here, unlike the other nodes), so OUTPUT_DIR is patched
to pytest's tmp_path fixture instead — real writes still happen, just
somewhere that gets cleaned up automatically and never touches the
project's actual output/ folder.
"""

from src.nodes.assembler import assembler_node


def test_assembler_node_writes_manifest_referencing_every_scene(tmp_path, monkeypatch):
    monkeypatch.setattr("src.nodes.assembler.OUTPUT_DIR", str(tmp_path))

    state = {
        "run_id": "abc123",
        "scenes": [
            {"scene": 1, "description": "intro", "duration": 10},
            {"scene": 2, "description": "outro", "duration": 10},
        ],
        "clips": ["output/clip_1.txt", "output/clip_2.txt"],
        "narration": ["output/narration_1.mp3", "output/narration_2.mp3"],
    }
    result = assembler_node(state)

    manifest_path = tmp_path / "abc123" / "manifest.txt"
    assert result["output_path"] == str(manifest_path)

    content = manifest_path.read_text(encoding="utf-8")
    assert "output/clip_1.txt" in content
    assert "output/narration_1.mp3" in content
    assert "output/clip_2.txt" in content
    assert "output/narration_2.mp3" in content
