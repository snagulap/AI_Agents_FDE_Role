"""
Builds and wires the LangGraph pipeline.

This file only assembles nodes into a graph — the logic for each stage
lives in nodes/. Keeping wiring separate from logic means you can look at
this one file to see the whole pipeline's shape without reading every
node's implementation.
"""

from langgraph.graph import END, StateGraph

from src.nodes.planner import planner_node
from src.state import VideoState

# from src.nodes.generator import generator_node   # wire in at Step 2
# from src.nodes.reviewer import reviewer_node      # wire in at Step 3, with a
#                                                    # conditional edge back to
#                                                    # "generator" on a failed review
# from src.nodes.narrator import narrator_node      # wire in at Step 4
# from src.nodes.assembler import assembler_node    # wire in at Step 5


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

    # Where a run starts when someone calls app.invoke(...).
    graph.set_entry_point("planner")

    # Only node so far — planner runs once, then the graph ends.
    # Step 2 will change this last line to point at "generator" instead of END.
    graph.add_edge("planner", END)

    # .compile() validates the graph (entry point set? every edge points
    # somewhere real?) and turns the builder into an object with .invoke()
    # you can actually run. A wiring mistake surfaces here, not later.
    return graph.compile()
