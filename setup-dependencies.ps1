$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-SetupStep($program, [string[]]$parameters) {
    & $program @parameters
    if ($LASTEXITCODE -ne 0) { throw "$program failed with exit code $LASTEXITCODE" }
}
if (-not (py -0p | Select-String '3\.12\b')) {
    Invoke-SetupStep winget @('install','--id','Python.Python.3.12','--exact','--scope','user')
}
Invoke-SetupStep py @('-3.12','-m','venv','.venv312')
$python = '.\.venv312\Scripts\python.exe'
Invoke-SetupStep $python @('-m','pip','install','--find-links','.downloads','-r','requirements.lock')
Invoke-SetupStep $python @('-m','pip','check')
Invoke-SetupStep $python @('-c','import app.main, uvicorn, faiss, pymupdf')
Invoke-SetupStep npm.cmd @('--prefix','frontend','install','--no-save','--no-audit','--no-fund')
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (Get-Command ollama.exe -ErrorAction SilentlyContinue) { $ollama = 'ollama.exe' }
if (-not (Get-Command $ollama -ErrorAction SilentlyContinue)) {
    Invoke-SetupStep winget @('install','--id','Ollama.Ollama','--exact')
}
$env:OLLAMA_HOST = '127.0.0.1:11434'
try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' | Out-Null }
catch {
    Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden
    Start-Sleep -Seconds 5
}
Invoke-SetupStep $ollama @('pull','qwen2.5:3b')
Invoke-SetupStep $ollama @('pull','nomic-embed-text')
Invoke-SetupStep $ollama @('list')

