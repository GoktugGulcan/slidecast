from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


@dataclass
class SlideText:
    index: int
    lines: list[str] = field(default_factory=list)
    notes: str = ""


def read_deck(path: str | Path) -> list[SlideText]:
    slides = []
    for i, slide in enumerate(Presentation(str(path)).slides, 1):
        item = SlideText(i)
        for shape in _walk(slide.shapes):
            if shape.has_text_frame and shape.text_frame.text.strip():
                item.lines.append(shape.text_frame.text.strip())
            elif getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    item.lines.append(" | ".join(c.text.strip() for c in row.cells))
        if slide.has_notes_slide:
            item.notes = slide.notes_slide.notes_text_frame.text.strip()
        slides.append(item)
    return slides


def slide_size(path: str | Path, width: int = 1920) -> tuple[int, int]:
    prs = Presentation(str(path))
    height = round(width * prs.slide_height / prs.slide_width)
    return width, height + height % 2


def export_images(
    pptx: str | Path, out_dir: str | Path, width: int = 1920, backend: str = "auto"
) -> list[Path]:
    pptx, out_dir = Path(pptx).resolve(), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slide*.png"):
        old.unlink()

    if backend == "auto":
        backend = "powerpoint" if sys.platform == "win32" and _has_powerpoint() else "libreoffice"
    size = slide_size(pptx, width)

    # PowerPoint and soffice both choke on some non-ASCII paths, so work on a copy
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "deck.pptx"
        shutil.copy2(pptx, deck)
        if backend == "powerpoint":
            _export_powerpoint(deck, out_dir.resolve(), size)
        elif backend == "libreoffice":
            _export_libreoffice(deck, out_dir, size[0])
        else:
            raise ValueError(f"unknown backend {backend!r}")
    return sorted(out_dir.glob("slide*.png"))


def _export_powerpoint(deck: Path, out_dir: Path, size: tuple[int, int]) -> None:
    ps = f"""
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open('{deck}', $true, $false, $false)
foreach ($s in $p.Slides) {{
  $name = 'slide{{0:D2}}.png' -f $s.SlideIndex
  $s.Export((Join-Path '{out_dir}' $name), 'PNG', {size[0]}, {size[1]})
}}
$p.Close(); $pp.Quit()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def _export_libreoffice(deck: Path, out_dir: Path, width: int) -> None:
    import fitz

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice not found; install it or use the PowerPoint backend")
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(deck.parent), str(deck)],
        check=True,
        capture_output=True,
    )
    with fitz.open(deck.with_suffix(".pdf")) as pdf:
        for i, page in enumerate(pdf, 1):
            zoom = width / page.rect.width
            page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(out_dir / f"slide{i:02d}.png")


def _has_powerpoint() -> bool:
    try:
        import winreg

        winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "PowerPoint.Application").Close()
        return True
    except OSError:
        return False


def _walk(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk(shape.shapes)
        else:
            yield shape
