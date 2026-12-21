"""Asking the agent and showing questions, answers, their tool calls and their sources."""

from __future__ import annotations

import html
import logging

import streamlit as st
from langchain_core.messages import BaseMessage
from langgraph.graph.state import CompiledStateGraph

from agent import ask, build_agent
from config import AgentSettings
from ui import LOGO_PATH
from ui.conversations import current_turns
from ui.question_limits import count_question_or_refuse
from ui.sources import linkable, split_sources
from ui.texts import TOOL_TOPICS, UI_TEXT

logger = logging.getLogger(__name__)


@st.cache_resource
def get_agent() -> CompiledStateGraph:
    """Build the agent once per process and share it between all browser sessions.

    One agent means one in-memory checkpointer: conversations are kept apart by their ``thread_id``, and every
    conversation is lost when the process stops.

    Returns:
        CompiledStateGraph: The agent from ``build_agent``.
    """
    return build_agent(AgentSettings())


def tool_calls_of(messages: list[BaseMessage]) -> list[dict]:
    """List the tool calls of one turn.

    Args:
        messages: One turn's messages, from ``ask``.

    Returns:
        list[dict]: One ``{"name", "args"}`` per call in order, e.g. ``{"name": "get_course", "args": {...}}``.
    """
    return [
        {"name": call["name"], "args": call["args"]}
        for message in messages
        for call in getattr(message, "tool_calls", None) or []
    ]


def show_sources(sources: list[dict], text: dict[str, str]) -> None:
    """Show the cited sources as numbered cards; a linked one opens in a new tab.

    Args:
        sources: From ``split_sources``.
        text: The interface language's labels (``UI_TEXT``).
    """
    cards = []
    for number, source in enumerate(sources, start=1):
        inner = (
            f'<span class="n">{number}</span><span><div class="t">{html.escape(source["title"])}</div>'
            f'<div class="d">{html.escape(source["detail"])}</div></span>'
        )
        if source["url"]:
            href = html.escape(linkable(source["url"]), quote=True)
            cards.append(f'<a class="wt-source" href="{href}" target="_blank" rel="noopener">{inner}</a>')
        else:
            cards.append(f'<div class="wt-source">{inner}</div>')
    st.html(f'<div class="wt-sources-label">{text["sources"]}</div><div class="wt-sources">{"".join(cards)}</div>')


def searched_label(tool_calls: list[dict], language: str) -> str:
    """Label of the folded tool calls above an answer: what kind of data the agent searched.

    Args:
        tool_calls: From ``tool_calls_of``.
        language: The interface language, "PL" or "EN".

    Returns:
        str: E.g. "Przeszukano dane: progi punktowe, kierunki", or the no-tools label.
    """
    text = UI_TEXT[language]
    if not tool_calls:
        return text["no_tools"]
    topics = dict.fromkeys(TOOL_TOPICS.get(call["name"], {}).get(language, call["name"]) for call in tool_calls)
    return text["searched"].format(topics=", ".join(topics))


def show_tool_calls(tool_calls: list[dict]) -> None:
    """Write the turn's tool calls, one code line each, into the container that is open.

    Args:
        tool_calls: From ``tool_calls_of``.
    """
    for call in tool_calls:
        st.code(f"{call['name']}({call['args']})", language=None, wrap_lines=True)


def show_answer_body(answer: str, language: str) -> None:
    """Show an answer's text and, under it, the source cards made from its source line.

    Args:
        answer: The agent's final message.
        language: The interface language, "PL" or "EN".
    """
    body, sources = split_sources(answer, UI_TEXT[language])
    st.markdown(linkable(body))
    if sources:
        show_sources(sources, UI_TEXT[language])


def show_question(question: str) -> None:
    """Show the user's question as a chat bubble.

    Args:
        question: The question as asked.
    """
    with st.chat_message("user"):
        st.markdown(question)


def show_turn(turn: dict, language: str) -> None:
    """Show a stored question and answer, with the answer's tool calls folded away above it.

    Args:
        turn: ``{"question", "answer", "tool_calls"}`` as stored in the conversation.
        language: The interface language, "PL" or "EN".
    """
    show_question(turn["question"])
    with st.chat_message("assistant", avatar=str(LOGO_PATH)):
        with st.expander(searched_label(turn["tool_calls"], language), icon=":material/check:", type="compact"):
            show_tool_calls(turn["tool_calls"])
        show_answer_body(turn["answer"], language)


def answer_question(question: str, language: str) -> None:
    """Ask the agent within the open conversation, store the turn and show the answer.

    Over a question limit the agent is not asked and nothing is stored; the user sees which limit it was.

    The turn is stored as soon as the agent has answered, before anything is drawn: a click elsewhere during the wait
    (another conversation, the language) reruns the page at the next drawing call, and the answer must survive it.

    Args:
        question: The question, typed or picked from the examples.
        language: The interface language, "PL" or "EN".
    """
    text = UI_TEXT[language]
    turns = current_turns()
    show_question(question)
    with st.chat_message("assistant", avatar=str(LOGO_PATH)):
        refusal_message = count_question_or_refuse(text)
        if refusal_message:
            st.warning(refusal_message, title=text["limit_reached"])
            return
        with st.status(f":shimmer[{text['searching']}]", type="compact") as status:
            try:
                messages = ask(get_agent(), question, st.session_state.current)
            # No database, no API key, an API error: the details can name the database host or part of the key, so they
            # go to the server's log and the user gets a general message.
            except Exception:
                logger.exception("The agent failed to answer")
                status.update(label=text["failed"], state="error")
                st.error(text["failed_advice"], title=text["failed"])
                return
            answer, tool_calls = messages[-1].content, tool_calls_of(messages)
            turns.append({"question": question, "answer": answer, "tool_calls": tool_calls})
            show_tool_calls(tool_calls)
            status.update(label=searched_label(tool_calls, language), state="complete")
        show_answer_body(answer, language)
