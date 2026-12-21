"""Taking the sources an answer cites out of its text, to be shown as source cards."""

from __future__ import annotations

import re
from urllib.parse import unquote

# An ECTS card link as the database stores it: spaces and brackets unescaped, e.g.
# "https://put.poznan.pl/cards/.../studia pierwszego stopnia/4/Systemy baz danych (SBD).pdf". Markdown would end the link
# at the first space, so these are escaped before an answer is shown.
ECTS_CARD_LINK = re.compile(r"https://put\.poznan\.pl/cards/[^\n<>]*?\.pdf")
# The answer's closing source line, which the agent writes as "Źródło: … (dane z 2026-11-15)" or in English.
SOURCE_LINE = re.compile(r"^\W*(źródł[oa]|sources?)\W*:", re.IGNORECASE | re.MULTILINE)
# The same citation when the agent slipped: any one-word label, in any language, at the start of a line or right after
# a sentence, e.g. "… zaliczenie. Источник: https://…". It must run to the end of the answer, so that an ordinary link
# in the text never takes the sentences after it away.
CLOSING_CITATION = re.compile(
    r"(?:^|(?<=[.!?…]\s))\W*[^\W\d_]+\W*:\W*(?:PDF:|https?://)[^\n]*\s*\Z", re.IGNORECASE | re.MULTILINE
)
OTHER_LINK = re.compile(r"https?://[^\s()<>\[\]]+")
THRESHOLDS_FILE = re.compile(r"PDF:\s*([^()\n]+?\.pdf)", re.IGNORECASE)
DATA_DATE = re.compile(r"(?:dane z|data of|data from)\s+(\d{4}-\d{2}-\d{2})", re.IGNORECASE)


def linkable(text: str) -> str:
    """Escape the spaces and brackets of ECTS card links, so Markdown shows each as one whole link.

    Args:
        text: Answer text.

    Returns:
        str: The same text; only inside ECTS card links (".pdf" under put.poznan.pl/cards/) are " ", "(" and ")"
            replaced by "%20", "%28" and "%29".
    """
    return ECTS_CARD_LINK.sub(
        lambda link: link.group().replace(" ", "%20").replace("(", "%28").replace(")", "%29"), text
    )


def describe_source(url: str, text: dict[str, str]) -> tuple[str, str]:
    """Name a cited link for its source card.

    Args:
        url: The link as cited.
        text: The interface language's labels (``UI_TEXT``).

    Returns:
        tuple[str, str]: Title and kind, e.g. ("Systemy baz danych (SBD)", "Karta ECTS · Informatyka").
    """
    if ECTS_CARD_LINK.fullmatch(url):
        parts = unquote(url).split("/")
        # .../cards/<academic year>/<major[_English name]>/.../<course (CODE)>.pdf
        major = parts[5].split("_")[0] if len(parts) > 5 else ""
        return parts[-1].removesuffix(".pdf"), f"{text['ects_card']} · {major}".rstrip(" ·")
    if "informator.put.poznan.pl" in url:
        return text["staff_card"], url.split("//", 1)[-1].split("/", 1)[0]
    if "/karty-ects/" in url:
        return text["ects_catalog"], unquote(url).split("/karty-ects/", 1)[-1].split("/")[1]
    return text["web_page"], url.split("//", 1)[-1].split("/", 1)[0]


def split_sources(answer: str, text: dict[str, str]) -> tuple[str, list[dict]]:
    """Take the closing source line off an answer and turn what it cites into source cards.

    The agent ends an answer with a line like "Źródło: <link or PDF> (dane z 2026-11-15)". It is shown as cards under
    the answer instead; a closing citation under a label in another language counts too. When nothing in it can be
    recognised, the answer is left whole.

    Args:
        answer: The agent's final message.
        text: The interface language's labels (``UI_TEXT``).

    Returns:
        tuple[str, list[dict]]: The answer without the source line, and one ``{"title", "detail", "url"}`` per cited
            source (``url`` None for the thresholds PDF, which is a local file).
    """
    labelled = list(SOURCE_LINE.finditer(answer))
    citation = labelled[-1] if labelled else CLOSING_CITATION.search(answer)
    if citation is None:
        return answer, []
    body, block = answer[: citation.start()].rstrip(), answer[citation.start() :]
    date = DATA_DATE.search(block)
    when = text["data_of"].format(date=date.group(1)) if date else ""

    sources: list[dict] = []
    for pdf in THRESHOLDS_FILE.findall(block):
        sources.append({"title": text["thresholds"], "detail": pdf.strip().rsplit("/", 1)[-1], "url": None})
    card_links = ECTS_CARD_LINK.findall(block)
    rest = ECTS_CARD_LINK.sub(" ", block)
    for url in [*card_links, *(link.rstrip(".,;") for link in OTHER_LINK.findall(rest))]:
        if any(source["url"] == url for source in sources):
            continue
        title, kind = describe_source(url, text)
        sources.append({"title": title, "detail": kind, "url": url})
    if not sources:
        return answer, []
    for source in sources:
        source["detail"] = " · ".join(part for part in (source["detail"], when) if part)
    return body, sources
