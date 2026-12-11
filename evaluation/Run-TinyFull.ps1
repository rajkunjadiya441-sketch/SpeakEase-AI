$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
& "$projectRoot\backend\.venv\Scripts\python.exe" -B "$projectRoot\evaluation\scripts\asr_full.py" --model tiny
<<<<<<< HEAD
exit $LASTEXITCODE
=======
exit $LASTEXITCODE
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
