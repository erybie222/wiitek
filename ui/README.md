# ui: browser chat

The parts of the browser chat, built with [Streamlit](https://streamlit.io/). `app.py` in the
repository root puts them together. Start it from there, with the database running and
`OPENAI_API_KEY` set in `.env`:

```bash
uv run streamlit run app.py
```

then open http://localhost:8501.

## What is on the page

- **Sidebar:** a new conversation (Ctrl+K), search over this browser tab's conversations, the list of
  them, and the interface language. The language switch changes only the page's own texts; the bot
  answers in the language of the question.
- **Welcome screen:** the question box and example questions.
- **Answers:** the cited sources are shown as cards under each answer. The fold above it lists the
  database tools the agent called, which helps when an answer looks wrong.

Follow-ups like "a w 2024?" work within a conversation. Reloading the page starts with an empty list
of conversations.

## Question limits

Every question costs money at OpenAI, so the chat limits questions per hour in one browser tab,
questions per day in the whole app, and the length of a question. Over a limit the user sees a
message and the agent is not called.

The counts are kept in memory: reloading the page resets the tab's count, restarting the app resets
both. Set a spending limit on your OpenAI account as well before sharing the chat publicly.

## Where to change things

| To change                                             | Edit                                             |
| ----------------------------------------------------- | ------------------------------------------------ |
| the page's texts (Polish and English) or the examples | `texts.py`                                       |
| the question limits                                   | the constants at the top of `question_limits.py` |
| the sidebar or the welcome screen                     | `pages.py`                                       |
| how questions and answers are shown                   | `chat.py`                                        |
| how sources are recognised in an answer               | `sources.py`                                     |
| starting and switching conversations                  | `conversations.py`                               |
| colours and fonts                                     | `.streamlit/config.toml`, then restart the app   |
| the rest of the look                                  | `style.css`                                      |
