# Tes PostgreSQL terisolasi. Jangan gunakan Compose atau volume aplikasi.
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Environment Python proyek belum tersedia.'
}

docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Docker Engine belum dapat diakses dari sesi ini.'
}

$name = 'uas-pg-test-' + [guid]::NewGuid().ToString('N')
$password = [guid]::NewGuid().ToString('N')
$previousPassword = $env:POSTGRES_PASSWORD
$previousDsn = $env:REGISTRATION_TEST_DSN
$started = $false
try {
    $env:POSTGRES_PASSWORD = $password
    docker run --rm -d --name $name --publish '127.0.0.1::5432' --env POSTGRES_PASSWORD --env POSTGRES_USER=uas_test --env POSTGRES_DB=uas_test --tmpfs /var/lib/postgresql/data postgres:17-alpine | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Gagal membuat container PostgreSQL uji.' }
    $started = $true

    $address = docker port $name 5432/tcp
    $match = [regex]::Match([string]$address, '^127\.0\.0\.1:(\d+)$')
    if ($LASTEXITCODE -ne 0 -or -not $match.Success) {
        throw 'Port loopback PostgreSQL uji tidak ditemukan.'
    }
    $port = $match.Groups[1].Value
    $ready = $false
    for ($i = 0; $i -lt 45; $i++) {
        docker exec $name pg_isready -h 127.0.0.1 -U uas_test -d uas_test | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $ready = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'PostgreSQL uji belum siap.' }

    $env:REGISTRATION_TEST_DSN = "postgresql://uas_test:${password}@127.0.0.1:${port}/uas_test"
    Push-Location $PSScriptRoot
    try {
        & $python -B -m unittest discover -s backend/tests
        if ($LASTEXITCODE -ne 0) { throw 'Tes backend gagal.' }
    } finally {
        Pop-Location
    }
} finally {
    $env:POSTGRES_PASSWORD = $previousPassword
    $env:REGISTRATION_TEST_DSN = $previousDsn
    if ($started) {
        docker stop $name | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Warning "Gagal menghentikan container uji $name." }
    }
}
