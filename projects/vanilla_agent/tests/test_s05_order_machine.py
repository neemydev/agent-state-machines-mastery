"""The tea order state machine: the rulebook, the referee, the log, and the demo.

No model and no network: these tests are free and give the same result every time.
"""
import io
import sys

import pytest

from vanilla_agent.s05_order_machine import EVENTS, START, STATES, TRANSITIONS, MoveRefused, Order, main

# The rules from the spec, written out by hand. If someone changes the table by mistake, the first test fails.
SPEC_RULES = {
    ("placed", "pay"): "paid",
    ("placed", "cancel"): "cancelled",
    ("paid", "ship"): "shipped",
    ("paid", "cancel"): "refund_due",
    ("shipped", "deliver"): "delivered",
    ("delivered", "return"): "refund_due",
    ("refund_due", "refund"): "refunded",
}

# Every (state, event) pair there is: 7 states x 6 events = 42.
ALL_PAIRS = [(state, event) for state in STATES for event in EVENTS]


# --- The rulebook ------------------------------------------------------------


def test_the_table_is_the_one_from_the_spec():
    assert TRANSITIONS == SPEC_RULES
    assert START == "placed"


def test_states_and_events_are_worked_out_from_the_table():
    assert set(STATES) == {"placed", "paid", "shipped", "delivered", "cancelled", "refund_due", "refunded"}
    assert set(EVENTS) == {"pay", "ship", "deliver", "cancel", "return", "refund"}
    assert len(ALL_PAIRS) == 42


def test_every_state_can_be_reached_from_placed():
    reached = {START}
    to_visit = [START]
    while to_visit:
        state = to_visit.pop()
        for (from_state, _event), to_state in TRANSITIONS.items():
            if from_state == state and to_state not in reached:
                reached.add(to_state)
                to_visit.append(to_state)
    assert reached == set(STATES)


# --- The referee: every pair -------------------------------------------------


@pytest.mark.parametrize(("state", "event"), ALL_PAIRS)
def test_every_pair(state, event):
    """The 7 pairs in the table move. The other 35 are refused, and nothing changes."""
    order = Order()
    order.state = state  # a TEST shortcut: put the order straight into this state, to try one move

    if (state, event) in SPEC_RULES:
        new_state = SPEC_RULES[(state, event)]
        assert order.send(event) == new_state
        assert order.state == new_state
        assert order.log == [(state, event, new_state)]
    else:
        with pytest.raises(MoveRefused):
            order.send(event)
        assert order.state == state  # did not move
        assert order.log == []  # nothing was logged


# --- An order's life ---------------------------------------------------------


def test_a_new_order():
    order = Order()
    assert order.state == "placed"
    assert order.log == []
    assert order.story() == "placed"
    assert not order.is_finished()


def test_the_happy_path_with_a_return_ends_in_refunded():
    order = Order()
    for event in ["pay", "ship", "deliver", "return", "refund"]:
        order.send(event)
    assert order.state == "refunded"
    assert order.is_finished()
    assert order.story() == "placed → paid → shipped → delivered → refund_due → refunded"


def test_cancel_after_paying_needs_a_refund():
    order = Order()
    order.send("pay")
    order.send("cancel")
    assert order.state == "refund_due"
    assert order.allowed_events() == ["refund"]
    order.send("refund")
    assert order.state == "refunded"


def test_cancel_before_paying_is_final():
    order = Order()
    order.send("cancel")
    assert order.state == "cancelled"
    assert order.is_finished()


# --- The log -----------------------------------------------------------------


def test_the_log_keeps_every_move_in_order():
    order = Order()
    order.send("pay")
    order.send("ship")
    assert order.log == [("placed", "pay", "paid"), ("paid", "ship", "shipped")]


def test_a_refused_move_adds_nothing_to_the_log():
    order = Order()
    order.send("pay")
    with pytest.raises(MoveRefused):
        order.send("deliver")  # not shipped yet
    assert order.state == "paid"
    assert order.log == [("placed", "pay", "paid")]


# --- The refusal message -----------------------------------------------------


