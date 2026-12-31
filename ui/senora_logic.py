"""Conversation state and safe rendering for the SENORA AI page.

Nothing here imports Gradio, so it can be tested on its own. All banking work
stays in the FastAPI backend, reached through serendib_assistant.api_client.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from datetime import datetime

from serendib_assistant import api_client

TITLE_LIMIT = 42
_INLINE_IMAGE = re.compile(r"!(\[[^\]]*\]\([^)]*\))")
_REFERENCE_IMAGE = re.compile(r"!(\[[^\]]*\]\[[^\]]*\])")


def new_state() -> dict:
    return {"chats": [_new_chat()], "active": 0}


def _new_chat() -> dict:
    return {"title": "", "conversation_id": None, "messages": [], "pending": None}


def active_chat(state: dict) -> dict:
    return state["chats"][state["active"]]


def start_new_chat(state: dict) -> dict:
    """Open an empty conversation. Reuse the current one if it is still empty."""
    if active_chat(state)["messages"]:
        empty = [i for i, c in enumerate(state["chats"]) if not c["messages"]]
        if empty:
            state["active"] = empty[0]
        else:
            state["chats"].append(_new_chat())
            state["active"] = len(state["chats"]) - 1
    return state


def select_chat(state: dict, index: int | None) -> dict:
    if index is not None and 0 <= index < len(state["chats"]):
        state["active"] = index
    return state


def history_choices(state: dict) -> list[tuple[str, int]]:
    return [
        (chat["title"], i) for i, chat in enumerate(state["chats"]) if chat["messages"]
    ]


def _now() -> str:
    return datetime.now().strftime("%H:%M")


def send(state: dict, text: str, base_url: str) -> Iterator[tuple[dict, bool]]:
    """Yield (state, busy): once with the question shown, once with the reply."""
    text = (text or "").strip()
    if not text:
        yield state, False
        return

    chat = active_chat(state)
    if not chat["title"]:
        short = text[:TITLE_LIMIT].rstrip()
        chat["title"] = short + ("..." if len(text) > TITLE_LIMIT else "")
    chat["messages"].append({"role": "user", "text": text, "time": _now()})
    yield state, True

    try:
        reply = api_client.send_message(base_url, text, chat["conversation_id"])
    except api_client.ApiError as exc:
        chat["messages"].append(
            {"role": "assistant", "text": str(exc), "time": _now(), "error": True}
        )
        yield state, False
        return

    chat["messages"].append(
        {
            "role": "assistant",
            "text": reply.answer,
            "time": _now(),
            "sources": reply.sources,
            "tool_calls": reply.tool_calls,
        }
    )
    if reply.conversation_id:
        chat["conversation_id"] = reply.conversation_id

    # Show a proposal only if there is something exact for the user to approve.
    if (
        reply.confirmation_required
        and reply.pending_action_id
        and isinstance(reply.pending_action, dict)
        and reply.conversation_id
    ):
        chat["pending"] = {
            "id": reply.pending_action_id,
            "conversation_id": reply.conversation_id,
            "details": reply.pending_action,
            "status": "pending",
            "note": "",
        }
    yield state, False


def confirm(state: dict, base_url: str) -> Iterator[tuple[dict, bool]]:
    """Send the user's explicit approval. Only a pending proposal can be sent."""
    pending = active_chat(state)["pending"]
    if not pending or pending["status"] != "pending":
        yield state, False
        return

    pending["status"] = "sending"
    pending["note"] = ""
    yield state, True
    try:
        reply = api_client.confirm_action(
            base_url, pending["id"], pending["conversation_id"]
        )
    except api_client.ApiError as exc:
        # The server consumes a proposal before writing, so never resend it.
        pending["status"] = "failed"
        pending["note"] = str(exc)
    else:
        pending["status"] = "confirmed"
        pending["note"] = reply.answer
    yield state, False


