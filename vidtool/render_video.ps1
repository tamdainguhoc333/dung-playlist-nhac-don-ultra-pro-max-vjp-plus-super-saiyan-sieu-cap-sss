# Render video playlist tu render_plan.json (do Claude tao). Chay bang file "Render video.bat" ben canh.
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$Root = $PSScriptRoot
Set-Location -LiteralPath $Root
[Environment]::CurrentDirectory = $Root

function Update-PathEnv {
    $env:Path = $env:Path + ';' +
                [Environment]::GetEnvironmentVariable('Path','Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path','User') + ';' +
                (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links')
}
Update-PathEnv
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host '==> Đang cài FFmpeg ...' -ForegroundColor Cyan
    winget install --id Gyan.FFmpeg -e --silent --accept-source-agreements --accept-package-agreements
    Update-PathEnv
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host 'Không tìm thấy FFmpeg. Hãy đóng cửa sổ này và chạy lại.' -ForegroundColor Red
    exit 1
}

$planPath = Join-Path $Root 'render_plan.json'
if (-not (Test-Path -LiteralPath $planPath)) {
    Write-Host 'Không thấy render_plan.json trong thư mục này.' -ForegroundColor Red
    exit 1
}
$plan = Get-Content -LiteralPath $planPath -Raw -Encoding UTF8 | ConvertFrom-Json

# 1) Chuẩn bị file nhạc trong thư mục "nhac"
New-Item -ItemType Directory -Force -Path (Join-Path $Root 'nhac') | Out-Null
foreach ($t in $plan.tracks) {
    $dst = Join-Path $Root $t.file
    if (-not [System.IO.File]::Exists($dst)) {
        if ($t.src -and [System.IO.File]::Exists($t.src)) {
            Write-Host "Chép nhạc: $($t.title)"
            [System.IO.File]::Copy($t.src, $dst, $true)
        } else {
            Write-Host "Thiếu file nhạc cho bài: $($t.title)" -ForegroundColor Red
            Write-Host "  (cần file $($t.file) hoặc file gốc $($t.src))" -ForegroundColor Red
            exit 1
        }
    }
}

# 2) Render
$tmpName = '_dang_render.mp4'
$tmpPath = Join-Path $Root $tmpName
$outPath = Join-Path $Root $plan.output
if ([System.IO.File]::Exists($tmpPath)) { [System.IO.File]::Delete($tmpPath) }
$inv = [Globalization.CultureInfo]::InvariantCulture

# Loi bai hat (phu de ASS): font nam trong khung\fonts. File fonts.conf rieng de FFmpeg khong di tim cau hinh
# font cua he thong (tranh dong bao "Fontconfig error" vo hai) - chi dung font cua du an.
$fc = Join-Path $Root 'khung\fonts.conf'
if ([System.IO.File]::Exists($fc)) { $env:FONTCONFIG_FILE = $fc }