def test_the_refusal_says_what_is_allowed_instead():
    with pytest.raises(MoveRefused) as refused:
        Order().send("ship")
    assert str(refused.value) == "cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel"


def test_the_refusal_in_a_final_state_says_none():
    order = Order()
    order.send("cancel")
    with pytest.raises(MoveRefused) as refused:
        order.send("pay")
    assert str(refused.value) == "cannot 'pay' when the order is 'cancelled'. Allowed now: none"


def test_an_unknown_event_is_refused_the_same_way():
    with pytest.raises(MoveRefused) as refused:
        Order().send("py")  # a typo
    assert str(refused.value) == "cannot 'py' when the order is 'placed'. Allowed now: pay, cancel"


def test_move_refused_is_a_kind_of_value_error():
    assert issubclass(MoveRefused, ValueError)


# --- What may happen next ----------------------------------------------------


def test_allowed_events_for_every_state():
    expected = {
        "placed": ["pay", "cancel"],
        "paid": ["ship", "cancel"],
        "shipped": ["deliver"],
        "delivered": ["return"],
        "refund_due": ["refund"],
        "cancelled": [],
        "refunded": [],
    }
    order = Order()
    for state, events in expected.items():
        order.state = state
        assert order.allowed_events() == events, state


def test_only_cancelled_and_refunded_are_final():
    order = Order()
    finished = []
    for state in STATES:
        order.state = state
        if order.is_finished():
            finished.append(state)
    assert set(finished) == {"cancelled", "refunded"}


# --- The demo ----------------------------------------------------------------


def typed(*lines):
    """Stands in for the keyboard. If the demo asks for MORE lines than we typed, the test fails.
    That is how we prove the demo stops by itself at a final state."""
    answers = list(lines)

    def fake_input(prompt=""):
        if not answers:
            raise AssertionError("the demo asked for more input than was typed")
        return answers.pop(0)

    return fake_input


def test_demo_a_refused_move_then_all_the_way_to_refunded(capsys):
    main(input_fn=typed("ship", "pay", "ship", "deliver", "return", "refund"))
    assert capsys.readouterr().out.splitlines() == [
        "Leaf & Kettle order machine. Type an event, /log for the story, /quit to leave.",
        "order is: placed   allowed: pay, cancel",
        "refused: cannot 'ship' when the order is 'placed'. Allowed now: pay, cancel",
        "order is: placed   allowed: pay, cancel",
        "placed --pay--> paid",
        "order is: paid   allowed: ship, cancel",
        "paid --ship--> shipped",
        "order is: shipped   allowed: deliver",
        "shipped --deliver--> delivered",
        "order is: delivered   allowed: return",
        "delivered --return--> refund_due",
        "order is: refund_due   allowed: refund",
        "refund_due --refund--> refunded",
        "The order is finished: refunded.",
        "story: placed → paid → shipped → delivered → refund_due → refunded",
    ]


def test_demo_log_shows_the_story_and_quit_leaves_early(capsys):
    main(input_fn=typed("pay", "/log", "/quit"))
    out = capsys.readouterr().out
    assert "story: placed → paid" in out
    assert "finished" not in out


def test_demo_ignores_spaces_and_empty_lines(capsys):
    main(input_fn=typed(" pay ", "", "/quit"))
    out = capsys.readouterr().out
    assert "placed --pay--> paid" in out
    assert out.count("order is: paid") == 2  # the empty line just showed the status again


@pytest.mark.parametrize("key", [EOFError, KeyboardInterrupt], ids=["ctrl_d", "ctrl_c"])
def test_demo_ctrl_d_or_ctrl_c_leaves_quietly(key):
    def press(prompt=""):
        raise key

    main(input_fn=press)  # no traceback: the test fails if main lets the error out


def test_demo_story_arrow_does_not_crash_a_cp1252_screen(monkeypatch):
    # Bug found in a real run on Windows: piped output uses the old cp1252 encoding,
    # which has no "→", so printing the story crashed the demo. (Same bug as spec 001's emoji.)
    raw = io.BytesIO()
    screen = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", screen)

    main(input_fn=typed("pay", "/log", "/quit"))

    screen.flush()
    assert "story: placed → paid" in raw.getvalue().decode("utf-8")
