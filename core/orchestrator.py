"""Central OVARO orchestrator.

Single runtime pipeline for text/voice-derived text interactions.
Coordinates session state, confirmation, intent recognition, action
execution, memory commands, and response wording.

Safety: no arbitrary shell/code execution; only registered action handlers.
"""

from dataclasses import dataclass
from typing import Optional

from core.actions import ActionExecutor, ActionRegistry
from core.actions.builtin import register_builtin_actions
from core.conversation.context import ConversationContext
from core.conversation.engine import ConversationEngine
from core.conversation.expression import ExpressionEngine
from core.intent.engine import understand
from core.memory.commands import parse_memory_command
from core.memory.store import MemoryConfig, MemoryStore
from core.scheduler.session import SessionManager
from core.types import ActionResult, ActionStatus, AssistantResponse


WAKE_PHRASE = "hey ovaro"


@dataclass
class OrchestratorConfig:
    wake_phrase: str = WAKE_PHRASE
    timeout_seconds: int = 300
    user_name: Optional[str] = None
    memory_db_path: Optional[str] = None  # default: ~/.ovaro_lite/memory.db (local)
    memory_retention_days: int = 60


class Orchestrator:
    def __init__(self, config: Optional[OrchestratorConfig] = None,
                 session: Optional[SessionManager] = None,
                 context: Optional[ConversationContext] = None,
                 conversation: Optional[ConversationEngine] = None,
                 expression: Optional[ExpressionEngine] = None,
                 action_registry: Optional[ActionRegistry] = None,
                 action_executor: Optional[ActionExecutor] = None,
                 memory: Optional[MemoryStore] = None):
        self.config = config or OrchestratorConfig()
        self.session = session or SessionManager(timeout=self.config.timeout_seconds)
        # Legacy context kept for compatibility; orchestrator uses explicit pending_action.
        self.context = context or ConversationContext()
        self.expression = expression or ExpressionEngine(user_name=self.config.user_name)
        self.conversation = conversation or ConversationEngine(self.expression)
        self.action_registry = action_registry or ActionRegistry()
        register_builtin_actions(self.action_registry)
        self.actions = action_executor or ActionExecutor(self.action_registry)
        self.pending_action = None  # ActionRequest when awaiting confirmation
        self.pending_memory_action = None  # dict describing destructive memory action
        self.memory = memory or self._build_default_memory()

    def _build_default_memory(self) -> Optional[MemoryStore]:
        try:
            from pathlib import Path
            db = Path(self.config.memory_db_path) if self.config.memory_db_path else (Path.home() / ".ovaro_lite" / "memory.db")
            return MemoryStore(MemoryConfig(db_path=db, retention_days=self.config.memory_retention_days))
        except Exception:
            return None

    def handle_text(self, text: str) -> AssistantResponse:
        raw = "" if text is None else str(text)
        text = raw.strip()

        if self.session.check_timeout():
            self._clear_pending()
            # continue processing this input as asleep-state input

        if not self.session.active:
            if text.lower() == self.config.wake_phrase:
                self.session.wake()
                return AssistantResponse(text=self.conversation.wake(), intent="wake")
            return AssistantResponse(text="", asleep=True)

        if text.lower() in ("sleep", "go to sleep"):
            self.session.sleep()
            self._clear_pending()
            self.expression.reset_session()
            return AssistantResponse(text=self.conversation.sleep(), intent="sleep", asleep=True)

        if text.lower() == "exit":
            self.session.sleep()
            self._clear_pending()
            self.expression.reset_session()
            return AssistantResponse(
                text=self.conversation.exit(), intent="exit", should_exit=True, asleep=True
            )

        self.session.touch()

        normalized = text
        if normalized.lower().startswith("ovaro "):
            normalized = normalized[6:].strip()

        # Confirmation handling (explicit, tokenized by gate inside expression engine).
        gate_answer = self.expression.interpret_reply(normalized)
        if gate_answer is not None:
            token, approved = gate_answer
            # Memory confirmations are namespaced by token prefix
            if self.pending_memory_action is not None:
                return self._handle_memory_confirmation(token, approved)
            return self._handle_confirmation(token, approved)

        # If a confirmation is pending but the user said something else, keep it pending.
        if (self.pending_action is not None or self.pending_memory_action is not None) and self.expression.gate.pending:
            if normalized.lower().strip(" .!?") in {"cancel", "never mind", "nevermind", "stop"}:
                if self.pending_memory_action is not None:
                    pending = self.pending_memory_action
                    self._clear_pending()
                    return AssistantResponse(text="Okay, cancelled. I won't change your memory.", intent=pending.get("intent"))
                action = self.pending_action
                self._clear_pending()
                result = ActionResult(status=ActionStatus.CANCELLED, intent=action.intent, target=action.target, message="Cancelled.")
                return AssistantResponse(text=self.conversation.cancelled(action.intent), intent=action.intent, action=result)
            prompt = (self.pending_memory_action or {}).get("prompt") or (self.pending_action.confirmation_prompt if self.pending_action else "Please answer yes or no.")
            return AssistantResponse(
                text=f"I still need confirmation. {prompt}",
                intent=(self.pending_memory_action or {}).get("intent") or (self.pending_action.intent if self.pending_action else None),
                action=ActionResult(status=ActionStatus.NEEDS_CONFIRMATION,
                                    intent=(self.pending_action.intent if self.pending_action else "memory_action"),
                                    message=prompt),
            )

        # Memory commands (explicit, local, no arbitrary execution)
        mem_cmd = parse_memory_command(normalized)
        if mem_cmd is not None:
            return self._handle_memory_command(mem_cmd)

        parsed = understand(normalized)
        intent = parsed.get("intent", "unknown")
        target = parsed.get("target")

        # Side-effect or action intents go through executor.
        if intent in ("open_app", "call_contact", "web_search", "get_time", "get_battery", "check_internet"):
            return self._handle_action_intent(intent, target, user_text=normalized)

        # Conversational/non-action intents.
        if intent == "unknown":
            text_out = self.conversation.reply_for_intent(intent, target, user_text=normalized)
            return AssistantResponse(text=text_out, intent=intent)
        if intent == "empty":
            text_out = self.conversation.reply_for_intent(intent, target, user_text=normalized)
            return AssistantResponse(text=text_out, intent=intent)

        text_out = self.conversation.reply_for_intent(intent, target, user_text=normalized)
        return AssistantResponse(text=text_out, intent=intent)

    def _handle_action_intent(self, intent: str, target: Optional[str], user_text: str = "") -> AssistantResponse:
        request = self.actions.build_request(intent, target)
        if request.requires_confirmation:
            # Arm gate and store pending request.
            self.pending_action = request
            prompt = self.conversation.confirm_prompt(request.confirmation_prompt)
            self.expression.ask_confirmation(request.token, prompt)
            result = ActionResult(
                status=ActionStatus.NEEDS_CONFIRMATION,
                intent=intent,
                target=target,
                message=prompt,
            )
            ack = self.conversation.reply_for_intent(intent, target, user_text=user_text)
            return AssistantResponse(text=f"{ack} {prompt}", intent=intent, action=result)

        # No confirmation required: execute safe handler.
        result = self.actions.execute(request, confirmed=False)
        return AssistantResponse(text=self.conversation.reply_for_action(result, user_text=user_text), intent=intent, action=result)

    def _handle_confirmation(self, token: str, approved: bool) -> AssistantResponse:
        pending = self.pending_action
        if pending is None or pending.token != token:
            # Stale/mismatched token.
            self._clear_pending()
            return AssistantResponse(text=self.conversation.no_question())

        if not approved:
            self._clear_pending()
            result = ActionResult(
                status=ActionStatus.CANCELLED,
                intent=pending.intent,
                target=pending.target,
                message="Cancelled by user.",
            )
            return AssistantResponse(text=self.conversation.cancelled(pending.intent), intent=pending.intent, action=result)

        # Approved: execute allowlisted handler only.
        request = pending
        self._clear_pending()
        result = self.actions.execute(request, confirmed=True)
        return AssistantResponse(text=self.conversation.reply_for_action(result), intent=request.intent, action=result)

    def _handle_memory_command(self, cmd) -> AssistantResponse:
        if self.memory is None:
            return AssistantResponse(text="Memory is unavailable right now because the local memory store could not be initialized.", intent="memory_error")
        try:
            if cmd.name == "show_memory":
                status = self.memory.status()
                perm = self.memory.list_permanent()
                temp = self.memory.list_temporary()[:5]
                perm_keys = ", ".join(p["key"] for p in perm) if perm else "none"
                temp_preview = "; ".join(t["content"][:60] for t in temp) if temp else "none"
                msg = (f"Permanent memory items: {status['permanent_count']} ({perm_keys}). "
                       f"Temporary memory items: {status['temporary_count']} (recent: {temp_preview}). "
                       f"Temporary retention is {status['retention_days']} days.")
                return AssistantResponse(text=msg, intent="memory_show")
            if cmd.name == "export_memory":
                data = self.memory.export_all()
                # Do not dump raw content to logs; return a compact summary. Full export is returned in data via caller.
                msg = f"Memory export ready. Permanent items: {len(data['permanent_memory'])}. Temporary items: {len(data['temporary_memory'])}."
                return AssistantResponse(text=msg, intent="memory_export", action=ActionResult(status=ActionStatus.OK, intent="memory_export", message=msg, data=data))
            if cmd.name == "remember_temporary_prompt":
                return AssistantResponse(text="What would you like me to remember temporarily? Say: 'remember this: ...'", intent="memory_prompt")
            if cmd.name == "remember_temporary":
                item = self.memory.add_temporary(kind="user_note", content=cmd.value or "", metadata={"source": "user"})
                if item.get("duplicate"):
                    return AssistantResponse(text="I already have that in temporary memory.", intent="memory_remember_temp")
                return AssistantResponse(text="Okay, I'll remember that temporarily.", intent="memory_remember_temp")
            if cmd.name == "remember_permanent":
                # Never store without explicit confirmation+approval.
                if not cmd.key or not cmd.value:
                    return AssistantResponse(text="To save permanent memory, use: remember permanently: key=value. I'll ask for confirmation before saving.", intent="memory_prompt")
                prompt = f"Do you want me to permanently remember '{cmd.key}'? (yes/no)"
                self.pending_memory_action = {"intent": "memory_remember_perm", "key": cmd.key, "value": cmd.value, "prompt": prompt, "token": f"memory_perm:{cmd.key}"}
                self.expression.ask_confirmation(self.pending_memory_action["token"], prompt)
                return AssistantResponse(text=prompt, intent="memory_confirm", action=ActionResult(status=ActionStatus.NEEDS_CONFIRMATION, intent="memory_remember_perm", message=prompt))
            if cmd.name in {"clear_temporary", "forget_temporary", "delete_permanent_all", "delete_permanent_key"}:
                prompt_map = {
                    "clear_temporary": "Do you want me to clear ALL temporary memory? (yes/no)",
                    "forget_temporary": f"Do you want me to forget temporary memory matching '{cmd.contains or 'that'}'? (yes/no)",
                    "delete_permanent_all": "Do you want me to DELETE your entire permanent profile? This cannot be undone. (yes/no)",
                    "delete_permanent_key": f"Do you want me to delete permanent memory '{cmd.key or ''}'? (yes/no)",
                }
                prompt = prompt_map[cmd.name]
                token = f"memory:{cmd.name}:{cmd.key or cmd.contains or 'all'}"
                self.pending_memory_action = {"intent": cmd.name, "key": cmd.key, "contains": cmd.contains, "prompt": prompt, "token": token}
                self.expression.ask_confirmation(token, prompt)
                return AssistantResponse(text=prompt, intent="memory_confirm", action=ActionResult(status=ActionStatus.NEEDS_CONFIRMATION, intent=cmd.name, message=prompt))
            return AssistantResponse(text="I couldn't understand that memory request.", intent="memory_unknown")
        except PermissionError as e:
            return AssistantResponse(text=str(e), intent="memory_denied")
        except Exception as e:
            return AssistantResponse(text=f"Memory action failed safely: {e.__class__.__name__}.", intent="memory_error")

    def _handle_memory_confirmation(self, token: str, approved: bool) -> AssistantResponse:
        pending = self.pending_memory_action
        if pending is None or pending.get("token") != token:
            self._clear_pending()
            return AssistantResponse(text=self.conversation.no_question())
        if not approved:
            self._clear_pending()
            return AssistantResponse(text="Okay, cancelled. I won't change your memory.", intent=pending.get("intent"))
        action = pending
        self._clear_pending()
        try:
            if action["intent"] == "clear_temporary":
                n = self.memory.clear_temporary()
                return AssistantResponse(text=f"Cleared {n} temporary memory item(s). Permanent memory was not touched.", intent=action["intent"])
            if action["intent"] == "forget_temporary":
                n = self.memory.forget_temporary(contains=action.get("contains"))
                return AssistantResponse(text=f"Forgot {n} temporary memory item(s) matching that.", intent=action["intent"])
            if action["intent"] == "delete_permanent_all":
                n = self.memory.delete_permanent(delete_all=True)
                return AssistantResponse(text=f"Deleted {n} permanent memory item(s).", intent=action["intent"])
            if action["intent"] == "delete_permanent_key":
                n = self.memory.delete_permanent(key=action.get("key"))
                return AssistantResponse(text=f"Deleted {n} permanent memory item(s).", intent=action["intent"])
            if action["intent"] == "memory_remember_perm":
                self.memory.approve_and_store_permanent(action["key"], action["value"], category="profile", approved=True)
                return AssistantResponse(text=f"Saved permanent memory for '{action['key']}'.", intent=action["intent"])
        except Exception as e:
            return AssistantResponse(text=f"Memory action failed safely: {e.__class__.__name__}.", intent="memory_error")
        return AssistantResponse(text="I couldn't complete that memory action.", intent="memory_error")

    def _clear_pending(self) -> None:
        self.pending_action = None
        self.pending_memory_action = None
        self.context.clear()
        self.expression.gate.clear()
