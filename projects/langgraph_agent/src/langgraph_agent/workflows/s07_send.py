"""Section 7.1, shape 5: SEND. One worker per item, when you only know how many items while it runs.

                        ┌→ price_item("green") ──────┐
    START ──hand_out──→─┼→ price_item("oolong") ─────┼→ add_up → END
                        └→ price_item("earl grey") ──┘
                          (as many as the basket has)

Run it: uv run python -m langgraph_agent.workflows.s07_send
"""
import operator
import sys
from typing import Annotated

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from typing_extensions import TypedDict

PRICE_PER_100G = {"green": 4.50, "oolong": 6.00, "earl grey": 5.00}  # copied in each shape file, on purpose


# --- The state -------------------------------------------------------------------------


class BasketState(TypedDict, total=False):
    basket: list  # ["green", "oolong", "earl grey"]   (from the input)
    lines: Annotated[list, operator.add]  # each worker ADDS one line, all in the same tick: needs a reducer
    total: float  # add_up writes this


# --- The routing function: it returns a list of Sends, one per tea -----------------------


def hand_out(state: BasketState):
    if not state["basket"]:
        return "add_up"  # no teas, so no Sends. Go straight to add_up, or the graph would end with no total.
    return [Send("price_item", {"tea": tea}) for tea in state["basket"]]


# --- The nodes -------------------------------------------------------------------------


def price_item(state: dict) -> dict:
    """A worker. It gets ONLY its own small input, {"tea": ...}, not the whole basket state."""
    tea = state["tea"]
    return {"lines": [(tea, PRICE_PER_100G[tea])]}


def add_up(state: BasketState) -> dict:
    return {"total": sum(price for _, price in state.get("lines", []))}


# --- The wiring --------------------------------------------------------------------------


def build_graph():
    builder = StateGraph(BasketState)
    builder.add_node("price_item", price_item)
    builder.add_node("add_up", add_up)
    builder.add_conditional_edges(START, hand_out, ["price_item", "add_up"])  # the arrows are made WHILE it runs
    builder.add_edge("price_item", "add_up")
    builder.add_edge("add_up", END)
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

    print("Leaf & Kettle: Send shape (price every tea in the basket at the same time)\n")
    graph = build_graph()
    basket = {"basket": ["green", "oolong", "earl grey"]}

    print(f"input: {basket}")
    ticks = run_in_ticks(graph, basket)
    show_ticks(ticks)
    print(f"result: total: £{ticks[-1][1]['total']:.2f}\n")

    print("graph (Mermaid):")
    print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
