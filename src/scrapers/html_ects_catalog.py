"""Scraper for the ECTS catalog on put.poznan.pl.

Each major has one catalog page per academic year listing every course by
semester. The page structure the scraper relies on:

- ``<h2>`` — a semester heading, e.g. "Semestr 1";
- ``<h3>`` — a course group under it, e.g. "Przedmioty obligatoryjne";
- the ``<table>`` right after each ``<h3>`` — one course per row, with the
  columns name+code, ECTS, hours (lecture, classes, lab, project, other) and
  links to the ECTS card.

A change to this layout raises ``EctsCatalogLayoutError`` and the major's stored courses are kept, rather than storing
wrong numbers or letting the sync delete courses the parser could no longer read: every course table must have exactly
the columns ``EXPECTED_TABLE_HEADERS`` (hours and links are read by position), every row other than an elective group
row must be a course row with its name and code marked, and ECTS points must be a whole number. A ``<h3>`` with no table after
it (the page repeats the catalog in a mobile view without tables) is not a course table.
"""

from __future__ import annotations

import re

import requests
from bs4 import BeautifulSoup, Tag
from psycopg import Cursor as DBCursor

from database.queries.courses import delete_courses_not_seen_in_run, upsert_course

# Where each form of classes sits in a catalog row; "other" holds e.g. a placement's hours.
HOURS_COLUMNS = {"hours_lecture": 2, "hours_classes": 3, "hours_lab": 4, "hours_project": 5, "hours_other": 6}
# The header of every course table, in order; HOURS_COLUMNS and the "PL" link column (index 7) rely on it.
EXPECTED_TABLE_HEADERS = (
    "Nazwa przedmiotu",
    "ECTS",
    "Wykład",
    "Ćwiczenia",
    "Laboratoria",
    "Projekty",
    "Inne",
    "PL",
    "EN",
)


class EctsCatalogLayoutError(Exception):
    """The catalog page no longer has the layout the parser reads; its courses must not be trusted."""


def parse_hours(hours_str: str) -> tuple[int, bool]:
    """Read the number of hours, and the exam marker, from one hours cell.

    Args:
        hours_str: Cell text, e.g. ``"30"`` or ``"30 (E)"``. "(E)" in the lecture column means the course ends with an
            exam.

    Returns:
        tuple[int, bool]: The hours (0 for an empty cell) and whether the
        cell contains "(E)".
    """
    if not hours_str or hours_str.strip() == "":
        return 0, False

    # Check for the Exam flag (case-insensitive)
    has_exam = "(e)" in hours_str.lower()

    # Extract only the digits using regex
    digits = re.findall(r"\d+", hours_str)
    hours_int = int(digits[0]) if digits else 0

    return hours_int, has_exam


def parse_row_hours(cells: list[Tag]) -> tuple[dict[str, int | None], bool]:
    """Read every form's hours, and the exam marker, from one catalog row.

    An empty cell next to filled ones means the course has no classes of that form, so it counts as 0. A row with no
    hours at all says nothing about the course (the summer PE rows are published like this), so its hours stay unknown
    rather than becoming zeros.

    Args:
        cells: The row's ``<td>`` cells.

    Returns:
        tuple[dict[str, int | None], bool]: Hours per ``HOURS_COLUMNS`` key, all None when every hours cell is empty, and
            whether the lecture cell carries the "(E)" exam marker.
    """
    cell_texts = {column: cells[index].get_text(strip=True) for column, index in HOURS_COLUMNS.items()}
    if not any(cell_texts.values()):
        return dict.fromkeys(cell_texts), False

    parsed_cells = {column: parse_hours(text) for column, text in cell_texts.items()}
    hours = {column: hours_in_cell for column, (hours_in_cell, _) in parsed_cells.items()}
    # Only the lecture cell carries the exam marker.
    return hours, parsed_cells["hours_lecture"][1]


