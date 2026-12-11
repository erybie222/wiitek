"""Course card parser (``scrapers.pdf_course_cards``) on real course card PDFs.

Each fixture's whole parse is compared with its ``<name>.expected.json``. A missing one is written from the current
output and its test fails, so it is never accepted unchecked: check it against the PDF, then run again. To regenerate
after a deliberate parser change, delete the files and run twice.
"""

import json
from dataclasses import asdict
from pathlib import Path

import pytest

from scrapers.pdf_course_cards import (
    STAFF_SECTION,
    CourseCardUnavailableError,
    ParsedCourseCard,
    parse_course_card,
    reject_unusable_card,
)

COURSE_CARDS_DIR = Path(__file__).parent / "fixtures" / "course_cards"
COURSE_CARD_NAMES = ["zwykla", "cel-w-tresci", "wf-letni-bez-osob", "wykladowcy-na-2-stronie", "po-angielsku"]


def assert_matches_expected(parser_output: dict, expected_file: Path) -> None:
    """Compare a parse with its expected-output file; a missing file is written and fails the test."""
    # No expected file yet: save the current output as one, but fail, so it is checked by hand before it counts.
    if not expected_file.exists():
        # ensure_ascii=False keeps Polish letters readable in the file instead of escape codes.
        expected_file.write_text(json.dumps(parser_output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pytest.fail(f"{expected_file.name} written: check it against its source, then run again")
    # Any changed character in any section makes the dicts differ; pytest then shows where.
    assert parser_output == json.loads(expected_file.read_text(encoding="utf-8"))


# Runs the test once per card name: five tests, reported as test_course_card_parses_as_expected[zwykla] etc.
@pytest.mark.parametrize("card_name", COURSE_CARD_NAMES)
def test_course_card_parses_as_expected(card_name):
    """The whole parse of each fixture equals its checked expected output."""
    card = parse_course_card(COURSE_CARDS_DIR / f"{card_name}.pdf")
    # asdict turns the ParsedCourseCard dataclass into a plain dict, which JSON can store.
    assert_matches_expected(asdict(card), COURSE_CARDS_DIR / f"{card_name}.expected.json")


def test_summer_pe_card_has_no_staff_section():
    """A summer PE card really lists no staff, and still yields its language."""
    card = parse_course_card(COURSE_CARDS_DIR / "wf-letni-bez-osob.pdf")
    assert STAFF_SECTION not in card.sections
    assert card.language == "polski"


def test_staff_list_continued_on_page_two_stays_one_section():
    """The repeated lone "Wykładowcy" heading on page 2 continues the staff section."""
    card = parse_course_card(COURSE_CARDS_DIR / "wykladowcy-na-2-stronie.pdf")
    # The lone "Wykładowcy" at the top of page 2 is not taken for a new, unknown section...
    assert card.unknown_headings == []
    # ...and the lecturers' label appears once: the names from page 2 were appended to the same list.
    assert card.sections[STAFF_SECTION].count("Wykładowcy:") == 1


def test_both_staff_columns_are_kept_apart():
    """Coordinators and lecturers, printed side by side, end up under their own labels."""
    staff_text = parse_course_card(COURSE_CARDS_DIR / "zwykla.pdf").sections[STAFF_SECTION]
    # The parser writes the left column under "Koordynatorzy:", then a blank line, then the right one under
    # "Wykładowcy:". Unpacking into two names fails if the label is missing or appears twice (columns mixed).
    coordinators_text, lecturers_text = staff_text.split("\n\nWykładowcy:\n")
    assert coordinators_text.startswith("Koordynatorzy:\n")
    # Each person on this card is listed with their e-mail address, so an "@" means the column really holds a
    # person and was not left empty with its text moved to the other column.
    assert "@" in coordinators_text
    assert "@" in lecturers_text


def test_pasted_heading_words_do_not_start_a_section():
    """Heading words in body text stay body text: headings are recognised by font."""
    card = parse_course_card(COURSE_CARDS_DIR / "cel-w-tresci.pdf")
    assert card.unknown_headings == []
    # This card has the words "Cel przedmiotu" inside another section's text; they must stay in that text.
    assert any(
        "Cel przedmiotu" in section_text
        for section_name, section_text in card.sections.items()
        if section_name != "Cel przedmiotu"
    )


def test_english_taught_course_card_language():
    """The teaching language is read from the card's field."""
    assert parse_course_card(COURSE_CARDS_DIR / "po-angielsku.pdf").language == "angielski"


# The "Bilans nakładu pracy przeciętnego studenta" heading follows the last stored section (e.g. "Literatura") and
# stops the reading. Had the parser missed it, the workload table's hours would end up in that last section.
@pytest.mark.parametrize("card_name", COURSE_CARD_NAMES)
def test_card_reading_stops_at_the_workload_table(card_name):
    """The parser reaches the "Bilans" heading, so no workload numbers leak into the last section."""
    card = parse_course_card(COURSE_CARDS_DIR / f"{card_name}.pdf")
    assert card.reached_last_section


def test_card_with_unknown_heading_is_rejected():
    """A renamed heading must not let the run delete the stored section: the whole card is skipped instead."""
    # No real card has an unknown heading, so the parse is built by hand.
    card_with_unknown_heading = ParsedCourseCard(sections={"Literatura": "x"}, unknown_headings=["Nowa sekcja"])
    # Passes only if the call raises this error with "Nowa sekcja" in its message; no error fails the test.
    with pytest.raises(CourseCardUnavailableError, match="Nowa sekcja"):
        reject_unusable_card(card_with_unknown_heading)
