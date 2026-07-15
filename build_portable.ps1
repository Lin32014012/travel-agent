$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$venvPython = Join-Path $root "venv\Scripts\python.exe"
$python = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }
$releaseRoot = Join-Path $root "release"
$productRoot = Join-Path $releaseRoot "TravelAssistant"
$envTemplate = Join-Path $root ".env.example"

Set-Location -LiteralPath $root
New-Item -ItemType Directory -Path (Join-Path $root "build") -Force | Out-Null

& $python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $python -m pip install -r requirements-build.txt
}

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name "TravelAssistant" `
    --distpath $releaseRoot `
    --workpath (Join-Path $root "build\portable") `
    --specpath (Join-Path $root "build") `
    --add-data "$envTemplate;." `
    --collect-all uvicorn `
    --collect-all langchain `
    --collect-all langchain_core `
    --collect-all langchain_openai `
    --collect-all tavily `
    portable_main.py

if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }

Copy-Item -LiteralPath $envTemplate -Destination (Join-Path $productRoot ".env.example") -Force
Copy-Item -LiteralPath (Join-Path $root "docs\portable-readme.txt") -Destination (Join-Path $productRoot "README.txt") -Force
New-Item -ItemType Directory -Path (Join-Path $productRoot "data") -Force | Out-Null

Write-Host ""
Write-Host "Portable build completed: $productRoot" -ForegroundColor Green
Write-Host "Copy the entire folder, not only the EXE."
