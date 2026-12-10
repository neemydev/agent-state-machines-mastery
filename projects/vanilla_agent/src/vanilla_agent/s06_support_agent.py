"""A support agent: a HUB step (browsing) with two workflows, leads and complaints.

Built on s06_lead_agent.py. Compare the two files: the lines marked NEW are what changed.
  - Look tools (list_teas, look_up_tea) are in EVERY step. Only action tools are locked to a step.
  - go_back: "never mind" is now an event, so the step can move back to the hub.
  - A lead needs an email OR a phone. A complaint gets a ticket number.
  - Check B looks at the step the model saw AND the step now (the double-save loophole is closed).

                 ┌──── save_lead OK / go_back ──────────┐
                 ▼                                       │
            browsing ──start_lead──────▶ collecting_lead
            (hub)    ──start_complaint─▶ collecting_complaint
                 ▲                                       │
                 └──── file_complaint OK / go_back ─────┘

Run it:  uv run python -m vanilla_agent.s06_support_agent
"""
import json
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from vanilla_agent.config import MODEL

INSTRUCTIONS = (
    "You are the support agent for Leaf & Kettle, a small made-up tea shop. "
    "Use the tools for tea names, prices and stock. Never guess them. "
    "If a tool returns an error, tell the user plainly. Prices are in GBP. Keep answers short."
)

MAX_ROUNDS = 5  # GUARD 1 (from section 4): the most rounds one question may take
LIMIT_MESSAGE = "Sorry, I could not finish that. Please try a simpler question."

# --- STEP: the rulebook. The ONLY place the rules live. ------------------------------

START = "browsing"  # the hub: every chat starts here, and every workflow comes back here

# NEW: the LOOK tools. They only read, so a wrong call does no harm. Every step gets them.
ALWAYS_TOOLS = ["list_teas", "look_up_tea"]

# Table 1: the ACTION tools each step allows (they change something), and what the model should do now.
STEP_TOOLS = {
    "browsing": ["start_lead", "start_complaint"],
    "collecting_lead": ["save_lead", "go_back"],
    "collecting_complaint": ["file_complaint", "go_back"],
}
STEP_PROMPTS = {
    "browsing": "Answer questions about our teas. If the customer wants to buy in bulk or wholesale, call start_lead. "
    "If they want to complain about an order, call start_complaint.",
    "collecting_lead": "Collect a bulk-buying lead: their name, an email or a phone number, and how much tea they need. "
    "When you have them, call save_lead. Answer tea questions with the tools and stay in this step. "
    "If the customer does not want to go on, or wants something else, call go_back.",
    "collecting_complaint": "Collect a complaint: the order number (like LK-1001) and what went wrong. "
    "When you have both, call file_complaint. Answer tea questions with the tools and stay in this step. "
    "If the customer does not want to go on, or wants something else, call go_back.",
}

# Table 2: which tool, when it WORKS, moves the step. Anything not here does not move it.
MOVES = {
    ("browsing", "start_lead"): "collecting_lead",
    ("browsing", "start_complaint"): "collecting_complaint",
    ("collecting_lead", "save_lead"): "browsing",  # NEW: a finished workflow goes back to the hub
    ("collecting_lead", "go_back"): "browsing",  # NEW: the way back
    ("collecting_complaint", "file_complaint"): "browsing",
    ("collecting_complaint", "go_back"): "browsing",
}


def tools_for(step: str) -> list[str]:
    """NEW: every tool a step allows = the look tools + that step's action tools. A and B both use this."""
    return ALWAYS_TOOLS + STEP_TOOLS[step]


LEADS_FILE = Path("data/leads.jsonl")  # one JSON line per lead. data/ is in .gitignore: personal data.
COMPLAINTS_FILE = Path("data/complaints.jsonl")  # NEW: one JSON line per complaint
ORDER_NUMBER = re.compile(r"LK-\d{4}")  # NEW: "LK-" and exactly 4 digits. The format only, not a real order list.

