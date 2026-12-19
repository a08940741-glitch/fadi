"""Executes UI actions on the local desktop (Windows, macOS or Linux/X11).

Every action is a plain dict, e.g. {"type": "click", "x": 100, "y": 200}.
The model only proposes actions; this module is the only place that touches
the mouse and keyboard, so the safety checks in safety.py sit in front of it.
"""
import base64
import io
import sys

# pyautogui imports mouseinfo (a coordinate viewer we do not use). On Linux
# without tkinter that import calls sys.exit(), so block it: pyautogui then
# falls back cleanly. Windows and macOS ship tkinter, so this is only needed here.
sys.modules.setdefault("mouseinfo", None)

import pyautogui  # noqa: E402

# Keep a pause between actions and make the mouse corner an emergency stop:
# moving the pointer to the top-left corner raises FailSafeException.
pyautogui.PAUSE = 0.15
pyautogui.FAILSAFE = True


def screenshot_png_base64() -> str:
    # Pillow's ImageGrab works on Windows, macOS and X11 with no extra tools.
    from PIL import ImageGrab
    img = ImageGrab.grab()
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.standard_b64encode(buf.getvalue()).decode("ascii")


def screen_size() -> tuple[int, int]:
    return tuple(pyautogui.size())


def execute(action: dict) -> str:
    kind = action.get("type")
    if kind == "click":
        pyautogui.click(int(action["x"]), int(action["y"]), button=action.get("button", "left"))
        return f"clicked {action['x']},{action['y']}"
    if kind == "double_click":
        pyautogui.doubleClick(int(action["x"]), int(action["y"]))
        return f"double-clicked {action['x']},{action['y']}"
    if kind == "move":
        pyautogui.moveTo(int(action["x"]), int(action["y"]))
        return f"moved to {action['x']},{action['y']}"
    if kind == "type":
        pyautogui.write(str(action["text"]), interval=0.02)
        return f"typed {len(action['text'])} chars"
    if kind == "key":
        keys = action["keys"]
        if isinstance(keys, str):
            keys = [keys]
        pyautogui.hotkey(*keys) if len(keys) > 1 else pyautogui.press(keys[0])
        return f"pressed {'+'.join(keys)}"
    if kind == "scroll":
        pyautogui.scroll(int(action.get("amount", -300)))
        return "scrolled"
    if kind == "wait":
        import time
        time.sleep(float(action.get("seconds", 1)))
        return "waited"
    if kind == "done":
        return "done"
    raise ValueError(f"unknown action type: {kind!r}")