def cancel(state: dict, base_url: str) -> Iterator[tuple[dict, bool]]:
    pending = active_chat(state)["pending"]
    if not pending or pending["status"] != "pending":
        yield state, False
        return

    pending["status"] = "sending"
    pending["note"] = ""
    yield state, True
    try:
        api_client.cancel_action(base_url, pending["id"], pending["conversation_id"])
    except api_client.ApiError as exc:
        pending["status"] = "pending"
        pending["note"] = f"Cancellation failed: {exc}"
    else:
        pending["status"] = "cancelled"
    yield state, False


# ------------------------------------------------------------- rendering ----


def safe_text(value: object) -> str:
    """Stop backend or user text from injecting HTML or loading remote images."""
    text = str(value or "").replace("<", "&lt;")
    text = _INLINE_IMAGE.sub(r"\1", text)
    return _REFERENCE_IMAGE.sub(r"\1", text)


def _escape(value: object) -> str:
    """Escape a value placed inside our own HTML."""
    return html.escape(str(value or ""), quote=True)


def _sources_html(sources: list[dict]) -> str:
    if not sources:
        return ""
    items = []
    for source in sources:
        details = [source.get("publisher")]
        if source.get("page"):
            details.append(f"page {source['page']}")
        if source.get("section"):
            details.append(source["section"])
        meta = " · ".join(_escape(part) for part in details if part)
        url = source.get("url")
        link = ""
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            link = (
                f' <a href="{_escape(url)}" target="_blank" '
                'rel="noopener noreferrer">Open source</a>'
            )
        items.append(
            f"<li><strong>{_escape(source.get('title'))}</strong><br>"
            f"<span>{meta}</span>{link}</li>"
        )
    return (
        f'<details class="senora-details"><summary>Sources ({len(items)})</summary>'
        f"<ul>{''.join(items)}</ul></details>"
    )


def _tools_html(tool_calls: list[dict]) -> str:
    if not tool_calls:
        return ""
    items = "".join(
        f"<li><strong>{_escape(call.get('name'))}</strong> "
        f"<em>{_escape(call.get('status'))}</em><br>"
        f"<span>{_escape(call.get('summary'))}</span></li>"
        for call in tool_calls
    )
    return (
        '<details class="senora-details">'
        f"<summary>Agent activity ({len(tool_calls)})</summary>"
        f"<ul>{items}</ul></details>"
    )


def chat_messages(state: dict, busy: bool) -> list[dict]:
    """The active conversation in the format gr.Chatbot expects."""
    rows = []
    for message in active_chat(state)["messages"]:
        body = safe_text(message["text"])
        if message.get("error"):
            body = f'<span class="senora-error">Something went wrong</span>\n\n{body}'
        for block in (
            _sources_html(message.get("sources") or []),
            _tools_html(message.get("tool_calls") or []),
        ):
            if block:
                body += f"\n\n{block}"
        body += f'\n\n<span class="senora-time">{_escape(message["time"])}</span>'
        rows.append({"role": message["role"], "content": body})

    messages = active_chat(state)["messages"]
    if busy and messages and messages[-1]["role"] == "user":
        rows.append(
            {
                "role": "assistant",
                "content": '<span class="senora-typing"><i></i><i></i><i></i></span> '
                "SENORA is analysing your request...",
            }
        )
    return rows


def pending_html(pending: dict) -> str:
    details = pending["details"]
    status = pending["status"]
    headline = {
        "pending": "Review your complaint",
        "sending": "Sending your decision...",
        "confirmed": "Confirmation processed",
        "cancelled": "Cancelled. Nothing was submitted.",
        "failed": "Confirmation failed",
    }[status]
    hint = ""
    if status == "pending":
        hint = "<p>Nothing is submitted unless you press Confirm.</p>"
    note = f'<p class="note">{_escape(pending["note"])}</p>' if pending["note"] else ""
    return (
        f'<div class="senora-complaint {status}"><h3>{headline}</h3>{hint}'
        f"<dl><dt>Category</dt><dd>{_escape(details.get('category'))}</dd>"
        f"<dt>Description</dt><dd>{_escape(details.get('description'))}</dd></dl>"
        f"{note}</div>"
    )