$ffArgs = @('-hide_banner', '-nostdin', '-loglevel', 'error', '-stats', '-y')
if ($plan.inputs) {
    # Video nen dong (bai le / playlist nen dong / mau danh sach + nen video): dau vao theo dung thu tu cua filter
    # a) Chep video nen cua nguoi dung (tu _dau_vao) vao khung\
    foreach ($c in @($plan.copy)) {
        if (-not $c) { continue }
        $dst = Join-Path $Root $c.file
        if ([System.IO.File]::Exists($dst)) { continue }
        if ($c.src -and [System.IO.File]::Exists($c.src)) {
            Write-Host ("Chép video nền: " + [System.IO.Path]::GetFileName($c.src))
            [System.IO.File]::Copy($c.src, $dst, $true)
        } else {
            Write-Host ("Thiếu video nền: " + $c.file) -ForegroundColor Red
            Write-Host ("  (cần file gốc " + $c.src + " - đừng xoá/đổi tên video trong _dau_vao trước khi render xong)") -ForegroundColor Red
            exit 1
        }
    }
    # b) Ghep cac clip nen thanh 1 chuoi lap lien mach (chi chay lan dau)
    foreach ($p in @($plan.prep)) {
        if (-not $p) { continue }
        $po = Join-Path $Root $p.out
        if ([System.IO.File]::Exists($po)) { continue }
        Write-Host ("==> " + $p.label) -ForegroundColor Cyan
        $pa = @('-hide_banner', '-nostdin', '-loglevel', 'error', '-stats', '-y')
        foreach ($i in $p.inputs) {
            if ($i.ss) { $pa += @('-ss', ([double]$i.ss).ToString('0.###', $inv)) }
            if ($i.t)  { $pa += @('-t', ([double]$i.t).ToString('0.###', $inv)) }
            $pa += @('-i', $i.file)
        }
        $tmpPrep = Join-Path $Root '_dang_ghep_nen.mp4'
        $pa += @('-filter_complex', $p.filter) + @($p.args) + @($tmpPrep)
        & ffmpeg @pa
        if ($LASTEXITCODE -ne 0 -or -not [System.IO.File]::Exists($tmpPrep)) {
            if ([System.IO.File]::Exists($tmpPrep)) { [System.IO.File]::Delete($tmpPrep) }
            Write-Host 'Ghép video nền bị lỗi. Hãy chụp màn hình gửi Claude.' -ForegroundColor Red
            exit 1
        }
        [System.IO.File]::Move($tmpPrep, $po)
    }
    $missing = @()
    foreach ($x in $plan.inputs) {
        if ($x.type -ne 'video' -or -not $x.url) { continue }
        $f = Join-Path $Root $x.file
        if (-not [System.IO.File]::Exists($f)) {
            Write-Host ("==> Đang tải clip nền: " + $x.file) -ForegroundColor Cyan
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                $ProgressPreference = 'SilentlyContinue'
                Invoke-WebRequest -Uri $x.url -OutFile $f -UseBasicParsing
            } catch {
                Write-Host ("Không tải được: " + $_.Exception.Message) -ForegroundColor Yellow
                if ([System.IO.File]::Exists($f)) { [System.IO.File]::Delete($f) }
            }
        }
        if (-not [System.IO.File]::Exists($f) -or (Get-Item -LiteralPath $f).Length -lt 10000) { $missing += $x }
    }
    if ($missing.Count -gt 0) {
        Write-Host 'Thiếu clip nền -> tạm dùng ảnh nền tĩnh cho clip đó. Muốn nền động: tải ở link dưới, đặt đúng tên trong thư mục khung rồi chạy lại.' -ForegroundColor Yellow
        foreach ($x in $missing) { Write-Host ("  " + $x.file + "  <-  " + $x.url) }
    }
    if ($plan.thumb_from_motion -and $plan.thumb_source -and [System.IO.File]::Exists((Join-Path $Root $plan.thumb_source)) -and -not [System.IO.File]::Exists((Join-Path $Root $plan.still_image))) {
        # anh nen khong co san: lay khung dau cua clip dau tien lam nen du phong + thumbnail
        & ffmpeg -hide_banner -nostdin -loglevel error -y -i $plan.thumb_source -frames:v 1 -vf 'scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080' -q:v 2 $plan.still_image
        if ($plan.overlay_thumb) {
            & ffmpeg -hide_banner -nostdin -loglevel error -y -i $plan.still_image -i $plan.overlay_thumb -filter_complex '[0:v]scale=1920:1080[b];[b][1:v]overlay=0:0,scale=1280:720' -frames:v 1 -q:v 2 thumbnail.jpg
        } else {
            & ffmpeg -hide_banner -nostdin -loglevel error -y -i $plan.still_image -vf 'scale=1280:720' -frames:v 1 -q:v 2 thumbnail.jpg
        }
    }
    foreach ($x in $plan.inputs) {
        $file = $x.file
        $typ = $x.type
        if ($typ -eq 'video' -and -not [System.IO.File]::Exists((Join-Path $Root $file))) {
            $fb = $x.fallback
            if (-not $fb) { $fb = $plan.still_image }
            if (-not [System.IO.File]::Exists((Join-Path $Root $fb))) {
                Write-Host ("Thiếu " + $file + " và không có ảnh dự phòng. Hãy chụp màn hình gửi Claude.") -ForegroundColor Red
                exit 1
            }
            $file = $fb
            $typ = 'image'
        }
        if ($typ -eq 'video' -and $x.crossfade) {
            # clip khong tu lap lien mach: hoa tron 1 giay cuoi vao 1 giay dau
            $lap = ($x.file -replace '\.[A-Za-z0-9]+$', '') + '_lap.mp4'
            if (-not [System.IO.File]::Exists((Join-Path $Root $lap))) {
                $lenTxt = & ffprobe -v error -show_entries format=duration -of csv=p=0 $x.file | Select-Object -First 1
                $L = [double]::Parse($lenTxt.Trim(), $inv)
                $xf = [Math]::Min(1.0, $L / 4)
                $xfs = $xf.ToString('0.###', $inv)
                $off = ($L - 2 * $xf).ToString('0.###', $inv)
                $xfFilter = "[0:v]split[a][b];[a]trim=start=$xfs,setpts=PTS-STARTPTS[body];[b]trim=end=$xfs,setpts=PTS-STARTPTS[head];[body][head]xfade=transition=fade:duration=${xfs}:offset=$off,format=yuv420p[v]"
                & ffmpeg -hide_banner -nostdin -loglevel error -y -i $x.file -filter_complex $xfFilter -map '[v]' -an -c:v libx264 -crf 18 -preset veryfast $lap
            }
            if ([System.IO.File]::Exists((Join-Path $Root $lap))) { $file = $lap }
        }
        $tArg = @()
        if ($x.t) { $tArg = @('-t', ([double]$x.t).ToString('0.###', $inv)) }
        switch ($typ) {
            'image'  { $ffArgs += @('-loop', '1', '-framerate', '1') + $tArg + @('-i', $file) }
            'video'  { if ($x.loop) { $ffArgs += @('-stream_loop', '-1') }; $ffArgs += $tArg + @('-i', $file) }
            'concat' { $ffArgs += @('-f', 'concat', '-safe', '0', '-i', $file) }
            default  { $ffArgs += @('-i', $file) }
        }
    }
    $filter = $plan.filter
} else {
    $ffArgs += @('-f', 'concat', '-safe', '0', '-i', $plan.frames_concat)
}
if (-not $plan.inputs) {
    foreach ($t in $plan.tracks) { $ffArgs += @('-i', $t.file) }
    $filter = $plan.filter
}
$ffArgs += @(
    '-filter_complex', $filter,
    '-map', '[v]', '-map', '[a]',
    '-c:v', 'libx264', '-preset', $plan.preset, '-crf', $plan.crf, '-pix_fmt', 'yuv420p', '-r', $plan.fps,
    '-c:a', 'aac', '-b:a', $plan.audio_bitrate,
    '-t', $plan.total_duration, '-movflags', '+faststart',
    $tmpName
)

