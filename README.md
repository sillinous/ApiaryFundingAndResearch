# ApiaryFundingAndResearch

This repository now contains a structured SQLite database that captures the key
findings from the Perplexity answer shared at
`https://www.perplexity.ai/search/what-are-the-most-challenging-UXPyyKvHS8iFHGI.ph49cA`.

## Contents

* `perplexity.md` - Markdown export of the public Perplexity page, used as the
  data source.
* `scripts/build_database.py` - Parser that extracts questions, thematic
  sections, summary table entries, and limiting factors from the markdown export
  and materializes them into a SQLite database.
* `data/bee_research_insights.sqlite` - Generated database containing the
  structured records (questions, challenge sections, summary table items,
  limiting factors, and unique source links).

### Database schema overview

The SQLite file normalizes shared references so each entity links to its cited
sources through join tables. The core tables are:

| Table | Purpose |
| --- | --- |
| `sources` | Deduplicated list of every citation extracted from the markdown. |
| `questions` | High-level question text and narrative summary for each Perplexity answer. |
| `question_sources` | Mapping between questions and the sources cited in their summaries. |
| `challenge_sections` | Narrative sections under the "bee research challenges" answer. |
| `section_sources` | Source links for each challenge section. |
| `challenge_summary` | Rows from the summary table in the first answer. |
| `summary_sources` | Cited sources for each summary table row. |
| `limiting_factors` | Key and additional limiting factors from the second answer. |
| `limiting_factor_sources` | Source links supporting each limiting factor. |

## Regenerating the database

The database is reproducible from the markdown export. Re-run the build script
whenever the source file is updated:

```bash
python scripts/build_database.py
```

Pass `--source` or `--database` to regenerate the dataset from alternative input
files or to write the SQLite output to a different location. Add
`--export-json path/to/output.json` if you would like a human-readable JSON
snapshot of the parsed content alongside the SQLite database. The command
overwrites `data/bee_research_insights.sqlite` with a freshly parsed version of
the dataset.

## Publishing this repository to GitHub

This project was bootstrapped locally and does not ship with a configured Git
remote. To upload the history to GitHub, create an empty repository in your
GitHub account and then connect and push from this directory:

```bash
# Replace <your-username> and <repo-name> with your GitHub details.
git remote add origin git@github.com:<your-username>/<repo-name>.git
git branch -M main  # optional: rename the default branch to main
git push -u origin main
```

If you prefer using HTTPS instead of SSH keys, substitute the remote URL with
`https://github.com/<your-username>/<repo-name>.git`. After pushing, subsequent
commits can be published with `git push`.


## Application & Deployment

### Local API
1. Create a virtual environment and install requirements:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Launch the service:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Navigate to `http://localhost:8000/docs` for interactive OpenAPI docs.

### Docker Compose
```bash
docker compose up --build
```
This starts the API and the background agent container. Findings are written to `scout_*` tables and surfaced via `/api/v1/findings`.

### Agentic Scouts
- Configure feeds in `config/scout_feeds.yaml`.
- Trigger a manual run:
  ```bash
  python -m agents.cli --run perplexity-markdown
  ```
- Continuously monitor (e.g., in production):
  ```bash
  python -m agents.cli --loop
  ```
