from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def ensure_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed or not available in PATH")


def cut_segment(input_path: Path, output_path: Path, start: float, end: float) -> None:
    ensure_ffmpeg()
    duration = max(0.1, end - start)
    command = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start),
        "-i",
        str(input_path),
        "-t",
        str(duration),
        "-c",
        "copy",
        str(output_path),
    ]
    subprocess.run(command, check=True, capture_output=True)


def transcode_vertical(
    input_path: Path,
    output_path: Path,
    subtitle_path: Path | None = None,
    subtitle_style: str | None = None,
) -> None:
    ensure_ffmpeg()
    filters = [
        "scale=1080:1920:force_original_aspect_ratio=increase",
        "crop=1080:1920",
    ]
    if subtitle_path:
        subtitle_filter = f"subtitles='{subtitle_path.as_posix()}'"
        if subtitle_style:
            subtitle_filter += f":force_style='{subtitle_style}'"
        filters.append(subtitle_filter)

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vf",
        ",".join(filters),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(output_path),
    ]
    subprocess.run(command, check=True, capture_output=True)
