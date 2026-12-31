"""SENORA AI: the Gradio interface for the Serendib Bank assistant.

Run from the repository root, with the FastAPI backend already running:

    python ui/gradio_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

UI_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(UI_DIR))
sys.path.insert(0, str(UI_DIR.parent / "src"))

import gradio as gr  # noqa: E402
import senora_logic as logic  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from serendib_assistant import api_client  # noqa: E402

WELCOME = (
    "Hello! I'm SENORA, your intelligent banking assistant. How can I help you today?"
)
SUGGESTIONS = (
    "What services does Serendib Bank offer?",
    "How can I report a lost debit card?",
    "What documents are required to open an account?",
    "How can I check my account-related information?",
    "How do I submit a banking complaint?",
)
CATEGORIES = {
    "Savings accounts": "What are the conditions for a savings account?",
    "Fixed deposits": "What are the terms of a fixed deposit?",
    "Credit cards": "What fees apply to a credit card?",
    "Personal loans": "What are the eligibility rules for a personal loan?",
    "Complaints": "What is the procedure for making a complaint?",
}

LOGO = (
    '<svg viewBox="0 0 64 64" aria-hidden="true"><defs>'
    '<linearGradient id="sg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#3b82f6"/>'
    '</linearGradient></defs><rect width="64" height="64" rx="18" fill="url(#sg)"/>'
    '<path d="M43 21c-3-5-8-6-13-5-6 1-9 4-9 8 0 10 23 6 23 17 0 5-5 8-11 8-6 0'
    '-11-2-13-7" fill="none" stroke="#06122b" stroke-width="6" '
    'stroke-linecap="round"/></svg>'
)
BRAND = (
    f'<div class="senora-brand">{LOGO}<div><b>SENORA AI</b>'
    "<span>Your Intelligent Banking Assistant</span></div></div>"
)
HERO = (
    f'<div class="senora-hero"><div class="senora-orb">{LOGO}</div>'
    f"<h1>SENORA AI</h1><p>{WELCOME}</p></div>"
)
HELP = """
Ask about accounts, deposits, cards, loans and complaint procedures. Open
**Sources** under an answer to check where it came from.

This is an academic prototype using public documents and synthetic data. Do not
enter real account numbers or personal details. Answers are not financial advice.

