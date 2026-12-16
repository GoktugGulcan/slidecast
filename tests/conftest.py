import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "examples"))

from make_sample_deck import SLIDES, build  # noqa: E402

from slidecast.video import find_tool  # noqa: E402


def _ffmpeg():
    try:
        return find_tool("ffmpeg")
    except FileNotFoundError:
        return None


FFMPEG = _ffmpeg()
needs_ffmpeg = pytest.mark.skipif(FFMPEG is None, reason="ffmpeg not installed")


@pytest.fixture
def deck(tmp_path):
    path = tmp_path / "solar basics.pptx"
    build(path)
    return path


@pytest.fixture
def sample_slides():
    return SLIDES


def make_png(path: Path, size="320x180", color="navy"):
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}",
         "-frames:v", "1", str(path)],
        check=True,
    )  # fmt: skip
    return path


def make_tone(path: Path, seconds: float):
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"sine=frequency=440:duration={seconds}", "-c:a", "libmp3lame", str(path)],
        check=True,
    )  # fmt: skip
    return path
