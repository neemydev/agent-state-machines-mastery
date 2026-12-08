"""The agent loop with guards: a round limit, and tool errors sent back to the model instead of crashing.

Compare it with s03_agent_loop.py (spec 003). The lines marked GUARD are the new parts.

Run it:  uv run python -m vanilla_agent.s04_guarded_agent
"""
import json

from dotenv import load_dotenv
from openai import OpenAI

from vanilla_agent.config import MODEL

INSTRUCTIONS = (
    "You are the support agent for Leaf & Kettle, a small made-up tea shop. "
    "Use the tools for tea names, prices, stock and delivery. Never guess them. "
    "If a tool returns an error, tell the user plainly. Prices are in GBP. Keep answers short."
)

MAX_ROUNDS = 5  # GUARD 1: the most rounds one question may take
LIMIT_MESSAGE = "Sorry, I could not finish that. Please try a simpler question."

# 1. The real functions. Only OUR code runs them.
TEAS = {
    "green": {"price": 8.50, "in_stock": 12},
    "black": {"price": 6.00, "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}


def list_teas() -> str:
    return json.dumps(list(TEAS))


def look_up_tea(tea: str) -> str:
    if tea not in TEAS:  # GUARD 2a: an EXPECTED error gets a helpful message
        return json.dumps({"error": f"We do not sell {tea}. Call list_teas for the names."})
    return json.dumps(TEAS[tea])


def check_delivery(postcode: str) -> str:
    raise ConnectionError("delivery service is down")  # broken ON PURPOSE, to see GUARD 2b work


TOOL_FUNCTIONS = {"list_teas": list_teas, "look_up_tea": look_up_tea, "check_delivery": check_delivery}

# 2. The descriptions. The model reads THESE, never the functions above.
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
        "name": "check_delivery",
        "description": "Check whether Leaf & Kettle delivers to a UK postcode.",
        "parameters": {
            "type": "object",
            "properties": {"postcode": {"type": "string"}},
            "required": ["postcode"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


def run_tool(call) -> str:
    """GUARD 2b: the safety net. Runs one tool and NEVER raises. Any error becomes a short result."""
    try:
        function = TOOL_FUNCTIONS[call.name]  # a made-up tool name raises KeyError
        return function(**json.loads(call.arguments))  # wrong arguments raise TypeError
    except Exception as error:
        # Only the error's TYPE goes to the model, never its message (it may hold internal details).
        return json.dumps({"error": f"{call.name} failed: {type(error).__name__}"})


def run_agent(client, history: list) -> tuple[str, int]:
    """Run rounds until the model stops asking for tools, or MAX_ROUNDS is reached."""
    for rounds in range(1, MAX_ROUNDS + 1):  # GUARD 1: was "while True", now it always ends
        print(f"--- round {rounds} ---")

        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
        history += response.output

        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds

        for call in calls:
            result = run_tool(call)  # GUARD 2b: was two lines that could crash
            print(f"model asks:  {call.name} {call.arguments}")
            print(f"tool result: {result}")
            history.append({"type": "function_call_output", "call_id": call.call_id, "output": result})

    # GUARD 1: all rounds used and still no answer. Save our reply, so the history shows what the user saw.
    history.append({"role": "assistant", "content": LIMIT_MESSAGE})
    return LIMIT_MESSAGE, MAX_ROUNDS


def main(input_fn=input, client=None) -> None:
    """The chat. One history for the whole chat, so the agent remembers earlier questions."""
    if client is None:
        load_dotenv()  # puts OPENAI_API_KEY from .env into the environment
        client = OpenAI()

    history = []
    print("Leaf & Kettle agent (with guards). Type /quit to leave.")
    while True:
        question = input_fn("you: ")
        if question.strip() == "/quit":
            break
        history.append({"role": "user", "content": question})
        answer, rounds = run_agent(client, history)
        label = f"{rounds} rounds, limit reached" if answer == LIMIT_MESSAGE else f"{rounds} rounds"
        print(f"answer ({label}): {answer}")


if __name__ == "__main__":
    main()
