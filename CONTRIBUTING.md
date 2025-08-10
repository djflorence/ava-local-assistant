# Contributing to AVA 
 
Thanks for your interest! This project targets Windows 11 + Python 3.11. 
 
## Dev setup 
- Python 3.11 virtualenv: .\\.venv311\\Scripts\\Activate.ps1 
- Install deps: pip install -r requirements.txt 
- Run app: python -m streamlit run app_v3_7_streamlit_skills.py --server.port 8505 
 
## Pull requests 
- Create a feature branch from master. 
- Ensure: 
  - tools/audit.py passes 
  - tools/smoke_tests.py passes 
  - No secrets or large binaries committed; state/logs are ignored 
- Submit a PR and fill out the template. One approval required. 
 
## Coding standards 
- Python 3.11, type hints for non-trivial functions 
- Explicit names, minimal nesting, guard clauses 
- Keep edits focused; avoid unrelated reformatting 
 
## Reporting bugs 
- Use the Bug template; include exact steps and relevant logs under runtime/logs/* 
 
## Security 
- Do not include API keys in code or tests. Use env vars or repo secrets for CI.
