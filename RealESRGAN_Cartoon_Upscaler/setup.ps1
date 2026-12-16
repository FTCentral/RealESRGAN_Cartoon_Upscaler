$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Windows PowerShell 5.1 may otherwise negotiate an obsolete TLS version.
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$AppDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$EngineDir = Join-Path $AppDir 'engine'
$Exe = Join-Path $EngineDir 'realesrgan-ncnn-vulkan.exe'
$Zip = Join-Path $AppDir 'realesrgan-portable.zip'
$Stage = Join-Path $AppDir '_engine_extract'
$Vendor = Join-Path $AppDir '_vendor'
$Url = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip'

Write-Host 'Checking Python, FFmpeg and FFprobe...' -ForegroundColor Cyan
py -3 -c "import tkinter; print('Python/Tkinter OK')"
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source
$ffprobe = (Get-Command ffprobe -ErrorAction Stop).Source
Write-Host "FFmpeg:  $ffmpeg"
Write-Host "FFprobe: $ffprobe"

function Test-ModelFiles {
    $modelDir = Join-Path $EngineDir 'models'
    foreach ($scale in 'x2', 'x4') {
        foreach ($ext in 'param', 'bin') {
            if (-not (Test-Path (Join-Path $modelDir "realesr-animevideov3-$scale.$ext"))) { return $false }
        }
    }
    return $true
}

if (-not (Test-Path $Exe) -or -not (Test-ModelFiles)) {
    Write-Host 'Downloading/verifying official Real-ESRGAN portable Windows package...' -ForegroundColor Cyan
    if (Test-Path $Zip) { Remove-Item $Zip -Force }
    try {
        Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
    } catch {
        throw "Could not download the official Real-ESRGAN archive. Check internet access/GitHub availability. Details: $($_.Exception.Message)"
    }
    if (-not (Test-Path $Zip) -or (Get-Item $Zip).Length -lt 1000000) {
        throw 'The downloaded portable archive is missing or unexpectedly small.'
    }

    if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Expand-Archive -LiteralPath $Zip -DestinationPath $Stage -Force

    $found = Get-ChildItem -LiteralPath $Stage -Filter 'realesrgan-ncnn-vulkan.exe' -File -Recurse | Select-Object -First 1
    if (-not $found) { throw 'The downloaded archive did not contain realesrgan-ncnn-vulkan.exe.' }

    if (Test-Path $EngineDir) { Remove-Item $EngineDir -Recurse -Force }
    New-Item -ItemType Directory -Path $EngineDir | Out-Null
    # Keep every DLL and the models directory beside the executable.
    Copy-Item -Path (Join-Path $found.Directory.FullName '*') -Destination $EngineDir -Recurse -Force
    Remove-Item $Stage -Recurse -Force
    Remove-Item $Zip -Force -ErrorAction SilentlyContinue
}

if (-not (Test-Path $Exe)) { throw "Engine executable not found at $Exe" }
$ModelDir = Join-Path $EngineDir 'models'
if (-not (Test-Path $ModelDir)) { throw "Portable engine's models folder is missing: $ModelDir" }
foreach ($scale in 'x2', 'x4') {
    foreach ($ext in 'param', 'bin') {
        $modelFile = Join-Path $ModelDir "realesr-animevideov3-$scale.$ext"
        if (-not (Test-Path $modelFile)) {
            throw "AnimeVideo-v3 $scale model file is missing: $modelFile. Re-run INSTALL.bat to download a fresh portable package."
        }
    }
}

# Optional drag-and-drop support, installed locally into _vendor (does not modify system Python).
if (-not (Test-Path (Join-Path $Vendor 'tkinterdnd2'))) {
    Write-Host 'Installing drag-and-drop support (tkinterdnd2)...' -ForegroundColor Cyan
    $pipLog = Join-Path $AppDir 'vendor_install.log'
    Remove-Item $pipLog -Force -ErrorAction SilentlyContinue
    $oldPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & py -3 -m pip install --disable-pip-version-check --no-input --quiet --target $Vendor tkinterdnd2 *> $pipLog
    $pipCode = $LASTEXITCODE
    $ErrorActionPreference = $oldPref
    if ($pipCode -eq 0 -and (Test-Path (Join-Path $Vendor 'tkinterdnd2'))) {
        Remove-Item $pipLog -Force -ErrorAction SilentlyContinue
        Write-Host 'Drag-and-drop support installed.' -ForegroundColor Green
    } else {
        Write-Host 'Warning: drag-and-drop support (tkinterdnd2) could not be installed.' -ForegroundColor Yellow
        Write-Host 'The app still works: use the "Add Videos..." button instead. Details: vendor_install.log'
    }
} else {
    Write-Host 'Drag-and-drop support already present.' -ForegroundColor Green
}

Write-Host 'Testing Real-ESRGAN engine...' -ForegroundColor Cyan
# Windows PowerShell 5.1 can treat a native executable's stderr output as a
# terminating NativeCommandError when ErrorActionPreference is Stop. The
# NCNN executable prints its usage banner to stderr for -h, so capture both
# streams through Start-Process instead of invoking it with 2>&1.
$TestOut = Join-Path $AppDir 'engine_test_stdout.txt'
$TestErr = Join-Path $AppDir 'engine_test_stderr.txt'
Remove-Item $TestOut, $TestErr -Force -ErrorAction SilentlyContinue
$testProcess = Start-Process -FilePath $Exe -ArgumentList '-h' -PassThru -Wait -NoNewWindow `
    -RedirectStandardOutput $TestOut -RedirectStandardError $TestErr
$helpOutput = @()
if (Test-Path $TestOut) { $helpOutput += Get-Content -LiteralPath $TestOut -ErrorAction SilentlyContinue }
if (Test-Path $TestErr) { $helpOutput += Get-Content -LiteralPath $TestErr -ErrorAction SilentlyContinue }
$helpText = $helpOutput -join "`n"
Remove-Item $TestOut, $TestErr -Force -ErrorAction SilentlyContinue
if ($helpText -notmatch 'Usage:| -i infile|realesrgan-ncnn-vulkan') {
    throw "Real-ESRGAN executable launched but did not return its expected usage text. Exit code: $($testProcess.ExitCode)."
}
Write-Host 'Engine launch test passed.' -ForegroundColor Green
Write-Host 'Installation checks passed.' -ForegroundColor Green
Write-Host "Engine: $Exe"
Write-Host 'Models: realesr-animevideov3 (2x and 4x)'
