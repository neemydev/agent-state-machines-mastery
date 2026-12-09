"""A lead capture agent: section 4's guarded loop, controlled by a state machine.

A `step` picks which tools and which step prompt the model gets. Only OUR code moves the step,
after a tool really worked. Compare it with s04_guarded_agent.py: the lines marked STEP are the new parts.

    browsing ──start_lead OK──▶ collecting_lead ──save_lead OK──▶ lead_saved

Run it:  uv run python -m vanilla_agent.s06_lead_agent
"""
import json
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

START = "browsing"  # every new chat starts here

# Table 1: what each step allows (the tools the model gets, and what it should do now).
STEP_TOOLS = {
    "browsing": ["list_teas", "look_up_tea", "start_lead"],
    "collecting_lead": ["look_up_tea", "save_lead"],
    "lead_saved": ["list_teas", "look_up_tea"],  # no save_lead: a lead is saved once
}
STEP_PROMPTS = {
    "browsing": "Answer questions about our teas. If the customer wants to buy in bulk or wholesale, call start_lead.",
    "collecting_lead": "Ask for their name, email and how much tea they need. When you have all three, call save_lead.",
    "lead_saved": "The lead is saved. Thank them, and say our team will email them within one day. "
    "Keep helping with questions.",
}

# Table 2: which tool, when it WORKS, moves the step. Anything not here does not move it.
MOVES = {
    ("browsing", "start_lead"): "collecting_lead",
    ("collecting_lead", "save_lead"): "lead_saved",
}

LEADS_FILE = Path("data/leads.jsonl")  # one JSON line per lead. data/ is in .gitignore: leads are personal data.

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


def save_lead(name: str, email: str, quantity: str) -> str:
    """Check the details first. A wrong detail is an error result: nothing is saved, and the step does not move."""
    for field, value in (("name", name), ("email", email), ("quantity", quantity)):
        if not value.strip():
            return json.dumps({"error": f"Missing: {field}. Ask the customer for it."})
    if "@" not in email:
        return json.dumps({"error": "That email looks wrong. Ask the customer again."})

    LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LEADS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps({"name": name.strip(), "email": email.strip(), "quantity": quantity.strip()}) + "\n")
    return json.dumps({"saved": True})


TOOL_FUNCTIONS = {
    "list_teas": list_teas,
    "look_up_tea": look_up_tea,
    "start_lead": start_lead,
    "save_lead": save_lead,
}

# The descriptions. The model reads THESE. The step decides which of them are sent.
TOOLS = [
    {
        "type": "function",
        "name": "list_teas",
        "description": "List the names of all teas sold by Leaf & Kettle.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        "strict": True,
    },
    {
        "type": "function",
        "name": "look_up_tea",
        "description": "Get the price (in GBP) and stock of one tea. Use a name from list_teas.",
        "parameters": {
            "type": "object",
            "properties": {"tea": {"type": "string"}},
            "required": ["tea"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "start_lead",
        "description": "Call this when the customer wants to buy in bulk or wholesale. It starts collecting their details.",
        "parameters": {
            "type": "object",
            "properties": {"interest": {"type": "string", "description": "What they want, e.g. 'bulk green tea'."}},
            "required": ["interest"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "save_lead",
        "description": "Save a bulk-buying lead for our sales team. Only call it when you have all three details.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "email": {"type": "string"},
                "quantity": {"type": "string", "description": "How much tea they need, e.g. '20 kg green'."},
            },
            "required": ["name", "email", "quantity"],
            "additionalProperties": False,
        },
        "strict": True,
    },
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
        step = state["step"]  # the step the model SEES this round. B checks against this one.
        print(f"--- round {rounds} (step: {step}) ---")

        # STEP A: send only this step's tools, and add this step's prompt.
        tools = [tool for tool in TOOLS if tool["name"] in STEP_TOOLS[step]]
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
            # STEP B: the second lock. A tool not allowed in this step is not run.
            if call.name not in STEP_TOOLS[step]:
                result = json.dumps({"error": f"{call.name} is not allowed in step {step}"})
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
    print("Leaf & Kettle agent (lead capture). Type /quit to leave.")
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
