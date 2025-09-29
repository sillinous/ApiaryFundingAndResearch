from __future__ import annotations

import re
from pathlib import Path

from agents.types import CandidateFinding

_URL_PATTERN = re.compile(r"https?://[^)\s]+")


def scan_markdown(path: Path, topic: str | None = None) -> list[CandidateFinding]:
    if not path.exists():
        return []

    text = path.read_text(encoding="utf-8")
    findings: list[CandidateFinding] = []
    for match in _URL_PATTERN.finditer(text):
        url = match.group(0)
        context_start = max(0, match.start() - 160)
        context_end = min(len(text), match.end() + 160)
        context = text[context_start:context_end].replace("\n", " ")
        summary = context.strip()
        title = f"Discovered link ({topic})" if topic else "Discovered link"
        findings.append(
            CandidateFinding(
                title=title,
                summary=summary,
                source_url=url,
                metadata={"source": str(path)},
            )
        )
    return findings
