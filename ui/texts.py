"""What the page says, per interface language: labels, tool topics and example questions."""

from __future__ import annotations

# The page's own labels, per interface language.
UI_TEXT = {
    "PL": {
        "subtitle": "Asystent studenta WIiT PP",
        "new_chat": "Nowa rozmowa",
        "search": "Szukaj w rozmowach",
        "today": "Dzisiaj",
        "last_week": "Ostatnie 7 dni",
        "older": "Starsze",
        "language": "Język",
        "data_note": "Dane: progi punktowe (PDF), katalog ECTS, karty ECTS, Informator PP.",
        "badge": "Każda liczba w odpowiedzi ma podane źródło",
        "welcome": "W czym mogę pomóc?",
        "welcome_text": "Pytaj o progi punktowe, plany studiów, karty ECTS i konsultacje "
        "na Wydziale Informatyki i Telekomunikacji PP.",
        "input": "Zadaj pytanie o studia na WIiT…",
        "follow_up": "Zadaj pytanie uzupełniające…",
        "examples": "Zacznij od przykładu",
        "disclaimer": "WIiTek może się pomylić. Decyzje rekrutacyjne sprawdzaj w oficjalnych komunikatach uczelni.",
        "searching": "Szukam w danych",
        "searched": "Przeszukano dane: {topics}",
        "no_tools": "Odpowiedź bez sięgania do danych",
        "failed": "Nie udało się odpowiedzieć",
        "failed_advice": "Coś poszło nie tak po naszej stronie. Spróbuj ponownie za chwilę.",
        "limit_reached": "Limit pytań wyczerpany",
        "hourly_limit": "Limit to {limit} pytań na godzinę. Następne pytanie możesz zadać za {minutes} min.",
        "daily_limit": "Wszyscy użytkownicy razem wykorzystali dzienny limit pytań. Spróbuj ponownie później.",
        "sources": "Źródła",
        "ects_card": "Karta ECTS",
        "thresholds": "Progi punktowe (PDF)",
        "staff_card": "Informator PP",
        "ects_catalog": "Katalog ECTS",
        "web_page": "Strona",
        "data_of": "dane z {date}",
    },
    "EN": {
        "subtitle": "WIiT PUT student assistant",
        "new_chat": "New chat",
        "search": "Search chats",
        "today": "Today",
        "last_week": "Last 7 days",
        "older": "Older",
        "language": "Language",
        "data_note": "Data: admission thresholds (PDF), ECTS catalog, ECTS cards, Informator PP.",
        "badge": "Every number in an answer cites its source",
        "welcome": "How can I help?",
        "welcome_text": "Ask about admission thresholds, study plans, ECTS cards and office hours "
        "at the Faculty of Computing and Telecommunications, Poznań University of Technology.",
        "input": "Ask about studying at WIiT…",
        "follow_up": "Ask a follow-up question…",
        "examples": "Start from an example",
        "disclaimer": "WIiTek can make mistakes. Check admission decisions in the university's official announcements.",
        "searching": "Searching the data",
        "searched": "Searched: {topics}",
        "no_tools": "Answered without the data",
        "failed": "Could not answer",
        "failed_advice": "Something went wrong on our side. Please try again in a moment.",
        "limit_reached": "Question limit reached",
        "hourly_limit": "The limit is {limit} questions per hour. You can ask the next one in {minutes} min.",
        "daily_limit": "All users together have used up the daily question limit. Please try again later.",
        "sources": "Sources",
        "ects_card": "ECTS card",
        "thresholds": "Admission thresholds (PDF)",
        "staff_card": "Informator PP",
        "ects_catalog": "ECTS catalog",
        "web_page": "Web page",
        "data_of": "data of {date}",
    },
}
LANGUAGES = list(UI_TEXT)

# What each tool searches, for the "Searched: …" line above an answer.
TOOL_TOPICS = {
    "get_admission_threshold": {"PL": "progi punktowe", "EN": "admission thresholds"},
    "get_course": {"PL": "plany studiów", "EN": "study plans"},
    "search_ects_cards": {"PL": "karty ECTS", "EN": "ECTS cards"},
    "get_staff": {"PL": "pracownicy", "EN": "staff"},
    "get_staff_function": {"PL": "pracownicy", "EN": "staff"},
    "get_office_hour": {"PL": "konsultacje", "EN": "office hours"},
    "get_major": {"PL": "kierunki", "EN": "majors"},
    "get_department": {"PL": "jednostki", "EN": "units"},
    "get_faculties": {"PL": "wydziały", "EN": "faculties"},
}

# Example cards on the welcome screen: (icon, topic, question); picking one asks it as if typed. Each question was
# tried on the agent; together they cover several majors and every kind of data.
EXAMPLES = {
    "PL": [
        (":material/show_chart:", "Progi punktowe", "Jaki był próg punktowy na Teleinformatykę w 2023 roku?"),
        (":material/calendar_month:", "Plany studiów", "Jakie przedmioty są na 3. semestrze Bioinformatyki?"),
        (
            ":material/description:",
            "Karty ECTS",
            "Jak się zalicza Technikę kwantową na Mikroelektronice i komunikacji cyfrowej?",
        ),
        (":material/person:", "Prowadzący i konsultacje", "Kto prowadzi Bazy danych na Informatyce?"),
    ],
    "EN": [
        (
            ":material/show_chart:",
            "Admission thresholds",
            "What was the admission threshold for Computer Science in 2024?",
        ),
        (":material/calendar_month:", "Study plans", "Which courses are in the 4th semester of Teleinformatics?"),
        (
            ":material/description:",
            "ECTS cards",
            "What do students learn in Virtualization Methods on Cybersecurity?",
        ),
        (":material/person:", "Lecturers and office hours", "Who teaches Databases on Computer Science?"),
    ],
}
