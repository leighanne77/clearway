# DEPLOY.md — deployment (R-APP3/R-APP4)

## Local
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests/ -q && python -m golden.score     # gates before any deploy
streamlit run app.py                                     # http://localhost:8501
```

## Take-home URL: Streamlit Community Cloud
**Deployed:** https://h8jsylyxhwwdmmwjfg3lzl.streamlit.app/ — smoke-test with **Load sample batch**.

Python-native hosting, NOT Vercel — the backbone is Python/openpyxl and the UI is a
long-running Streamlit server, not JS serverless.

1. Push this repo to GitHub (public or private; `data/`, `stubs/`, `memory/`, `golden/`
   must be committed — they are runtime inputs; `.gitignore` keeps `.venv/ out/ runs/`
   and the author-facing prep docs local, none of which the app needs at runtime).
2. share.streamlit.io → New app → pick the repo/branch → main file `app.py`.
3. Advanced: Python 3.9+ (matches local); no secrets needed — the app makes NO network
   calls (R18: the deployed backbone runs live per upload, no API, no spend).
4. Smoke-test the URL: click **Load sample batch** → expect 59 → 14 → 45 → 6+45=51,
   14 decisions, 3 compliance items, validation PASS → download the workbook.
5. Generate the D1 result artifact from the DEPLOYED app (not locally): Load sample batch →
   download `macys_jackets_completed_template.xlsx` → ships with the submission.

## Memory persistence (R-APP4 — stated honestly)
Durable state = `memory/*.csv` + `golden/candidates.jsonl`. Streamlit Cloud's filesystem is
EPHEMERAL: repo-committed seed memory survives every redeploy; answers taught at runtime
live until the app restarts. Acceptable for the demo; the "fewer questions next week"
contract is proven by the run-twice test + committed seeds. If cross-restart persistence of
runtime teaching becomes a requirement, that is the volume upgrade below — do NOT bolt on a
database (scope guard).

## Persistence-correct upgrade (propose-only — describe, don't do)
Render / Railway / Fly with a mounted volume; point `memory/` + `golden/candidates.jsonl` +
`runs/` at the volume path. A config change at the System/World seam; zero pipeline code.
The demo URL stays as deployed.
