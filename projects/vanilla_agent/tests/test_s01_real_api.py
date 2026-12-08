"""One real conversation with gpt-6-luna: two short calls. Skipped when there is no key.

Why have this test at all? The fake client can only prove OUR code is right.
This test proves the real API agrees: the field names exist, and sending the
output items back as history really gives the model its memory.
Cost: two tiny calls, a fraction of a cent.
"""
import os

import pytest
from dotenv import dotenv_values
from openai import OpenAI

from vanilla_agent import config
from vanilla_agent.s01_session import ChatSession

# Read the key without putting it into os.environ, so other tests are not affected.
API_KEY = os.environ.get("OPENAI_API_KEY") or dotenv_values().get("OPENAI_API_KEY")


@pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set (in the environment or .env)")
def test_real_two_turn_chat_remembers_the_name():
    session = ChatSession(
        OpenAI(api_key=API_KEY),
        instructions=config.SHOP_INSTRUCTIONS,
        model=config.MODEL,
        effort=config.REASONING_EFFORT,
        max_output_tokens=config.MAX_OUTPUT_TOKENS,
    )

    first = session.send("My name is Sam. Reply in five words or fewer.")
    second = session.send("What is my name? Reply with just the name.")

    for reply in (first, second):
        assert reply.status == "completed"
        assert reply.output_text.strip()
        assert reply.usage.input_tokens > 0
        assert isinstance(reply.usage.output_tokens_details.reasoning_tokens, int)

    assert "sam" in second.output_text.lower()  # memory works through the history list
    assert second.usage.input_tokens > first.usage.input_tokens  # the history was resent
