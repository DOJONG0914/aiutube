from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

KEYWORD_BOOST = {"결론", "핵심", "중요", "정리", "요약", "인트로", "summary", "conclusion", "key"}


@dataclass
class Segment:
    start: float
    end: float
    text: str


def load_segments(transcript_json: Path) -> list[Segment]:
    data = json.loads(transcript_json.read_text(encoding="utf-8"))
    segments: list[Segment] = []
    for item in data.get("segments", []):
        segments.append(Segment(start=item["start"], end=item["end"], text=item["text"]))
    return segments


def generate_candidates(
    segments: Iterable[Segment],
    clip_length: int,
    window_step: int = 5,
) -> list[tuple[float, float]]:
    if not segments:
        return []
    start_time = min(seg.start for seg in segments)
    end_time = max(seg.end for seg in segments)
    candidates = []
    current = start_time
    while current + clip_length <= end_time:
        candidates.append((current, current + clip_length))
        current += window_step
    if not candidates:
        candidates.append((start_time, min(end_time, start_time + clip_length)))
    return candidates


def score_candidate(candidate: tuple[float, float], segments: list[Segment]) -> dict:
    start, end = candidate
    duration = end - start
    words = 0
    keyword_hits = 0
    sentence_count = 0
    repetition_penalty = 0
    last_text = ""
    active_duration = 0.0

    for seg in segments:
        if seg.end < start or seg.start > end:
            continue
        overlap_start = max(seg.start, start)
        overlap_end = min(seg.end, end)
        active_duration += max(0.0, overlap_end - overlap_start)
        text = seg.text.strip()
        if not text:
            continue
        words += len(text.split())
        sentence_count += text.count(".") + text.count("?") + text.count("!")
        for keyword in KEYWORD_BOOST:
            if keyword.lower() in text.lower():
                keyword_hits += 1
        if text == last_text:
            repetition_penalty += 1
        last_text = text

    silence_ratio = 1 - (active_duration / duration) if duration > 0 else 1
    speech_density_score = max(0.0, 1 - silence_ratio)
    keyword_score = keyword_hits * 2
    sentence_density = sentence_count / duration if duration > 0 else 0
    repetition_score = -1 * repetition_penalty

    total = (
        speech_density_score * 4
        + keyword_score
        + sentence_density * 3
        + repetition_score
    )

    return {
        "score": total,
        "speech_density": speech_density_score,
        "keywords": keyword_hits,
        "sentence_density": sentence_density,
        "repetition_penalty": repetition_penalty,
    }


def select_highlight(segments: list[Segment], clip_length: int) -> dict:
    candidates = generate_candidates(segments, clip_length)
    if not candidates:
        return {"start": 0, "end": clip_length, "score": 0, "breakdown": {}}
    best = None
    for candidate in candidates:
        breakdown = score_candidate(candidate, segments)
        candidate_score = breakdown["score"]
        if best is None or candidate_score > best["score"]:
            best = {
                "start": candidate[0],
                "end": candidate[1],
                "score": candidate_score,
                "breakdown": breakdown,
            }
    return best
