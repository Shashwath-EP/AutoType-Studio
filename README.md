# AutoType Studio

A modern, lightweight, **offline-only** Windows desktop application for human-like automatic typing. Built with Python, CustomTkinter, PyAutoGUI, Pynput, PyWin32, and Windows `SendInput` Unicode support.

Includes two ready-to-use interfaces:
- **AutoType Studio (`main.py`)** — Full dashboard with 4 typing modes, reusable profiles, live statistics, file imports (`.txt`, `.md`, `.docx`), dark/light theme, and advanced settings.
- **HumanType (`simple_typer.py` / `HumanType.exe`)** — Compact, always-on-top mini app designed for the fastest workflow: click where you want to type, then press `F6` or **Start Typing**.

---

## Features

- **4 Typing Modes:** Standard Typing, Natural Typing, Human Simulation, and Instant Insertion (clipboard-based with preservation).
- **Human-Like Engine:** Adjustable speed (10–200 WPM), variable keystroke intervals, word-level rhythm, punctuation/sentence/paragraph pauses, thinking pauses, typing bursts, gradual speed drift, and optional simulated mistakes with safe automatic backspace corrections.
- **Reusable Profiles:** Slow, Casual, Average, Fast, and Custom typist profiles with create/duplicate/delete support.
- **Global Hotkeys:**
  - `F6` — Start or resume typing
  - `F7` — Pause typing
  - `F8` — Emergency stop
  - `F9` — Show or hide the AutoType Studio window
- **Target-Window Protection:** Auto-pause on unexpected focus change and emergency stop if the target window closes.
- **File Import:** `.txt`, `.md`, and `.docx` import plus clipboard paste.
- **Offline & Private:** No APIs, cloud services, or telemetry. Session history (SQLite) is disabled by default and never stores typed text.

---

## Project Structure

```text
AutoType-Studio/
├── main.py                # Full AutoType Studio dashboard
├── simple_typer.py        # Compact always-on-top HumanType app
├── core/                  # Typing engine, rhythm, pauses, mistakes, corrections, window guard
├── ui/                    # CustomTkinter main window, dialogs, statistics, theme
├── utils/                 # Config manager, file handler, hotkeys, validators, logger
├── config/                # Default settings & built-in typing profiles
├── tests/                 # Automated pytest suite (mocked keyboard, deterministic seeds)
├── docs/                  # Architecture, user guide, development plan
├── build.spec             # PyInstaller spec for AutoType Studio
├── HumanType.spec         # PyInstaller spec for HumanType.exe
├── requirements.txt
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Installation

```powershell
git clone https://github.com/Shashwath-EP/AutoType-Studio.git
cd AutoType-Studio
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### Full Dashboard (AutoType Studio)
```powershell
python main.py
```

### Compact Mini App (HumanType)
```powershell
python simple_typer.py
```

## Running Tests

```powershell
python -m pytest -v
```

All unit tests mock keyboard input and use deterministic random seeds so they never type into your active window.

## Building Standalone Executables

### HumanType (Single-file EXE)
```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name HumanType --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 simple_typer.py
```
Output: `dist/HumanType.exe`

### AutoType Studio
```powershell
python -m PyInstaller build.spec
```
Output: `dist/AutoTypeStudio/AutoTypeStudio.exe`

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [User Guide](docs/user_guide.md)
- [Development Plan & Status](docs/development_plan.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## Disclaimer

This tool is intended for personal productivity, typing demonstrations, accessibility, and authorized application testing. Do not use it to violate platform terms of service or bypass automated-input restrictions.

## License

Released under the [MIT License](LICENSE).
