"""Rule-based memory command parsing.

Keeps memory handling explicit and local (no model-generated actions).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class MemoryCommand:
    name: str
    key: Optional[str] = None
    value: Optional[str] = None
    contains: Optional[str] = None
    approved: bool = False


def parse_memory_command(text: str) -> Optional[MemoryCommand]:
    raw = (text or "").strip()
    low = raw.lower().strip()
    if not low:
        return None

    if low in {"what do you remember", "what do you remember?", "show memory", "show my memory"}:
        return MemoryCommand(name="show_memory")
    if low in {"export my memory", "export memory"}:
        return MemoryCommand(name="export_memory")
    if low in {"clear temporary memory", "clear temp memory", "delete temporary memory"}:
        return MemoryCommand(name="clear_temporary")
    if low.startswith("forget this temporary information"):
        # format: forget this temporary information: <text>
        _, _, rest = raw.partition(":")
        return MemoryCommand(name="forget_temporary", contains=rest.strip() or None)
    if low.startswith("forget "):
        return MemoryCommand(name="forget_temporary", contains=raw[7:].strip() or None)
    if low in {"delete my permanent profile", "delete permanent profile", "clear permanent memory"}:
        return MemoryCommand(name="delete_permanent_all")
    if low.startswith("delete permanent "):
        key = raw[len("delete permanent "):].strip()
        return MemoryCommand(name="delete_permanent_key", key=key or None)

    # "Remember this." / "remember this: ..." / "remember that ..."
    if low.startswith("remember this"):
        rest = raw[len("remember this"):].strip(" :.-")
        if not rest:
            return MemoryCommand(name="remember_temporary_prompt")
        # sensitive guard is in store; here we just route
        return MemoryCommand(name="remember_temporary", value=rest)
    if low.startswith("remember that "):
        rest = raw[len("remember that "):].strip()
        return MemoryCommand(name="remember_temporary", value=rest)

    # Permanent profile: "remember permanently: key=value" (requires explicit approval flow)
    if low.startswith("remember permanently"):
        rest = raw.split(":", 1)[1].strip() if ":" in raw else ""
        key, sep, value = rest.partition("=")
        return MemoryCommand(name="remember_permanent", key=key.strip() or None, value=value.strip() or None, approved=False)

    return None
