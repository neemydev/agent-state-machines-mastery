"""A tea order as a state machine: a rulebook, a referee, and a log. No AI.

In section 6 the same idea goes inside the agent loop: the step picks the tools, and only our code moves the step.

Run it:  uv run python -m vanilla_agent.s05_order_machine
"""
import sys

# 1. THE RULEBOOK: (state now, event) -> next state. The ONLY place the rules live.
#    Anything not in this table is forbidden.
TRANSITIONS = {
    ("placed", "pay"): "paid",
    ("placed", "cancel"): "cancelled",
    ("paid", "ship"): "shipped",
    ("paid", "cancel"): "refund_due",
    ("shipped", "deliver"): "delivered",
    ("delivered", "return"): "refund_due",
    ("refund_due", "refund"): "refunded",
}

START = "placed"

# Every state and every event, worked out FROM the table, so they can never disagree with it.
STATES = []
EVENTS = []
for (state, event), next_state in TRANSITIONS.items():
    for name in (state, next_state):
        if name not in STATES:
            STATES.append(name)
    if event not in EVENTS:
        EVENTS.append(event)


class MoveRefused(ValueError):
    """A move that is not in the rulebook. Our own error type, so callers can tell it apart from a bug."""


# 2. ONE ORDER: the variable (its state) and its story (the log).
class Order:
    def __init__(self):
        self.state = START
        self.log = []  # one (old state, event, new state) per move, oldest first

    def allowed_events(self) -> list[str]:
        """What may happen next? Read straight from the table."""
        return [event for (state, event) in TRANSITIONS if state == self.state]

    def is_finished(self) -> bool:
        """A final state has no moves out of it."""
        return not self.allowed_events()

    def send(self, event: str) -> str:
        """3. THE REFEREE: make the move if the table allows it. Otherwise refuse, and change nothing."""
        if (self.state, event) not in TRANSITIONS:
            allowed = ", ".join(self.allowed_events()) or "none"
            raise MoveRefused(f"cannot '{event}' when the order is '{self.state}'. Allowed now: {allowed}")

        new_state = TRANSITIONS[(self.state, event)]
        self.log.append((self.state, event, new_state))
        self.state = new_state
        return new_state

    def story(self) -> str:
        """The path so far, like 'placed → paid → shipped'."""
        return " → ".join([START] + [new_state for (_, _, new_state) in self.log])


# 4. THE DEMO: you are the outside world. You type the events.
def main(input_fn=input) -> None:
    # The story uses "→". On Windows, piped output uses the old cp1252 encoding, which has no "→",
    # so printing it would crash. Write UTF-8 instead (the same fix as s01_chat.py).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    order = Order()
    print("Leaf & Kettle order machine. Type an event, /log for the story, /quit to leave.")

    while not order.is_finished():
        print(f"order is: {order.state}   allowed: {', '.join(order.allowed_events())}")
        try:
            event = input_fn("event: ").strip()
        except (EOFError, KeyboardInterrupt):  # Ctrl+D or Ctrl+C: leave quietly
            print()
            return

        if event == "/quit":
            return
        if event == "/log":
            print(f"story: {order.story()}")
            continue
        if not event:
            continue

        old_state = order.state
        try:
            order.send(event)
            print(f"{old_state} --{event}--> {order.state}")
        except MoveRefused as refused:
            print(f"refused: {refused}")

    print(f"The order is finished: {order.state}.")
    print(f"story: {order.story()}")


if __name__ == "__main__":
    main()
