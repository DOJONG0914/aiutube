from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def ensure_ytdlp() -> None:
    if not shutil.which("yt-dlp"):
        raise RuntimeError("yt-dlp is not installed or not available in PATH")


def download_youtube(url: str, output_dir: Path) -> Path:
    ensure_ytdlp()
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = output_dir / "source.%(ext)s"
    command = [
        "yt-dlp",
        "-f",
        "bestvideo+bestaudio/best",
        "-o",
        str(output_template),
        url,
    ]
    subprocess.run(command, check=True, capture_output=True)
    candidates = sorted(output_dir.glob("source.*"))
    if not candidates:
        raise RuntimeError("Download completed but output file not found")
    return candidates[0]
