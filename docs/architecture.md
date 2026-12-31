# AutoType Studio Architecture

## Overview

AutoType Studio separates UI rendering, background session orchestration, keyboard simulation, and human-like timing into modular packages:

- `core/`: Typing engines, timing/rhythm/pause/mistake/correction models, text processing, state machine, window manager, session worker, and Windows `SendInput` Unicode input.
- `ui/`: CustomTkinter main window, statistics panel, profile manager dialog, advanced settings modal, reusable widgets, and theme tokens.
- `utils/`: JSON config & optional SQLite history, file/clipboard import, global hotkey listener, validators, and privacy-safe logger.
- `config/`: Default application settings (`defaults.json`) and built-in typing profiles (`profiles.json`).
- `tests/`: Automated unit tests using mocked keyboard backends and deterministic random seeds.

## Threading & Safety

- All typing runs inside a single daemon worker thread owned by `SessionManager`.
- All UI updates flow through a `queue.Queue` polled by `MainWindow.after(60, ...)`.
- Every sleep uses `threading.Event.wait()` in 20 ms slices so `F8` emergency stop responds in well under 200 ms.
- `CorrectionHandler` tracks `session_chars_typed` to guarantee backspaces never delete text that existed before the session started.
