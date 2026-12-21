# src: data and agent

This folder holds the two halves of WIiTek: **ingestion**, which fills the database, and the
**agent**, which answers questions from it. Run every command below from the repository root.

```
run_ingestion.py       loads all data into the database
clean_db.py            deletes all loaded data, keeps the tables
agent.py               builds the agent and asks it a question
templates.py           all prompts: the agent's and the evaluation judges'
language.py            detects questions in neither Polish nor English
config.py              settings read from .env
embeddings.py          vectors of the ECTS card sections
scrapers/              one scraper per data source
database/
  queries/             all SQL, one file per table
  repository.py        the database tools the agent can call
  connection.py        shared database connection pool
```

## Where the data comes from

| Source                                           | What it provides                                                                | Scraper                                     |
| ------------------------------------------------ | ------------------------------------------------------------------------------- | ------------------------------------------- |
| ECTS catalogs on put.poznan.pl                   | courses per major and semester, ECTS points, hours, exam or not                 | `scrapers/html_ects_catalog.py`             |
| Admission thresholds PDF                         | minimum points and number of places per major and year                          | `scrapers/pdf_thresholds.py`                |
| Informator PP (the university's staff directory) | faculty units, staff, administrative functions, office hours                    | `scrapers/informator_staff_office_hours.py` |
| ECTS cards (PDFs linked from the catalogs)       | each course's prerequisites, topics, how it is passed, literature, coordinators | `scrapers/pdf_ects_cards.py`                |

## Load the data

Two sources need something from you first:

- **Admission thresholds:** put the PDF in `data/`, named `progi punktowe <anything>.pdf` (e.g.
  `progi punktowe 2025-2021.pdf`), and keep exactly one such file there. The years are read from the
  table header, so a newer PDF just replaces the old file.
- **Staff data:** set `INFORMATOR_SESSION` in `.env`, a session cookie copied from your browser
  (`.env.example` says how). Informator is protected by a captcha, so the scraper cannot log in by
  itself, and the cookie expires after a while.

Without one of them that step is skipped and everything else is still saved. Then run:

```bash
uv run src/run_ingestion.py
```

The first run downloads every ECTS card PDF into `data/ects_cards/` (several hundred files with
pauses between them, so over an hour). Later runs read them from there and take a few minutes. An
ECTS card that cannot be downloaded or read is skipped and listed at the end.

Each ECTS card section also gets a vector (OpenAI embeddings), so that it can be found by meaning.
Vectors are computed only for new or changed text, so later runs cost next to nothing. Without an
`OPENAI_API_KEY` this step is skipped and searching the ECTS cards finds nothing.

Everything is saved in a single transaction at the end, so a crash leaves the database as it was.

To start again from an empty database without recreating it:

```bash
uv run src/clean_db.py
```

## How the agent answers

The agent gets the question and decides which read-only database tools to call, one or more per
question. Thresholds, courses and hours are always read with SQL, because similarity search is
unreliable on numbers. Only the ECTS cards' text is searched by similarity, after filtering by
course, major, semester or section, so "which course covers 3D graphics?" finds the right card even
when it uses other words.

Its rules are in the system prompt in `templates.py`: cite the source, ask when a name is ambiguous,
refuse questions outside WIiT. It answers in Polish or English, following the question; a question in
any other language is answered in English.

## Manage the database

The tables are defined in `docker/init.sql`, which runs only on an empty database. After changing
it, either apply the change by hand or delete the data and load it again.

```bash
# stop, keep the data
docker-compose -f docker/docker-compose.yml --env-file .env down
# stop and delete all data
docker-compose -f docker/docker-compose.yml --env-file .env down -v
```

**pgAdmin**, a web interface for browsing the database, runs at `http://localhost:5050`. Log in with
`PGADMIN_EMAIL` / `PGADMIN_PASSWORD` from `.env`, then add a server:

- **Host name/address:** `PUT_Bot_db` (the container name; pgAdmin reaches the database inside
  Docker's network, so `localhost` does not work here)
- **Port:** `5432`
- **Maintenance database / Username / Password:** `DB_NAME` / `DB_USER` / `DB_PASSWORD` from `.env`
