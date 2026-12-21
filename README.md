# WIiTek

[![checks](https://github.com/erybie222/wiitek/actions/workflows/checks.yml/badge.svg)](https://github.com/erybie222/wiitek/actions/workflows/checks.yml)

A chatbot that answers questions about studying at the Faculty of Computing and
Telecommunications (WIiT) of Poznań University of Technology: admission thresholds,
study plans (courses and ECTS points), what each course covers and how it is passed, and staff
office hours.

The rule the bot is built around: **it never makes up a number.** Every figure in an answer comes
from the database, with its source and date. If the database has no answer, the bot says it does
not know.

## How it works

1. **Ingestion** collects data from the university's official sources and stores it in PostgreSQL.
2. **The agent** (LangChain + OpenAI) answers a question by calling read-only database tools. Facts
   such as thresholds or hours are read with SQL; only the text of ECTS cards is searched by meaning.
3. **The evaluation** asks the agent questions with verified answers and checks both the data it
   fetched and what it wrote.

## Quick start

You need [Docker](https://www.docker.com/), [uv](https://github.com/astral-sh/uv) and Python 3.12
or newer.

```bash
uv sync                          # install the dependencies
cp .env.example .env             # then set OPENAI_API_KEY in .env
docker-compose -f docker/docker-compose.yml --env-file .env up -d   # start the database
uv run src/run_ingestion.py      # load the data; the first run takes over an hour
uv run streamlit run app.py      # chat at http://localhost:8501
```

Admission thresholds and staff data need a PDF and a browser cookie that you supply yourself; without
them those two steps are skipped. See [Load the data](src/README.md#load-the-data).

To chat in the terminal instead, run `uv run main.py`.

## Where to find more

| Folder                    | What its README covers                                                |
| ------------------------- | --------------------------------------------------------------------- |
| [`src/`](src/README.md)   | the data sources, loading the data, the agent, managing the database  |
| [`ui/`](ui/README.md)     | the browser chat: what is on the page, question limits, where to edit |
| [`eval/`](eval/README.md) | measuring answer quality and checking the judges                      |

The parser tests are in `tests/` (`uv run pytest`), the database definition is in `docker/`, and
every setting is explained in `.env.example`.
