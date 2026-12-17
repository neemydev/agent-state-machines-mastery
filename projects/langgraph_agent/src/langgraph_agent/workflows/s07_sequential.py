"""Section 7.1, shape 1: SEQUENTIAL. One step after another, each using what the step before it wrote.

    START → find_price → add_postage → write_receipt → END

Run it: uv run python -m langgraph_agent.workflows.s07_sequential
"""
import sys

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

PRICE_PER_100G = {"green": 4.50, "oolong": 6.00, "earl grey": 5.00}  # copied in each shape file, on purpose
POSTAGE = 3.00
FREE_POSTAGE_FROM = 20.00


# --- The state: the shared data every step can read -----------------------------


class OrderState(TypedDict, total=False):  # total=False: a key may be missing until a step fills it in
    tea: str  # "green"            (from the input)
    grams: int  # 200              (from the input)
    price: float  # 9.0            (find_price adds it)
    total: float  # 12.0           (add_postage adds it)
    receipt: str  # "200g green tea: £12.00"   (write_receipt adds it)


# --- The nodes: each one returns ONLY what it changed -----------------------------


def find_price(state: OrderState) -> dict:
    return {"price": PRICE_PER_100G[state["tea"]] * state["grams"] / 100}


def add_postage(state: OrderState) -> dict:
    postage = 0 if state["price"] >= FREE_POSTAGE_FROM else POSTAGE
    return {"total": state["price"] + postage}


def write_receipt(state: OrderState) -> dict:
    return {"receipt": f"{state['grams']}g {state['tea']} tea: £{state['total']:.2f}"}


# --- The wiring: the heart of the file ----------------------------------------------


def build_graph():
    builder = StateGraph(OrderState)  # 1. a builder, with our state shape
    builder.add_node("find_price", find_price)  # 2. the nodes
    builder.add_node("add_postage", add_postage)
    builder.add_node("write_receipt", write_receipt)
    builder.add_edge(START, "find_price")  # 3. the edges: in a straight line
    builder.add_edge("find_price", "add_postage")
    builder.add_edge("add_postage", "write_receipt")
    builder.add_edge("write_receipt", END)
    return builder.compile()  # 4. check the wiring, make it runnable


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

    print("Leaf & Kettle: sequential shape (find the price → add postage → write the receipt)\n")
    graph = build_graph()
    order = {"tea": "green", "grams": 200}

    print(f"input: {order}")
    ticks = run_in_ticks(graph, order)
    show_ticks(ticks)
    print(f"result: {ticks[-1][1]['receipt']}\n")

    print("graph (Mermaid):")
    print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
