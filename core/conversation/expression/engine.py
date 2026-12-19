"""ExpressionEngine: picks WORDING only. It does not decide what OVARO does,
and it never reports an Android action as completed."""
import random
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Optional, Tuple

from .confirm import ConfirmationGate
from .kinds import Category, Tone, resolve_category
from .library import LIBRARY
from .tone import detect_tone


def _first_word(fragment: str) -> str:
    return fragment.split()[0].lower().strip(".,!?")


@dataclass
class ExpressionConfig:
    slot_memory: int = 6        # fragments remembered per slot (clipped to size//2)
    combo_memory: int = 200     # full combinations remembered (clipped to size//2)
    max_retries: int = 24       # redraws before accepting a repeat
    name_gap: int = 3           # responses between uses of the user's name
    session_log: int = 100      # indices-only log length
    confirm_timeout_s: float = 30.0


@dataclass
class Expression:
    text: str
    category: Category   # what was actually used
    requested: Category  # what the caller asked for
    tone: Tone

    def __str__(self) -> str:
        return self.text


class ExpressionEngine:
    def __init__(self, user_name: Optional[str] = None, seed: Optional[int] = None,
                 config: Optional[ExpressionConfig] = None, clock=None):
        self.user_name = user_name  # kept in memory only, never logged
        self.config = config or ExpressionConfig()
        self._rng = random.Random(seed)
        kw = {"clock": clock} if clock else {}
        self.gate = ConfirmationGate(self.config.confirm_timeout_s, **kw)
        self.last: Optional[Expression] = None
        self._init_state()

    def _init_state(self) -> None:
        self._slot_recent: Dict[Tuple[Category, int], Deque[int]] = {}
        self._combos: Dict[Category, Deque[Tuple[int, ...]]] = {}
        self._last_first: Dict[Category, str] = {}
        self._since_name = self.config.name_gap
        self._log: Deque[Tuple[str, Tuple[int, ...]]] = deque(maxlen=self.config.session_log)

    def reset_session(self) -> None:
        """Call when OVARO's session ends/restarts (e.g. five-minute timeout)."""
        self._init_state()
        self.gate.clear()
        self.last = None

    # ---- selection -------------------------------------------------------
    def _recent(self, cat: Category, slot: int, size: int) -> Deque[int]:
        key = (cat, slot)
        if key not in self._slot_recent:
            self._slot_recent[key] = deque(maxlen=min(self.config.slot_memory, size // 2))
        return self._slot_recent[key]

    def _pick_slot(self, cat, slot, frags, allow_name) -> int:
        recent = self._recent(cat, slot, len(frags))
        ok = lambda i: allow_name or "{name}" not in frags[i]
        fresh = [i for i in range(len(frags)) if i not in recent and ok(i)]
        if fresh:
            return self._rng.choice(fresh)
        for i in recent:               # pool exhausted: reuse least-recently-used
            if ok(i):
                return i
        return self._rng.randrange(len(frags))

    def express(self, category: Category, tone: Optional[Tone] = None,
                user_text: Optional[str] = None) -> Expression:
        cfg = self.config
        if tone is None:
            tone = detect_tone(user_text) if user_text else Tone.NEUTRAL
        cat = resolve_category(category, tone)
        pool = LIBRARY[cat]
        if cat not in self._combos:
            self._combos[cat] = deque(maxlen=min(cfg.combo_memory, pool.combinations // 2))
        combos = self._combos[cat]
        allow_name = self._since_name >= cfg.name_gap
        last_first = self._last_first.get(cat)

        idx: Tuple[int, ...] = ()
        for _ in range(cfg.max_retries):
            idx = tuple(self._pick_slot(cat, s, f, allow_name)
                        for s, f in enumerate(pool.slots))
            first = _first_word(pool.slots[0][idx[0]])
            if idx not in combos and first != last_first:
                break  # else redraw; after max_retries accept (graceful fallback)

        frags = [pool.slots[s][i] for s, i in enumerate(idx)]
        for s, i in enumerate(idx):
            self._recent(cat, s, len(pool.slots[s])).append(i)
        combos.append(idx)
        self._last_first[cat] = _first_word(frags[0])
        used_name = any("{name}" in f for f in frags)
        self._since_name = 0 if used_name else self._since_name + 1
        self._log.append((cat.value, idx))  # indices only: no text, no name

        text = " ".join(frags).replace("{name}", self.user_name or "bro")
        self.last = Expression(text, cat, category, tone)
        return self.last

    # ---- convenience -----------------------------------------------------
    def wake_greeting(self) -> str:
        return self.express(Category.WAKE).text

    def ack(self, tone: Optional[Tone] = None, user_text: Optional[str] = None) -> str:
        return self.express(Category.ACK, tone, user_text).text

    def casual(self, tone: Optional[Tone] = None, user_text: Optional[str] = None) -> str:
        return self.express(Category.CASUAL, tone, user_text).text

    def humor(self, tone: Optional[Tone] = None) -> str:
        return self.express(Category.HUMOR, tone).text

    def surprise(self, tone: Optional[Tone] = None) -> str:
        return self.express(Category.SURPRISE, tone).text

    def thoughtful(self) -> str:
        return self.express(Category.THOUGHTFUL).text

    # ---- yes/no ----------------------------------------------------------
    def ask_confirmation(self, token: str, question: str) -> str:
        """Arm the gate. YES/NO mean nothing until this has been called."""
        self.gate.arm(token)
        return question

    def interpret_reply(self, text: str):
        """(token, bool) if it answers a pending question, otherwise None."""
        return self.gate.resolve(text)
