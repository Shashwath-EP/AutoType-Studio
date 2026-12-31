"""Text normalization, statistics, and Unicode compatibility inspection."""

from __future__ import annotations

import re
from dataclasses import dataclass

SENTENCE_END_RE = re.compile(r"[.!?]+(?:\s+|$)")
WORD_RE = re.compile(r"\S+")


@dataclass(frozen=True)
class TextStats:
    """Summary counts for a source text block."""

    characters: int
    words: int
    sentences: int
    paragraphs: int
    non_ascii_chars: int


class TextProcessor:
    """Prepares and analyzes input text while preserving formatting."""

    @staticmethod
    def normalize(text: str) -> str:
        """Normalize CRLF/CR line endings to LF without altering indentation or content."""
        if not text:
            return ""
        return text.replace("\r\n", "\n").replace("\r", "\n")

    @staticmethod
    def analyze(text: str) -> TextStats:
        """Compute character, word, sentence, paragraph, and non-ASCII counts."""
        normalized = TextProcessor.normalize(text)
        if not normalized:
            return TextStats(0, 0, 0, 0, 0)

        characters = len(normalized)
        words = len(WORD_RE.findall(normalized))
        paragraphs = sum(1 for block in normalized.split("\n") if block.strip())
        if paragraphs == 0 and normalized.strip():
            paragraphs = 1

        sentences = len(SENTENCE_END_RE.findall(normalized.strip()))
        if sentences == 0 and normalized.strip():
            sentences = 1

        non_ascii_chars = sum(1 for ch in normalized if ord(ch) > 127)
        return TextStats(
            characters=characters,
            words=words,
            sentences=sentences,
            paragraphs=paragraphs,
            non_ascii_chars=non_ascii_chars,
        )

    @staticmethod
    def find_unicode_characters(text: str) -> list[str]:
        """Return sorted unique characters that require Unicode SendInput handling."""
        return sorted({ch for ch in text if ord(ch) > 127 or ch == "\u00a0"})

    @staticmethod
    def find_control_characters(text: str) -> list[str]:
        """Return unsupported ASCII control characters (excluding newline and tab)."""
        return sorted(
            {
                ch
                for ch in text
                if ord(ch) < 32 and ch not in {"\n", "\t"}
            }
        )

    @staticmethod
    def estimate_duration_seconds(text: str, wpm: float) -> float:
        """Estimate standard typing duration in seconds based on 5 chars/word."""
        if not text or wpm <= 0:
            return 0.0
        char_delay = 60.0 / (max(10.0, min(200.0, wpm)) * 5.0)
        return len(text) * char_delay

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Format seconds as MM:SS or HH:MM:SS."""
        total = max(0, int(round(seconds)))
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
