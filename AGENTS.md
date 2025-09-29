# Repository Guidelines

## Project Structure & Module Organization
The repository is intentionally lean. Add application logic beneath <code>src/apiary_funding/</code>, grouping domain services, data-access helpers, and shared models into focused modules. Place reusable utilities in <code>src/apiary_funding/common/</code>. Keep exploratory analysis, briefs, and diagrams in <code>docs/research/</code>, and store datasets in <code>data/raw/</code> with derived artefacts in <code>data/processed/</code>. Automated tests live in <code>tests/</code> and should mirror the package layout so maintainers can trace coverage quickly.

## Build, Test, and Development Commands
- <code>python -m venv .venv</code> — create an isolated environment for dependencies.
- <code>. .venv/bin/activate</code> (or <code>.venv\Scripts\activate</code> on Windows) — activate the environment.
- <code>pip install -r requirements.txt</code> — sync runtime and tooling packages.
- <code>pytest</code> — run the full suite locally.
- <code>pytest --cov=src/apiary_funding</code> — capture coverage for critical funding logic.
- <code>ruff check src tests</code> — lint the codebase once configuration is committed.
- <code>pre-commit run --all-files</code> — execute formatting and static analysis hooks before opening a PR.

## Coding Style & Naming Conventions
Follow PEP 8 with four-space indentation, descriptive snake_case for functions and variables, PascalCase for classes, and UPPER_CASE for constants. Prefer module files under 300 lines and keep responsibilities narrow. Document complex flows with concise docstrings and type-annotate public interfaces. Store secrets or local overrides in <code>.env</code> files excluded via <code>.gitignore</code>.

## Testing Guidelines
Use pytest fixtures in <code>tests/conftest.py</code> for shared setup. Name test modules <code>test_<feature>.py</code> and focus assertions on business outcomes instead of implementation details. Target at least 85% statement coverage on funding scenarios and add regression tests whenever you fix a defect. Ship new features and their tests in the same pull request.

## Commit & Pull Request Guidelines
Write imperative commit subjects under 72 characters (e.g., "Add grant disbursement validation"). Bundle related edits together and squash noisy work-in-progress commits before pushing. Every pull request should summarize the change, list validation steps, and link to any tracking issues. Attach screenshots or CLI output when user-visible behaviour changes, ensure CI is green, and request at least one peer review before merging.

## Security & Configuration Tips
Never commit credentials, API tokens, or proprietary datasets. Document required configuration keys in <code>docs/research/environment.md</code> and share secrets through secure channels. Review dependency updates for known CVEs and rotate temporary keys immediately after use.
