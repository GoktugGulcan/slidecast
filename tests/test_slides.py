import shutil

import pytest

from slidecast import cli, slides


def test_read_deck(deck, sample_slides):
    texts = slides.read_deck(deck)
    assert len(texts) == len(sample_slides)
    title, bullets, notes = sample_slides[1]
    assert texts[1].index == 2
    assert texts[1].lines[0] == title
    assert bullets[0] in texts[1].lines[1]
    assert texts[1].notes == notes


def test_slide_size_keeps_aspect_ratio(deck):
    assert slides.slide_size(deck, 1920) == (1920, 1080)
    assert slides.slide_size(deck, 1280) == (1280, 720)


def test_unknown_backend(deck, tmp_path):
    with pytest.raises(ValueError, match="unknown backend"):
        slides.export_images(deck, tmp_path / "out", backend="keynote")


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice not installed")
def test_libreoffice_export(deck, tmp_path):
    images = slides.export_images(deck, tmp_path / "out", width=960, backend="libreoffice")
    assert [p.name for p in images] == [f"slide0{i}.png" for i in range(1, 6)]
    w, h = cli.png_size(images[0])
    assert w == 960
    assert 538 <= h <= 540
