param([switch]$SkipTraining, [switch]$IncludeTraining, [switch]$VerifyKeras)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$failed = @()
function Step($name, [scriptblock]$action) {
    Write-Host "== $name =="
    try {
        & $action
        if ($LASTEXITCODE -ne 0) { throw "Exit code $LASTEXITCODE" }
    } catch {
        $script:failed += $name
        Write-Warning "$name - $_"
    }
}
if (!(Test-Path $python)) {
    $base = Join-Path $HOME '.pyenv/pyenv-win/versions/3.12.10/python.exe'
    if (Test-Path $base) { & $base -m venv .venv } else { py -3.12 -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 diperlukan' }
}
if ($VerifyKeras) {
    $runtime = Join-Path $PSScriptRoot '.venv/keras-dl/Scripts/python.exe'
    if (!(Test-Path $runtime)) {
        & $python -m venv .venv/keras-dl
        if ($LASTEXITCODE -ne 0) { throw 'Gagal membuat environment Keras.' }
    }
    & $runtime -m pip install --only-binary=:all: -r backend/requirements-keras.txt
    if ($LASTEXITCODE -ne 0) { throw 'Instalasi runtime Keras gagal. Inferensi tidak dijalankan.' }
    & $runtime -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependensi Keras tidak konsisten.' }
    & $runtime -B -m backend.app.dl_inference
    if ($LASTEXITCODE -ne 0) { throw 'Verifikasi DL R1 gagal.' }
    return
}
if (!(Test-Path .env)) {
    & $python -c "import secrets; open('.env','x').write('POSTGRES_PASSWORD='+secrets.token_hex(32)+'\n')"
    if ($LASTEXITCODE -ne 0) { throw 'Gagal membuat .env' }
}
Step 'Backend' { & $python -m pip install -r backend/requirements.txt -r backend/requirements-test.txt }
Step 'Tes API' { & $python -m unittest discover -s backend/tests }
Push-Location frontend
try {
    Step 'Frontend' { if (Test-Path bun.lock) { bun install --frozen-lockfile } else { bun install } }
    Step 'TypeScript' { bun run typecheck }
    Step 'Build' { bun run build }
} finally { Pop-Location }
if ($IncludeTraining -and !$SkipTraining) {
    Step 'PyTorch CUDA' { & $python -m pip install 'torch>=2.9,<3' 'torchvision>=0.24,<1' --index-url https://download.pytorch.org/whl/cu128 }
    if ($failed -notcontains 'PyTorch CUDA') {
        Step 'Training' { & $python -m pip install -r machine-learning/requirements.txt }
        Step 'GPU' { & $python machine-learning/check_gpu.py }
    }
}
Step 'Python' { & $python -m pip check }
Step 'Compose lokal' { docker compose --env-file .env -f compose.yaml config -q }
if ($failed.Count) { throw ("Tahap gagal: " + ($failed -join ', ')) }
