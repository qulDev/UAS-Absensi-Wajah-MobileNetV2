$ErrorActionPreference = 'Stop'
foreach ($name in 'frontend-design', 'karpathy-guidelines') {
    $src = Join-Path $PSScriptRoot "skills/$name"
    $dst = Join-Path $PSScriptRoot ".agents/skills/$name"
    New-Item -ItemType Directory -Path $dst -Force | Out-Null
    foreach ($file in Get-ChildItem -LiteralPath $src -File) {
        $path = Join-Path $dst $file.Name
        if (Test-Path -LiteralPath $path) {
            if ((Get-FileHash $path).Hash -ne (Get-FileHash $file.FullName).Hash) {
                throw "Isi berbeda, file dipertahankan di $path"
            }
        } else {
            [IO.File]::Copy($file.FullName, $path, $false)
        }
    }
    Write-Output "Siap: $name"
}
