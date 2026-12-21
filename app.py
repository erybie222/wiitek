"""Browser chat with the WIiTek agent.

Run with ``uv run streamlit run app.py`` and open http://localhost:8501. Needs the database running and OPENAI_API_KEY
set, like ``main.py``.

Laid out like common chat apps: the sidebar holds "new chat", a search over this tab's conversations, the list of them
and the interface language (PL/EN); an empty conversation shows a welcome screen with the question box and example
questions. The interface language changes only the page's own labels and examples — the agent answers in the language
of the question either way. The look (dark theme, fonts, cards) comes from ``.streamlit/config.toml`` and
``ui/style.css``.

This file only puts the page together; its parts are in the ``ui`` package.

Streamlit reruns this script from the top on every interaction, so what the page shows lives in ``st.session_state``;
what the agent remembers lives separately, in its checkpointer, under each conversation's ``thread_id``.
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).resolve().parent

# The application code lives in src/ and imports itself by module name
# (``from config import ...``), so src/ has to be on the import path.
sys.path.insert(0, str(_ROOT / "src"))

from ui import LOGO_PATH
from ui.chat import answer_question, show_turn
from ui.conversations import current_turns, start_new_conversation
from ui.pages import show_sidebar, show_welcome
from ui.question_limits import MAX_CHARACTERS_PER_QUESTION
from ui.texts import LANGUAGES, UI_TEXT

STYLE_PATH = _ROOT / "ui" / "style.css"


def main() -> None:
    """Draw the sidebar and the chat page, answering the question just asked, if any."""
    st.set_page_config(page_title="WIiTek", page_icon=str(LOGO_PATH), layout="centered")
    st.html(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>")
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}  # thread_id -> {"started": datetime, "turns": [...]}
        st.session_state.session_question_times = []  # when this session asked its questions, oldest first
        start_new_conversation()
    # The language control is drawn in the sidebar below; its value from the previous run is already in the state.
    language = st.session_state.get("ui_language", LANGUAGES[0])
    show_sidebar(language)

    turns = current_turns()
    question = st.session_state.pop("pending_question", None)
    if turns:
        st.html(f'<div class="wt-chat-title">{html.escape(turns[0]["question"])}</div>')
        for turn in turns:
            show_turn(turn, language)
        question = (
            st.chat_input(UI_TEXT[language]["follow_up"], submit_mode="disable", max_chars=MAX_CHARACTERS_PER_QUESTION)
            or question
        )
    else:
        # In a placeholder, so it can be cleared at once when the conversation starts: otherwise the welcome screen
        # stays on the page, greyed out, until the answer is done.
        welcome = st.empty()
        with welcome.container():
            question = show_welcome(language) or question
        if question:
            welcome.empty()

    if question:
        first_turn = not turns
        answer_question(question, language)
        if first_turn and turns:
            st.rerun()  # list the new conversation in the sidebar, drawn before it had a title


if __name__ == "__main__":
    main()
