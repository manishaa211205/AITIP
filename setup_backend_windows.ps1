Set-Location "$PSScriptRoot\backend"
if (!(Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path ".env")) { Copy-Item .env.example .env }
$env:PYTHONPATH="."
python scripts\init_db.py
Write-Host "Backend setup complete. Starting AITIP at http://127.0.0.1:8000/docs"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
