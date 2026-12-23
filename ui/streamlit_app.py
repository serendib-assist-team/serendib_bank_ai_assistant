"""ARTHENA AI — Intelligent Banking Assistant Streamlit interface."""

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from serendib_assistant import api_client  # noqa: E402

load_dotenv()

st.set_page_config(
    page_title="ARTHENA AI | Intelligent Banking Assistant",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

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
    return [
        {
            "Tool": str(item.get("name") or ""),
            "Status": str(item.get("status") or ""),
            "Summary": str(item.get("summary") or ""),
        }
        for item in tool_calls
    ]


def inject_styles() -> None:
    """Install ARTHENA AI visual theme and animations."""

    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

        :root {
            --navy: #0b1424;
            --navy-light: #111f34;
            --navy-soft: #182943;
            --gold: #d7b875;
            --gold-light: #f0dca9;
            --text: #e9edf4;
            --muted: #98a6b9;
            --border: rgba(215, 184, 117, 0.19);
            --surface: rgba(20, 34, 54, 0.82);
        }

        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
        }

        .stApp {
            background:
                radial-gradient(
                    ellipse at 75% 0%,
                    rgba(42, 69, 105, .22),
                    transparent 38%
                ),
                radial-gradient(
                    ellipse at 0% 45%,
                    rgba(215, 184, 117, .045),
                    transparent 32%
                ),
                var(--navy);
            color: var(--text);
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        [data-testid="stMainBlockContainer"] {
            max-width: 1120px;
            padding-top: 2.2rem;
            padding-bottom: 7rem;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #101d30 0%, #0b1424 100%);
            border-right: 1px solid var(--border);
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.4rem;
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: var(--muted);
        }

        [data-testid="stChatMessage"] {
            background: rgba(20, 34, 54, .60);
            border: 1px solid rgba(255,255,255,.055);
            border-radius: 17px;
            padding: 1.1rem 1.2rem;
            margin-bottom: 1rem;
            animation: messageIn .35s ease both;
        }

        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
            background: rgba(215, 184, 117, .075);
            border-color: rgba(215, 184, 117, .15);
        }

        [data-testid="stChatInput"] {
            border: 1px solid rgba(215,184,117,.32);
            border-radius: 17px;
            background: #111f34;
            box-shadow: 0 8px 35px rgba(0,0,0,.20);
        }

        [data-testid="stChatInput"]:focus-within {
            border-color: var(--gold);
            box-shadow: 0 0 0 2px rgba(215,184,117,.12);
        }

        [data-testid="stChatInput"] textarea {
            color: var(--text);
        }

        [data-testid="stExpander"] {
            border: 1px solid rgba(215,184,117,.14);
            border-radius: 13px;
            background: rgba(17,31,52,.55);
            overflow: hidden;
        }

        [data-testid="stExpander"] summary {
            color: var(--gold-light);
        }

        .stButton > button {
            border-radius: 11px;
            border: 1px solid rgba(215,184,117,.25);
            background: rgba(215,184,117,.07);
            color: var(--gold-light);
            font-weight: 600;
            transition: all .22s ease;
        }

        .stButton > button:hover {
            border-color: var(--gold);
            background: rgba(215,184,117,.16);
            color: white;
            transform: translateY(-2px);
            box-shadow: 0 7px 20px rgba(0,0,0,.18);
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #d7b875, #b99755);
            color: #111a29;
            border: none;
        }

        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #f0dca9, #d7b875);
            color: #111a29;
        }

        [data-testid="stStatusWidget"] {
            background: transparent;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border);
            border-radius: 10px;
            overflow: hidden;
        }

        .arthena-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 1.6rem;
        }

        .arthena-symbol {
            width: 43px;
            height: 43px;
            border: 1px solid rgba(215,184,117,.55);
            border-radius: 13px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--gold-light);
            font-size: 25px;
            background: linear-gradient(
                145deg,
                rgba(215,184,117,.18),
                rgba(215,184,117,.025)
            );
            box-shadow: 0 0 24px rgba(215,184,117,.08);
        }

        .arthena-name {
            font-family: 'Manrope', sans-serif;
            font-size: 21px;
            font-weight: 800;
            letter-spacing: 2px;
            color: #f4f0e7;
            line-height: 1.2;
        }

        .arthena-tagline {
            font-size: 10px;
            color: var(--gold);
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-top: 4px;
        }

        .eyebrow {
            color: var(--gold);
            font-size: 11px;
            letter-spacing: 3px;
            text-transform: uppercase;
            font-weight: 700;
            margin-bottom: 13px;
        }

        .hero-title {
            font-family: 'Manrope', sans-serif;
            font-size: clamp(34px, 5vw, 53px);
            line-height: 1.13;
            letter-spacing: -1.8px;
            font-weight: 800;
            color: #f4f0e7;
            margin: 0;
        }

        .hero-title span {
            color: var(--gold);
        }

        .hero-description {
            color: #a7b3c4;
            font-size: 15px;
            line-height: 1.8;
            max-width: 620px;
            margin-top: 17px;
        }

        .hero-line {
            height: 1px;
            background: linear-gradient(90deg, var(--gold), transparent);
            margin: 27px 0 30px;
            opacity: .55;
        }

        .section-label {
            font-family: 'Manrope', sans-serif;
            font-size: 13px;
            font-weight: 700;
            color: #e7eaf0;
            letter-spacing: .5px;
            margin-bottom: 13px;
        }

        .suggestion-card {
            min-height: 112px;
            padding: 17px;
            border: 1px solid rgba(215,184,117,.17);
            border-radius: 15px;
            background: linear-gradient(
                145deg,
                rgba(27,45,69,.83),
                rgba(15,28,46,.78)
            );
            transition: all .25s ease;
        }

        .suggestion-card:hover {
            transform: translateY(-4px);
            border-color: rgba(215,184,117,.55);
            background: linear-gradient(
                145deg,
                rgba(37,57,83,.9),
                rgba(18,32,51,.9)
            );
        }

        .suggestion-icon {
            color: var(--gold);
            font-size: 20px;
            margin-bottom: 9px;
        }

        .suggestion-title {
            color: #edf0f5;
            font-weight: 700;
            font-size: 13px;
            margin-bottom: 5px;
        }

        .suggestion-description {
            color: #93a2b6;
            font-size: 11px;
            line-height: 1.5;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 7px 11px;
            border: 1px solid rgba(215,184,117,.2);
            background: rgba(215,184,117,.07);
            color: var(--gold-light);
            border-radius: 30px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: .5px;
        }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #58c99a;
            box-shadow: 0 0 10px rgba(88,201,154,.7);
        }

        .status-dot.offline {
            background: #d69b62;
            box-shadow: 0 0 10px rgba(214,155,98,.5);
        }

        .sidebar-caption {
            font-size: 10px;
            color: #8190a5;
            line-height: 1.7;
        }

        .footer-note {
            text-align: center;
            color: #748399;
            font-size: 10px;
            letter-spacing: .4px;
            margin-top: 35px;
            padding-top: 16px;
            border-top: 1px solid rgba(255,255,255,.06);
        }

        @keyframes messageIn {
            from { opacity: 0; transform: translateY(9px); }
            to { opacity: 1; transform: translateY(0); }
        }

        @keyframes softGlow {
            0%, 100% { box-shadow: 0 0 18px rgba(215,184,117,.05); }
            50% { box-shadow: 0 0 30px rgba(215,184,117,.13); }
        }

        .arthena-symbol {
            animation: softGlow 5s ease-in-out infinite;
        }

        @media (max-width: 700px) {
            [data-testid="stMainBlockContainer"] {
                padding: 1.2rem 1rem 6rem;
            }

            .hero-title {
                font-size: 35px;
            }

            .arthena-name {
                font-size: 18px;
            }
        }

        /* Keep Streamlit controls legible in the dark theme. */
        [data-testid="stMarkdownContainer"],
        [data-testid="stChatMessageContent"] {
            color: var(--text);
        }

        [data-testid="stCaptionContainer"] {
            color: var(--muted);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    st.markdown(
        """
        <div class="arthena-brand">
            <div class="arthena-symbol">✦</div>
            <div>
                <div class="arthena-name">ARTHENA AI</div>
                <div class="arthena-tagline">Intelligence with Purpose</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_evidence(message: dict) -> None:
    """Display sources and tool calls under an assistant answer."""
    sources = message.get("sources", [])
    tool_calls = message.get("tool_calls", [])

    with st.expander(f"✦  Evidence & sources  ·  {len(sources)}"):
        if sources:
            st.dataframe(
                source_rows(sources),
                hide_index=True,
                width="stretch",
                column_config={
                    "Link": st.column_config.LinkColumn("Open source"),
                },
            )
        else:
            st.caption("No source documents were returned for this answer.")

    with st.expander(f"⚙  Agent activity  ·  {len(tool_calls)}"):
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

    if not isinstance(action, dict) or not isinstance(action_id, str) or not action_id:
        return

    st.divider()
    st.subheader("Review your complaint")
    st.warning(
        "This action requires your explicit approval. "
        "Nothing will be submitted unless you confirm."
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

    cancellation_error = message.get("cancellation_error")
    if isinstance(cancellation_error, str) and cancellation_error:
        st.error(f"Cancellation failed: {cancellation_error}")

    confirm_col, cancel_col = st.columns(2)

    with confirm_col:
        confirm_clicked = st.button(
            "Confirm complaint",
            key=f"confirm_{action_id}",
            type="primary",
            use_container_width=True,
        )

    with cancel_col:
        cancel_clicked = st.button(
            "Cancel complaint",
            key=f"cancel_{action_id}",
            use_container_width=True,
        )

    conversation_id = message.get("conversation_id")

    if cancel_clicked:
        if not isinstance(conversation_id, str) or not conversation_id:
            message["cancellation_error"] = (
                "The conversation ID is missing. Please start a new conversation."
            )
            st.error(message["cancellation_error"])
            return

        with st.spinner("Cancelling your complaint..."):
            try:
                reply = api_client.cancel_action(
                    api_client.get_base_url(),
                    pending_action_id=action_id,
                    conversation_id=conversation_id,
                )

                message["pending_status"] = "cancelled"
                message.pop("cancellation_error", None)

                if reply.conversation_id:
                    st.session_state.conversation_id = reply.conversation_id

                st.success("You cancelled this complaint. It was not submitted.")

            except api_client.ApiError as exc:
                message["cancellation_error"] = str(exc)
                st.error(f"Cancellation failed: {exc}")

        return

    if confirm_clicked:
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
                message.pop("cancellation_error", None)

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
    avatar = "✦" if message["role"] == "assistant" else "●"
    with st.chat_message(message["role"], avatar=avatar):
        render_body(message)


def render_welcome(api_online: bool) -> None:
    """Render the branded first-visit experience."""
    st.markdown(
        """
        <div style="margin-top:35px;">
            <div class="eyebrow">Your intelligent banking companion</div>
            <div class="hero-title">
                Banking clarity.<br>
                <span>Powered by intelligence.</span>
            </div>
            <div class="hero-description">
                Welcome to ARTHENA AI. Explore banking products, understand fees,
                and discover procedures through evidence-grounded answers.
                Every response is designed to be clear, useful, and transparent.
            </div>
            <div style="margin-top:23px;">
                <span class="status-pill">
                    <span class="status-dot"></span>
                    Secure assistant experience
                </span>
            </div>
            <div class="hero-line"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="section-label">Explore what you can ask</div>',
        unsafe_allow_html=True,
    )

    suggestions = [
        (
            "01",
            "Bank accounts",
            "What types of bank accounts are available?",
            "Explore account options and features.",
        ),
        (
            "02",
            "Fees & charges",
            "What fees and charges should I know about?",
            "Understand banking costs and charges.",
        ),
        (
            "03",
            "Banking procedures",
            "How do I open a bank account?",
            "Learn about common banking procedures.",
        ),
        (
            "04",
            "Eligibility",
            "What documents are needed to open an account?",
            "Explore requirements and eligibility.",
        ),
    ]

    columns = st.columns(2)

    for index, (number, title, question, description) in enumerate(suggestions):
        with columns[index % 2]:
            st.markdown(
                f"""
                <div class="suggestion-card">
                    <div class="suggestion-icon">✧</div>
                    <div class="suggestion-title">{html.escape(title)}</div>
                    <div class="suggestion-description">
                        {html.escape(description)}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                f"Ask about {title}  →",
                key=f"suggestion_{number}",
                use_container_width=True,
            ):
                st.session_state.queued_prompt = question
                st.rerun()

    if not api_online:
        st.warning(
            "The assistant API is currently offline. Start the FastAPI backend "
            "to send questions."
        )


# ---------------------------------------------------------------- state ----

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None

base_url = api_client.get_base_url()

if "api_online" not in st.session_state:
    st.session_state.api_online = api_client.check_health(base_url)

inject_styles()

# -------------------------------------------------------------- sidebar ----

with st.sidebar:
    render_brand()

    st.markdown("---")
    st.markdown("##### SYSTEM STATUS")

    if st.session_state.api_online:
        st.markdown(
            """
            <span class="status-pill">
                <span class="status-dot"></span>
                API connected
            </span>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <span class="status-pill">
                <span class="status-dot offline"></span>
                API offline
            </span>
            """,
            unsafe_allow_html=True,
        )

    st.caption("Backend endpoint")
    st.code(base_url, language=None)

    if st.button("↻  Check connection", use_container_width=True):
        st.session_state.api_online = api_client.check_health(base_url)
        st.rerun()

    st.markdown("---")

    st.markdown("##### WORKSPACE")

    if st.button("＋  New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.session_state.queued_prompt = None
        st.rerun()

    st.markdown("---")

    st.markdown("##### ABOUT ARTHENA")
    st.markdown(
        """
        <div class="sidebar-caption">
            ARTHENA AI is an intelligent banking assistant developed
            for an academic project.<br><br>
            It uses public banking documents and synthetic data
            for its demonstrations.<br><br>
            Answers are informational and are not financial advice.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sidebar-caption" style="text-align:center;">
            ARTHENA AI · INTELLIGENCE WITH PURPOSE
        </div>
        """,
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------- main ----

header_left, header_right = st.columns([3, 1])

with header_left:
    st.markdown(
        """
        <div class="eyebrow">INTELLIGENT BANKING ASSISTANT</div>
        <div style="
            font-family:Manrope,sans-serif;
            font-size:23px;
            font-weight:800;
            color:#f4f0e7;
            letter-spacing:-.5px;">
            How can I help you today?
        </div>
        """,
        unsafe_allow_html=True,
    )

with header_right:
    api_status_class = "" if st.session_state.api_online else "offline"
    api_status_text = "ONLINE" if st.session_state.api_online else "OFFLINE"

    st.markdown(
        f"""
        <div style="text-align:right;padding-top:8px;">
            <span class="status-pill">
                <span class="status-dot {api_status_class}"></span>
                {api_status_text}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

if not st.session_state.messages:
    render_welcome(st.session_state.api_online)

for past_message in st.session_state.messages:
    render_message(past_message)


# --------------------------------------------------------------- chat ----

typed_prompt = st.chat_input(
    "Ask ARTHENA anything about banking...",
)

prompt = st.session_state.queued_prompt or typed_prompt

if prompt and prompt.strip():
    st.session_state.queued_prompt = None

    user_message = {
        "role": "user",
        "content": prompt.strip(),
    }

    st.session_state.messages.append(user_message)
    render_message(user_message)

    with st.chat_message("assistant", avatar="✦"):
        with st.spinner("ARTHENA is analysing your question..."):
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

st.markdown(
    """
    <div class="footer-note">
        ARTHENA AI · INTELLIGENCE WITH PURPOSE · POWERED BY EVIDENCE
    </div>
    """,
    unsafe_allow_html=True,
)
