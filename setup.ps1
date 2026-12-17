$ErrorActionPreference = "Stop"

Write-Host "=== Cai dat Dung Playlist / Nhac don (dung-video-playlist v1.2.0) ===" -ForegroundColor Cyan

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = @($machine, $user) -join ";"
}

$winget = Get-Command winget -ErrorAction SilentlyContinue

# 1. Kiem tra / tu dong cai Python & FFmpeg
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    if ($winget) {
        Write-Host "Chua co Python -> dang cai Python 3.12 qua winget..." -ForegroundColor Yellow
        winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
        Refresh-Path
        $py = Get-Command python -ErrorAction SilentlyContinue
    }
    if (-not $py) {
        throw "Khong tim thay 'python'. Hay cai Python 3.11+ tu https://www.python.org/downloads/ (tick Add to PATH) roi chay lai."
    }
}

$ff = Get-Command ffmpeg -ErrorAction SilentlyContinue
if (-not $ff) {
    if ($winget) {
        Write-Host "Chua co FFmpeg -> dang cai Gyan.FFmpeg qua winget..." -ForegroundColor Yellow
        winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
        Refresh-Path
        $ff = Get-Command ffmpeg -ErrorAction SilentlyContinue
    }
    if (-not $ff) {
        throw "Khong tim thay 'ffmpeg'. Hay cai FFmpeg (gyan.dev full/essentials co libass) roi chay lai."
    }
}

Write-Host "Python: $(python --version)"
Write-Host "FFmpeg: $((ffmpeg -version | Select-Object -First 1))"

# Kiem tra libass trong FFmpeg (can cho phu de loi bai hat ASS)
$assFilter = ffmpeg -hide_banner -filters 2>&1 | Select-String -Pattern '\bass\b'
if (-not $assFilter) {
    Write-Warning "FFmpeg hien tai KHONG co filter 'ass' (libass). Video co loi bai hat se bi loi khi render. Nen dung ban Gyan.FFmpeg (full/essentials)."
} else {
    Write-Host "FFmpeg libass: OK" -ForegroundColor Green
}

# 2. Cai thu vien Python
Write-Host "`n[1/4] Cai dat thu vien Python tu requirements.txt..." -ForegroundColor Yellow
python -m pip install --upgrade pip
python -m pip install -r "$PSScriptRoot\requirements.txt"

# 3. Copy plugin Antigravity
$pluginDest = Join-Path $env:USERPROFILE ".gemini\config\plugins\dung-video-playlist"
Write-Host "`n[2/4] Cai dat plugin vao: $pluginDest" -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path $pluginDest | Out-Null
Copy-Item -Path "$PSScriptRoot\plugin\dung-video-playlist\*" -Destination $pluginDest -Recurse -Force

# 4. Copy vidtool & Bo nhan dien kenh
$baseDir = Join-Path $env:USERPROFILE "Videos\AI Music\Dung video"
$congCu = Join-Path $baseDir "_cong_cu"
$dauVao = Join-Path $baseDir "_dau_vao"
$saoLuu = Join-Path $baseDir "_sao_luu"
$kenhDir = Join-Path $baseDir "Bo nhan dien kenh"

Write-Host "`n[3/4] Copy bo cong cu & bo nhan dien kenh vao: $baseDir" -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path $congCu, $dauVao, $saoLuu, $kenhDir | Out-Null
Copy-Item -Path "$PSScriptRoot\vidtool\*" -Destination $congCu -Recurse -Force
Copy-Item -Path "$PSScriptRoot\Bo nhan dien kenh\*" -Destination $kenhDir -Recurse -Force
if (Test-Path "$congCu\HUONG DAN.txt") {
    Copy-Item -Path "$congCu\HUONG DAN.txt" -Destination "$dauVao\HUONG DAN.txt" -Force
}

# 5. Tai mo hinh IS-Net va kiem tra CLI
Write-Host "`n[4/4] Tai mo hinh IS-Net (~170 MB) va kiem tra CLI..." -ForegroundColor Yellow
Push-Location $congCu
try {
    python -c "import sys; sys.path.insert(0, '.'); import chuyen_dong; print('IS-Net:', chuyen_dong.tim_mo_hinh('anh_that'))"
    python -I dung_video.py render -h | Out-Null
    Write-Host "`nCAI DAT THANH CONG! Tha MP3 + anh nen vao: $dauVao" -ForegroundColor Green
} finally {
    Pop-Location
}
