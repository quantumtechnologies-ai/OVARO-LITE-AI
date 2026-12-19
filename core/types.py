"""Shared core types for OVARO LITE AI.

These types define the stable contracts between the orchestrator, intent
engine, action executor, and conversation layer.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class ActionStatus(str, Enum):
    OK = "ok"
    UNSUPPORTED = "unsupported"
    NEEDS_CONFIRMATION = "needs_confirmation"
    CANCELLED = "cancelled"
    ERROR = "error"
    DENIED = "denied"


class IntentKind(str, Enum):
    OPEN_APP = "open_app"
    CALL_CONTACT = "call_contact"
    WEB_SEARCH = "web_search"
    GET_TIME = "get_time"
    GET_BATTERY = "get_battery"
    CHECK_INTERNET = "check_internet"
    UNKNOWN = "unknown"
    EMPTY = "empty"


# Intents that can cause side effects or require Android/external integration.
SIDE_EFFECT_INTENTS = {
    IntentKind.OPEN_APP.value,
    IntentKind.CALL_CONTACT.value,
    IntentKind.WEB_SEARCH.value,
}

# Intents that are recognized but not implemented on-device yet.
UNSUPPORTED_INTENTS = {
    IntentKind.OPEN_APP.value,
    IntentKind.CALL_CONTACT.value,
    IntentKind.WEB_SEARCH.value,
    IntentKind.GET_BATTERY.value,
    IntentKind.CHECK_INTERNET.value,
}


@dataclass
class IntentResult:
    intent: str
    target: Optional[str] = None
    confidence: float = 1.0
    raw_text: str = ""


@dataclass
class ActionRequest:
    intent: str
    target: Optional[str] = None
    requires_confirmation: bool = False
    confirmation_prompt: str = ""
    token: str = ""


@dataclass
class ActionResult:
    status: ActionStatus
    intent: str
    target: Optional[str] = None
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == ActionStatus.OK


@dataclass
class AssistantResponse:
    text: str
    intent: Optional[str] = None
    action: Optional[ActionResult] = None
    should_exit: bool = False
    asleep: bool = False
