from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MD_PATH = ROOT / "perplexity.md"
DEFAULT_DB_PATH = ROOT / "data" / "bee_research_insights.sqlite"

LINK_PATTERN = re.compile(r"(?<!\!)\[(?P<label>[^\]]+)\]\((?P<url>https?://[^)]+)\)")
PARAGRAPH_PATTERN = re.compile(r"\n\s*\n")


def clean_text(value: str) -> str:
    """Collapse whitespace and strip outer spacing."""
    return re.sub(r"\s+", " ", value.strip())


class SourceRegistry:
    """Track unique sources and provide stable identifiers."""

    def __init__(self) -> None:
        self._sources: dict[str, dict[str, str | int]] = {}

    def register(self, label: str, url: str) -> int:
        label = label.strip()
        url = url.strip()
        if url not in self._sources:
            source_id = len(self._sources) + 1
            self._sources[url] = {"id": source_id, "label": label}
        else:
            source_id = int(self._sources[url]["id"])
            if not str(self._sources[url]["label"]).strip() and label:
                self._sources[url]["label"] = label
        return source_id

    def entries(self) -> Iterable[tuple[int, str, str]]:
        for url, meta in sorted(self._sources.items(), key=lambda item: int(item[1]["id"])):
            yield int(meta["id"]), str(meta["label"]), url

@dataclass(slots=True)
class Section:
    title: str
    summary: str
    sources: list[int]


@dataclass(slots=True)
class SummaryRow:
    challenge: str
    details: str
    sources: list[int]


@dataclass(slots=True)
class LimitingFactor:
    factor: str
    description: str
    category: str
    sources: list[int]


@dataclass(slots=True)
class QuestionRecord:
    slug: str
    question: str
    summary: str
    summary_sources: list[int]
    sections: list[Section]
    summary_rows: list[SummaryRow]
    limiting_factors: list[LimitingFactor]


def extract_links(text: str, registry: SourceRegistry) -> tuple[str, list[int]]:
    """Replace markdown links with bracketed labels and collect source IDs."""

    source_ids: list[int] = []

    def _replace(match: re.Match[str]) -> str:
        label = match.group("label")
        url = match.group("url")
        source_id = registry.register(label, url)
        source_ids.append(source_id)
        return f"[{label.strip()}]"

    plain = LINK_PATTERN.sub(_replace, text)
    plain = clean_text(plain)
    return plain, sorted(set(source_ids))


def split_paragraphs(block: str) -> list[str]:
    paragraphs = [segment.strip() for segment in PARAGRAPH_PATTERN.split(block) if segment.strip()]
    return paragraphs


def select_primary_paragraph(paragraphs: Iterable[str], skip: Iterable[str] = ()) -> str:
    skip_lower = {value.strip().lower() for value in skip if value.strip()}
    for paragraph in paragraphs:
        normalized = paragraph.strip()
        lower = normalized.lower()
        if not normalized:
            continue
        if lower in {"answer", "images", "sources", "steps", "share", "export", "·"}:
            continue
        if normalized.startswith("![") or normalized.startswith("[!["):
            continue
        if normalized.startswith("[") and not normalized.endswith("]"):
            # Skip bare link or reference style lines.
            continue
        if len(normalized.split()) < 6:
            continue
        if lower in skip_lower:
            continue
        return normalized
    raise ValueError("Unable to locate a descriptive paragraph in block")

def parse_section_blocks(block: str, registry: SourceRegistry) -> list[Section]:
    pattern = re.compile(
        r"(?P<title>^[A-Z][^\n]+)\n[-]{2,}\n(?P<body>.*?)(?=\n[A-Z][^\n]+\n[-]{2,}|\nSummary Table|\Z)",
        re.S | re.M,
    )
    sections: list[Section] = []
    for match in pattern.finditer(block):
        title = clean_text(match.group("title"))
        if title.lower().startswith("summary table"):
            continue
        summary, sources = extract_links(match.group("body"), registry)
        sections.append(Section(title=title, summary=summary, sources=sources))
    return sections


def parse_summary_table(block: str, registry: SourceRegistry) -> list[SummaryRow]:
    header = "| Challenge |"
    start = block.find(header)
    if start == -1:
        return []
    end = block.find("Bee researchers universally", start)
    if end == -1:
        end = len(block)
    table_text = block[start:end]
    rows = [line for line in table_text.splitlines() if line.strip().startswith("|")]
    summary_rows: list[SummaryRow] = []
    for row in rows[2:]:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        if len(cells) != 2:
            continue
        challenge = clean_text(cells[0])
        details, sources = extract_links(cells[1], registry)
        summary_rows.append(SummaryRow(challenge=challenge, details=details, sources=sources))
    return summary_rows


TERMINATING_PREFIXES = (
    "combined,",
    "share",
    "export",
    "map research",
    "answer",
    "images",
    "sources",
    "steps",
)


