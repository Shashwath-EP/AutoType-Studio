# AutoType Studio User Guide

## Quick Start

1. Run `python main.py` (or `AutoTypeStudio.exe` after packaging).
2. Enter text manually, click **Paste Clipboard**, or click **Import File** (`.txt`, `.md`, `.docx`).
3. Choose a **Typing Mode**:
   - **Standard Typing**: Constant interval, predictable duration, no mistakes.
   - **Natural Typing**: Variable rhythm and punctuation/paragraph pauses, no mistakes.
   - **Human Simulation**: Full rhythm, bursts, thinking pauses, speed drift, and optional simulated mistakes with automatic corrections.
   - **Instant Insertion**: Clipboard paste (`Ctrl+V`) while preserving the prior clipboard content.
4. Select a **Typing Profile**, adjust **WPM** (10–200), and set **Start Countdown** (0–30 s).
5. Click **Start Typing (F6)** and switch to your target window before the countdown finishes.

## Default Global Shortcuts

- `F6`: Start or resume typing
- `F7`: Pause typing
- `F8`: Emergency stop
- `F9`: Show or hide the AutoType Studio window

## Known Limitations

- Applications with aggressive auto-indent, autocomplete, or autocorrect (e.g., some IDEs or word processors) may alter typed characters.
- Elevated (Administrator) target windows may ignore simulated input unless AutoType Studio is run with matching privileges.
- DOCX import extracts plain paragraph text only (rich formatting, tables, and embedded images are excluded).
