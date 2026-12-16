from pathlib import Path

import pytest

from slidecast import cli, script

from .conftest import make_png, make_tone, needs_ffmpeg


@pytest.fixture
def fake_export(monkeypatch):
    def export(deck, out_dir, width=1920, backend="auto"):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        files = []
        for i in range(1, 6):
            f = out_dir / f"slide{i:02d}.png"
            f.write_bytes(b"")
            files.append(f)
        return files

    monkeypatch.setattr(cli.slides, "export_images", export)


def test_init_writes_script_from_notes(deck, tmp_path, fake_export, sample_slides, capsys):
    project = tmp_path / "proj"
    assert cli.main(["init", str(deck), "-o", str(project)]) == 0

    narration = script.read(project / "script.txt")
    assert narration[1] == sample_slides[0][2]
    assert len(narration) == 5
    assert "## Slide 3" in (project / "slides.md").read_text(encoding="utf-8")
    assert "5 of 5 slides from speaker notes" in capsys.readouterr().out


def test_init_keeps_existing_script(deck, tmp_path, fake_export, capsys):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "script.txt").write_text("=== Slide 1 ===\nmine\n", encoding="utf-8")
    cli.main(["init", str(deck), "-o", str(project)])
    assert script.read(project / "script.txt") == {1: "mine"}
    assert "kept" in capsys.readouterr().out


def test_init_missing_deck(tmp_path, capsys):
    assert cli.main(["init", str(tmp_path / "nope.pptx")]) == 2
    assert "does not exist" in capsys.readouterr().err


def test_render_without_slides(tmp_path, capsys):
    assert cli.main(["render", str(tmp_path)]) == 2
    assert "slidecast init" in capsys.readouterr().err


def test_render_rejects_script_longer_than_deck(tmp_path, capsys):
    (tmp_path / "slides").mkdir()
    (tmp_path / "slides" / "slide01.png").write_bytes(b"")
    (tmp_path / "script.txt").write_text("=== Slide 2 ===\nhi\n", encoding="utf-8")
    assert cli.main(["render", str(tmp_path)]) == 2
    assert "slides [2]" in capsys.readouterr().err


@needs_ffmpeg
def test_render_with_own_audio(tmp_path):
    slides_dir = tmp_path / "slides"
    slides_dir.mkdir()
    make_png(slides_dir / "slide01.png", size="640x360")
    make_png(slides_dir / "slide02.png", size="640x360", color="orange")
    audio_dir = tmp_path / "voice"
    audio_dir.mkdir()
    make_tone(audio_dir / "slide01.mp3", 1.0)

    out = tmp_path / "out.mp4"
    assert cli.main(["render", str(tmp_path), "--audio-dir", str(audio_dir), "-o", str(out)]) == 0
    assert out.stat().st_size > 0


def test_png_size(tmp_path):
    header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (1921).to_bytes(4, "big")
    header += (1081).to_bytes(4, "big")
    f = tmp_path / "x.png"
    f.write_bytes(header + b"\x00" * 10)
    assert cli.png_size(f) == (1920, 1080)


def test_png_size_rejects_other_files(tmp_path):
    f = tmp_path / "x.png"
    f.write_bytes(b"GIF89a" + b"\x00" * 30)
    with pytest.raises(ValueError):
        cli.png_size(f)
