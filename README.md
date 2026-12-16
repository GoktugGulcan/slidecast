# slidecast

[![CI](https://github.com/GoktugGulcan/slidecast/actions/workflows/ci.yml/badge.svg)](https://github.com/GoktugGulcan/slidecast/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Turn a PowerPoint deck into a narrated video.

Training material, onboarding decks and course slides often need a video version, and
recording a voice-over by hand means redoing it every time a slide changes. `slidecast`
keeps the narration in a plain text file next to the slides: edit a sentence, run one
command, get a new MP4.

![demo](docs/demo.gif)

*The sample deck in [`examples/`](examples/), sped up. The real video is narrated.*

- Speaker notes become the first draft of the narration
- Neural voices in 70+ languages through Microsoft Edge's free text-to-speech service
- Each slide stays on screen exactly as long as its narration, with soft fades in between
- Optional background music, ducked under the voice and faded out at the end
- Bring your own recordings (ElevenLabs, a microphone, anything) instead of TTS
- A Whisper-based check that catches sentences a multilingual voice read in the wrong language

## Install

```bash
pip install git+https://github.com/GoktugGulcan/slidecast.git
```

You also need **ffmpeg** on your PATH (`winget install Gyan.FFmpeg`, `brew install ffmpeg`
or `apt install ffmpeg`) and one of these to turn slides into images:

- **Microsoft PowerPoint** on Windows (used automatically when present)
- **LibreOffice** anywhere else, plus `pip install "slidecast[libreoffice] @ git+https://github.com/GoktugGulcan/slidecast.git"`

## Usage

### 1. Start a project from a deck

```bash
slidecast init onboarding.pptx -o onboarding
```

```
onboarding/
├── slides/         slide01.png, slide02.png, ...
├── slides.md       text of every slide, for reference
└── script.txt      narration, pre-filled from the speaker notes
```

### 2. Write the narration

`script.txt` has one block per slide. A slide with an empty block is shown silently for
four seconds.

```
=== Slide 1 ===
Hi! In the next minute we will follow sunlight on its way through a solar panel
and see how it turns into the electricity in your home.

=== Slide 2 ===
A solar panel is made of silicon cells. When sunlight hits a cell, its energy
knocks electrons loose from the silicon atoms.
```

The voice reads exactly what is written, so spell out what should be pronounced:
`2 GW` → `two gigawatts`, `info@example.com` → `info at example dot com`.

### 3. Render

```bash
slidecast render onboarding
```

```
Narrating 5 slides with en-US-AvaMultilingualNeural...
Building video...
  slide 1: 8.9 s
  slide 2: 9.1 s
  ...
Done: onboarding/video.mp4 (0.8 min)
```

| option | |
|---|---|
| `--voice tr-TR-EmelNeural` | pick a voice; `slidecast voices --locale tr` lists them |
| `--rate +10%`, `--pitch +2Hz` | speaking speed and pitch |
| `--music music.mp3 --music-level 0.08` | background music and its volume |
| `--audio-dir my_recordings` | use `slide01.mp3`, `slide02.mp3`, ... instead of TTS |
| `-o final.mp4` | output file |

### 4. Check the language (optional)

Multilingual voices such as Ava guess the language sentence by sentence and sometimes read
a short sentence in English. This check transcribes every sentence with Whisper and flags
the ones that came out wrong:

```bash
pip install "slidecast[check] @ git+https://github.com/GoktugGulcan/slidecast.git"
slidecast check onboarding --lang tr
```

Output for the sample deck (`--lang en`):

```
slide 01   0.1s  0.66  Hi!
slide 01   0.8s  1.00  In the next minute we will follow sunlight on its way through a solar
slide 02   0.1s  0.99  A solar panel is made of silicon cells.
...
0 sentence(s) in the wrong language
```

A flagged sentence is marked `<-- read as en` (or whichever language was heard), and the
command exits with status 1.

Rewrite the flagged sentence (make it longer or merge it with the next one) and render
again. If you only need one language, a monolingual voice like `tr-TR-EmelNeural` never
switches.

### When the deck changes

Run `init` again on the new deck. Slides are re-exported, `slides.md` is rewritten and your
`script.txt` is kept, so you can diff `slides.md` against the old version and update only
the slides that changed.

## Try it

```bash
python examples/make_sample_deck.py
slidecast init examples/solar-basics.pptx -o demo
slidecast render demo
```

## Development

```bash
pip install -e ".[dev]"
pytest          # video tests run when ffmpeg is installed
ruff check . && ruff format --check .
```

CI renders the sample deck end to end with LibreOffice on every push and keeps the video as
a build artifact.

## License

[MIT](LICENSE)
