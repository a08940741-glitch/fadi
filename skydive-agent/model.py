"""Model backends. Each one takes a goal, a screenshot and history, and returns
one action dict. Pick the provider with SKYDIVE_PROVIDER=openai|anthropic|mock.

Keys are read from the environment only (OPENAI_API_KEY / ANTHROPIC_API_KEY).
Nothing here stores or prints a key.
"""
import json
import os
import re

SYSTEM_PROMPT = """You control a desktop computer one step at a time.
You receive the user's goal and the current screenshot. Reply with ONLY one JSON object
describing the next action, no prose. Allowed actions:
{"type":"click","x":int,"y":int}
{"type":"double_click","x":int,"y":int}
{"type":"type","text":str}
{"type":"key","keys":["ctrl","c"]}   (or a single key name like "enter")
{"type":"scroll","amount":int}       (negative = down)
{"type":"wait","seconds":number}
{"type":"done","summary":str}        (when the goal is complete or impossible)
Coordinates are pixels on the screenshot. Never type passwords or payment details.
"""

_JSON = re.compile(r"\{.*\}", re.DOTALL)


def _parse(text: str) -> dict:
    match = _JSON.search(text)
    if not match:
        raise ValueError(f"model did not return JSON: {text[:200]!r}")
    return json.loads(match.group(0))


class MockModel:
    """Scripted actions for tests; no network, no key."""

    def __init__(self, script):
        self.script = list(script)

    def next_action(self, goal, png_b64, history):
        return self.script.pop(0) if self.script else {"type": "done", "summary": "script finished"}


class OpenAIModel:
    def __init__(self, model=None):
        from openai import OpenAI  # imported lazily so mock tests need no SDK
        self.client = OpenAI()  # reads OPENAI_API_KEY
        self.model = model or os.environ.get("SKYDIVE_MODEL", "gpt-5")

    def next_action(self, goal, png_b64, history):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "input_text", "text": f"Goal: {goal}\nPrevious actions: {history[-5:]}"},
                {"type": "input_image", "image_url": f"data:image/png;base64,{png_b64}"},
            ]},
        ]
        resp = self.client.responses.create(model=self.model, input=messages)
        return _parse(resp.output_text)


class AnthropicModel:
    def __init__(self, model=None):
        import anthropic
        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model or os.environ.get("SKYDIVE_MODEL", "claude-sonnet-5-5")

    def next_action(self, goal, png_b64, history):
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64}},
                {"type": "text", "text": f"Goal: {goal}\nPrevious actions: {history[-5:]}"},
            ]}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return _parse(text)


def make_model(script=None):
    provider = os.environ.get("SKYDIVE_PROVIDER", "openai").lower()
    if provider == "mock":
        return MockModel(script or [])
    if provider == "anthropic":
        return AnthropicModel()
    if provider == "openai":
        return OpenAIModel()
    raise ValueError(f"unknown SKYDIVE_PROVIDER: {provider}")
