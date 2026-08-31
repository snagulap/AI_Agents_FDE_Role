"""
Builds and wires the LangGraph pipeline.

This file only assembles nodes into a graph — the logic for each stage
lives in nodes/. Keeping wiring separate from logic means you can look at
this one file to see the whole pipeline's shape without reading every
node's implementation.
"""

from langgraph.graph import END, StateGraph

from src.nodes.assembler import assembler_node
from src.nodes.generator import generator_node
from src.nodes.narrator import narrator_node
from src.nodes.planner import planner_node
from src.nodes.reviewer import reviewer_node, should_retry
from src.state import VideoState


def build_graph():
    # Wrapped in a function, not loose module-level code, so nothing runs
    # just from importing this file — main.py explicitly calls this when
    # it actually wants a graph. Also makes the graph testable on its own:
    # a test can call build_graph() directly, no main.py needed.

    # StateGraph is the builder. Passing VideoState here tells it upfront
    # what shape of state will flow between nodes.
    graph = StateGraph(VideoState)

    # Registers planner_node under the string id "planner". Edges below
    # refer to nodes by this string, not the Python function name — that's
    # what makes "planner" -> END read clearly instead of a wall of
    # function references.
    graph.add_node("planner", planner_node)
    graph.add_node("generator", generator_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("narrator", narrator_node)
    graph.add_node("assembler", assembler_node)

    # Where a run starts when someone calls app.invoke(...).
    graph.set_entry_point("planner")

    graph.add_edge("planner", "generator")
    graph.add_edge("generator", "reviewer")

    # The loop: after "reviewer" runs, should_retry(state) decides what
    # happens next. It returns "retry" or "done" — path_map below maps
    # those abstract keys to actual node names. "retry" sends execution
    # back to "generator", which regenerates only the scenes that failed
    # review (see generator_node) — not the whole batch. "done" moves on
    # to "narrator", whether every clip actually passed or the attempt
    # budget just ran out.
    graph.add_conditional_edges(
        "reviewer",
        should_retry,
        {"retry": "generator", "done": "narrator"},
    )
    graph.add_edge("narrator", "assembler")
    graph.add_edge("assembler", END)

    # .compile() validates the graph (entry point set? every edge points
    # somewhere real?) and turns the builder into an object with .invoke()
    # you can actually run. A wiring mistake surfaces here, not later.
    return graph.compile()
