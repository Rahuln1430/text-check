"""Detection rules for the cyberbullying text check.

This file is the only place you need to edit to make the detector
stronger. Each category has:

  weight   how many risk points one strong ("notable") match adds.
           A single mild insult should stay low; threats and doxxing
           have the highest weights, so they reach "High" on their own.
  rules    plain terms or regular expressions, each with:
             strength - "mild" (x0.5), "notable" (x1), "severe" (x1.6)
             reason   - short plain-English text shown next to the phrase

Terms are matched case-insensitively and must stand alone as a whole
word (so "ass" does not match "class"). Add plural forms explicitly.
Patterns are Python regular expressions and are matched globally.

The lists are illustrative, not complete. Treat this as a spelling
checker for harmful language, not as an authority.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Union


@dataclass(frozen=True)
class TermRule:
    terms: Sequence[str]
    strength: str
    reason: str


@dataclass(frozen=True)
class PatternRule:
    pattern: str
    strength: str
    reason: str
    # Extra regex flags, for example re.IGNORECASE. Global matching is always on.
    flags: int = 0
    # Optional extra check on the matched text, for example a digit count.
    is_valid: Optional[Callable[[str], bool]] = None


Rule = Union[TermRule, PatternRule]


@dataclass(frozen=True)
class Category:
    id: str
    label: str
    blurb: str
    weight: int
    rules: Sequence[Rule]


def _is_phone(match: str) -> bool:
    """A real number has 7 to 15 digits. This skips dates and prices."""
    digits = sum(char.isdigit() for char in match)
    return 7 <= digits <= 15


CATEGORIES: Sequence[Category] = [
    Category(
        id="insult",
        label="Insults and name-calling",
        blurb="Rude labels, put-downs and words that attack a person.",
        # Low weight: one insult alone should not look like a serious case.
        weight=24,
        rules=[
            TermRule(
                terms=(
                    "stupid", "dumb", "dummy", "idiot", "idiotic", "moron", "loser",
                    "losers", "pathetic", "worthless", "useless", "freak", "weirdo",
                ),
                strength="mild",
                reason="This is a put-down aimed at a person.",
            ),
            TermRule(
                terms=(
                    "ugly", "fat", "disgusting", "trash", "garbage", "clown",
                    "failure", "crybaby", "snowflake", "psycho",
                ),
                strength="notable",
                reason="This attacks a person's looks, worth or character.",
            ),
            TermRule(
                # Strong ableist and sexist slurs. They are listed only so the
                # detector can find them. Keep additions in the same spirit.
                terms=("retard", "retarded", "spastic", "bitch", "bastard", "scum"),
                strength="severe",
                reason="This is a strong insult or slur.",
            ),
            PatternRule(
                # "you are such a loser". Marked mild so the individual word still
                # carries the weight and one insult stays low.
                pattern=(
                    r"you(?:'re| are| r)\s+(?:so|such a|a|an)?\s*"
                    r"(?:stupid|dumb|idiot|loser|fat|ugly|pathetic|worthless)"
                ),
                strength="mild",
                reason="This directly labels the reader with an insult.",
                flags=re.IGNORECASE,
            ),
        ],
    ),
    Category(
        id="threat",
        label="Threats",
        blurb="Words that promise harm, violence or that push someone to self-harm.",
        # Highest weight: one clear threat should read as High risk.
        weight=50,
        rules=[
            TermRule(
                terms=(
                    "kill you", "hurt you", "beat you up", "punch you",
                    "smash your face", "you're dead", "youre dead", "ur dead",
                    "watch your back", "i will find you", "ill find you",
                    "you will regret this", "you'll regret this", "kys",
                    "kill yourself", "go die", "go kill yourself",
                ),
                strength="severe",
                reason="This is a direct threat or a call to self-harm.",
            ),
            PatternRule(
                # Imperative threat: "I will / I'll / I'm gonna + harm verb".
                pattern=(
                    r"\bi(?:'ll| will| am going to| am gonna|'m gonna| gonna)\s+"
                    r"(?:find|hurt|kill|beat|punch|hit|stab|smash|end|destroy|come for)\b"
                ),
                strength="severe",
                reason="A promise of future harm, which is a threat.",
                flags=re.IGNORECASE,
            ),
            PatternRule(
                # Conditional threat: "if you don't ... you'll be sorry / get hurt".
                pattern=(
                    r"\bif you (?:don't|dont|do not|keep|say|post|tell)\b"
                    r"[^.!?\n]{0,70}"
                    r"\b(?:regret|sorry|pay for it|get hurt|be hurt|find out)\b"
                ),
                strength="notable",
                reason="This threatens a bad result if the reader does not obey.",
                flags=re.IGNORECASE,
            ),
            TermRule(
                terms=(
                    "you better watch out", "you'd better watch out",
                    "i know where you live", "i'll come for you", "ill come for you",
                ),
                strength="severe",
                reason="This suggests tracking or coming after the reader.",
            ),
        ],
    ),
    Category(
        id="harassment",
        label="Harassment and repeated targeting",
        blurb="Pressure, repeated attacks and demands that someone stop or leave.",
        weight=28,
        rules=[
            TermRule(
                terms=(
                    "stop texting me", "stop messaging me", "stop bothering",
                    "leave me alone", "i told you to stop", "why do you keep",
                    "you never stop", "you always do this", "you always ruin",
                    "keep spamming", "stop spamming", "why are you still here",
                ),
                strength="mild",
                reason="This shows pressure or repeated contact.",
            ),
            PatternRule(
                pattern=(
                    r"\b(?:again and again|over and over|every single day|"
                    r"every time you|all day long)\b"
                ),
                strength="mild",
                reason="This describes repeated behaviour rather than a one-off comment.",
                flags=re.IGNORECASE,
            ),
            TermRule(
                terms=(
                    "i'll keep messaging", "ill keep messaging", "i will keep messaging",
                    "i'll keep calling", "i will keep calling", "i'll keep posting",
                    "i will keep posting", "i'll send it to everyone",
                    "i will send it to everyone",
                ),
                strength="notable",
                reason="This promises ongoing unwanted contact or sharing.",
            ),
        ],
    ),
    Category(
        id="hate",
        label="Hate speech about a group",
        blurb="Attacks on a group because of who they are.",
        weight=36,
        rules=[
            TermRule(
                # Group-hate phrases. Real slurs are not needed to show the idea,
                # but you can add the ones you see in your community.
                terms=(
                    "go back to your country", "your kind", "you people",
                    "illegal alien", "illegal aliens", "terrorist", "terrorists",
                    "subhuman", "vermin", "should be banned from this country",
                    "don't belong here", "dont belong here",
                ),
                strength="notable",
                reason="This attacks or excludes a group of people.",
            ),
            PatternRule(
                # "all women are ...", "all Muslims should ..."
                pattern=(
                    r"\b(?:all|every)\s+(?:women|men|girls|boys|muslims|jews|christians|"
                    r"hindus|sikhs|immigrants|refugees|black people|white people|"
                    r"asian people|gay people|trans people|disabled people|poor people)\b"
                    r"[^.!?\n]{0,60}\b(?:are|is|should|must|deserve)\b"
                ),
                strength="notable",
                reason="This makes a hostile claim about a whole group.",
                flags=re.IGNORECASE,
            ),
            PatternRule(
                pattern=(
                    r"\b(?:women|men|muslims|jews|immigrants|refugees|gay people|"
                    r"trans people|black people|asian people)\s+"
                    r"(?:should (?:all )?(?:be killed|die|leave|be banned)|"
                    r"deserve to (?:die|suffer))\b"
                ),
                strength="severe",
                reason="This expresses hatred or a wish for harm against a group.",
                flags=re.IGNORECASE,
            ),
        ],
    ),
    Category(
        id="exclusion",
        label="Exclusion",
        blurb="Being pushed out of a group, chat or activity on purpose.",
        # Lowest weight: exclusion is hurtful but often less severe alone.
        weight=16,
        rules=[
            TermRule(
                terms=(
                    "nobody likes you", "no one likes you", "nobody wants you here",
                    "no one wants you here", "we don't want you", "we dont want you",
                    "you can't sit with us", "you cant sit with us",
                    "you're not invited", "youre not invited",
                    "we're not friends anymore", "were not friends anymore",
                    "get out of our chat", "leave the group", "find new friends",
                    "nobody asked you", "no one asked you",
                ),
                strength="notable",
                reason="This pushes the reader out of the group.",
            ),
            TermRule(
                terms=("go away", "shut up", "get lost", "nobody cares", "no one cares"),
                strength="mild",
                reason="This dismisses or pushes the reader away.",
            ),
        ],
    ),
    Category(
        id="sexual",
        label="Sexual harassment",
        blurb="Sexual comments, requests for images, or sexual name-calling.",
        weight=40,
        rules=[
            TermRule(
                terms=(
                    "send nudes", "send me nudes", "nudes", "nude pic", "nude pics",
                    "naked pics", "send pics", "dick pic", "dick pics",
                    "show me your body", "show me your boobs", "sext me", "sexting",
                    "i wanna see you naked", "i want to see you naked",
                ),
                strength="notable",
                reason="This asks for sexual images or sexual contact.",
            ),
            TermRule(
                terms=("slut", "whore", "skank", "hoe", "thot"),
                strength="severe",
                reason="This is a sexual insult aimed at a person.",
            ),
            PatternRule(
                pattern=(
                    r"\byou(?:'d| would)\s+(?:look|be)\s+(?:better|hot|sexy)\b"
                    r"[^.!?\n]{0,40}\b(?:naked|without clothes|in bed)\b"
                ),
                strength="notable",
                reason="This makes a sexual comment about the reader's body.",
                flags=re.IGNORECASE,
            ),
        ],
    ),
    Category(
        id="shaming",
        label="Shaming and humiliation",
        blurb="Mocking someone in public, spreading embarrassment or threats to expose.",
        weight=16,
        rules=[
            TermRule(
                terms=(
                    "everyone is laughing at you", "everyone's laughing at you",
                    "we're all laughing at you", "we are all laughing at you",
                    "you should be ashamed", "you embarrassed yourself", "what a joke",
                    "you're a joke", "youre a joke", "you ruined everything",
                    "they all saw", "everyone saw what you did",
                    "you made a fool of yourself", "cringe",
                ),
                strength="notable",
                reason="This mocks or humiliates the reader in front of others.",
            ),
            PatternRule(
                pattern=(
                    r"\b(?:i'll|i will|i'm going to|im going to|we'll|we will|"
                    r"we're going to)\s+(?:post|share|send|expose|leak|screenshot)\b"
                    r"[^.!?\n]{0,60}"
                    r"\b(?:everywhere|to everyone|to the group|online|screenshot|"
                    r"photo|picture|video)\b"
                ),
                strength="severe",
                reason="This threatens to spread private or embarrassing material.",
                flags=re.IGNORECASE,
            ),
            TermRule(
                terms=(
                    "meme of you", "screenshot of you", "expose you", "exposed you",
                    "everyone will see", "i'll post it", "ill post it",
                ),
                strength="notable",
                reason="This threatens public embarrassment.",
            ),
        ],
    ),
    Category(
        id="doxxing",
        label="Doxxing (private information)",
        blurb="Phone numbers, emails, addresses, school names or other private details.",
        # Near the top: sharing private details is serious and hard to undo.
        weight=48,
        rules=[
            PatternRule(
                # Phone numbers: 7 or more digits with optional spaces, dots,
                # dashes and brackets. The check skips years and prices.
                pattern=r"(?<![\d+])(?:\+?\d[\d\s().-]{6,}\d)(?!\d)",
                strength="notable",
                reason="This looks like a phone number.",
                is_valid=_is_phone,
            ),
            PatternRule(
                pattern=r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}",
                strength="notable",
                reason="This looks like an email address.",
                flags=re.IGNORECASE,
            ),
            PatternRule(
                # Street address: a house number, words, then a street type.
                pattern=(
                    r"\b\d{1,5}\s+(?:[A-Za-z][A-Za-z.'-]*\s+){1,4}"
                    r"(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|court|ct|way|"
                    r"close|boulevard|blvd|terrace|place|pl)\b"
                ),
                strength="notable",
                reason="This looks like a home address.",
                flags=re.IGNORECASE,
            ),
            PatternRule(
                # Named school, college or university (capitalised name required).
                pattern=(
                    r"\b(?:[A-Z][A-Za-z'.-]+\s+){1,3}"
                    r"(?:High School|School|College|Academy|University)\b"
                ),
                strength="notable",
                reason="This names a school, which can identify where someone goes.",
            ),
            PatternRule(
                # UK postcode, for example "SW1A 1AA".
                pattern=r"\b[A-Z]{1,2}\d{1,2}[A-Z]?\s?\d[A-Z]{2}\b",
                strength="notable",
                reason="This looks like a postcode.",
            ),
            TermRule(
                terms=(
                    "home address", "my address is", "her address is", "his address is",
                    "their address is", "lives at", "she lives on", "he lives on",
                    "find his house", "find her house", "home phone number",
                    "her number is", "his number is",
                ),
                strength="notable",
                reason="This points to where someone lives or how to reach them privately.",
            ),
        ],
    ),
]
