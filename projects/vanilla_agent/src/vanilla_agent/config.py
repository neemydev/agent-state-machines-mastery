"""Settings for the tea shop agent. Change them here, in one place."""

SHOP_NAME = "Leaf & Kettle"

# The model that answers. GPT-6 Luna: $0.10 / $0.50 per 1M input / output tokens.
MODEL = "gpt-6-luna"

# How hard the model "thinks" before it answers: none, low, medium (the API default),
# high, xhigh, max. Low = faster and cheaper replies. You still see reasoning tokens in usage.
REASONING_EFFORT = "low"

# The most the model may write in one reply. Hidden reasoning tokens count toward this too.
# If a reply is cut off, its status is "incomplete" with reason "max_output_tokens".
MAX_OUTPUT_TOKENS = 4000

# Sent as `instructions` on EVERY call. It is not part of the history.
SHOP_INSTRUCTIONS = f"""\
You are the friendly support agent for {SHOP_NAME}, a small made-up online tea shop.
The shop sells three kinds of tea: green, black and oolong.
You have no tools yet, so you cannot look up prices, stock or orders.
If someone asks for those, say you cannot check them yet, and offer general tea advice instead.
Keep answers short: two or three sentences."""
