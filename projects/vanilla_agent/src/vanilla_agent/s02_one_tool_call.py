"""One tool call: the model asks for a tool, our code runs it, the model answers.

Run it:  uv run python -m vanilla_agent.s02_one_tool_call "How much is your oolong?"
"""
import json
import sys

from dotenv import load_dotenv
from openai import OpenAI

from vanilla_agent.config import MODEL

INSTRUCTIONS = (
    "You are the support agent for Leaf & Kettle, a small made-up tea shop. "
    "Use the look_up_tea tool for prices and stock. Prices are in GBP. Keep answers short."
)

# 1. The real function. Only OUR code runs it.
TEAS = {
    "green": {"price": 8.50, "in_stock": 12},
    "black": {"price": 6.00, "in_stock": 30},
    "oolong": {"price": 12.00, "in_stock": 0},
}


def look_up_tea(tea: str) -> str:
    return json.dumps(TEAS[tea])  # the result goes back to the model as a string


# 2. The description. The model reads THIS, never the function above.
TOOLS = [
    {
        "type": "function",
        "name": "look_up_tea",
        "description": "Get the price (in GBP) and stock of one tea sold by Leaf & Kettle.",
        "parameters": {
            "type": "object",
            "properties": {"tea": {"type": "string", "enum": ["green", "black", "oolong"]}},
            "required": ["tea"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]


def ask(client, question: str) -> str:
    history = [{"role": "user", "content": question}]

    # 3. Call 1: the model may ask for a tool.
    response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
    history += response.output  # keep the function_call (and any reasoning) items

    # 4. Run every tool the model asked for.
    for item in response.output:
        if item.type == "function_call":
            args = json.loads(item.arguments)  # '{"tea": "oolong"}' -> {"tea": "oolong"}
            result = look_up_tea(**args)
            print(f"model asks:  {item.name} {item.arguments}")
            print(f"tool result: {result}")
            history.append({"type": "function_call_output", "call_id": item.call_id, "output": result})

    # 5. Call 2: the model reads the results and answers.
    response = client.responses.create(model=MODEL, instructions=INSTRUCTIONS, tools=TOOLS, input=history)
    return response.output_text


if __name__ == "__main__":
    load_dotenv()  # puts OPENAI_API_KEY from .env into the environment
    question = " ".join(sys.argv[1:]) or "How much is your oolong?"
    print(f"answer:      {ask(OpenAI(), question)}")
