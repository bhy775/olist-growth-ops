# Deploy to Streamlit Community Cloud

The repository includes a 17 MB pre-aggregated DuckDB database at
`database/warehouse.duckdb`, so the public demo does not need Kaggle, dbt, a
database server, or API keys.

## One-time setup

1. Create a public GitHub repository named `olist-growth-ops`.
2. Push this folder to the repository.
3. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
4. Choose **New app**, select the repository, set the main file to `app.py`,
   and deploy.
5. Use Python 3.12 in advanced settings if the platform asks for a version.
6. Copy the public URL into the README and your resume.

No secrets are required. The app opens DuckDB in read-only mode.

## Suggested Git commands

```bash
git init
git add .
git commit -m "Build Olist growth and fulfillment analytics dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/olist-growth-ops.git
git push -u origin main
```

## Local verification

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

On Windows PowerShell, activate the environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

