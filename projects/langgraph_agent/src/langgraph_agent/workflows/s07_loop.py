"""Section 7.1, shape 4: LOOP. Go back and try again, until it is good enough.

    START → steep ──strong enough?──yes──→ serve → END
              ▲            │
              └─────no─────┘        (taste decides)

Also Trap 3: a loop that never gets there stops at the recursion limit, with GraphRecursionError.

Run it: uv run python -m langgraph_agent.workflows.s07_loop
"""
import operator
import sys
from typing import Annotated

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

# The most ticks one run may take. Our old MAX_ROUNDS. The default is 10,007: far too many for an agent
# that pays for every model call, so we always set our own. (A loop of N node runs needs a limit above N.)
RECURSION_LIMIT = 10


# --- The state -------------------------------------------------------------------------


class BrewState(TypedDict, total=False):
    minutes: int  # how long it has steeped so far
    target: int  # how long it must steep to be strong enough
    log: Annotated[list, operator.add]  # a reducer: each lap ADDS a line, it does not replace the list


# --- The nodes -------------------------------------------------------------------------


def steep(state: BrewState) -> dict:
    minutes = state["minutes"] + 1
    return {"minutes": minutes, "log": [f"steeped {minutes} min"]}


def serve(state: BrewState) -> dict:
    return {"log": ["served"]}


# --- The routing function: it can point BACK to steep. That is the loop. -----------------


def taste(state: BrewState) -> str:
    return "serve" if state["minutes"] >= state["target"] else "steep"


# --- The wiring --------------------------------------------------------------------------


def build_graph():
    builder = StateGraph(BrewState)
    builder.add_node("steep", steep)
    builder.add_node("serve", serve)
    builder.add_edge(START, "steep")
    builder.add_conditional_edges("steep", taste, ["steep", "serve"])  # "steep" = go back again
    builder.add_edge("serve", END)
    return builder.compile()


# --- Watching it run, tick by tick (copied in each shape file, on purpose) ---------


def run_in_ticks(graph, inputs, config=None) -> list[tuple[list[str], dict]]:
    """Run the graph. Return one (nodes that ran, state after the tick) pair per tick."""
    ticks, ran = [], []
    for mode, chunk in graph.stream(inputs, config, stream_mode=["updates", "values"]):
        if mode == "updates":
            ran.extend(chunk)  # chunk is {node name: its update}, so this adds the node name
        elif ran:  # a "values" chunk closes a tick (the very first one is just the input)
            ticks.append((sorted(ran), chunk))
            ran = []
    return ticks


def show_ticks(ticks) -> None:
    for number, (ran, state) in enumerate(ticks, start=1):
        print(f"tick {number}: {', '.join(ran)} ran")
        print(f"        state: {state}")


# --- The demo -------------------------------------------------------------------------


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # £ and → on a Windows screen

    print("Leaf & Kettle: loop shape (steep, taste, steep again until strong enough)\n")
    graph = build_graph()
    config = {"recursion_limit": RECURSION_LIMIT}  # a top-level config key, not under "configurable"
    brew = {"minutes": 0, "target": 3, "log": []}

    print(f"input: {brew}")
    ticks = run_in_ticks(graph, brew, config)
    show_ticks(ticks)
    print(f"result: served after {ticks[-1][1]['minutes']} minutes\n")

    print("graph (Mermaid; steep -.-> steep is the arrow that points BACK):")
    print(graph.get_graph().draw_mermaid())

    print(f"Trap 3: target 100 minutes, recursion_limit {RECURSION_LIMIT}")
    try:
        graph.invoke({"minutes": 0, "target": 100, "log": []}, config)
    except GraphRecursionError as error:
        print(f"  → GraphRecursionError: {str(error).splitlines()[0]}")


if __name__ == "__main__":
    main()
