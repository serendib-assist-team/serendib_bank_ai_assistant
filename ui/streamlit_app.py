"""Streamlit interface for the Serendib Bank AI Assistant."""

import re
import sys
from pathlib import Path

# Add src/ to the import path because the project is not installed as a package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from serendib_assistant import api_client  # noqa: E402

load_dotenv()

st.set_page_config(page_title="Serendib Bank AI Assistant", layout="wide")

# Remove Markdown images to prevent external image requests from model output.
_INLINE_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_REFERENCE_IMAGE = re.compile(r"!\[([^\]]*)\]\[[^\]]*\]")


def safe_answer_text(text: str) -> str:
    """Remove Markdown image syntax before displaying model text."""
    text = _INLINE_IMAGE.sub(r"\1", text)
    return _REFERENCE_IMAGE.sub(r"\1", text)


def _safe_link(url: object) -> str:
    """Return a URL only if it is a normal HTTP or HTTPS link."""
    if isinstance(url, str) and url.startswith(("http://", "https://")):
        return url
    return ""


def source_rows(sources: list[dict]) -> list[dict[str, str]]:
    """Convert source items into plain table rows."""
    return [
        {
            "Title": str(item.get("title") or ""),
            "Publisher": str(item.get("publisher") or ""),
            "Page": str(item.get("page") or ""),
            "Section": str(item.get("section") or ""),
            "Link": _safe_link(item.get("url")),
        }
        for item in sources
    ]


def tool_call_rows(tool_calls: list[dict]) -> list[dict[str, str]]:
    """Convert tool call items into plain table rows."""
    return [
        {
            "Tool": str(item.get("name") or ""),
            "Status": str(item.get("status") or ""),
            "Summary": str(item.get("summary") or ""),
        }
        for item in tool_calls
    ]


def render_evidence(message: dict) -> None:
    """Display sources and tool calls under an assistant answer."""
    sources = message.get("sources", [])
    tool_calls = message.get("tool_calls", [])

    with st.expander(f"Sources ({len(sources)})"):
        if sources:
            st.dataframe(
                source_rows(sources),
                hide_index=True,
                width="stretch",
                column_config={"Link": st.column_config.LinkColumn("Link")},
            )
        else:
            st.caption("The backend returned no sources for this answer.")

    with st.expander(f"Tool calls ({len(tool_calls)})"):
        if tool_calls:
            st.dataframe(
                tool_call_rows(tool_calls),
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("No tools were used for this answer.")


def render_confirmation(message: dict) -> None:
    """Display a pending complaint and require explicit user confirmation."""
    action = message.get("pending_action")
    action_id = message.get("pending_action_id")
    status = message.get("pending_status", "pending")

    if not isinstance(action, dict) or not action_id:
        return

    st.divider()
    st.subheader("Complaint confirmation")
    st.warning(
        "Please review the complaint below. It will not be submitted "
        "unless you explicitly confirm."
    )

    st.write("**Category:**", str(action.get("category") or "Not provided"))
    st.write("**Description:**", str(action.get("description") or "Not provided"))

    if status == "confirmed":
        st.success("The complaint confirmation was processed.")
        result = message.get("confirmation_result")
        if isinstance(result, str) and result:
            st.markdown(safe_answer_text(result))
        return

    if status == "cancelled":
        st.info("You cancelled this complaint. It was not submitted.")
        return

    if status == "failed":
        st.error(
            message.get(
                "confirmation_error",
                "Confirmation could not be processed.",
            )
        )
        return

    confirm_col, cancel_col = st.columns(2)

    with confirm_col:
        confirm_clicked = st.button(
            "Confirm complaint",
            key=f"confirm_{action_id}",
            type="primary",
        )

    with cancel_col:
        cancel_clicked = st.button(
            "Cancel complaint",
            key=f"cancel_{action_id}",
        )

    if cancel_clicked:
        message["pending_status"] = "cancelled"
        st.info("You cancelled this complaint. It was not submitted.")
        return

    if confirm_clicked:
        conversation_id = message.get("conversation_id")

        if not isinstance(conversation_id, str) or not conversation_id:
            message["pending_status"] = "failed"
            message["confirmation_error"] = (
                "The conversation ID is missing. Please start a new conversation."
            )
            st.error(message["confirmation_error"])
            return

        with st.spinner("Processing your confirmation..."):
            try:
                reply = api_client.confirm_action(
                    api_client.get_base_url(),
                    pending_action_id=action_id,
                    conversation_id=conversation_id,
                )

                message["pending_status"] = "confirmed"
                message["confirmation_result"] = reply.answer

                if reply.conversation_id:
                    st.session_state.conversation_id = reply.conversation_id

                st.success("The complaint confirmation was processed.")
                st.markdown(safe_answer_text(reply.answer))

            except api_client.ApiError as exc:
                message["pending_status"] = "failed"
                message["confirmation_error"] = str(exc)
                st.error(str(exc))


def render_body(message: dict) -> None:
    """Render the content inside one chat message."""
    if message.get("error"):
        st.error(message["error"])
        return

    st.markdown(safe_answer_text(message["content"]))

    if message["role"] == "assistant":
        render_evidence(message)
        render_confirmation(message)


def render_message(message: dict) -> None:
    """Render one user or assistant chat bubble."""
    with st.chat_message(message["role"]):
        render_body(message)


# ---------------------------------------------------------------- state ----

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

base_url = api_client.get_base_url()

if "api_online" not in st.session_state:
    st.session_state.api_online = api_client.check_health(base_url)


# -------------------------------------------------------------- sidebar ----

with st.sidebar:
    st.header("Backend")
    st.caption(base_url)

    if st.button("Check connection"):
        st.session_state.api_online = api_client.check_health(base_url)

    if st.session_state.api_online:
        st.success("Connected")
    else:
        st.warning("Not connected. Start the FastAPI server, then check again.")

    if st.button("New conversation"):
        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.rerun()

    st.divider()
    st.caption(
        "Serendib Bank is a fictional bank used for a university project. "
        "Answers come from public documents and are not financial advice."
    )


# ----------------------------------------------------------------- main ----

st.title("Serendib Bank AI Assistant")
st.caption(
    "Ask about banking products, fees and procedures. "
    "Each answer shows its sources and the tools the assistant used."
)

for past_message in st.session_state.messages:
    render_message(past_message)


prompt = st.chat_input("Ask a question")

if prompt and prompt.strip():
    user_message = {
        "role": "user",
        "content": prompt.strip(),
    }

    st.session_state.messages.append(user_message)
    render_message(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Working on it..."):
            try:
                reply = api_client.send_message(
                    base_url,
                    user_message["content"],
                    st.session_state.conversation_id,
                )

                assistant_message = {
                    "role": "assistant",
                    "content": reply.answer,
                    "sources": reply.sources,
                    "tool_calls": reply.tool_calls,
                    "conversation_id": reply.conversation_id,
                }

                if reply.confirmation_required:
                    assistant_message.update(
                        {
                            "pending_action_id": reply.pending_action_id,
                            "pending_action": reply.pending_action,
                            "pending_status": "pending",
                        }
                    )

                if reply.conversation_id:
                    st.session_state.conversation_id = reply.conversation_id

                st.session_state.api_online = True

            except api_client.ApiError as exc:
                assistant_message = {
                    "role": "assistant",
                    "content": "",
                    "error": str(exc),
                }

        render_body(assistant_message)

    st.session_state.messages.append(assistant_message)
