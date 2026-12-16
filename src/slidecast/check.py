from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SAMPLE_RATE = 16000


@dataclass(frozen=True)
class SentenceCheck:
    slide: int
    start: float
    text: str
    detected: str
    probability: float
    ok: bool


def check_language(audio_dir: str | Path, language: str, model_size: str = "small"):
    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    for mp3 in sorted(Path(audio_dir).glob("slide*.mp3")):
        timings = mp3.with_suffix(".json")
        if not timings.exists():
            continue
        slide = int(mp3.stem.removeprefix("slide"))
        audio = decode_audio(str(mp3), sampling_rate=SAMPLE_RATE)
        for s in json.loads(timings.read_text(encoding="utf-8")):
            a = int(s["start"] * SAMPLE_RATE)
            b = int((s["start"] + s["duration"] + 0.2) * SAMPLE_RATE)
            detected, _, probs = model.detect_language(audio[a:b])
            yield SentenceCheck(
                slide=slide,
                start=s["start"],
                text=s["text"],
                detected=detected,
                probability=dict(probs).get(language, 0.0),
                ok=detected == language,
            )