def parse_bullet_block(block: str, registry: SourceRegistry, category: str) -> list[LimitingFactor]:
    entries: list[LimitingFactor] = []
    bullet_pattern = re.compile(r"^\*\s+\*\*(?P<name>[^*]+)\*\*\s*(?P<body>.*)")
    pending: LimitingFactor | None = None

    for line in block.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = bullet_pattern.match(stripped)
        if match:
            if pending is not None:
                entries.append(pending)
            name = clean_text(match.group("name").rstrip(":"))
            description, sources = extract_links(match.group("body"), registry)
            pending = LimitingFactor(
                factor=name,
                description=description,
                category=category,
                sources=sources,
            )
            continue

        lowered = stripped.lower()
        if any(lowered.startswith(prefix) for prefix in TERMINATING_PREFIXES):
            if pending is not None:
                entries.append(pending)
                pending = None
            break

        if pending is not None:
            continuation, sources = extract_links(stripped, registry)
            pending.description = clean_text(f"{pending.description} {continuation}")
            pending.sources = sorted(set(pending.sources + sources))

    if pending is not None:
        entries.append(pending)
    return entries

def parse_challenges_question(block: str, registry: SourceRegistry, prompt: str) -> QuestionRecord:
    paragraphs = split_paragraphs(block)
    if not paragraphs:
        raise ValueError("Challenge block is empty")
    question_text = prompt

    summary_paragraph = select_primary_paragraph(paragraphs[1:], skip=[prompt])
    summary, summary_sources = extract_links(summary_paragraph, registry)

    conclusion_line = next(
        (line.strip() for line in block.splitlines() if line.startswith("Bee researchers universally")),
        None,
    )
    if conclusion_line:
        conclusion_plain, conclusion_sources = extract_links(conclusion_line, registry)
        summary = clean_text(f"{summary} {conclusion_plain}")
        summary_sources = sorted(set(summary_sources + conclusion_sources))

    sections = parse_section_blocks(block, registry)
    summary_rows = parse_summary_table(block, registry)

    return QuestionRecord(
        slug="bee-research-challenges",
        question=question_text,
        summary=summary,
        summary_sources=summary_sources,
        sections=sections,
        summary_rows=summary_rows,
        limiting_factors=[],
    )


def parse_limiting_factors_question(block: str, registry: SourceRegistry, prompt: str) -> QuestionRecord:
    paragraphs = split_paragraphs(block)
    if not paragraphs:
        raise ValueError("Limiting factors block is empty")
    question_text = prompt

    summary_paragraph = select_primary_paragraph(paragraphs[1:], skip=[prompt])
    summary, summary_sources = extract_links(summary_paragraph, registry)

    conclusion_line = next(
        (line.strip() for line in block.splitlines() if line.startswith("Combined, these limiting factors")),
        None,
    )
    if conclusion_line:
        conclusion_plain, conclusion_sources = extract_links(conclusion_line, registry)
        summary = clean_text(f"{summary} {conclusion_plain}")
        summary_sources = sorted(set(summary_sources + conclusion_sources))

    key_start = block.index("Key Limiting Factors")
    add_start = block.index("Additional Barriers")
    key_block = block[key_start:add_start]
    additional_block = block[add_start:]

    key_factors = parse_bullet_block(key_block, registry, category="key_factor")
    additional_factors = parse_bullet_block(additional_block, registry, category="additional_barrier")

    return QuestionRecord(
        slug="bee-health-limiting-factors",
        question=question_text,
        summary=summary,
        summary_sources=summary_sources,
        sections=[],
        summary_rows=[],
        limiting_factors=key_factors + additional_factors,
    )

def extract_question_blocks(text: str, prompts: list[str]) -> list[str]:
    positions: list[int] = []
    search_from = 0
    for prompt in prompts:
        try:
            pos = text.index(prompt, search_from)
        except ValueError as exc:  # pragma: no cover - defensive path
            raise ValueError(f"Could not locate prompt '{prompt}' in markdown export") from exc
        positions.append(pos)
        search_from = pos + len(prompt)

    blocks: list[str] = []
    for idx, start in enumerate(positions):
        end = positions[idx + 1] if idx + 1 < len(positions) else len(text)
        blocks.append(text[start:end])
    return blocks


def parse_markdown(text: str) -> tuple[list[QuestionRecord], SourceRegistry]:
    registry = SourceRegistry()
    prompts = [
        "What are the most challenging bee researcher scientists see with the overall field?",
        "Which factors most limit progress in bee health research",
    ]
    blocks = extract_question_blocks(text, prompts)

    if len(blocks) != 2:
        raise ValueError("Unexpected number of question blocks parsed")

    questions: list[QuestionRecord] = [
        parse_challenges_question(blocks[0], registry, prompts[0]),
        parse_limiting_factors_question(blocks[1], registry, prompts[1]),
    ]
    return questions, registry


