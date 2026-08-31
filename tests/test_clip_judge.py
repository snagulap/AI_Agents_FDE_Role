"""
Tests judge_clip's heuristic directly — real file I/O against pytest's
tmp_path, no mocking needed since this function has no external
dependency of its own to mock.
"""

from src.clip_judge import MIN_CLIP_SIZE_BYTES, judge_clip


def test_judge_clip_fails_when_file_does_not_exist(tmp_path):
    missing_path = str(tmp_path / "does_not_exist.mp4")
    assert judge_clip(missing_path, "a scene description") is False


def test_judge_clip_fails_when_file_is_too_small(tmp_path):
    tiny_clip = tmp_path / "tiny.mp4"
    tiny_clip.write_bytes(b"x" * 100)  # far below MIN_CLIP_SIZE_BYTES
    assert judge_clip(str(tiny_clip), "a scene description") is False


def test_judge_clip_passes_when_file_is_a_plausible_size(tmp_path):
    real_clip = tmp_path / "real.mp4"
    real_clip.write_bytes(b"x" * (MIN_CLIP_SIZE_BYTES + 1))
    assert judge_clip(str(real_clip), "a scene description") is True
