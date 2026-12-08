"""ChatSession: one conversation with the model, and its memory.

The model remembers NOTHING between calls. So this class keeps a list, `history`,
and sends ALL of it on every call. That list is the agent's whole memory.

One turn:
    1. append the user's message to the history
    2. call the model with the whole history
    3. append ALL output items of the reply (reasoning items too, not only the text)
"""
from typing import Any

from openai.types.responses import Response


class ChatSession:
    def __init__(
        self,
        client: Any,
        *,
        instructions: str,
        model: str,
        effort: str,
        max_output_tokens: int,
    ) -> None:
        # `client` is a real `OpenAI()` client, or a fake one in tests.
        # Anything with `.responses.create(...)` works.
        self.client = client
        self.instructions = instructions
        self.model = model
        self.effort = effort
        self.max_output_tokens = max_output_tokens
        # User messages are plain dicts. Model output items are SDK objects.
        # The API accepts both kinds in `input`.
        self.history: list[Any] = []

    def send(self, text: str) -> Response:
        """Send one user message with the whole history. Return the model's reply."""
        self.history.append({"role": "user", "content": text})
        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=self.instructions,  # sent every call, never stored in history
                input=self.history,  # the WHOLE conversation so far
                max_output_tokens=self.max_output_tokens,
                reasoning={"effort": self.effort},
            )
        except BaseException:
            # The call failed (or was stopped with Ctrl+C), so there is no answer.
            # Remove the user message again. Otherwise the next call would send
            # two user messages in a row, with no answer between them.
            self.history.pop()
            raise
        # Keep EVERY output item. OpenAI's docs say to pass reasoning items back,
        # and from section 2 on the output will also hold tool calls.
        self.history.extend(response.output)
        return response
