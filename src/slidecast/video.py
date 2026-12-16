from __future__ import annotations

import glob
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

FPS = 30


@dataclass(frozen=True)
class Timing:
    lead_in: float = 0.4
    tail: float = 0.8
    fade: float = 0.3
    silent_slide: float = 4.0

    def slide_duration(self, audio_seconds: float | None) -> float:
        if audio_seconds is None:
            return self.silent_slide
        return self.lead_in + audio_seconds + self.tail


def find_tool(name: str) -> str:
    path = shutil.which(name)
    if path:
        return path
    # winget installs ffmpeg without touching PATH of already-open terminals
    pattern = os.path.expandvars(
        rf"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\{name}.exe"
    )
    hits = glob.glob(pattern)
    if hits:
        return hits[0]
    raise FileNotFoundError(f"{name} not found; install ffmpeg and make sure it is on PATH")


def probe_duration(path: str | Path, ffprobe: str | None = None) -> float:
    ffprobe = ffprobe or find_tool("ffprobe")
    out = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


def segment_command(
    ffmpeg: str,
    image: Path,
    audio: Path | None,
    duration: float,
    out: Path,
    size: tuple[int, int] = (1920, 1080),
    timing: Timing = Timing(),
) -> list[str]:
    w, h = size
    video_filter = (
        f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:white,setsar=1,"
        f"fade=in:st=0:d={timing.fade},fade=out:st={duration - timing.fade:.3f}:d={timing.fade},"
        "format=yuv420p[v]"
    )
    if audio is None:
        audio_input = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        audio_filter = "[1:a]anull[a]"
    else:
        audio_input = ["-i", str(audio)]
        delay = int(timing.lead_in * 1000)
        audio_filter = f"[1:a]aresample=48000,adelay={delay}:all=1,apad[a]"

    return [
        ffmpeg, "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-i", str(image),
        *audio_input,
        "-filter_complex", f"{video_filter};{audio_filter}",
        "-map", "[v]", "-map", "[a]",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-tune", "stillimage", "-preset", "medium", "-crf", "20",
        "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ac", "2",
        str(out),
    ]  # fmt: skip


def concat_command(
    ffmpeg: str,
    list_file: Path,
    out: Path,
    music: Path | None = None,
    music_level: float = 0.12,
    total: float = 0.0,
) -> list[str]:
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if music:
        fade_start = max(total - 3, 0)
        mix = (
            f"[1:a]volume={music_level},afade=t=out:st={fade_start:.2f}:d=3[m];"
            "[0:a][m]amix=inputs=2:duration=first:normalize=0[a]"
        )
        cmd += ["-stream_loop", "-1", "-i", str(music), "-filter_complex", mix]
        cmd += ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-c", "copy"]
    return cmd + ["-movflags", "+faststart", str(out)]


def render(
    images: list[Path],
    audio: dict[int, Path],
    out: str | Path,
    work_dir: str | Path,
    size: tuple[int, int] = (1920, 1080),
    timing: Timing = Timing(),
    music: Path | None = None,
    music_level: float = 0.12,
    on_progress=None,
) -> float:
    ffmpeg, ffprobe = find_tool("ffmpeg"), find_tool("ffprobe")
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    segments, total = [], 0.0
    for n, image in enumerate(images, 1):
        track = audio.get(n)
        seconds = probe_duration(track, ffprobe) if track else None
        duration = timing.slide_duration(seconds)
        seg = work_dir / f"segment{n:02d}.mp4"
        subprocess.run(
            segment_command(ffmpeg, image, track, duration, seg, size, timing), check=True
        )
        segments.append(seg)
        total += duration
        if on_progress:
            on_progress(n, duration)

    list_file = work_dir / "segments.txt"
    list_file.write_text("".join(f"file '{s.resolve().as_posix()}'\n" for s in segments))
    subprocess.run(
        concat_command(ffmpeg, list_file, Path(out), music, music_level, total), check=True
    )
    return probe_duration(out, ffprobe)
