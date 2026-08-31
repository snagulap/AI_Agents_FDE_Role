from typing_extensions import TypedDict


class VideoState(TypedDict, total=False):
    run_id: str
    topic: str
    description: str
    duration: float
    scenes: list[dict]
    clips: list[str]
    review_notes: list[dict]
    review_attempts: int
    narration: list[str]
    output_path: str