Conversation history is kept only until you reload this page.
"""


def status_html() -> str:
    online = api_client.check_health(api_client.get_base_url())
    label = "Backend reachable" if online else "Backend offline"
    return (
        f'<div class="senora-status {"on" if online else "off"}" role="status">'
        f"<i></i>{label}</div>"
    )


def build_app() -> gr.Blocks:
    with gr.Blocks(
        title="SENORA AI | Your Intelligent Banking Assistant",
        analytics_enabled=False,
        fill_height=True,
    ) as demo:
        state = gr.State(logic.new_state())

        with gr.Sidebar(elem_id="senora-sidebar", width=300):
            gr.HTML(BRAND)
            new_button = gr.Button("+ New conversation", elem_classes="senora-primary")
            history = gr.Radio(
                [], label="This session", visible=False, elem_id="senora-history"
            )
            gr.HTML('<p class="senora-label">Banking help</p>')
            category_buttons = [
                gr.Button(name, size="sm", elem_classes="senora-category")
                for name in CATEGORIES
            ]
            with gr.Accordion("Help and about", open=False):
                gr.Markdown(HELP)
            status = gr.HTML()
            status_button = gr.Button("Check connection", size="sm")

        with gr.Column(elem_id="senora-main"):
            gr.HTML('<div class="senora-topbar">' + BRAND + "</div>")
            with gr.Column(elem_id="senora-welcome") as welcome:
                gr.HTML(HERO)
                with gr.Row(elem_classes="senora-cards"):
                    suggestion_buttons = [
                        gr.Button(question, elem_classes="senora-card")
                        for question in SUGGESTIONS
                    ]
            chatbot = gr.Chatbot(
                elem_id="senora-chat",
                show_label=False,
                visible=False,
                height="56vh",
                buttons=[],
                allow_tags=False,
            )
            with gr.Column(visible=False, elem_id="senora-confirm") as confirm_panel:
                confirm_view = gr.HTML()
                with gr.Row():
                    confirm_button = gr.Button(
                        "Confirm complaint", elem_classes="senora-primary"
                    )
                    cancel_button = gr.Button("Cancel complaint")
            with gr.Row(elem_id="senora-composer", equal_height=True):
                message = gr.Textbox(
                    placeholder="Ask SENORA anything about banking...",
                    show_label=False,
                    container=False,
                    lines=1,
                    max_lines=5,
                    max_length=4000,
                    scale=8,
                )
                send_button = gr.Button(
                    "Send", elem_classes="senora-primary", scale=1, min_width=90
                )
            gr.HTML(
                '<p class="senora-foot">SENORA AI can make mistakes. '
                "Check the sources before relying on an answer.</p>"
            )

        lockable = [
            new_button,
            send_button,
            *suggestion_buttons,
            *category_buttons,
        ]
        outputs = [
            state,
            chatbot,
            welcome,
            history,
            confirm_panel,
            confirm_view,
            confirm_button,
            cancel_button,
            message,
            *lockable,
        ]

        def view(current: dict, busy: bool, draft: object = None) -> list:
            chat = logic.active_chat(current)
            has_messages = bool(chat["messages"])
            choices = logic.history_choices(current)
            pending = chat["pending"]
            open_proposal = bool(pending) and pending["status"] == "pending"
            textbox = {"interactive": not busy}
            if draft is not None:
                textbox["value"] = draft
            return [
                current,
                gr.update(
                    value=logic.chat_messages(current, busy), visible=has_messages
                ),
                gr.update(visible=not has_messages),
                gr.update(
                    choices=choices,
                    value=current["active"] if has_messages else None,
                    visible=bool(choices),
                    interactive=not busy,
                ),
                gr.update(visible=bool(pending)),
                logic.pending_html(pending) if pending else "",
                gr.update(visible=open_proposal, interactive=not busy),
                gr.update(visible=open_proposal, interactive=not busy),
                gr.update(**textbox),
                *[gr.update(interactive=not busy) for _ in lockable],
            ]

        def submit(current: dict, text: str):
            draft = "" if text.strip() else None
            for current_state, busy in logic.send(
                current, text, api_client.get_base_url()
            ):
                yield view(current_state, busy, draft)
                draft = None

        def ask(question: str):
            def handler(current: dict):
                for current_state, busy in logic.send(
                    current, question, api_client.get_base_url()
                ):
                    yield view(current_state, busy)

            return handler

        def decide(action):
            def handler(current: dict):
                for current_state, busy in action(current, api_client.get_base_url()):
                    yield view(current_state, busy)

            return handler

        options = {"show_progress": "hidden", "api_visibility": "private"}
        send_button.click(submit, [state, message], outputs, **options)
        message.submit(submit, [state, message], outputs, **options)
        for button, question in zip(suggestion_buttons, SUGGESTIONS):
            button.click(ask(question), state, outputs, **options)
        for button, question in zip(category_buttons, CATEGORIES.values()):
            button.click(ask(question), state, outputs, **options)
        confirm_button.click(decide(logic.confirm), state, outputs, **options)
        cancel_button.click(decide(logic.cancel), state, outputs, **options)
        new_button.click(
            lambda current: view(logic.start_new_chat(current), False, ""),
            state,
            outputs,
            **options,
        )
        history.input(
            lambda current, index: view(logic.select_chat(current, index), False),
            [state, history],
            outputs,
            **options,
        )
        status_button.click(status_html, None, status, **options)
        demo.load(status_html, None, status, **options)

    return demo


def launch_options() -> dict:
    """Styling and server settings. Gradio 6 takes these in launch()."""
    system_font = ["Inter", "ui-sans-serif", "system-ui", "sans-serif"]
    return {
        "server_name": "127.0.0.1",
        "theme": gr.themes.Base(primary_hue="blue", font=system_font),
        "css_paths": UI_DIR / "senora.css",
        "js": (UI_DIR / "senora.js").read_text(encoding="utf-8"),
        "head": '<meta name="description" content="SENORA AI: Your Intelligent '
        'Banking Assistant"><meta name="application-name" content="SENORA AI">',
        "favicon_path": UI_DIR / "senora_logo.svg",
        "footer_links": [],
    }


if __name__ == "__main__":
    load_dotenv()
    build_app().queue(default_concurrency_limit=8).launch(**launch_options())
