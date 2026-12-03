$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (Test-Path -LiteralPath runtime/model_process.json) {
    $taskModelPid = (Get-Content -LiteralPath runtime/model_process.json -Raw | ConvertFrom-Json).pid
    $taskModelProcess = Get-Process -Id $taskModelPid -ErrorAction SilentlyContinue
    if ($taskModelProcess -and $taskModelProcess.ProcessName -eq 'llama-server' -and $taskModelProcess.Path.StartsWith((Join-Path $PSScriptRoot '.cache\llama'), [System.StringComparison]::OrdinalIgnoreCase)) {
        Stop-Process -Id $taskModelPid
    }
}
