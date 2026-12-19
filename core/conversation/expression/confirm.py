"""Yes/No handling. YES/NO count ONLY while OVARO has armed a question."""
import re
import time
from typing import Callable, Optional, Tuple

YES = frozenset({"yes", "yeah", "yep", "yup", "sure", "ok", "okay",
                 "go ahead", "do it", "please do", "absolutely"})
NO = frozenset({"no", "nope", "nah", "cancel", "dont", "don't", "do not",
                "stop", "never mind", "nevermind"})


def _normalize(text: str) -> str:
    text = re.sub(r"[^a-z' ]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


class ConfirmationGate:
    def __init__(self, timeout_s: float = 30.0,
                 clock: Callable[[], float] = time.monotonic):
        self.timeout_s = timeout_s
        self._clock = clock
        self._token: Optional[str] = None
        self._armed_at = 0.0

    @property
    def pending(self) -> bool:
        if self._token is None:
            return False
        if self._clock() - self._armed_at > self.timeout_s:
            self.clear()
            return False
        return True

    def arm(self, token: str) -> None:
        self._token = token
        self._armed_at = self._clock()

    def clear(self) -> None:
        self._token = None

    def resolve(self, text: str) -> Optional[Tuple[str, bool]]:
        """(token, answer) if a pending question was answered, else None."""
        if not self.pending:
            return None
        norm = _normalize(text)
        if norm in YES:
            answer = True
        elif norm in NO:
            answer = False
        else:
            return None  # ambiguous: stay pending until timeout
        token = self._token
        self.clear()
        return token, answer
