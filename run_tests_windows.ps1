Set-Location "$PSScriptRoot\backend"
& .\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
pytest -q
