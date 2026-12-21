"""This browser session's conversations, kept in ``st.session_state``: starting, opening and reading them."""

from __future__ import annotations

import uuid
from datetime import datetime

import streamlit as st


def current_turns() -> list[dict]:
    """Return the open conversation's turns (the list itself, so appending to it stores a turn).

    Returns:
        list[dict]: ``{"question", "answer", "tool_calls"}`` per turn, oldest first.
    """
    return st.session_state.conversations[st.session_state.current]["turns"]


def start_new_conversation() -> None:
    """Switch to a new, empty conversation (a fresh ``thread_id``), unless the open one is still empty."""
    current = st.session_state.get("current")
    if current is not None and not st.session_state.conversations[current]["turns"]:
        return
    thread_id = str(uuid.uuid4())
    st.session_state.conversations[thread_id] = {"started": datetime.now(), "turns": []}
    st.session_state.current = thread_id


def open_conversation(thread_id: str) -> None:
    """Switch to an earlier conversation of this tab; the agent still remembers it under its ``thread_id``.

    Args:
        thread_id: The conversation to show.
    """
    st.session_state.current = thread_id
