"""Confirmation gate for risky actions.

The agent pauses and asks the user before any action that could send a
message, delete data, make a payment, or type a secret. Everything else runs.
"""
import re

RISKY_KEYS = {"delete", "backspace+delete"}
RISKY_TEXT = re.compile(
    r"(password|passwd|secret|token|api[_ -]?key|iban|card|cvv|"
    r"\bpay\b|purchase|buy now|send|submit|confirm)",
    re.IGNORECASE,
)
RISKY_KEYS_SINGLE = {"delete", "del"}


def needs_confirmation(action: dict) -> str | None:
    """Return a reason string if the action needs user approval, else None."""
    kind = action.get("type")
    if kind == "type" and RISKY_TEXT.search(str(action.get("text", ""))):
        return "the text being typed looks sensitive or sends something"
    if kind == "key":
        keys = action.get("keys", [])
        if isinstance(keys, str):
            keys = [keys]
        lowered = {k.lower() for k in keys}
        if lowered & RISKY_KEYS_SINGLE or {"shift", "delete"} <= lowered:
            return "this key combination deletes something"
        if "enter" in lowered and action.get("after_text_send"):
            return "this presses Enter to send"
    return None


def ask(reason: str, action: dict) -> bool:
    print(f"\n⚠ يحتاج موافقتك: {reason}")
    print(f"  الإجراء: {action}")
    return input("  هل تسمح بتنفيذه؟ [y/N] ").strip().lower() in {"y", "yes", "نعم"}