# --- The real functions. Only OUR code runs them. ------------------------------------
TEAS = {
    "green": {"price": 8.50, "in_stock": 12},
    "black": {"price": 6.00, "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}


def list_teas() -> str:
    return json.dumps(list(TEAS))


def look_up_tea(tea: str) -> str:
    if tea not in TEAS:  # GUARD 2a (from section 4): an expected error gets a helpful message
        return json.dumps({"error": f"We do not sell {tea}. Call list_teas for the names."})
    return json.dumps(TEAS[tea])


def start_lead(interest: str) -> str:
    """A SIGNAL tool: it saves nothing. It only tells our code 'this looks like a lead', so the step can move."""
    return json.dumps({"ok": True})


def start_complaint(about: str) -> str:
    """NEW: a signal tool, like start_lead."""
    return json.dumps({"ok": True})


def go_back(reason: str) -> str:
    """NEW: a signal tool. 'Never mind' becomes an EVENT, so our code can hear it and move the step."""
    return json.dumps({"ok": True})


def save_lead(name: str, email: str, phone: str, quantity: str) -> str:
    """NEW: an email OR a phone. An empty string means 'not given'. A wrong detail saves nothing."""
    name, email, phone, quantity = name.strip(), email.strip(), phone.strip(), quantity.strip()
    for field, value in (("name", name), ("quantity", quantity)):
        if not value:
            return json.dumps({"error": f"Missing: {field}. Ask the customer for it."})
    if not email and not phone:
        return json.dumps({"error": "Missing: an email or a phone number. Ask the customer for one of them."})
    if email and "@" not in email:
        return json.dumps({"error": "That email looks wrong. Ask the customer again."})
    if phone and sum(char.isdigit() for char in phone) < 7:
        return json.dumps({"error": "That phone number looks wrong. Ask the customer again."})

    LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LEADS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps({"name": name, "email": email, "phone": phone, "quantity": quantity}) + "\n")
    # NEW: the result tells the model what to say, so we need no "lead_saved" step.
    return json.dumps({"saved": True, "tell_customer": "Thank them. Say our sales team will contact them within one day."})


def file_complaint(order_number: str, problem: str) -> str:
    """NEW: check the order number's format, then log the complaint with the next ticket number."""
    order_number, problem = order_number.strip().upper(), problem.strip()  # "lk-1042 " → "LK-1042"
    if not ORDER_NUMBER.fullmatch(order_number):
        return json.dumps({"error": "That order number looks wrong. It looks like LK-1001. Ask the customer again."})
    if not problem:
        return json.dumps({"error": "Missing: problem. Ask the customer what went wrong."})

    COMPLAINTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    count = len(COMPLAINTS_FILE.read_text(encoding="utf-8").splitlines()) if COMPLAINTS_FILE.exists() else 0
    ticket = f"T-{count + 1:04d}"  # 1 → "T-0001"
    with COMPLAINTS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps({"ticket": ticket, "order_number": order_number, "problem": problem}) + "\n")
    return json.dumps(
        {"ticket": ticket, "tell_customer": f"Give them ticket {ticket}. Say sorry, and that we will reply within two days."}
    )


TOOL_FUNCTIONS = {
    "list_teas": list_teas,
    "look_up_tea": look_up_tea,
    "start_lead": start_lead,
    "start_complaint": start_complaint,
    "save_lead": save_lead,
    "file_complaint": file_complaint,
    "go_back": go_back,
}


def _schema(name: str, description: str, properties: dict) -> dict:
    """One strict tool schema. Strict means every property is required, so 'not given' is an empty string."""
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
        "strict": True,
    }


