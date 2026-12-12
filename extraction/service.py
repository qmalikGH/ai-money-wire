"""The connection to Anthropic's API: what is sent, and what comes back (spec 004).

The requests of a run go out together through the Batch API, at half the
usual price. A batch is answered within 24 hours, mostly within an hour.

The key comes from the environment variable ANTHROPIC_API_KEY: on Q's machine
from .env. In the cloud session the settings of the cloud environment hold it
as MONEY_MAP_API_KEY, and the command that starts a run hands it on under this
name (see .env.example). A program that finds the variable empty sends nothing. No program prints the
key or writes it to a file or a log.
"""

import os
import time
from dataclasses import dataclass

import anthropic

from source_check.text import Document

# Thinking counts towards this limit. A label and a quote need far less.
MAX_TOKENS = 16000
# How much the model thinks before it answers, the same for every model
# (spec 004, "Other decisions")
EFFORT = "medium"
# How long to wait between two looks at a batch that is not done yet
WAIT_SECONDS = 30
# How long the daily run waits for a batch before it ends as "waiting"
# (spec 008, "Other decisions"). The next run reads the answers.
DAILY_WAIT_SECONDS = 120 * 60

# The fixed form of an answer. The service makes the model answer in it.
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": ["yes", "borderline", "no"]},
        "quote": {"type": "string"},
        "document": {"type": "string"},
    },
    "required": ["label", "quote", "document"],
    "additionalProperties": False,
}


# The reason stored when the service refuses a filing as too long. The next
# run then asks for it in part (spec 009).
TOO_LONG = "the filing is too long for the model"


class KeyMissing(Exception):
    pass


class ServiceFailed(Exception):
    """The service did not take a batch, or did not give its answers.

    The message names the kind of error and its status, never the key.
    """


def failure(error: anthropic.APIError) -> ServiceFailed:
    status = getattr(error, "status_code", None)
    name = type(error).__name__
    return ServiceFailed(name if status is None else f"{name}, status {status}")


def check_key(environ=None) -> None:
    """Stops the program if ANTHROPIC_API_KEY is empty. Never shows the value."""
    environ = os.environ if environ is None else environ
    if not environ.get("ANTHROPIC_API_KEY", "").strip():
        raise KeyMissing(
            "ANTHROPIC_API_KEY is not set, see .env.example. No request was sent."
        )


def filing_text(accession: str, docs: list[Document]) -> str:
    """The cut of a filing as the model reads it: each document in its own tags."""
    parts = [f"The filing {accession}."]
    for doc in docs:
        parts.append(
            f'<document file="{doc.file_name}" type="{doc.type}">\n{doc.text}\n</document>'
        )
    return "\n\n".join(parts)


def request_params(
    model_id: str, instructions: str, text: str, schema: dict = ANSWER_SCHEMA
) -> dict:
    """One request: the instructions, then the filing, and the fixed form of the answer."""
    return {
        "model": model_id,
        "max_tokens": MAX_TOKENS,
        "system": instructions,
        "messages": [{"role": "user", "content": text}],
        "output_config": {
            "effort": EFFORT,
            "format": {"type": "json_schema", "schema": schema},
        },
    }


@dataclass
class Reply:
    """What came back for one request. An error, or the model's text with its tokens."""

    error: str = ""
    stop_reason: str = ""
    text: str = ""
    tokens_in: int = 0
    tokens_out: int = 0


def reply_of(result) -> Reply:
    """The Reply for one result of a batch."""
    if result.type == "errored":
        error = result.error.error
        # The service says how many tokens the request has. Only the fact is kept
        message = getattr(error, "message", "") or ""
        if error.type == "invalid_request_error" and "too long" in message:
            return Reply(error=TOO_LONG)
        return Reply(error=f"error from the service: {error.type}")
    if result.type != "succeeded":
        # "canceled" or "expired"
        return Reply(error=f"the request was {result.type}")
    message = result.message
    text = next((block.text for block in message.content if block.type == "text"), "")
    return Reply(
        stop_reason=message.stop_reason or "",
        text=text,
        tokens_in=message.usage.input_tokens,
        tokens_out=message.usage.output_tokens,
    )


class BatchService:
    """Sends requests through the Batch API and waits for their answers."""

    def __init__(self, client=None, sleep=time.sleep, max_wait_seconds=None):
        self.client = client or anthropic.Anthropic()
        self.sleep = sleep
        # Without a limit, a run waits until the batch has ended. The limit
        # counts for all batches of a run together.
        self.max_wait_seconds = max_wait_seconds
        self.waited = 0

    def create(self, requests: dict[str, dict]) -> str:
        """Sends one batch. The keys of `requests` come back with the answers."""
        try:
            batch = self.client.messages.batches.create(
                requests=[
                    {"custom_id": custom_id, "params": params}
                    for custom_id, params in requests.items()
                ]
            )
        except anthropic.APIError as error:
            raise failure(error) from None
        return batch.id

    def results(self, batch_id: str) -> dict[str, Reply]:
        """Waits until the batch has ended, then returns a Reply for each request."""
        try:
            while True:
                batch = self.client.messages.batches.retrieve(batch_id)
                if batch.processing_status == "ended":
                    break
                if (
                    self.max_wait_seconds is not None
                    and self.waited >= self.max_wait_seconds
                ):
                    raise ServiceFailed(
                        f"not ended after {self.waited // 60} minutes of waiting"
                    )
                self.waited += WAIT_SECONDS
                counts = batch.request_counts
                print(
                    f"Batch {batch_id}: {counts.processing} processing, "
                    f"{counts.succeeded} done. Waiting {WAIT_SECONDS} seconds.",
                    flush=True,
                )
                self.sleep(WAIT_SECONDS)
            # The results come in any order, so they are kept by their key.
            return {
                item.custom_id: reply_of(item.result)
                for item in self.client.messages.batches.results(batch_id)
            }
        except anthropic.APIError as error:
            raise failure(error) from None
