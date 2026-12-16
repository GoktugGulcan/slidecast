from pathlib import Path

import pytest

from slidecast import video
from slidecast.video import Timing

from .conftest import make_png, make_tone, needs_ffmpeg


def test_slide_duration():
    t = Timing(lead_in=0.5, tail=1.0, silent_slide=3.0)
    assert t.slide_duration(10.0) == 11.5
    assert t.slide_duration(None) == 3.0


def test_segment_command_with_audio():
    cmd = video.segment_command(
        "ffmpeg", Path("s.png"), Path("a.mp3"), 5.0, Path("o.mp4"), (1280, 720), Timing()
    )
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert "scale=1280:720" in graph
    assert "fade=out:st=4.700" in graph
    assert "adelay=400" in graph
    assert cmd[cmd.index("-t") + 1] == "5.000"
    assert "a.mp3" in cmd


def test_segment_command_without_audio_uses_silence():
    cmd = video.segment_command("ffmpeg", Path("s.png"), None, 4.0, Path("o.mp4"))
    assert "anullsrc=r=48000:cl=stereo" in cmd


def test_concat_command_with_music():
    cmd = video.concat_command(
        "ffmpeg", Path("l.txt"), Path("o.mp4"), Path("m.mp3"), music_level=0.1, total=60
    )
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert "volume=0.1" in graph
    assert "afade=t=out:st=57.00" in graph
    assert "-stream_loop" in cmd


def test_concat_command_plain_copies_streams():
    cmd = video.concat_command("ffmpeg", Path("l.txt"), Path("o.mp4"))
    assert cmd[cmd.index("-c") + 1] == "copy"


@needs_ffmpeg
def test_render_end_to_end(tmp_path):
    images = [make_png(tmp_path / f"slide0{i}.png") for i in (1, 2)]
    audio = {1: make_tone(tmp_path / "slide01.mp3", 2.0)}
    timing = Timing(lead_in=0.4, tail=0.8, silent_slide=1.5)

    out = tmp_path / "video.mp4"
    total = video.render(images, audio, out, tmp_path / "build", size=(320, 180), timing=timing)

    assert out.exists()
    # slide 1: 0.4 + ~2.0 + 0.8, slide 2: 1.5 silent
    assert total == pytest.approx(4.7, abs=0.25)


@needs_ffmpeg
def test_render_with_music(tmp_path):
    images = [make_png(tmp_path / "slide01.png")]
    music = make_tone(tmp_path / "music.mp3", 1.0)
    out = tmp_path / "video.mp4"
    total = video.render(
        images, {}, out, tmp_path / "build", size=(320, 180), timing=Timing(silent_slide=2.0),
        music=music,
    )  # fmt: skip
    assert total == pytest.approx(2.0, abs=0.25)
