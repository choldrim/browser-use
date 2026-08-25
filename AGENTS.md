# AGENTS.md

## Cursor Cloud specific instructions

`browser-use` is an async Python (>=3.11) library that drives Chromium via Playwright/Patchright,
managed with `uv`. Standard commands already live in `bin/` (`setup.sh`, `lint.sh`, `test.sh`) and
`.github/workflows/` (`test.yaml`, `lint.yml`) — read those rather than re-deriving commands.

The startup/update script already runs `uv sync --dev --all-extras` and `uv run playwright install chromium`,
so a booted agent has the venv (`.venv`, Python 3.11) and the Chromium binary ready. Playwright system
libraries were installed once via `sudo uv run playwright install-deps chromium` and persist in the VM
image; that step is intentionally NOT in the update script (it needs sudo/apt and is not a per-boot refresh).

### Non-obvious gotchas

- **Playwright must stay `<1.53`.** `BrowserProfile` passes `devtools=` to `BrowserType.launch()`, a kwarg
  that playwright-python removed in 1.53. The repo ships no committed `uv.lock` (it is gitignored), so a bare
  `uv sync` otherwise resolves the newest playwright (1.62) and **every** `BrowserSession.start()` dies with
  `TypeError: BrowserType.launch() got an unexpected keyword argument 'devtools'`. This is pinned via
  `[tool.uv] constraint-dependencies` in `pyproject.toml` (which caps resolution only; it does not change the
  published `project.dependencies`). If that pyproject change is not merged, the browser will not launch —
  merge the setup PR so this stays fixed.
- **`uv run` auto-syncs.** Before running, `uv run` re-resolves the venv from `pyproject.toml`, so a manual
  `uv pip install <older-version>` is silently reverted on the next `uv run`. Pin versions through pyproject
  constraints, not ad-hoc `uv pip install`.
- **`pyright` currently crashes.** `uv run pyright` (1.1.411) aborts with an internal
  `RangeError: Maximum call stack size exceeded` while checking `browser_use/__init__.py`. `typeCheckingMode`
  is `off`, so this is upstream tooling flakiness, not a code error. The reliable lint gates are
  `uv run ruff check --no-fix --select PLE` and `uv run pre-commit run --all-files` (both pass).

### Testing / running

- Tests: `IN_DOCKER=True uv run pytest tests/ci` (or `bin/test.sh`). CI sets `IN_DOCKER=True` and runs headless.
  `tests/ci/*.py` drive a real headless Chromium against a local `pytest-httpserver`, so **no LLM API key is needed**.
- The LLM-driven `Agent` loop needs a provider key (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, ...) in `.env`;
  none is set in this environment. The core browser engine (`BrowserSession` + `Controller`) runs fully
  offline without a key — use it for browser-automation smoke tests.
