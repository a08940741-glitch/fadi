"""Tests for the prototype. Run with a display, e.g.:
    xvfb-run -a .venv/bin/python -m unittest test_agent -v
These use the mock model, so no API key or network is needed.
"""
import unittest

import agent  # imports executor first, which sets up pyautogui safely
import executor
import safety
from model import MockModel
import pyautogui


class SafetyTests(unittest.TestCase):
    def test_plain_typing_is_allowed(self):
        self.assertIsNone(safety.needs_confirmation({"type": "type", "text": "hello world"}))

    def test_sensitive_text_needs_confirmation(self):
        self.assertIsNotNone(safety.needs_confirmation({"type": "type", "text": "my password is x"}))

    def test_delete_key_needs_confirmation(self):
        self.assertIsNotNone(safety.needs_confirmation({"type": "key", "keys": ["delete"]}))

    def test_clicks_need_no_confirmation(self):
        self.assertIsNone(safety.needs_confirmation({"type": "click", "x": 1, "y": 2}))


class ExecutorTests(unittest.TestCase):
    def test_move_places_pointer(self):
        executor.execute({"type": "move", "x": 120, "y": 130})
        self.assertEqual(tuple(pyautogui.position()), (120, 130))

    def test_unknown_action_raises(self):
        with self.assertRaises(ValueError):
            executor.execute({"type": "explode"})

    def test_screenshot_is_base64_png(self):
        import base64
        raw = base64.standard_b64decode(executor.screenshot_png_base64())
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")


class AgentLoopTests(unittest.TestCase):
    def test_loop_runs_script_and_stops_on_done(self):
        model = MockModel([
            {"type": "move", "x": 200, "y": 210},
            {"type": "done", "summary": "moved"},
        ])
        history = agent.run("move the pointer", model=model, confirm=lambda r, a: False)
        self.assertEqual(len(history), 1)
        self.assertEqual(tuple(pyautogui.position()), (200, 210))

    def test_refused_risky_action_stops_the_loop(self):
        model = MockModel([
            {"type": "type", "text": "enter my password now"},
            {"type": "move", "x": 5, "y": 5},
        ])
        history = agent.run("type something", model=model, confirm=lambda r, a: False)
        self.assertEqual(history[-1]["result"], "refused by user")
        self.assertNotEqual(tuple(pyautogui.position()), (5, 5))

    def test_max_steps_is_enforced(self):
        model = MockModel([{"type": "wait", "seconds": 0}] * 5)
        history = agent.run("wait", model=model, confirm=lambda r, a: False, max_steps=3)
        self.assertEqual(len(history), 3)


if __name__ == "__main__":
    unittest.main()
