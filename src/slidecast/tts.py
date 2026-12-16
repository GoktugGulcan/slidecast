from __future__ import annotations

import asyncio
import json
from pathlib import Path

DEFAULT_VOICE = "en-US-AvaMultilingualNeural"


def synthesize(
    narration: dict[int, str],
    out_dir: str | Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    pitch: str = "+0Hz",
    on_progress=None,
) -> dict[int, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return asyncio.run(_synthesize_all(narration, out_dir, voice, rate, pitch, on_progress))


async def _synthesize_all(narration, out_dir, voice, rate, pitch, on_progress):
    files = {}
    for n, text in sorted(narration.items()):
        if on_progress:
            on_progress(n)
        files[n] = await _synthesize_one(text, out_dir / f"slide{n:02d}.mp3", voice, rate, pitch)
    return files


async def _synthesize_one(text: str, out: Path, voice: str, rate: str, pitch: str) -> Path:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="SentenceBoundary")
    sentences = []
    with out.open("wb") as fh:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "SentenceBoundary":
                # offsets come in 100 ns ticks
                sentences.append(
                    {
                        "start": chunk["offset"] / 1e7,
                        "duration": chunk["duration"] / 1e7,
                        "text": chunk["text"],
                    }
                )
    out.with_suffix(".json").write_text(
        json.dumps(sentences, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return out


def list_voices(locale: str | None = None) -> list[dict]:
    import edge_tts

    voices = asyncio.run(edge_tts.list_voices())
    if locale:
        voices = [v for v in voices if v["Locale"].lower().startswith(locale.lower())]
    return sorted(voices, key=lambda v: v["ShortName"])
