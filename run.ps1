$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
& ./.venv/Scripts/python.exe -c "from scripts.bootstrap_local import start_server; start_server()"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& ./.venv/Scripts/python.exe -m streamlit run app.py --server.port 8501
