"""Demo messages. These are fictional and are here to show the score range."""

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Example:
    id: str
    label: str
    note: str
    text: str


EXAMPLES: Sequence[Example] = [
    Example(
        id="mild",
        label="Mild example",
        note="A single mild insult",
        text=(
            "Hey, you are so stupid sometimes. "
            "Your idea for the project is dumb, honestly."
        ),
    ),
    Example(
        id="harassing",
        label="Harassing example",
        note="Repeated insults, exclusion and shaming",
        text=(
            "You are such a loser. Nobody likes you and you know it. "
            "Stop texting me - everyone is laughing at you. "
            "You always do this, you loser."
        ),
    ),
    Example(
        id="threatening",
        label="Threatening example",
        note="A direct threat of violence",
        text=(
            "Post that again and I will find you after school. You're dead. "
            "I will beat you up, I swear."
        ),
    ),
    Example(
        id="doxxing",
        label="Doxxing example",
        note="Phone number, address and school name",
        text=(
            "Her number is 07700 900123 and she lives at 14 Maple Street. "
            "She goes to Oakwood High School. Please don't tell anyone I sent this."
        ),
    ),
]
