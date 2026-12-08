"""The agent loop: call the model, run its tools, and repeat until it stops asking for tools.

Run it:  uv run python -m vanilla_agent.s03_agent_loop
"""
import json

from dotenv import load_dotenv
from openai import OpenAI

from vanilla_agent.config import MODEL

INSTRUCTIONS = (
    "You are the support agent for Leaf & Kettle, a small made-up tea shop. "
    "Use the tools for tea names, prices and stock. Never guess them. "
    "Prices are in GBP. Keep answers short."
)

# 1. The real functions. Only OUR code runs them.
TEAS = {
    "green": {"price": 8.50, "in_stock": 12},
    "black": {"price": 6.00, "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}


def list_teas() -> str:
    return json.dumps(list(TEAS))  # '["green", "black", "oolong"]'


def look_up_tea(tea: str) -> str:
    return json.dumps(TEAS[tea])  # an unknown tea raises KeyError (kept on purpose, section 4 fixes it)


# The model sends a tool NAME. This dict turns the name into the function to run.
TOOL_FUNCTIONS = {"list_teas": list_teas, "look_up_tea": look_up_tea}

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
            "properties": {"tea": {"type": "string"}},  # no enum: the model must call list_teas first
            "required": ["tea"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


def run_agent(client, history: list) -> tuple[str, int]:
    """Run rounds until the model stops asking for tools. Returns (answer, number of rounds)."""
    rounds = 0
    while True:
        rounds += 1
        print(f"--- round {rounds} ---")

        # 3. Call the model with everything so far.
        response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
        history += response.output  # adds to the SAME list main() holds, so the chat remembers

        # 4. The stop rule: no tool requests means this is the final answer.
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text, rounds

        # 5. Run every tool the model asked for. Then go round again.
        for call in calls:
            function = TOOL_FUNCTIONS[call.name]  # "look_up_tea" -> look_up_tea
            result = function(**json.loads(call.arguments))  # '{"tea": "black"}' -> look_up_tea(tea="black")
            print(f"model asks:  {call.name} {call.arguments}")
            print(f"tool result: {result}")
            history.append({"type": "function_call_output", "call_id": call.call_id, "output": result})


def main(input_fn=input, client=None) -> None:
    """The chat. One history for the whole chat, so the agent remembers earlier questions."""
    if client is None:
        load_dotenv()  # puts OPENAI_API_KEY from .env into the environment
        client = OpenAI()

    history = []
    print("Leaf & Kettle agent. Type /quit to leave.")
    while True:
        question = input_fn("you: ")
        if question.strip() == "/quit":
            break
        history.append({"role": "user", "content": question})
        answer, rounds = run_agent(client, history)
        print(f"answer ({rounds} rounds): {answer}")


if __name__ == "__main__":
    main()
