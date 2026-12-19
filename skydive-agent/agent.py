"""Skydive-style prototype: goal in, screenshots and desktop actions out.

Usage (on Windows, macOS or Linux with a display):
    set SKYDIVE_PROVIDER=openai        # or anthropic, or mock
    set OPENAI_API_KEY=...             # the key stays in your environment
    python agent.py "open Notepad and write hello"

Stop at any time by moving the mouse to the top-left corner (pyautogui fail-safe),
or with Ctrl+C.
"""
import sys

import executor
import safety
from model import make_model

MAX_STEPS = 25


def run(goal: str, model=None, confirm=safety.ask, max_steps: int = MAX_STEPS) -> list[dict]:
    model = model or make_model()
    history: list[dict] = []
    for step in range(1, max_steps + 1):
        png = executor.screenshot_png_base64()
        action = model.next_action(goal, png, history)
        print(f"[{step}] {action}")

        if action.get("type") == "done":
            print("✔", action.get("summary", ""))
            break

        reason = safety.needs_confirmation(action)
        if reason and not confirm(reason, action):
            history.append({"action": action, "result": "refused by user"})
            print("  تم رفض الإجراء، أتوقف عن المحاولة.")
            break

        result = executor.execute(action)
        history.append({"action": action, "result": result})
    else:
        print("وصلت إلى الحد الأقصى من الخطوات.")
    return history


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python agent.py "your goal"')
    run(" ".join(sys.argv[1:]))
