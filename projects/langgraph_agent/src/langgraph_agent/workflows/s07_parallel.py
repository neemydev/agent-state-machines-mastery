"""Section 7.1, shape 2: PARALLEL. Steps that do not need each other run at the same time, then join.

              ┌→ check_stock ────┐
    START ────┼→ check_price ────┼→ summarise → END
              └→ check_delivery ─┘

Also the two traps of parallel steps:
  Trap 1: two parallel steps write the SAME key  → InvalidUpdateError, unless the key has a reducer.
  Trap 2: branches of different lengths          → the join runs twice, unless you use a list edge.

Run it: uv run python -m langgraph_agent.workflows.s07_parallel
"""
import operator
import sys
from typing import Annotated

from langgraph.errors import InvalidUpdateError
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

PRICE_PER_100G = {"green": 4.50, "oolong": 6.00, "earl grey": 5.00}  # copied in each shape file, on purpose
OUT_OF_STOCK = {"oolong"}
CHECKS = ["check_stock", "check_price", "check_delivery"]


# --- The state: each check writes ITS OWN key, so nothing clashes ------------------


class CheckState(TypedDict, total=False):
    tea: str
    in_stock: bool  # check_stock writes this
    price: float  # check_price writes this
    delivery_days: int  # check_delivery writes this
    summary: str  # summarise writes this, after all three


# --- The nodes ---------------------------------------------------------------------


def check_stock(state: CheckState) -> dict:
    return {"in_stock": state["tea"] not in OUT_OF_STOCK}


def check_price(state: CheckState) -> dict:
    return {"price": PRICE_PER_100G[state["tea"]]}


def check_delivery(state: CheckState) -> dict:
    return {"delivery_days": 2}


def summarise(state: CheckState) -> dict:
    stock = "in stock" if state["in_stock"] else "out of stock"
    return {"summary": f"{state['tea']}: {stock}, £{state['price']:.2f}/100g, {state['delivery_days']} days"}


# --- The wiring ------------------------------------------------------------------------


def build_graph():
    builder = StateGraph(CheckState)
    builder.add_node("check_stock", check_stock)
    builder.add_node("check_price", check_price)
    builder.add_node("check_delivery", check_delivery)
    builder.add_node("summarise", summarise)
    for check in CHECKS:
        builder.add_edge(START, check)  # fan OUT: three arrows leave START, so all three run in ONE tick
    builder.add_edge(CHECKS, "summarise")  # fan IN: a LIST edge, so summarise waits for all three
    builder.add_edge("summarise", END)
    return builder.compile()


# --- Trap 1: two parallel steps write the SAME key -----------------------------------


class NotesNoReducer(TypedDict, total=False):
    notes: list  # no reducer: LangGraph does not know how to join two values


class NotesWithReducer(TypedDict, total=False):
    notes: Annotated[list, operator.add]  # reducer: ADD new items to the old list


def build_notes_graph(with_reducer: bool):
    builder = StateGraph(NotesWithReducer if with_reducer else NotesNoReducer)
    builder.add_node("check_stock", lambda state: {"notes": ["stock ok"]})
    builder.add_node("check_price", lambda state: {"notes": ["price ok"]})
    builder.add_edge(START, "check_stock")  # both in the same tick...
    builder.add_edge(START, "check_price")
    builder.add_edge("check_stock", END)  # ...and both write "notes"
    builder.add_edge("check_price", END)
    return builder.compile()


# --- Trap 2: branches of different lengths ---------------------------------------------


class JoinState(TypedDict, total=False):
    log: Annotated[list, operator.add]  # each node adds its own name, so we can count the runs


def _log(name: str):
    return lambda state: {"log": [name]}


def build_join_graph(wait_for_all: bool):
    builder = StateGraph(JoinState)
    for name in ["check_price", "find_warehouse", "book_courier", "confirm_order"]:
        builder.add_node(name, _log(name))
    builder.add_edge(START, "check_price")  # the short branch: 1 step
    builder.add_edge(START, "find_warehouse")  # the long branch: 2 steps
    builder.add_edge("find_warehouse", "book_courier")
    if wait_for_all:
        builder.add_edge(["check_price", "book_courier"], "confirm_order")  # ONE list edge: wait for both
    else:
        builder.add_edge("check_price", "confirm_order")  # two separate edges:
        builder.add_edge("book_courier", "confirm_order")  # confirm_order runs after EACH one
    builder.add_edge("confirm_order", END)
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

    print("Leaf & Kettle: parallel shape (check stock, price and delivery at the same time)\n")
    graph = build_graph()
    order = {"tea": "green"}

    print(f"input: {order}")
    ticks = run_in_ticks(graph, order)
    show_ticks(ticks)
    print(f"result: {ticks[-1][1]['summary']}\n")

    print("graph (Mermaid):")
    print(graph.get_graph().draw_mermaid())

    print("Trap 1: two parallel steps write 'notes', no reducer")
    try:
        build_notes_graph(with_reducer=False).invoke({"notes": []})
    except InvalidUpdateError as error:
        print(f"  → InvalidUpdateError: {str(error).splitlines()[0]}")
    notes = build_notes_graph(with_reducer=True).invoke({"notes": []})["notes"]
    print(f"  with a reducer → notes: {notes}")

    print("Trap 2: branches of different lengths")
    for wait_for_all, label in [(False, "separate edges"), (True, "list edge     ")]:
        runs = build_join_graph(wait_for_all).invoke({"log": []})["log"].count("confirm_order")
        print(f"  {label} → confirm_order ran {runs} time{'s' if runs > 1 else ''}")


if __name__ == "__main__":
    main()
