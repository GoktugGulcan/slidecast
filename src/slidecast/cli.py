from __future__ import annotations

import argparse
import struct
import sys
from collections.abc import Sequence
from pathlib import Path

from slidecast import __version__, script, slides, tts, video

SCRIPT_FILE = "script.txt"
SLIDES_DIR = "slides"
BUILD_DIR = "build"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="slidecast", description="Turn a slide deck into a narrated video."
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="export slides and start a narration script")
    init.add_argument("deck", type=Path, help=".pptx file")
    init.add_argument("-o", "--out", type=Path, help="project folder (default: deck name)")
    init.add_argument("--width", type=int, default=1920)
    init.add_argument("--backend", choices=["auto", "powerpoint", "libreoffice"], default="auto")

    render = sub.add_parser("render", help="narrate the script and build the video")
    render.add_argument("project", type=Path)
    render.add_argument("--voice", default=tts.DEFAULT_VOICE)
    render.add_argument("--rate", default="+0%", help="speaking rate, e.g. +10%%")
    render.add_argument("--pitch", default="+0Hz")
    render.add_argument(
        "--audio-dir", type=Path, help="use your own slideNN.mp3 files instead of TTS"
    )
    render.add_argument("--music", type=Path, help="background music, looped under the narration")
    render.add_argument("--music-level", type=float, default=0.12)
    render.add_argument("-o", "--out", type=Path, help="output file (default: <project>/video.mp4)")

    check = sub.add_parser("check", help="flag sentences the voice read in the wrong language")
    check.add_argument("project", type=Path)
    check.add_argument("--lang", required=True, help="expected language code, e.g. tr")
    check.add_argument("--model", default="small", help="Whisper model size")

    voices = sub.add_parser("voices", help="list available voices")
    voices.add_argument("--locale", help="filter, e.g. tr or en-GB")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return {"init": cmd_init, "render": cmd_render, "check": cmd_check, "voices": cmd_voices}[
            args.command
        ](args)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"slidecast: error: {exc}", file=sys.stderr)
        return 2


def cmd_init(args) -> int:
    deck: Path = args.deck
    if not deck.is_file():
        raise FileNotFoundError(f"{deck} does not exist")
    project = args.out or Path(deck.stem)
    project.mkdir(parents=True, exist_ok=True)

    images = slides.export_images(deck, project / SLIDES_DIR, args.width, args.backend)
    texts = slides.read_deck(deck)
    (project / "slides.md").write_text(_outline(texts), encoding="utf-8")

    script_path = project / SCRIPT_FILE
    if script_path.exists():
        print(f"{script_path} kept; compare it with slides.md for changes")
    else:
        notes = {s.index: s.notes for s in texts if s.notes}
        script.write(script_path, notes, len(images))
        print(f"{script_path} written ({len(notes)} of {len(images)} slides from speaker notes)")
    print(f"{len(images)} slides -> {project / SLIDES_DIR}")
    return 0


def cmd_render(args) -> int:
    project: Path = args.project
    images = sorted((project / SLIDES_DIR).glob("slide*.png"))
    if not images:
        raise FileNotFoundError(f"no slides in {project / SLIDES_DIR}; run `slidecast init` first")

    if args.audio_dir:
        audio = {n: args.audio_dir / f"slide{n:02d}.mp3" for n in range(1, len(images) + 1)}
        audio = {n: f for n, f in audio.items() if f.exists()}
    else:
        narration = script.read(project / SCRIPT_FILE)
        extra = sorted(n for n in narration if n > len(images))
        if extra:
            raise ValueError(f"script has text for slides {extra} but only {len(images)} images")
        print(f"Narrating {len(narration)} slides with {args.voice}...")
        audio = tts.synthesize(
            narration,
            project / BUILD_DIR / "audio",
            voice=args.voice,
            rate=args.rate,
            pitch=args.pitch,
            on_progress=lambda n: print(f"  slide {n}"),
        )

    out = args.out or project / "video.mp4"
    print("Building video...")
    total = video.render(
        images,
        audio,
        out,
        project / BUILD_DIR,
        size=png_size(images[0]),
        music=args.music,
        music_level=args.music_level,
        on_progress=lambda n, d: print(f"  slide {n}: {d:.1f} s"),
    )
    print(f"Done: {out} ({total / 60:.1f} min)")
    return 0


def cmd_check(args) -> int:
    from slidecast.check import check_language

    audio_dir = args.project / BUILD_DIR / "audio"
    if not any(audio_dir.glob("slide*.json")):
        raise FileNotFoundError(f"no narration in {audio_dir}; run `slidecast render` first")
    bad = 0
    for c in check_language(audio_dir, args.lang, args.model):
        flag = "" if c.ok else f"   <-- read as {c.detected}"
        bad += not c.ok
        print(f"slide {c.slide:02d} {c.start:5.1f}s  {c.probability:.2f}  {c.text[:70]}{flag}")
    print(f"\n{bad} sentence(s) in the wrong language")
    return 1 if bad else 0


def cmd_voices(args) -> int:
    for v in tts.list_voices(args.locale):
        print(f"{v['ShortName']:<40}{v['Gender']}")
    return 0


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as fh:
        header = fh.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    w, h = struct.unpack(">II", header[16:24])
    return w - w % 2, h - h % 2


def _outline(texts: list[slides.SlideText]) -> str:
    blocks = []
    for s in texts:
        body = "\n".join(s.lines)
        if s.notes:
            body += f"\n\n> Notes: {s.notes}"
        blocks.append(f"## Slide {s.index}\n\n{body}".rstrip())
    return "\n\n".join(blocks) + "\n"


if __name__ == "__main__":
    sys.exit(main())
