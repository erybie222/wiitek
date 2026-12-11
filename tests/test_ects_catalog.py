"""ECTS catalog parser (``scrapers.html_ects_catalog``) on a real catalog page, cut down.

``informatyka.html`` is the Informatyka catalog of 2026/2027 with only semesters 1, 2, 6 and 7, the semester 2
electives cut to two groups, and one block of the page's mobile view. It still holds every kind of row the parser
handles: an exam, an elective group, summer PE rows with no hours at all, a placement with its hours under "Inne", and
"Przygotowanie pracy dyplomowej" with ECTS but no hours.

The layout-check tests break a copy of the page the way a redesign could and expect ``EctsCatalogLayoutError``.
"""

from pathlib import Path

import pytest
from expected_output import assert_matches_expected

from scrapers.html_ects_catalog import EctsCatalogLayoutError, parse_ects_catalog

ECTS_CATALOG_DIR = Path(__file__).parent / "fixtures" / "ects_catalog"
CATALOG_HTML = (ECTS_CATALOG_DIR / "informatyka.html").read_text(encoding="utf-8")


def course_by_code(code: str) -> dict:
    """Return the parsed fixture course with this code."""
    return next(course for course in parse_ects_catalog(CATALOG_HTML) if course["code"] == code)


def test_ects_catalog_parses_as_expected():
    """The whole parse of the page equals its checked expected output."""
    assert_matches_expected(parse_ects_catalog(CATALOG_HTML), ECTS_CATALOG_DIR / "informatyka.expected.json")


def test_exam_marker_in_lecture_column_means_exam():
    """An "(E)" next to the lecture hours makes the course end with an exam; without it, a graded credit."""
    assert course_by_code("S1Inf1>ANAM")["assessment_type"] == "Egzamin"
    assert course_by_code("S1Inf1>ALIN")["assessment_type"] == "Zaliczenie z ocena"


def test_summer_pe_row_without_hours_keeps_hours_unknown():
    """A row with every hours cell empty stores no hours rather than zeros: the university did not publish them."""
    summer_pe = course_by_code("C_CS>Bad30_L")
    assert summer_pe["ects_points"] == 0
    assert all(
        summer_pe[column] is None
        for column in ("hours_lecture", "hours_classes", "hours_lab", "hours_project", "hours_other")
    )


def test_empty_cell_next_to_filled_ones_is_zero_hours():
    """The winter PE row has only classes; its other, empty cells mean no classes of that form."""
    winter_pe = course_by_code("C_CS>Bad30_Z")
    assert winter_pe["hours_classes"] == 30
    assert winter_pe["hours_lecture"] == 0


def test_placement_hours_are_read_from_the_other_column():
    """A placement has its hours under "Inne"."""
    assert course_by_code("S1Inf1>PRAKT")["hours_other"] == 160


def test_courses_under_electives_heading_are_not_obligatory():
    """A course from an "obieralne" table is an elective; one from an "obligatoryjne" table is obligatory."""
    assert course_by_code("S1Inf1>ALG")["is_obligatory"] is False
    assert course_by_code("S1Inf1>ALIN")["is_obligatory"] is True


def test_elective_group_rows_are_not_courses():
    """A group row ("choose one of the courses below") has a code of its own but is not a course."""
    codes = [course["code"] for course in parse_ects_catalog(CATALOG_HTML)]
    # The codes of the fixture's two group rows: the electives group and the PE group.
    assert "S1Inf1_PO2" not in codes
    assert "C_CS_WF30" not in codes


def test_mobile_view_is_not_read_twice():
    """The page repeats the courses in a mobile view without tables; each course appears once."""
    codes = [course["code"] for course in parse_ects_catalog(CATALOG_HTML)]
    assert len(codes) == len(set(codes))


def test_relative_ects_card_link_gets_the_domain():
    """The page links ECTS cards as "/cards/..."; the stored link is a full address."""
    assert course_by_code("S1Inf1>ALIN")["source_url"].startswith("https://put.poznan.pl/cards/2026_2027/")


def test_page_without_tables_gives_no_courses():
    """A page with no catalog (e.g. a year not published yet) yields nothing, and is not a layout error."""
    assert parse_ects_catalog("<html><body><h1>Brak katalogu</h1></body></html>") == []


def test_swapped_hour_columns_are_a_layout_error():
    """Hours are read by column position, so reordered columns would store lab hours as classes."""
    swapped = (
        CATALOG_HTML.replace(">Ćwiczenia<", ">SWAP<", 1)
        .replace(">Laboratoria<", ">Ćwiczenia<", 1)
        .replace(">SWAP<", ">Laboratoria<", 1)
    )
    with pytest.raises(EctsCatalogLayoutError, match="Laboratoria"):
        parse_ects_catalog(swapped)


def test_extra_column_is_a_layout_error():
    """A new column would shift every column after it, including the ECTS card link."""
    with pytest.raises(EctsCatalogLayoutError, match="Nowa"):
        parse_ects_catalog(CATALOG_HTML.replace(">Inne</th>", ">Inne</th><th>Nowa</th>", 1))


def test_course_row_without_code_is_a_layout_error():
    """A course row whose code is no longer marked would be dropped, and the sync would delete the stored course."""
    with pytest.raises(EctsCatalogLayoutError, match="Algebra liniowa"):
        parse_ects_catalog(CATALOG_HTML.replace('<span class="course-code">', "<span>", 1))


def test_non_numeric_ects_points_is_a_layout_error():
    """ECTS points that are not a whole number would otherwise be stored as 0, an invented number."""
    with pytest.raises(EctsCatalogLayoutError, match="2,5"):
        parse_ects_catalog(
            CATALOG_HTML.replace(
                "S1Inf1&gt;ALIN</span>\n</td>\n<td>2</td>", "S1Inf1&gt;ALIN</span>\n</td>\n<td>2,5</td>", 1
            )
        )
