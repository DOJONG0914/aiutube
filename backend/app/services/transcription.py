from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

LANGUAGE_MAP = {
    "ko": "Korean",
    "en": "English",
    "ko+en": "Korean",
}


def ensure_whisper() -> None:
    if not shutil.which("whisper"):
        raise RuntimeError("whisper CLI is not installed or not available in PATH")


def transcribe(input_path: Path, output_dir: Path, language: str) -> Path:
    ensure_whisper()
    output_dir.mkdir(parents=True, exist_ok=True)
    language_arg = LANGUAGE_MAP.get(language)
    command = [
        "whisper",
        str(input_path),
        "--model",
        "small",
        "--output_format",
        "json",
        "--output_dir",
        str(output_dir),
    ]
    if language_arg:
        command.extend(["--language", language_arg])
    subprocess.run(command, check=True, capture_output=True)
    return output_dir / f"{input_path.stem}.json"
