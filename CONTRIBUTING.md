# Contributing to HandTrack

Thanks for your interest in improving HandTrack. This guide covers the development
setup, the standards we expect, and how to get a change merged.

By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- Report bugs with the issue templates.
- Propose features or improvements through a feature request.
- Improve documentation, tests, or code through a pull request.
- Triage issues by reproducing reports and adding details.

Please report security vulnerabilities privately as described in
[SECURITY.md](SECURITY.md), not in public issues.

## Development setup

Requirements: Git, Python 3.10–3.12, and (for manual verification) a webcam with a
desktop session. Automated tests do not need a webcam or the runtime dependencies.

```bash
git clone https://github.com/kolusukarthik94-source/handtracking.git
cd handtracking

python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install the development dependencies and the package in editable mode:

```bash
python -m pip install -c constraints.txt -r requirements-dev.txt
python -m pip install -e . --no-deps
```

`constraints.txt` pins the tested direct dependency and tool versions used by CI for
Python 3.10–3.12, while `pyproject.toml` keeps permissive ranges for library users.
Refresh the constraints after verifying upgraded versions in CI.

Install the runtime dependencies only if you need to run the camera application:

```bash
python -m pip install -c constraints.txt -r requirements.txt
```

## Running the checks

Run the same checks as CI before opening a pull request:

```bash
python -m pytest -m "not integration"
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m compileall -q handtracking
```

CI runs the unit tests on Python 3.10, 3.11, and 3.12, enforces an 85% coverage gate on
the core logic modules (`cli`, `config`, `gestures`, `landmarks`, `model`, `session`),
lints, format-checks and type-checks the code, builds the package, and runs the runtime
integration tests separately.

If you touch runtime code (`tracker.py`, `render.py`, `recording.py`, `app.py`), also run
the integration tests after installing the runtime dependencies and downloading the model:

```bash
pip install -c constraints.txt -r requirements.txt
python -m handtracking --download-model
python -m pytest tests/integration -m integration
```

Performance-sensitive changes should include before/after numbers from the scripts in
`benchmarks/` (see [docs/benchmarks.md](docs/benchmarks.md)) run on the same machine and
settings, with hardware and package versions recorded.

You can run the same quick checks automatically before each commit:

```bash
pip install -c constraints.txt pre-commit
pre-commit install
``` All three must pass.

## Coding standards

- Keep the camera-free core importable without MediaPipe or OpenCV. Tests under
  `tests/` must run without runtime dependencies or hardware.
- Add type annotations to new functions and methods. The code targets Python 3.10+ and
  uses `from __future__ import annotations`.
- Write docstrings for public modules, classes, and functions.
- Follow the Ruff configuration in `pyproject.toml` (line length 100, rules
  `E`, `F`, `I`, `UP`, `B`, `SIM`) and run `ruff format` on files you change.
- Keep `mypy` clean; the package is checked with `disallow_untyped_defs`.
- Prefer small, focused functions and composition over inheritance.
- Do not add runtime dependencies without discussing the need in an issue first.
- Never commit downloaded models (`models/`), recordings (`captures/`), environments,
  datasets, or secrets.

## Tests

Every behaviour change needs a test. The current suite covers landmark geometry,
gesture classification, temporal smoothing, session statistics, configuration
validation, and model handling.

- Bug fixes: add a regression test that fails before the fix and passes after it.
- New gestures or rules: add tests for the positive case and nearby ambiguous poses.
- Model or download changes: test failures without touching the network (mock or use
  temporary files).

### Manual verification

Changes that touch `app.py`, `render.py`, `recording.py`, or `tracker.py` cannot be fully
covered by unit tests. If you can, verify manually and describe what you did in the pull
request:

- The camera preview opens and closes cleanly with `Q` / `Esc`.
- All seven gestures are recognized and the HUD updates.
- `S` writes a screenshot and `R` starts and stops a recording.
- Mirror (`M`) and help (`H`) toggles still work.

## Branch and commit workflow

1. Open or find an issue describing the change.
2. Create a branch from `main`:

   ```bash
   git checkout -b fix/short-description
   ```

   Use a prefix that matches the change: `feat/`, `fix/`, `docs/`, `test/`, `ci/`, or
   `refactor/`.

3. Make small, focused commits. HandTrack follows
   [Conventional Commits](https://www.conventionalcommits.org/): `type: summary`, for
   example `fix: reject truncated model downloads`.
4. Rebase on `main` if it has moved on.
5. Open a pull request and fill in every section of the template.

## Pull request expectations

The pull request template asks for:

- **What changed and why** — link the issue if one exists.
- **How it was tested** — the commands you ran and the result.
- **Breaking changes** — describe them explicitly, or state that there are none.
- **Scope** — keep one logical change per pull request.

A maintainer reviews every pull request on correctness, scope, tests, documentation,
security implications, and fit with the [roadmap](ROADMAP.md). Passing CI is necessary
but not sufficient for a merge.

## Releases

Only maintainers merge to `main` and tag releases. Versions follow
[semantic versioning](https://semver.org/); notable changes are recorded in
[CHANGELOG.md](CHANGELOG.md).

## Questions

See [SUPPORT.md](SUPPORT.md) for where to ask questions.