def parse_ects_catalog(html: str) -> list[dict]:
    """Read every course row of one major's catalog page.

    Args:
        html: The catalog page.

    Returns:
        list[dict]: One dict per course row, with the keys ``upsert_course`` takes besides the cursor and major:
            ``code``, ``semester``, ``name``, ``is_obligatory``, ``ects_points``, the five ``HOURS_COLUMNS`` keys,
            ``assessment_type`` and ``source_url`` (the Polish ECTS card link, None when the row has none).

    Raises:
        EctsCatalogLayoutError: A course table has other columns than ``EXPECTED_TABLE_HEADERS``, a row is neither an
            elective group row nor a course row with its name and code, or ECTS points are not a whole number.
    """
    soup = BeautifulSoup(html, "html.parser")

    courses: list[dict] = []

    # Find all h3 headers (Obligatory / Elective subjects)
    sections = soup.find_all("h3")

    for section in sections:
        section_title = section.get_text(strip=True).lower()

        # Ignore h3 tags that do not relate to subjects
        if "przedmioty" not in section_title:
            continue

        # Check if course is obligatory or elective based on the section title
        is_obligatory = "obligatoryjne" in section_title

        # The semester is the nearest <h2> above this section, e.g. "Semestr 1"
        parent_h2 = section.find_previous("h2")
        if not parent_h2:
            continue

        semester_text = parent_h2.get_text(strip=True)  # e.g., "Semestr 1"
        semester_match = re.search(r"\d+", semester_text)

        # Skip the course insertion if semester was not found

        if semester_match:
            semester = int(semester_match.group())
        else:
            continue

        # The table containing courses immediately follows the H3 tag
        table = section.find_next_sibling("table")
        if not table:
            continue

        # Hours and the ECTS card link are read by column position, so a reordered or new column would store wrong
        # numbers without any other error.
        headers = tuple(th.get_text(strip=True) for th in table.find_all("th"))
        if headers != EXPECTED_TABLE_HEADERS:
            raise EctsCatalogLayoutError(
                f"semester {semester} table columns {headers}, expected {EXPECTED_TABLE_HEADERS}"
            )

        print(f"\n--- SEMESTER {semester} | {'Obligatory' if is_obligatory else 'Elective'} ---")

        # Find the tbody element and all rows within it (courses are set in table)
        tbody = table.find("tbody")
        rows = tbody.find_all("tr") if tbody else table.find_all("tr")

        for row in rows:
            # Check if the row is an elective group row and adjust the obligatory flag accordingly.
            # The flag is not reset: every later row in this section is treated as elective too.
            if "elective-group-row" in row.get("class", []):
                is_obligatory = False
                continue

            # Any other row is a course. One the parser cannot read would be left out, and the sync would then delete
            # the stored course, so it stops the major instead.
            cells = row.find_all("td")
            row_text = row.get_text(" ", strip=True)
            if len(cells) < 8:
                raise EctsCatalogLayoutError(f"semester {semester}: row with {len(cells)} cells: {row_text!r}")

            # 1. Name and code, found by their CSS classes rather than position
            name_span = cells[0].find("span", class_="course-name")
            code_span = cells[0].find("span", class_="course-code")

            if not name_span or not code_span:
                raise EctsCatalogLayoutError(f"semester {semester}: course name or code not marked: {row_text!r}")

            subject_name = name_span.get_text(strip=True)
            subject_code = code_span.get_text(strip=True)

            # 2. Extract ECTS points
            ects_points_text = cells[1].get_text(strip=True)
            if not ects_points_text.isdigit():
                raise EctsCatalogLayoutError(
                    f"semester {semester}: ECTS points {ects_points_text!r} is not a whole number: {row_text!r}"
                )
            ects_points = int(ects_points_text)

            # 3. Extract Hours and Exam info
            hours, has_exam = parse_row_hours(cells)

            assessment_type = "Egzamin" if has_exam else "Zaliczenie z ocena"

            # 4. Extract the PDF Link in Polish language (from the 'PL' column - index 7)
            pdf_link = None
            pl_cell = cells[7]
            anchor = pl_cell.find("a", class_="course-link")
            if anchor and "href" in anchor.attrs:
                pdf_link = anchor["href"]
                # Prefix with the main domain if the link is relative
                if pdf_link.startswith("/"):
                    pdf_link = f"https://put.poznan.pl{pdf_link}"

            print(f"Parsed -> [{subject_code}] {subject_name} (ECTS points: {ects_points})")

            courses.append(
                {
                    "code": subject_code,
                    "semester": semester,
                    "name": subject_name,
                    "is_obligatory": is_obligatory,
                    "ects_points": ects_points,
                    **hours,
                    "assessment_type": assessment_type,
                    "source_url": pdf_link,
                }
            )

    return courses


def ingest_ects_catalog(cursor: DBCursor, url: str, major_id: int) -> None:
    """Make the database hold exactly the courses on one major's catalog page.

    The courses on the page are stored (inserted, or updated in place), then the major's courses this run did not write
    are deleted, so courses dropped from the catalog disappear here too. A course still in the catalog is never deleted
    and re-inserted, so rows that reference it stay. If the page cannot be downloaded, its layout has changed
    (``EctsCatalogLayoutError``), or it yields no courses (more likely a layout change than an empty catalog), the
    stored courses are kept, a warning is printed and the rest of the ingestion continues.

    Args:
        cursor: Database cursor to run the SQL on.
        url: Address of the major's catalog page.
        major_id: Id of the major the courses belong to.
    """
    print(f"Fetching full catalog from: {url}")

    try:
        response = requests.get(url)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching the catalog, keeping stored courses: {e}")
        return

    # Parsed first and stored only at the end, so a page that yields nothing
    # never wipes the major's courses.
    try:
        courses = parse_ects_catalog(response.text)
    except EctsCatalogLayoutError as error:
        print(f"Catalog layout changed, keeping stored courses: {error}")
        return

    if not courses:
        print("\nWARNING: no courses found on the page (layout change?), keeping stored courses.")
        return

    for course in courses:
        upsert_course(cursor=cursor, major_id=major_id, **course)
    # Only after every course on the page is stored: what this run did not
    # write has left the catalog.
    removed = delete_courses_not_seen_in_run(cursor, major_id)

    print(f"\nCatalog processing complete: {len(courses)} course rows parsed, {removed} no longer listed removed.")
