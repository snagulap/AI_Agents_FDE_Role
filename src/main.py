"""
Entry point. Run with:  python -m src.main

Builds the graph, feeds it a starting topic/description/duration, prints
what comes out. This file should stay this small — it never contains
pipeline logic itself, only wiring the graph to a real input/output.
"""

from src.graph import build_graph


def main():
    app = build_graph()

    topic = input("Video topic: ").strip() or "why the sky is blue"
    description = input("Description (optional): ").strip()
    duration_input = input("Target duration in seconds (default 30): ").strip()
    duration = float(duration_input) if duration_input else 30.0

    result = app.invoke(
        {
            "topic": topic,
            "description": description,
            "duration": duration,
        }
    )

    print("\nScenes:")
    for scene in result["scenes"]:
        print(f"  {scene}")


if __name__ == "__main__":
    main()