# The descriptions. The model reads THESE. The step decides which of them are sent.
TOOLS = [
    _schema("list_teas", "List the names of all teas sold by Leaf & Kettle.", {}),
    _schema(
        "look_up_tea",
        "Get the price (in GBP) and stock of one tea. Use a name from list_teas.",
        {"tea": {"type": "string"}},
    ),
    _schema(
        "start_lead",
        "Call this when the customer wants to buy in bulk or wholesale. It starts collecting their details.",
        {"interest": {"type": "string", "description": "What they want, e.g. 'bulk green tea'."}},
    ),
    _schema(
        "start_complaint",
        "Call this when the customer wants to complain about an order. It starts collecting the details.",
        {"about": {"type": "string", "description": "What went wrong, in a few words."}},
    ),
    _schema(
        "save_lead",
        "Save a bulk-buying lead for our sales team. Call it when you have a name, an email or a phone, and a quantity.",
        {
            "name": {"type": "string"},
            "email": {"type": "string", "description": "Empty string if the customer gave no email."},
            "phone": {"type": "string", "description": "Empty string if the customer gave no phone number."},
            "quantity": {"type": "string", "description": "How much tea they need, e.g. '20 kg green'."},
        },
    ),
    _schema(
        "file_complaint",
        "Log a complaint about an order. Call it when you have the order number and what went wrong.",
        {
            "order_number": {"type": "string", "description": "Like LK-1001."},
            "problem": {"type": "string", "description": "What went wrong."},
        },
    ),
    _schema(
        "go_back",
        "Call this when the customer does not want to go on with the current request, or wants something else.",
        {"reason": {"type": "string", "description": "Why, in a few words."}},
    ),
]


def run_tool(call) -> str:
    """GUARD 2b (from section 4): the safety net. Runs one tool and NEVER raises."""
    try:
        function = TOOL_FUNCTIONS[call.name]
        return function(**json.loads(call.arguments))
    except Exception as error:
        return json.dumps({"error": f"{call.name} failed: {type(error).__name__}"})


def run_agent(client, state: dict) -> tuple[str, int]:
    """Run rounds for one question. Changes `state` in place: the history grows, and the step may move."""
    for rounds in range(1, MAX_ROUNDS + 1):
        step = state["step"]  # the step the model SEES this round
        print(f"--- round {rounds} (step: {step}) ---")

        # STEP A: send only this step's tools (look tools + action tools), and add this step's prompt.
        tools = [tool for tool in TOOLS if tool["name"] in tools_for(step)]
        response = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS + " " + STEP_PROMPTS[step],
            tools=tools,
            input=state["history"],
        )
        state["history"] += response.output

        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds

        for call in calls:
            # STEP B: the second lock. A tool must be allowed in the step the model SAW and in the step NOW.
            if call.name not in tools_for(step):  # the model was not given this tool
                result = json.dumps({"error": f"{call.name} is not allowed in step {step}"})
            elif call.name not in tools_for(state["step"]):  # NEW: an earlier call in this reply moved the step
                result = json.dumps({"error": f"{call.name} is not allowed in step {state['step']}"})
            else:
                result = run_tool(call)
            print(f"model asks:  {call.name} {call.arguments}")
            print(f"tool result: {result}")
            state["history"].append({"type": "function_call_output", "call_id": call.call_id, "output": result})

            # STEP C: only OUR code moves the step, and only when the tool worked.
            new_step = MOVES.get((state["step"], call.name))
            if new_step and "error" not in json.loads(result):  # a blocked call's result is an error too
                print(f"step: {state['step']} → {new_step}")
                state["step"] = new_step

    # GUARD 1: all rounds used and still no answer.
    state["history"].append({"role": "assistant", "content": LIMIT_MESSAGE})
    return LIMIT_MESSAGE, MAX_ROUNDS


def main(input_fn=input, client=None) -> None:
    """The chat. One state for the whole chat, so the step and the history carry across messages."""
    # The step arrow "→" would crash piped output on Windows (cp1252), so write UTF-8 (see s05_order_machine.py).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if client is None:
        load_dotenv()  # puts OPENAI_API_KEY from .env into the environment
        client = OpenAI()

    state = {"step": START, "history": []}  # STEP: the first step is set ONCE, when the chat starts
    print("Leaf & Kettle agent (leads and complaints). Type /quit to leave.")
    while True:
        question = input_fn("you: ")
        if question.strip() == "/quit":
            break
        state["history"].append({"role": "user", "content": question})
        answer, rounds = run_agent(client, state)
        label = f"{rounds} rounds, limit reached" if answer == LIMIT_MESSAGE else f"{rounds} rounds"
        print(f"answer ({label}): {answer}")


if __name__ == "__main__":
    main()
