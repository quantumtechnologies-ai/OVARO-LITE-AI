"""Tiny keyword tone heuristic. It is a hint only: if your intent engine knows
the tone better, pass it explicitly and skip this."""
import re
from .kinds import Tone

_RULES = (
    (Tone.FRUSTRATED, r"\b(not working|doesn'?t work|won'?t work|annoying|ugh+|wtf|"
                      r"frustrat\w*|keeps? (crashing|failing)|fed up|hate this|stuck)\b"),
    (Tone.SERIOUS, r"\b(serious|important|worried|anxious|sad|stressed|funeral|died|"
                   r"passed away|hospital|scared|need advice)\b"),
    (Tone.CONFUSED, r"\b(confused|confusing|don'?t (get|understand)|what do you mean|"
                    r"makes no sense|i'?m lost|huh)\b"),
    (Tone.HAPPY, r"\b(got the job|i passed|i won|it worked|finally worked|good news|"
                 r"yay+|promoted|got selected|we did it)\b"),
    (Tone.TECHNICAL, r"\b(error|traceback|exception|python|pip|termux|code|bug|"
                     r"compile|install|script|syntax|library|function)\b"),
    (Tone.PLAYFUL, r"(\blol\b|\blmao\b|\bhaha+\b|\bjk\b|\bjoke\b|\bjoking\b|😂|🤣)"),
)
_COMPILED = tuple((t, re.compile(p, re.I)) for t, p in _RULES)


def detect_tone(text: str) -> Tone:
    for tone, rx in _COMPILED:
        if rx.search(text or ""):
            return tone
    return Tone.NEUTRAL
