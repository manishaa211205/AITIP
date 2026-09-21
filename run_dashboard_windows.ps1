Set-Location "$PSScriptRoot"
& .\backend\.venv\Scripts\Activate.ps1
pip install -r dashboard\requirements.txt
Set-Location dashboard
streamlit run app.py
