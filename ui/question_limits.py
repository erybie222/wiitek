"""Limits on how many questions the browser chat takes, and how long they may be."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from threading import Lock

import streamlit as st

# Every question costs money at OpenAI, so a public chat needs limits. There is no login, so a "user" is one browser
# session: reloading the page starts a new one with its own count, and the limit for the whole app is what bounds the
# cost.
MAX_QUESTIONS_PER_HOUR_IN_SESSION = 10
MAX_QUESTIONS_PER_DAY_IN_APP = 100
MAX_CHARACTERS_PER_QUESTION = 500


@st.cache_resource
def get_app_question_times() -> tuple[list[datetime], Lock]:
    """Return when questions were asked in the whole app, one list shared between all browser sessions.

    Kept in process memory, so a restart of the app empties it.

    Returns:
        tuple[list[datetime], Lock]: The times, oldest first, and the lock to hold while reading or changing them.
    """
    return [], Lock()


def count_question_or_refuse(text: dict[str, str]) -> str | None:
    """Count a question towards both limits, or say why it cannot be asked now.

    Call it before asking the agent: a question that fails halfway may have cost money too. A refused question is not
    counted.

    Args:
        text: The interface language's labels (``UI_TEXT``).

    Returns:
        str | None: None when the question may be asked, else the message for the user, e.g. "Limit to 10 pytań na
            godzinę. Następne pytanie możesz zadać za 12 min."
    """
    now = datetime.now()
    one_hour, one_day = timedelta(hours=1), timedelta(days=1)
    session_question_times = st.session_state.session_question_times
    session_question_times[:] = [asked_at for asked_at in session_question_times if now - asked_at < one_hour]
    if len(session_question_times) >= MAX_QUESTIONS_PER_HOUR_IN_SESSION:
        minutes_to_wait = math.ceil((session_question_times[0] + one_hour - now) / timedelta(minutes=1))
        return text["hourly_limit"].format(limit=MAX_QUESTIONS_PER_HOUR_IN_SESSION, minutes=minutes_to_wait)
    app_question_times, lock = get_app_question_times()
    with lock:
        app_question_times[:] = [asked_at for asked_at in app_question_times if now - asked_at < one_day]
        if len(app_question_times) >= MAX_QUESTIONS_PER_DAY_IN_APP:
            return text["daily_limit"]
        app_question_times.append(now)
    session_question_times.append(now)
    return None
