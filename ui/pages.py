"""The sidebar and the empty conversation's welcome screen."""

from __future__ import annotations

import base64
from datetime import datetime

import streamlit as st

from ui import LOGO_PATH
from ui.conversations import open_conversation, start_new_conversation
from ui.question_limits import MAX_CHARACTERS_PER_QUESTION
from ui.texts import EXAMPLES, LANGUAGES, UI_TEXT


@st.cache_resource
def logo_data_uri() -> str:
    """Return the logo as a data URI, for the sidebar brand (HTML there cannot point at a local file).

    Returns:
        str: "data:image/png;base64,…".
    """
    return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")


def ask_example(question: str) -> None:
    """Queue an example question, to be asked in this rerun as if typed.

    Args:
        question: The example card's question.
    """
    st.session_state.pending_question = question


def age_group(started: datetime, text: dict[str, str]) -> str:
    """Name the sidebar group a conversation falls in by when it started.

    Args:
        started: When the conversation was created.
        text: The interface language's labels (``UI_TEXT``).

    Returns:
        str: "Dzisiaj", "Ostatnie 7 dni" or "Starsze" (or the English labels).
    """
    days = (datetime.now().date() - started.date()).days
    return text["today"] if days == 0 else text["last_week"] if days < 7 else text["older"]


def show_sidebar(language: str) -> None:
    """Draw the sidebar: brand, new chat, conversation search, conversations by age, interface language.

    Drawn before the chat, so it stays usable while the agent works; a conversation's first turn reruns the page to list
    it.

    Args:
        language: The interface language, "PL" or "EN".
    """
    text = UI_TEXT[language]
    with st.sidebar:
        st.html(
            f'<div class="wt-brand"><img class="wt-logo" src="{logo_data_uri()}" alt="">'
            f'<div><div class="wt-name">WIiTek</div><div class="wt-sub">{text["subtitle"]}</div></div></div>'
        )
        st.button(
            text["new_chat"],
            icon=":material/add:",
            type="primary",
            shortcut="Ctrl+K",
            on_click=start_new_conversation,
            width="stretch",
        )
        query = st.text_input(
            text["search"], placeholder=text["search"], icon=":material/search:", label_visibility="collapsed"
        )
        shown_group = None
        # Newest first; only conversations with a question, matching the search.
        for thread_id, conversation in reversed(st.session_state.conversations.items()):
            turns = conversation["turns"]
            if not turns or query.lower() not in " ".join(turn["question"] for turn in turns).lower():
                continue
            group = age_group(conversation["started"], text)
            if group != shown_group:
                st.html(f'<div class="wt-group">{group}</div>')
                shown_group = group
            st.button(
                turns[0]["question"],
                key=f"conversation_{thread_id}",
                on_click=open_conversation,
                args=(thread_id,),
                type="tertiary" if thread_id == st.session_state.current else "secondary",
                width="stretch",
            )
        st.divider()
        # One row that never wraps, so switching the language does not move the control to another line.
        with st.container(horizontal=True, vertical_alignment="center", wrap=False):
            st.markdown(text["language"])
            st.segmented_control(
                text["language"],
                LANGUAGES,
                default=LANGUAGES[0],
                required=True,
                key="ui_language",
                label_visibility="collapsed",
            )
        st.html(f'<div class="wt-sidebar-note">{text["data_note"]}</div>')


def show_welcome(language: str) -> str | None:
    """Show the empty conversation's welcome screen: badge, heading, the question box and example cards.

    Args:
        language: The interface language, "PL" or "EN".

    Returns:
        str | None: The question typed into the welcome screen's box, if one was just sent.
    """
    text = UI_TEXT[language]
    st.html(
        f'<div class="wt-hero"><span class="wt-badge"><b>✓</b> {text["badge"]}</span>'
        f"<h1>{text['welcome']}</h1><p>{text['welcome_text']}</p></div>"
    )
    # Inside a container the chat input sits here, under the heading, instead of at the bottom of the page.
    with st.container():
        question = st.chat_input(text["input"], key="welcome_input", max_chars=MAX_CHARACTERS_PER_QUESTION)
    st.html(f'<div class="wt-examples-label">{text["examples"]}</div>')
    columns = st.columns(2)
    for number, (icon, topic, example) in enumerate(EXAMPLES[language]):
        with columns[number % 2]:
            st.button(
                f"**{topic}**  \n{example}",
                key=f"ex_{language}_{number}",
                icon=icon,
                on_click=ask_example,
                args=(example,),
                width="stretch",
                wrap=True,
            )
    st.html(f'<div class="wt-disclaimer">{text["disclaimer"]}</div>')
    return question
