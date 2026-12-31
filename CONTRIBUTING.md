# Contributing to AutoType Studio

Thank you for your interest in improving AutoType Studio!

## Development Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Running Tests

Always run the automated test suite before opening a pull request:

```powershell
python -m pytest -v
```

All unit tests must mock keyboard input so they never type into active desktop applications.

## Pull Request Guidelines

1. Follow PEP 8 style and keep type annotations on new public functions.
2. Keep typing engine changes covered by deterministic tests in `tests/`.
3. Do not commit generated artifacts (`dist/`, `build/`, `*.db`, `*.log`, or `.venv/`).
4. Update documentation in `docs/` or `README.md` if user-facing behavior changes.
