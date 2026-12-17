"""Section 7.1, shape 3: CONDITIONAL. A routing function picks ONE branch, from the state.

                       ┌─→ complaint_flow → END
    START → classify ──┤        (pick_flow decides)
                       └─→ sales_flow ────→ END

Run it: uv run python -m langgraph_agent.workflows.s07_conditional
"""
import sys

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

COMPLAINT_WORDS = ("broken", "late", "refund", "wrong")


# --- The state -------------------------------------------------------------------------


class MessageState(TypedDict, total=False):
    message: str  # "My parcel arrived broken"   (from the input)
    kind: str  # "complaint" or "question"     (classify adds it)
    reply: str  # the flow's answer             (the chosen flow adds it)


# --- The nodes -------------------------------------------------------------------------


def classify(state: MessageState) -> dict:
    """A NODE: it does the work and writes what it found to the state. (In 7.2, a model will do this.)"""
    text = state["message"].lower()
    kind = "complaint" if any(word in text for word in COMPLAINT_WORDS) else "question"
    return {"kind": kind}


def complaint_flow(state: MessageState) -> dict:
    return {"reply": "Sorry! Let's file a complaint."}


def sales_flow(state: MessageState) -> dict:
    return {"reply": "Happy to help you choose a tea."}


# --- The routing function: NOT a node. It changes nothing, it only points ---------------


def pick_flow(state: MessageState) -> str:
    return "complaint_flow" if state["kind"] == "complaint" else "sales_flow"


# --- The wiring --------------------------------------------------------------------------


def build_graph():
    builder = StateGraph(MessageState)
    builder.add_node("classify", classify)
    builder.add_node("complaint_flow", complaint_flow)
    builder.add_node("sales_flow", sales_flow)
    builder.add_edge(START, "classify")
    # After classify, call pick_flow and go where it says. The list names every place it MAY go
    # (LangGraph uses it to draw the picture and to know the paths before it runs).
    builder.add_conditional_edges("classify", pick_flow, ["complaint_flow", "sales_flow"])
    builder.add_edge("complaint_flow", END)
    builder.add_edge("sales_flow", END)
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

    print("Leaf & Kettle: conditional shape (a complaint or a question? → the right flow)\n")
    graph = build_graph()

    for message in ["My parcel arrived broken", "Which tea is good at night?"]:
        print(f"input: {{'message': '{message}'}}")
        ticks = run_in_ticks(graph, {"message": message})
        show_ticks(ticks)
        print(f"result: {ticks[-1][1]['reply']}\n")

    print("graph (Mermaid; a dotted arrow -.-> is a conditional edge):")
    print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
