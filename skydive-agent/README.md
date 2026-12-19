# Skydive prototype (computer-use agent)

A small prototype of the idea behind OpenAI's Skydive: you give a goal, the agent
looks at the screen, proposes one action (click, type, key, scroll), runs it, and repeats.
Risky actions (sending, deleting, typing passwords or payment details) wait for your approval.

This is **not** a copy of the product. It has no voice input, no cloud sync and no
Mac app. It is a starting point you can run and extend.

## Files
- `agent.py`: the loop (screenshot, ask model, safety check, execute).
- `model.py`: model backends. `openai`, `anthropic`, or `mock` (scripted, for tests).
- `executor.py`: mouse and keyboard actions via pyautogui; screenshots via Pillow.
- `safety.py`: the approval gate.
- `test_agent.py`: unit tests (use the mock model, no key or network needed).

## Windows setup
```bat
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
set SKYDIVE_PROVIDER=openai
set OPENAI_API_KEY=your-key-here
.venv\Scripts\python agent.py "open Notepad and type hello"
```
Stop at any time by moving the mouse to the top-left corner (pyautogui fail-safe), or with Ctrl+C.

## Tests
```bash
SKYDIVE_PROVIDER=mock xvfb-run -a -s "-screen 0 1280x800x24" .venv/bin/python -m unittest test_agent -v
```
On Windows and macOS, drop `xvfb-run` and run the same unittest command. Those tests move the
mouse, so run them on a machine where that is safe.

## Status
- Tested: safety rules, the agent loop, step limit, refusal path, mouse move, screenshots (Linux under Xvfb, 10/10 tests).
- Not tested here: a live model call (no API key in this session) and a real Windows desktop.
- Model names are set in `model.py` (`SKYDIVE_MODEL` overrides them). Check them against your account before use.
