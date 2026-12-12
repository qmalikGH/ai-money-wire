"""Ask a model whether a quote names a person, before the quote is stored (spec 008).

Until package 008 Claude read every quote before it was committed. The daily
run has no person in it, so a program asks Claude Haiku 5.5 one question per
quote: does this text name a person? The instructions are in name_check.md.

Only a clear "no" lets a quote pass. A "yes", a refusal, an answer cut off or
an answer not in the fixed form all count as "names a person": the quote is
not stored. This is failing closed. If the service gives no answer at all,
the caller stores the filing's answer as failed, and the next run asks again.

Every check gets one row in extraction/data/name-checks.csv. The row holds
the verdict and the tokens, never the quote.

The question goes out as a single request, not in a batch, because the
answer is needed before the quote is written to a file.
"""

import json
from pathlib import Path

import anthropic

from extraction.files import (
    DATA_FOLDER,
    FOLDER,
    MODELS,
    NAME_CHECK_LOG_NAME,
    answer_cost,
    append_row,
    checksum,
)
from extraction.service import EFFORT, Reply, failure

INSTRUCTIONS_PATH = FOLDER / "name_check.md"
LOG_NAME = NAME_CHECK_LOG_NAME
LOG_COLUMNS = [
    # The run of the answer program that asked
    "run",
    "accession",
    "model",
    # The checksum of name_check.md at the time of the check
    "instructions",
    # "no person", "names a person" or "no clear answer"
    "verdict",
    "tokens_in",
    "tokens_out",
    # Dollars, at the usual price: a single request gets no batch discount
    "cost",
]

# The model that checks. The short name of extraction.files.MODELS
MODEL = "haiku"
# Thinking counts towards this limit. The answer itself is one word.
MAX_TOKENS = 4000

NO_PERSON = "no person"
NAMES_A_PERSON = "names a person"
NO_CLEAR_ANSWER = "no clear answer"

# The fixed form of the answer
SCHEMA = {
    "type": "object",
    "properties": {"names_a_person": {"type": "boolean"}},
    "required": ["names_a_person"],
    "additionalProperties": False,
}


def request_params(instructions: str, quote: str) -> dict:
    """One request: the instructions, then the quote between its tags."""
    return {
        "model": MODELS[MODEL][0],
        "max_tokens": MAX_TOKENS,
        "system": instructions,
        "messages": [{"role": "user", "content": f"<passage>\n{quote}\n</passage>"}],
        "output_config": {
            "effort": EFFORT,
            "format": {"type": "json_schema", "schema": SCHEMA},
        },
    }


class NameService:
    """Sends one question to the model and waits for its answer."""

    def __init__(self, client=None):
        self.client = client or anthropic.Anthropic()

    def ask(self, instructions: str, quote: str) -> Reply:
        """The model's reply. Raises ServiceFailed if none came."""
        try:
            message = self.client.messages.create(**request_params(instructions, quote))
        except anthropic.APIError as error:
            raise failure(error) from None
        text = next((b.text for b in message.content if b.type == "text"), "")
        return Reply(
            stop_reason=message.stop_reason or "",
            text=text,
            tokens_in=message.usage.input_tokens,
            tokens_out=message.usage.output_tokens,
        )


def verdict_of(reply: Reply) -> str:
    """What a reply says. Only a clear "false" is "no person"."""
    if reply.stop_reason in ("refusal", "max_tokens"):
        return NO_CLEAR_ANSWER
    try:
        answer = json.loads(reply.text)
    except json.JSONDecodeError:
        return NO_CLEAR_ANSWER
    if not isinstance(answer, dict):
        return NO_CLEAR_ANSWER
    if answer.get("names_a_person") is False:
        return NO_PERSON
    if answer.get("names_a_person") is True:
        return NAMES_A_PERSON
    return NO_CLEAR_ANSWER


class NameCheck:
    """Checks the quotes of one run of the answer program, and logs each check."""

    def __init__(
        self,
        service: NameService,
        run: str,
        data_folder: Path = DATA_FOLDER,
        instructions_path: Path = INSTRUCTIONS_PATH,
    ):
        self.service = service
        self.run = run
        self.log_path = Path(data_folder) / LOG_NAME
        self.instructions = Path(instructions_path).read_text()

    def passes(self, accession: str, quote: str) -> bool:
        """True only if the model answered that the quote names no person.

        Raises ServiceFailed if the service gave no answer. Then nothing is logged.
        """
        reply = self.service.ask(self.instructions, quote)
        verdict = verdict_of(reply)
        append_row(
            {
                "run": self.run,
                "accession": accession,
                "model": MODEL,
                "instructions": checksum(self.instructions),
                "verdict": verdict,
                "tokens_in": reply.tokens_in,
                "tokens_out": reply.tokens_out,
                "cost": round(
                    answer_cost(MODEL, reply.tokens_in, reply.tokens_out, batch=False),
                    6,
                ),
            },
            self.log_path,
            LOG_COLUMNS,
        )
        return verdict == NO_PERSON
