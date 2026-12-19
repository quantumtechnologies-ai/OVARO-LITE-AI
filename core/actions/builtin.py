"""Builtin action handlers.

These handlers are intentionally conservative:
- side-effect actions are never executed here (no Android integration yet)
- unsupported actions return honest UNSUPPORTED results
- only safe local read-only behavior is allowed (e.g. local time)
"""

from datetime import datetime

from core.types import ActionRequest, ActionResult, ActionStatus


def handle_get_time(request: ActionRequest) -> ActionResult:
    """Return the local device time (read-only)."""
    now = datetime.now().astimezone()
    return ActionResult(
        status=ActionStatus.OK,
        intent=request.intent,
        target=request.target,
        message=f"The current time is {now.strftime('%I:%M %p').lstrip('0')}.",
        data={"iso_time": now.isoformat(timespec='seconds')},
    )


def handle_get_battery(request: ActionRequest) -> ActionResult:
    """Battery status is not implemented yet (requires Android/Termux bridge)."""
    return ActionResult(
        status=ActionStatus.UNSUPPORTED,
        intent=request.intent,
        target=request.target,
        message=(
            "I can't check battery status yet because Android integration "
            "is not connected."
        ),
    )


def handle_check_internet(request: ActionRequest) -> ActionResult:
    """Internet status is not implemented yet (requires Android/Termux bridge)."""
    return ActionResult(
        status=ActionStatus.UNSUPPORTED,
        intent=request.intent,
        target=request.target,
        message=(
            "I can't check internet connectivity yet because Android "
            "integration is not connected."
        ),
    )


def handle_open_app(request: ActionRequest) -> ActionResult:
    """Opening apps is not implemented (requires Android integration + permission)."""
    target = request.target or "that app"
    return ActionResult(
        status=ActionStatus.UNSUPPORTED,
        intent=request.intent,
        target=request.target,
        message=(
            f"I understood you want to open {target}, but app launching is "
            "not implemented yet and requires Android permission/integration."
        ),
    )


def handle_call_contact(request: ActionRequest) -> ActionResult:
    """Calling contacts is not implemented (requires Android integration + permission)."""
    target = request.target or "that contact"
    return ActionResult(
        status=ActionStatus.UNSUPPORTED,
        intent=request.intent,
        target=request.target,
        message=(
            f"I understood you want to call {target}, but calling is not "
            "implemented yet and requires Android permission/integration."
        ),
    )


def handle_web_search(request: ActionRequest) -> ActionResult:
    """Web search is not implemented (network feature must be explicit/opt-in)."""
    target = request.target or "that"
    return ActionResult(
        status=ActionStatus.UNSUPPORTED,
        intent=request.intent,
        target=request.target,
        message=(
            f"I understood you want to search for {target}, but web search "
            "is not implemented yet. Network features must be explicit and opt-in."
        ),
    )


def register_builtin_actions(registry) -> None:
    registry.register("get_time", handle_get_time, requires_confirmation=False,
                      description="Read local device time")
    registry.register("get_battery", handle_get_battery, requires_confirmation=False,
                      description="Check battery status")
    registry.register("check_internet", handle_check_internet, requires_confirmation=False,
                      description="Check internet connectivity")
    registry.register("open_app", handle_open_app, requires_confirmation=True,
                      description="Open an Android app")
    registry.register("call_contact", handle_call_contact, requires_confirmation=True,
                      description="Call a contact")
    registry.register("web_search", handle_web_search, requires_confirmation=True,
                      description="Search the web")
