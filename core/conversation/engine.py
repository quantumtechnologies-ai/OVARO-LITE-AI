"""Conversation response engine adapter.

This is the single active wording engine for the orchestrator.
It delegates wording to the existing ExpressionEngine (no competing system).
"""

from typing import Optional

from core.conversation.expression import Category, ExpressionEngine, Tone
from core.types import ActionResult, ActionStatus


class ConversationEngine:
    def __init__(self, expression: Optional[ExpressionEngine] = None):
        self.expression = expression or ExpressionEngine()

    def wake(self) -> str:
        return self.expression.wake_greeting()

    def sleep(self) -> str:
        return "Alright, I'll go quiet until you call me again."

    def exit(self) -> str:
        return "Closing the prototype. See you."

    def no_question(self) -> str:
        return "I didn't ask you a yes-or-no question."

    def cancelled(self, intent: Optional[str] = None) -> str:
        return "Okay, cancelled. I won't do that."

    def confirm_prompt(self, prompt: str) -> str:
        # Prompt is explicit and action-specific; keep it clear.
        return prompt

    def reply_for_intent(self, intent: str, target: Optional[str] = None,
                         user_text: Optional[str] = None) -> str:
        tone = None
        if intent == "unknown":
            # Expression engine has no 'unknown' category; be honest and clear.
            return (
                "I'm not sure what you mean yet. I can help with things like "
                "time checks, opening apps, calls, or searches when those "
                "features are connected."
            )
        if intent == "empty":
            return self.expression.express(Category.ACK, tone=tone, user_text=user_text).text

        if intent in ("open_app", "call_contact", "web_search"):
            category = Category.ACK
            # Use a clear, honest acknowledgement with target.
            base = self.expression.express(category, tone=tone, user_text=user_text).text
            target_text = target or "that"
            if intent == "open_app":
                return f"{base} You asked to open {target_text}."
            if intent == "call_contact":
                return f"{base} You asked to call {target_text}."
            return f"{base} You asked to search for {target_text}."

        if intent == "get_time":
            return "Sure — let me check the local time."
        if intent == "get_battery":
            return "I can try to help with battery status."
        if intent == "check_internet":
            return "I can try to help with internet status."

        return self.expression.express(Category.CASUAL, tone=tone, user_text=user_text).text

    def reply_for_action(self, result: ActionResult, user_text: Optional[str] = None) -> str:
        if result.status == ActionStatus.OK:
            return result.message
        if result.status == ActionStatus.NEEDS_CONFIRMATION:
            return result.message
        if result.status == ActionStatus.CANCELLED:
            return "Okay, cancelled."
        if result.status == ActionStatus.UNSUPPORTED:
            return result.message
        if result.status == ActionStatus.DENIED:
            return result.message or "I can't do that without permission."
        if result.status == ActionStatus.ERROR:
            return result.message or "Something went wrong, but I handled it safely."
        return result.message or "I couldn't complete that request."
