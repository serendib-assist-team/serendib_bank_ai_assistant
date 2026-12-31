"""Tests for the SENORA AI page logic. No server or language model is needed."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ui"))

import senora_logic as logic  # noqa: E402

from serendib_assistant import api_client  # noqa: E402

URL = "http://api.test"


def _reply(**changes):
    values = {
        "answer": "An answer",
        "conversation_id": "c1",
        "sources": [],
        "tool_calls": [],
        "confirmation_required": False,
        "pending_action_id": None,
        "pending_action": None,
    }
    values.update(changes)
    return api_client.ChatReply(**values)


def _proposal():
    return _reply(
        confirmation_required=True,
        pending_action_id="p1",
        pending_action={"category": "Card", "description": "<b>Charged twice</b>"},
    )


@pytest.fixture
def calls(monkeypatch):
    made = []

    def send(base_url, message, conversation_id):
        made.append(("chat", conversation_id))
        return _proposal() if "complaint" in message else _reply()

    def confirm(base_url, pending_id, conversation_id):
        made.append(("confirm", pending_id, conversation_id))
        return _reply(answer="Recorded")

    def cancel(base_url, pending_id, conversation_id):
        made.append(("cancel", pending_id, conversation_id))

    monkeypatch.setattr(api_client, "send_message", send)
    monkeypatch.setattr(api_client, "confirm_action", confirm)
    monkeypatch.setattr(api_client, "cancel_action", cancel)
    return made


def _run(steps):
    return [busy for _, busy in steps]


def test_send_shows_busy_then_reply_and_keeps_conversation_id(calls):
    state = logic.new_state()
    assert _run(logic.send(state, "Fees?", URL)) == [True, False]
    _run(logic.send(state, "And cards?", URL))
    assert calls == [("chat", None), ("chat", "c1")]
    assert len(logic.chat_messages(state, False)) == 4


def test_blank_message_is_not_sent(calls):
    _run(logic.send(logic.new_state(), "   ", URL))
    assert calls == []


def test_complaint_is_not_submitted_without_confirmation(calls):
    state = logic.new_state()
    _run(logic.send(state, "complaint", URL))
    assert [call[0] for call in calls] == ["chat"]
    assert logic.active_chat(state)["pending"]["status"] == "pending"


def test_confirm_sends_once(calls):
    state = logic.new_state()
    _run(logic.send(state, "complaint", URL))
    _run(logic.confirm(state, URL))
    _run(logic.confirm(state, URL))
    assert calls.count(("confirm", "p1", "c1")) == 1
    assert logic.active_chat(state)["pending"]["status"] == "confirmed"


def test_cancel_then_confirm_submits_nothing(calls):
    state = logic.new_state()
    _run(logic.send(state, "complaint", URL))
    _run(logic.cancel(state, URL))
    _run(logic.confirm(state, URL))
    assert [call[0] for call in calls] == ["chat", "cancel"]


def test_api_errors_are_shown(monkeypatch):
    def fail(*args):
        raise api_client.ApiError("The API is unavailable.")

    monkeypatch.setattr(api_client, "send_message", fail)
    state = logic.new_state()
    _run(logic.send(state, "Fees?", URL))
    assert "Something went wrong" in logic.chat_messages(state, False)[-1]["content"]


def test_new_conversation_keeps_the_old_one(calls):
    state = logic.new_state()
    _run(logic.send(state, "Fees?", URL))
    logic.start_new_chat(state)
    assert logic.chat_messages(state, False) == []
    assert logic.history_choices(state) == [("Fees?", 0)]
    logic.select_chat(state, 0)
    assert len(logic.chat_messages(state, False)) == 2


def test_untrusted_text_is_neutralised(calls):
    assert logic.safe_text("<script>") == "&lt;script>"
    assert logic.safe_text("![a](http://x/a.png)") == "[a](http://x/a.png)"
    state = logic.new_state()
    _run(logic.send(state, "complaint", URL))
    shown = logic.pending_html(logic.active_chat(state)["pending"])
    assert "<b>" not in shown
