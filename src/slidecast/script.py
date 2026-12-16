from __future__ import annotations

import re
from pathlib import Path

HEADER = re.compile(r"^=== (?:Slide|Slayt) (\d+) ===[ \t]*$", re.M | re.I)


def parse(text: str) -> dict[int, str]:
    parts = HEADER.split(text)
    narration = {}
    for i in range(1, len(parts), 2):
        body = parts[i + 1].strip()
        if body:
            narration[int(parts[i])] = body
    return narration


def render(narration: dict[int, str], slide_count: int) -> str:
    blocks = [
        f"=== Slide {n} ===\n{narration.get(n, '')}".rstrip() for n in range(1, slide_count + 1)
    ]
    return "\n\n".join(blocks) + "\n"


def read(path: str | Path) -> dict[int, str]:
    return parse(Path(path).read_text(encoding="utf-8"))


def write(path: str | Path, narration: dict[int, str], slide_count: int) -> None:
    Path(path).write_text(render(narration, slide_count), encoding="utf-8")
