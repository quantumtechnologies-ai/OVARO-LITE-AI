"""Safe action executor.

This module NEVER executes arbitrary model-generated shell commands or code.
Only explicitly registered handlers may run, and side-effect actions require
explicit confirmation before the handler is called.
"""

from typing import Callable, Dict, Optional
from dataclasses import dataclass

from core.types import ActionRequest, ActionResult, ActionStatus, SIDE_EFFECT_INTENTS


ActionHandler = Callable[[ActionRequest], ActionResult]


@dataclass
class ActionSpec:
    intent: str
    handler: ActionHandler
    requires_confirmation: bool = False
    description: str = ""


class ActionRegistry:
    def __init__(self):
        self._handlers: Dict[str, ActionSpec] = {}

    def register(self, intent: str, handler: ActionHandler,
                 requires_confirmation: Optional[bool] = None,
                 description: str = "") -> None:
        if requires_confirmation is None:
            requires_confirmation = intent in SIDE_EFFECT_INTENTS
        self._handlers[intent] = ActionSpec(
            intent=intent,
            handler=handler,
            requires_confirmation=requires_confirmation,
            description=description,
        )

    def get(self, intent: str) -> Optional[ActionSpec]:
        return self._handlers.get(intent)

    def is_registered(self, intent: str) -> bool:
        return intent in self._handlers


class ActionExecutor:
    def __init__(self, registry: Optional[ActionRegistry] = None):
        self.registry = registry or ActionRegistry()

    def build_request(self, intent: str, target: Optional[str] = None) -> ActionRequest:
        spec = self.registry.get(intent)
        requires_confirmation = spec.requires_confirmation if spec else (intent in SIDE_EFFECT_INTENTS)
        token = f"{intent}:{target or ''}".strip(":")
        prompt = self._confirmation_prompt(intent, target) if requires_confirmation else ""
        return ActionRequest(
            intent=intent,
            target=target,
            requires_confirmation=requires_confirmation,
            confirmation_prompt=prompt,
            token=token,
        )

    def execute(self, request: ActionRequest, *, confirmed: bool = False) -> ActionResult:
        """Execute a registered action.

        Safety rules:
        - unknown/unregistered actions return UNSUPPORTED (never executed)
        - side-effect actions require explicit confirmation
        - handlers are allowlisted callables (no shell/code evaluation)
        """
        spec = self.registry.get(request.intent)
        if spec is None:
            return ActionResult(
                status=ActionStatus.UNSUPPORTED,
                intent=request.intent,
                target=request.target,
                message=f"'{request.intent}' is not supported.",
            )

        if spec.requires_confirmation and not confirmed:
            return ActionResult(
                status=ActionStatus.NEEDS_CONFIRMATION,
                intent=request.intent,
                target=request.target,
                message="Confirmation required before executing this action.",
            )

        try:
            result = spec.handler(request)
        except Exception as exc:  # noqa: BLE001 - boundary protection
            return ActionResult(
                status=ActionStatus.ERROR,
                intent=request.intent,
                target=request.target,
                message=f"Action failed safely: {exc.__class__.__name__}.",
            )

        if not isinstance(result, ActionResult):
            return ActionResult(
                status=ActionStatus.ERROR,
                intent=request.intent,
                target=request.target,
                message="Action handler returned an invalid result.",
            )
        return result

    @staticmethod
    def _confirmation_prompt(intent: str, target: Optional[str]) -> str:
        target_text = f" {target}" if target else ""
        if intent == "open_app":
            return f"Do you want me to open{target_text}? (yes/no)"
        if intent == "call_contact":
            return f"Do you want me to call{target_text}? (yes/no)"
        if intent == "web_search":
            return f"Do you want me to search for{target_text}? (yes/no)"
        return f"Do you want me to proceed with {intent}{target_text}? (yes/no)"
