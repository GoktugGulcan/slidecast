from slidecast import script

TEXT = """=== Slide 1 ===
Hello and welcome.

=== Slide 2 ===

=== Slide 3 ===
First line.
Second line.
"""


def test_parse_skips_empty_slides():
    assert script.parse(TEXT) == {1: "Hello and welcome.", 3: "First line.\nSecond line."}


def test_parse_accepts_turkish_header_and_any_case():
    assert script.parse("=== Slayt 2 ===\nMerhaba\n=== SLIDE 4 ===\nHi") == {
        2: "Merhaba",
        4: "Hi",
    }


def test_text_before_first_header_is_ignored():
    assert script.parse("notes to self\n=== Slide 1 ===\nHi") == {1: "Hi"}


def test_render_includes_every_slide():
    text = script.render({2: "Two"}, slide_count=3)
    assert text == "=== Slide 1 ===\n\n=== Slide 2 ===\nTwo\n\n=== Slide 3 ===\n"


def test_round_trip(tmp_path):
    narration = {1: "One.", 3: "Three.\nStill three."}
    path = tmp_path / "script.txt"
    script.write(path, narration, slide_count=3)
    assert script.read(path) == narration
