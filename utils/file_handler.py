"""File and clipboard import helpers for TXT, MD, and DOCX documents."""

from __future__ import annotations

from pathlib import Path

from utils.logger import get_logger

logger = get_logger(__name__)


def import_text_file(file_path: str | Path) -> str:
    """Import plain text from .txt, .md, or .docx files.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the extension is unsupported or DOCX parsing fails.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".markdown"}:
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return path.read_text(encoding="utf-8-sig", errors="replace")

    if suffix == ".docx":
        try:
            import docx  # type: ignore[import-untyped]
        except ImportError as exc:
            raise ImportError(
                "python-docx is required to import Word (.docx) files."
            ) from exc
        try:
            document = docx.Document(str(path))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
        except Exception as exc:
            raise ValueError(f"Failed to read DOCX file: {exc}") from exc

    raise ValueError(
        f"Unsupported file format '{suffix}'. Supported formats: .txt, .md, .docx"
    )


def get_clipboard_text() -> str:
    """Read text from the system clipboard via pyperclip."""
    try:
        import pyperclip  # type: ignore[import-untyped]

        return str(pyperclip.paste() or "")
    except Exception as exc:
        logger.warning("Clipboard read failed: %s", exc)
        return ""
