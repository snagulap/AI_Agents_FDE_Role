from typing_extensions import TypedDict


class VideoState(TypedDict, total=False):
    topic: str
    description: str
    duration: float
    scenes: list[dict]
