param(
    [string]$BuildDirectory = 'D:\Git\Mister\build\TerraCresta-hiscore-release',
    [string]$QuartusRoot = $env:QUARTUS_ROOTDIR,
    [switch]$ValidateOnly,
    [switch]$NoPause
)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
$sourceDirectory = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'hash-archivo.ps1')
$failed = $false
try {
    foreach ($test in @('test-fase-z80.py', 'test-pipelines.py', 'test-residual.py', 'test-cobertura-audio.py')) {
        python (Join-Path $PSScriptRoot $test)
        if ($LASTEXITCODE -ne 0) { throw "Ha fallado $test." }
    }
    if ($ValidateOnly) {
        Write-Host 'Modelos y cobertura Tcl correctos. No se ha compilado.'
        return
    }
    if (-not $QuartusRoot) {
        $QuartusRoot = [System.IO.Path]::GetFullPath((Join-Path $sourceDirectory '..\..\tools\quartus-19.1\quartus'))
    }
    if (-not (Test-Path -LiteralPath "$QuartusRoot\bin64\quartus_sh.exe")) {
        throw 'No se encuentra Quartus. Especifica -QuartusRoot o QUARTUS_ROOTDIR.'
    }
    $buildDirectory = [System.IO.Path]::GetFullPath($BuildDirectory)
    if ($buildDirectory.StartsWith($sourceDirectory.TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase) -or $buildDirectory -eq $sourceDirectory) {
        throw 'La carpeta de compilación debe estar fuera de las fuentes.'
    }
    $env:QUARTUS_ROOTDIR = $QuartusRoot
    $env:PATH = "$QuartusRoot\bin64;$env:PATH"
    Write-Host 'Preparando fuentes fuera de Dropbox para evitar bloqueos de la base de datos.'
    & robocopy.exe $sourceDirectory $buildDirectory /E /XD .git db incremental_db output_files .validation /XF .git '*.rpt' '*.summary' '*.smsg' '*.jdi' '*.qws' /NFL /NDL /NJH /NJS /NP
    if ($LASTEXITCODE -ge 8) { throw "No se pudieron preparar las fuentes: robocopy $LASTEXITCODE." }
    Set-Location -LiteralPath $buildDirectory
    Write-Host 'Compilando Terra Cresta con Hiscore y comprobando todos los márgenes publicados...'
    & "$env:QUARTUS_ROOTDIR\bin64\quartus_sh.exe" --flow compile terracresta 2>&1 |
        Tee-Object -FilePath "$buildDirectory\terracresta-compile.log"
    if ($LASTEXITCODE -ne 0) { throw "Quartus ha terminado con código $LASTEXITCODE." }
    $summary = [System.IO.File]::ReadAllText("$buildDirectory\output_files\terracresta.sta.summary")
    $margins = [regex]::Matches($summary, '(?m)^Slack\s*:\s*(-?\d+(?:\.\d+)?)')
    if ($margins.Count -eq 0) { throw 'No se han encontrado márgenes temporales.' }
    $negative = @($margins | Where-Object {
        [double]::Parse($_.Groups[1].Value, [System.Globalization.CultureInfo]::InvariantCulture) -lt 0
    })
    Write-Host $summary
    $auditDirectory = Join-Path $buildDirectory 'auditoria'
    New-Item -ItemType Directory -Force -Path $auditDirectory | Out-Null
    & "$QuartusRoot\bin64\quartus_sta.exe" -t "$PSScriptRoot\auditar-rutas-negativas.tcl" "$buildDirectory\terracresta" $auditDirectory 2>&1 |
        Tee-Object -FilePath "$auditDirectory\auditoria.log"
    if ($LASTEXITCODE -ne 0) { throw 'Ha fallado la auditoría temporal.' }
    python "$PSScriptRoot\resumir-auditoria.py" $auditDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Ha fallado el resumen de auditoría.' }
    python "$PSScriptRoot\verificar-auditoria.py" (Join-Path $auditDirectory 'resumen.json')
    if ($LASTEXITCODE -ne 0) { throw 'La auditoría encuentra destinos negativos. No se actualiza el RBF publicado.' }
    if ($negative.Count) { throw "Quedan $($negative.Count) márgenes negativos. No se actualiza el RBF publicado." }
    $log = [System.IO.File]::ReadAllText("$buildDirectory\terracresta-compile.log")
    if ($log -match 'Node:.*clk_(4M|6M|8M|16M).*without an associated clock assignment') {
        throw 'Faltan restricciones de un reloj funcional.'
    }
    $files = @(Get-ChildItem -LiteralPath "$buildDirectory\output_files" -Filter '*.rbf')
    if ($files.Count -ne 1) { throw 'No hay un único RBF identificable.' }
    $destination = Join-Path $sourceDirectory 'releases\TerraCresta_Hiscore.rbf'
    Copy-Item -LiteralPath $files[0].FullName -Destination $destination -Force
    $digest = Get-ArchivoSha256 -LiteralPath $destination
    [System.IO.File]::WriteAllText(($destination -replace '\.rbf$', '.sha256'), "$digest  TerraCresta_Hiscore.rbf`n", $utf8)
    Write-Host "COMPLETADO: releases\TerraCresta_Hiscore.rbf; SHA-256 $digest. Pendiente de prueba física."
} catch {
    $failed = $true
    Write-Host "ERROR: $_"
}
if (-not $NoPause) { Read-Host 'Pulsa Intro para cerrar' }
if ($failed) { exit 1 }