$total = [TimeSpan]::FromSeconds([double]::Parse($plan.total_duration, [Globalization.CultureInfo]::InvariantCulture))
Write-Host ''
Write-Host "==> Đang render: $($plan.title)" -ForegroundColor Cyan
Write-Host ("    {0} bài, dài {1:hh\:mm\:ss}. Theo dõi 'time=' bên dưới để biết tiến độ." -f $plan.tracks.Count, $total)
$sw = [Diagnostics.Stopwatch]::StartNew()
& ffmpeg @ffArgs
$code = $LASTEXITCODE
$sw.Stop()

if ($code -eq 0 -and [System.IO.File]::Exists($tmpPath) -and (Get-Item -LiteralPath $tmpPath).Length -gt 0) {
    if ([System.IO.File]::Exists($outPath)) { [System.IO.File]::Delete($outPath) }
    [System.IO.File]::Move($tmpPath, $outPath)
    Write-Host ''
    Write-Host ("XONG! Thời gian render: {0:hh\:mm\:ss}." -f $sw.Elapsed) -ForegroundColor Green
    Write-Host "Video: $outPath"
    Write-Host 'Mô tả + mốc thời gian cho YouTube: mo_ta_youtube.txt | Ảnh thumbnail: thumbnail.jpg'
} else {
    if ([System.IO.File]::Exists($tmpPath)) { [System.IO.File]::Delete($tmpPath) }
    Write-Host ''
    Write-Host "Render bị lỗi (mã $code). Hãy chụp màn hình gửi Claude." -ForegroundColor Red
    exit 1
}