SCHEMA = """
DROP TABLE IF EXISTS section_sources;
DROP TABLE IF EXISTS challenge_sections;
DROP TABLE IF EXISTS summary_sources;
DROP TABLE IF EXISTS challenge_summary;
DROP TABLE IF EXISTS limiting_factor_sources;
DROP TABLE IF EXISTS limiting_factors;
DROP TABLE IF EXISTS question_sources;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS sources;

CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    label TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE
);

CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    question TEXT NOT NULL,
    summary TEXT NOT NULL
);

CREATE TABLE question_sources (
    question_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    PRIMARY KEY (question_id, source_id),
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
);

CREATE TABLE challenge_sections (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    display_order INTEGER NOT NULL,
    section_title TEXT NOT NULL,
    section_summary TEXT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE section_sources (
    section_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    PRIMARY KEY (section_id, source_id),
    FOREIGN KEY (section_id) REFERENCES challenge_sections(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
);

CREATE TABLE challenge_summary (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    display_order INTEGER NOT NULL,
    challenge TEXT NOT NULL,
    details TEXT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE summary_sources (
    summary_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    PRIMARY KEY (summary_id, source_id),
    FOREIGN KEY (summary_id) REFERENCES challenge_summary(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
);

CREATE TABLE limiting_factors (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    display_order INTEGER NOT NULL,
    factor TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE limiting_factor_sources (
    factor_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    PRIMARY KEY (factor_id, source_id),
    FOREIGN KEY (factor_id) REFERENCES limiting_factors(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
);
"""

def write_database(db_path: Path, questions: list[QuestionRecord], registry: SourceRegistry) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)

        conn.executemany(
            "INSERT INTO sources (id, label, url) VALUES (?, ?, ?)",
            registry.entries(),
        )

        for question in questions:
            question_row = conn.execute(
                "INSERT INTO questions (slug, question, summary) VALUES (?, ?, ?)",
                (question.slug, question.question, question.summary),
            )
            question_id = question_row.lastrowid

            if question.summary_sources:
                conn.executemany(
                    "INSERT INTO question_sources (question_id, source_id) VALUES (?, ?)",
                    ((question_id, source_id) for source_id in question.summary_sources),
                )

            for order, section in enumerate(question.sections, start=1):
                section_row = conn.execute(
                    "INSERT INTO challenge_sections (question_id, display_order, section_title, section_summary) VALUES (?, ?, ?, ?)",
                    (question_id, order, section.title, section.summary),
                )
                section_id = section_row.lastrowid
                if section.sources:
                    conn.executemany(
                        "INSERT INTO section_sources (section_id, source_id) VALUES (?, ?)",
                        ((section_id, source_id) for source_id in section.sources),
                    )

            for order, row in enumerate(question.summary_rows, start=1):
                summary_row = conn.execute(
                    "INSERT INTO challenge_summary (question_id, display_order, challenge, details) VALUES (?, ?, ?, ?)",
                    (question_id, order, row.challenge, row.details),
                )
                summary_id = summary_row.lastrowid
                if row.sources:
                    conn.executemany(
                        "INSERT INTO summary_sources (summary_id, source_id) VALUES (?, ?)",
                        ((summary_id, source_id) for source_id in row.sources),
                    )

            for order, factor in enumerate(question.limiting_factors, start=1):
                factor_row = conn.execute(
                    "INSERT INTO limiting_factors (question_id, display_order, factor, description, category) VALUES (?, ?, ?, ?, ?)",
                    (question_id, order, factor.factor, factor.description, factor.category),
                )
                factor_id = factor_row.lastrowid
                if factor.sources:
                    conn.executemany(
                        "INSERT INTO limiting_factor_sources (factor_id, source_id) VALUES (?, ?)",
                        ((factor_id, source_id) for source_id in factor.sources),
                    )


def export_json(json_path: Path, questions: list[QuestionRecord], registry: SourceRegistry) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "sources": [
            {"id": source_id, "label": label, "url": url}
            for source_id, label, url in registry.entries()
        ],
        "questions": [asdict(question) for question in questions],
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the bee research insights SQLite database from the markdown export.")
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_MD_PATH,
        help="Path to the markdown export (defaults to perplexity.md)",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the SQLite database output (defaults to data/bee_research_insights.sqlite)",
    )
    parser.add_argument(
        "--export-json",
        type=Path,
        help="Optional path to also export the parsed content as a formatted JSON file",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.source.exists():
        raise FileNotFoundError(f"Source markdown not found at {args.source}")

    text = args.source.read_text(encoding="utf-8")
    questions, registry = parse_markdown(text)
    write_database(args.database, questions, registry)
    print(f"Wrote database to {args.database}")

    if args.export_json:
        export_json(args.export_json, questions, registry)
        print(f"Exported JSON summary to {args.export_json}")


if __name__ == "__main__":
    main()
