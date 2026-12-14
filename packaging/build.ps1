param([string]$Makensis="makensis.exe")
$ErrorActionPreference="Stop"
Set-Location "$PSScriptRoot\.."
function Assert-Success { if ($LASTEXITCODE) {throw "Build failed ($LASTEXITCODE)"} }
$stage="$PWD\tmp\build-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory -Path $stage -Force | Out-Null
$env:WIN_PACKAGE="1"
$env:API_ORIGIN="http://127.0.0.1:18080"
$env:NEXT_TELEMETRY_DISABLED="1"
if (!(Test-Path apps/web/node_modules)) {
    npm.cmd --prefix apps/web ci
    Assert-Success
}
npm.cmd --prefix apps/web run build
Assert-Success
uv export --project apps/api --no-dev --frozen --no-emit-project --output-file "$stage\requirements.txt" | Out-Null
Assert-Success
uv run --no-project --python 3.13 python packaging/runtime.py "$stage\python"
Assert-Success
uv pip install --target "$stage\python\packages" --python-version 3.13 --require-hashes -r "$stage\requirements.txt"
Assert-Success
uv run --no-project --python 3.13 python packaging/stage.py $stage
Assert-Success
$version=node -v
Invoke-WebRequest "https://raw.githubusercontent.com/nodejs/node/$version/LICENSE" -OutFile "$stage\NODE-LICENSE.txt"
& $Makensis -V2 -INPUTCHARSET UTF8 "-DSTAGE=$stage" packaging/ArchMentor.nsi
Assert-Success
Get-FileHash ArchMentor-AI-Setup.exe
