from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.services.highlight import Segment


@dataclass
class SubtitleStyle:
    font_name: str
    font_size: int
    bold: bool

    @property
    def ass_style(self) -> str:
        weight = 700 if self.bold else 400
        return f"FontName={self.font_name},FontSize={self.font_size},Bold={1 if self.bold else 0},Outline=1,Shadow=1,MarginV=80,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000"


STYLE_MAP = {
    "basic": SubtitleStyle(font_name="Arial", font_size=48, bold=False),
    "bold": SubtitleStyle(font_name="Arial", font_size=52, bold=True),
    "clean": SubtitleStyle(font_name="Helvetica", font_size=46, bold=False),
}


def format_timestamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def write_srt(segments: list[Segment], output_path: Path) -> None:
    lines = []
    for idx, seg in enumerate(segments, start=1):
        lines.append(str(idx))
        lines.append(f"{format_timestamp(seg.start)} --> {format_timestamp(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def resolve_style(font_style: str) -> SubtitleStyle:
    return STYLE_MAP.get(font_style, STYLE_MAP["basic"])
