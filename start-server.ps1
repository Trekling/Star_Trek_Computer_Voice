$python = Join-Path $PSScriptRoot '.tts-environments\faster\Scripts\python.exe'
$server = Join-Path $PSScriptRoot 'start_server.py'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    [Console]::Error.WriteLine('❌ Faster Qwen Python-Umgebung nicht gefunden. Bitte zuerst setup_tts.py ausführen. 🔧')
    exit 1
}

Write-Host '🚀 Star-Trek-Computer Voice-Server startet ... 🖖'
& $python $server @args
exit $LASTEXITCODE
