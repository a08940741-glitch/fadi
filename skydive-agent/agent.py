"""Skydive-style prototype: goal in, screenshots and desktop actions out.

Used by gui.py (the Windows app) and runnable directly:
    python agent.py "open Notepad and write hello"
Stop at any time by moving the mouse to the top-left corner (pyautogui fail-safe).
"""
import sys
import threading

import executor
import safety
from model import make_model

MAX_STEPS = 25


def run(goal, model=None, confirm=safety.ask, max_steps=MAX_STEPS, log=print, stop=None):
    """Run the loop. `stop` is an optional threading.Event checked each step."""
    model = model or make_model()
    history = []
    for step in range(1, max_steps + 1):
        if stop is not None and stop.is_set():
            log("أوقفت المستخدم العملية.")
            break
        png = executor.screenshot_png_base64()
        action = model.next_action(goal, png, history)
        log(f"[{step}] {action}")

        if action.get("type") == "done":
            log("✔ " + str(action.get("summary", "")))
            break

        reason = safety.needs_confirmation(action)
        if reason and not confirm(reason, action):
            history.append({"action": action, "result": "refused by user"})
            log("تم رفض الإجراء، أتوقف عن المحاولة.")
            break

        result = executor.execute(action)
        history.append({"action": action, "result": result})
    else:
        log("وصلت إلى الحد الأقصى من الخطوات.")
    return history


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python agent.py "your goal"')
    run(" ".join(sys.argv[1:]))
