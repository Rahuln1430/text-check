"""Rule-based cyberbullying classifier, in Python.

It is a text check, not a clinical assessment or a final judgement.
"""

from __future__ import annotations

import math

def risk_percent(weighted_hits: float) -> int:
    # 0 hits -> 0%, 3 points -> ~63%, 6 points -> ~86%
    return round(100 * (1 - math.exp(-weighted_hits / 3)))
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import List, Optional, Sequence

from .rules import CATEGORIES, Category, PatternRule, TermRule

STRENGTH_FACTOR = {"mild": 0.5, "notable": 1.0, "severe": 1.6}

# Each extra match in a category adds this much (up to a cap).
REPEAT_BOOST = 0.25
MAX_BOOST_MATCHES = 4

# When highlights overlap, the category with the higher number wins.
PRIORITY = {
    "threat": 8,
    "doxxing": 7,
    "sexual": 6,
    "hate": 5,
    "harassment": 4,
    "shaming": 3,
    "exclusion": 2,
    "insult": 1,
}

LEVEL_TEXT = {
    "Low": (
        "Few or no warning signs were found. This does not prove the text is "
        "harmless, so trust your own sense of how it feels."
    ),
    "Medium": (
        "Some harmful language is present. The message may hurt or intimidate "
        "the person who reads it."
    ),
    "High": (
        "Clear signs of serious harm were found. Treat this as a real problem "
        "and use the next steps below."
    ),
}


@dataclass
class Flag:
    category_id: str
    category_label: str
    phrase: str
    start: int
    end: int
    strength: str
    reason: str
    # True when the flag comes from this module, not from a rule in rules.py.
    derived: bool = False


@dataclass
class CategoryResult:
    id: str
    label: str
    blurb: str
    weight: int
    score: int = 0
    matches: List[Flag] = field(default_factory=list)


@dataclass
class Segment:
    text: str
    category_id: Optional[str] = None
    label: Optional[str] = None


@dataclass
class Analysis:
    score: int
    level: str
    summary: str
    categories: List[CategoryResult]
    flags: List[Flag]
    segments: List[Segment]
    words: int
    characters: int


def _round(value: float) -> int:
    """Round half up, like Math.round in JavaScript."""
    return int(math.floor(value + 0.5))


@lru_cache(maxsize=None)
def _term_pattern(term: str) -> re.Pattern[str]:
    """Whole-word, whitespace-tolerant matcher for a plain term."""
    words = term.split()
    body = r"\s+".join(re.escape(word) for word in words)
    return re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])", re.IGNORECASE)


def _collect_matches(original: str, category: Category) -> List[Flag]:
    found: List[Flag] = []
    seen = set()

    def add(phrase: str, start: int, end: int, strength: str, reason: str) -> None:
        key = (category.id, start, end)
        if key in seen:
            return
        seen.add(key)
        found.append(
            Flag(
                category_id=category.id,
                category_label=category.label,
                phrase=phrase,
                start=start,
                end=end,
                strength=strength,
                reason=reason,
            )
        )

    for rule in category.rules:
        if isinstance(rule, TermRule):
            for term in rule.terms:
                for match in _term_pattern(term).finditer(original):
                    add(
                        original[match.start():match.end()],
                        match.start(),
                        match.end(),
                        rule.strength,
                        rule.reason,
                    )
            continue

        assert isinstance(rule, PatternRule)
        # Patterns run on the original text so capitalised names still match.
        regex = re.compile(rule.pattern, rule.flags)
        for match in regex.finditer(original):
            phrase = match.group(0)
            if not phrase.strip():
                continue
            if rule.is_valid is not None and not rule.is_valid(phrase):
                continue
            add(phrase, match.start(), match.end(), rule.strength, rule.reason)

    return found


def _build_segments(text: str, flags: Sequence[Flag]) -> List[Segment]:
    """Merge overlapping highlights, keeping the more serious category."""
    ordered = sorted(
        flags,
        key=lambda flag: (
            flag.start,
            -PRIORITY[flag.category_id],
            -(flag.end - flag.start),
        ),
    )

    chosen: List[Flag] = []
    last_end = 0
    for flag in ordered:
        if flag.start < last_end:
            continue
        chosen.append(flag)
        last_end = flag.end

    segments: List[Segment] = []
    cursor = 0
    for flag in chosen:
        if flag.start > cursor:
            segments.append(Segment(text=text[cursor:flag.start]))
        segments.append(
            Segment(
                text=text[flag.start:flag.end],
                category_id=flag.category_id,
                label=flag.category_label,
            )
        )
        cursor = flag.end
    if cursor < len(text):
        segments.append(Segment(text=text[cursor:]))
    return segments


def analyse_text(text: str) -> Analysis:
    text = text or ""

    categories: List[CategoryResult] = []
    for category in CATEGORIES:
        matches = sorted(_collect_matches(text, category), key=lambda flag: flag.start)
        categories.append(
            CategoryResult(
                id=category.id,
                label=category.label,
                blurb=category.blurb,
                weight=category.weight,
                matches=matches,
            )
        )

    # Repeated targeting: if the same insult is used more than once, add one
    # harassment flag on the second use. This keeps a single mild word low.
    insults = next((item for item in categories if item.id == "insult"), None)
    harassment = next((item for item in categories if item.id == "harassment"), None)
    if insults is not None and harassment is not None:
        counts: dict[str, int] = {}
        for match in sorted(insults.matches, key=lambda flag: flag.start):
            key = match.phrase.lower().strip()
            counts[key] = counts.get(key, 0) + 1
            if counts[key] == 2:
                harassment.matches.append(
                    Flag(
                        category_id="harassment",
                        category_label=harassment.label,
                        phrase=match.phrase,
                        start=match.start,
                        end=match.end,
                        strength="mild",
                        reason=(
                            f'"{match.phrase}" is used more than once. '
                            "Repeated attacks are a form of harassment."
                        ),
                        derived=True,
                    )
                )
        harassment.matches.sort(key=lambda flag: flag.start)

    for result in categories:
        if not result.matches:
            continue
        max_factor = max(STRENGTH_FACTOR[match.strength] for match in result.matches)
        boost = 1 + REPEAT_BOOST * (min(len(result.matches), MAX_BOOST_MATCHES) - 1)
        result.score = min(100, _round(result.weight * max_factor * boost))

    # Combine category scores so extra categories raise the total, but a single
    # mild category stays low.
    remaining = 1.0
    for result in categories:
        remaining *= 1 - result.score / 100
    score = _round((1 - remaining) * 100)

    flags = [match for result in categories for match in result.matches]
    if flags and score < 5:
        score = 5

    level = "High" if score >= 70 else "Medium" if score >= 30 else "Low"

    return Analysis(
        score=score,
        level=level,
        summary=LEVEL_TEXT[level],
        categories=sorted(categories, key=lambda result: -result.score),
        flags=sorted(
            flags,
            key=lambda flag: (flag.start, -PRIORITY[flag.category_id]),
        ),
        segments=_build_segments(text, flags),
        words=len(text.split()),
        characters=len(text),
    )
