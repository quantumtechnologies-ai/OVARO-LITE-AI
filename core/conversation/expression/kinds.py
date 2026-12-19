"""Categories (what kind of line) and tones (how the user seems to feel)."""
from enum import Enum


class Category(str, Enum):
    WAKE = "wake"
    ACK = "ack"
    CASUAL = "casual"
    HUMOR = "humor"
    SURPRISE = "surprise"
    THOUGHTFUL = "thoughtful"
    CALM = "calm"            # frustrated user
    PATIENT = "patient"      # confused user
    POSITIVE = "positive"    # good news
    TECHNICAL = "technical"  # technical question


class Tone(str, Enum):
    NEUTRAL = "neutral"
    PLAYFUL = "playful"
    SERIOUS = "serious"
    CONFUSED = "confused"
    HAPPY = "happy"
    FRUSTRATED = "frustrated"
    TECHNICAL = "technical"


# Tones that must never receive slang-heavy / joking registers.
_SAFE_REMAP = {
    Tone.SERIOUS: Category.THOUGHTFUL,
    Tone.FRUSTRATED: Category.CALM,
    Tone.CONFUSED: Category.PATIENT,
    Tone.TECHNICAL: Category.TECHNICAL,
}
_REMAPPED = frozenset({
    Category.ACK, Category.CASUAL, Category.HUMOR,
    Category.SURPRISE, Category.POSITIVE,
})


def resolve_category(requested: Category, tone: Tone) -> Category:
    """Override a requested category when the user's tone makes it unsafe."""
    if tone in _SAFE_REMAP and requested in _REMAPPED:
        return _SAFE_REMAP[tone]
    return requested
