"""Offline test: the Anthropic call must only use arguments the SDK accepts."""
from types import SimpleNamespace

import common.llm as llm


def test_chat_completion_does_not_send_temperature(monkeypatch):
    captured = {}

    class FakeMessages:
        def create(self, *, model, max_tokens, system, messages):  # strict: no temperature
            captured.update(model=model, system=system, messages=messages)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=" ok ")])

    class FakeClient:
        def __init__(self, api_key=None):
            self.messages = FakeMessages()

    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    assert llm.chat_completion("sys", "hello", temperature=0.2) == "ok"
    assert captured["messages"] == [{"role": "user", "content": "hello"}]
