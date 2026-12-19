#!/usr/bin/env python3
"""Dung video playlist: phan tich audio + tao khung hinh + ke hoach render (chay tren cloud).

  python3 dung_video.py analyze  <mp3...> -o analysis.json
  python3 dung_video.py build    project.json            (tao khung hinh, render_plan.json, mo ta YouTube)
  python3 dung_video.py preview  project.json [--sec 6]  (render doan xem truoc ngan, de kiem tra)

Viec render video day du chay tren may nguoi dung bang render_video.ps1 (doc render_plan.json).
"""
import argparse, json, math, os, re, shutil, subprocess, sys, time, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _st in (sys.stdout, sys.stderr):  # console Windows: tranh loi in tieng Viet / emoji
    try:
        _st.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
FONTS = HERE / "fonts"
W, H = 1920, 1080
VERSION = "1.4.1"
INTRO_KENH_PHIEN_BAN = 1


# ----------------------------------------------------------------------------- helpers
def ffprobe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:format_tags=title,artist,album,genre",
                          "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", check=True).stdout
    j = json.loads(out)["format"]
    tags = {k.lower(): v for k, v in (j.get("tags") or {}).items()}
    return float(j["duration"]), tags


EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍←-⇿⌀-⏿]")


def clean_title(name):
    """Goi y ten bai ngan gon tu ten file / tag (Claude nen xem lai)."""
    s = Path(name).stem if name.lower().endswith(".mp3") else name
    s = EMOJI_RE.sub(" ", s)
    s = re.sub(r"#\S+", " ", s)
    s = s.replace("｜", "|").replace("：", ":")
    s = re.split(r"\s[|–—]\s|\s-\s|\|", s)[0]
    s = re.sub(r"\((?:[^)]*cover[^)]*|official[^)]*|lyrics?[^)]*|audio[^)]*)\)", " ", s, flags=re.I)
    s = re.sub(r"[–—-]?\s*\(?versi[oó]n cover\)?", " ", s, flags=re.I)
    s = re.sub(r"\b(19|20)\d{2}\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—|:.,")
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        s = s.title().replace("Ii", "II")
    return s


def song_name(name):
    """Ten bai ngan tu ten file YouTube: uu tien phan trong ngoac kep, cat o emoji / dau | – - / dau '…'."""
    s = Path(name).stem if name.lower().endswith(".mp3") else name
    q = re.search(r'[＂"“]([^＂"”]{3,60})[＂"”]', s)
    if q:
        s = q.group(1)
    else:
        parts = [x for x in EMOJI_RE.split(s) if len(re.findall(r"[^\W\d_]{2,}", x)) >= 2]
        s = parts[0] if parts else s
        s = re.split(r"…|\.\.\.|\.\s", s)[0]
    s = re.split(r"\s[-–—|｜]|[-–—|｜]\s", s)[0]
    s = clean_title(s)
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    s = re.sub(r"\s+(Ranchera|Bachata|Balada|M[uú]sica)\s+Rom[aá]ntica\S*$", "", s, flags=re.I)
    s = s.strip(" -–—|:.,")
    s = re.sub(r"(\s+(de|del|la|el|los|las|y|para|en|con|a))+$", "", s, flags=re.I)
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        s = s.title()
    return s or clean_title(name)


def fmt_time(sec):
    sec = int(round(sec))
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def ascii_slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9 _-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip() or "Video playlist"


def safe_filename(s):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", s)
    return re.sub(r"\s+", " ", s).strip(" .") or "video"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ----------------------------------------------------------------------------- analyze
KS_MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KS_MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def analyze_one(path):
    import numpy as np
    import librosa
    dur, tags = ffprobe(path)
    off = max(0.0, dur / 2 - 30)
    y, sr = librosa.load(str(path), sr=22050, mono=True, offset=off, duration=60)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    rms = librosa.feature.rms(y=y)[0]
    cent = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    best = None
    for i in range(12):
        for mode, prof in (("major", KS_MAJ), ("minor", KS_MIN)):
            r = float(np.corrcoef(chroma, np.roll(prof, i))[0, 1])
            if best is None or r > best[0]:
                best = (r, NOTES[i], mode)
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    return {
        "file": str(path),
        "duration_sec": round(dur, 2),
        "duration": fmt_time(dur),
        "tags": tags,
        "suggested_title": clean_title(tags.get("title") or Path(path).name),
        "tempo_bpm": round(tempo, 1),
        "key": f"{best[1]} {best[2]}",
        "energy_db": round(float(20 * np.log10(rms.mean() + 1e-9)), 1),
        "brightness_hz": int(cent.mean()),
        "rhythm_density": round(float(onset.mean()), 2),
    }


AUDIO_EXT = (".mp3",)
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")


def expand_inputs(items):
    """Cho phep truyen ca thu muc (lay moi .mp3 trong do, xep theo ten) hoac mau *.mp3 (Windows khong tu mo rong)."""
    import glob
    files, images = [], []
    for it in items:
        pth = Path(it)
        if pth.is_dir():
            kids = sorted(pth.iterdir(), key=lambda x: x.name.lower())
            files += [str(k) for k in kids if k.suffix.lower() in AUDIO_EXT]
            images += [k.name for k in kids if k.suffix.lower() in IMAGE_EXT]
        elif any(c in it for c in "*?"):
            files += sorted(glob.glob(it))
        else:
            files.append(it)
    return files, images


def write_ai_text(out, path):
    """File van ban gon de dan vao bat ky AI nao (ChatGPT, Gemini...)."""
    s = out["summary"]
    lines = ["=== DỮ LIỆU PHÂN TÍCH NHẠC (dán nguyên phần này vào AI, ngay sau prompt hướng dẫn) ===", ""]
    if out.get("images"):
        lines.append("Ảnh nền trong thư mục: " + ", ".join(out["images"]))
    if out.get("videos"):
        lines.append("VIDEO NỀN trong thư mục (dùng \"nen_video\" thay cho ảnh nền): "
                     + ", ".join(f"{v['file']} ({v['duration']} s, {v['huong']})" for v in out["videos"]))
    lines.append(f"Tổng: {s['tracks']} bài, {s['total']}. Tempo trung bình {s['avg_tempo']} BPM, "
                 f"tỉ lệ bài giọng thứ (minor) {int(s['minor_ratio'] * 100)}%.")
    lines.append("")
    lines.append("Danh sách file nhạc (giữ đúng thứ tự này):")
    for i, t in enumerate(out["tracks"], 1):
        lines.append(f"{i}. file: {Path(t['file']).name}")
        lines.append(f"   thời lượng {t['duration']} | {t['tempo_bpm']} BPM | {t['key']} | năng lượng {t['energy_db']} dB"
                     f" | gợi ý tên: {t['suggested_title']}")
    lines += ["", "Tên kênh: (điền tên kênh, ví dụ @TenKenh)", "Mẫu muốn dùng: (để trống để AI tự chọn)", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8-sig")


def cmd_analyze(args):
    res = []
    files, images = expand_inputs(args.files)
    if not files:
        raise SystemExit("Khong tim thay file .mp3 nao.")
    for p in files:
        print("phan tich:", Path(p).name, file=sys.stderr)
        res.append(analyze_one(p))
    total = sum(r["duration_sec"] for r in res)
    summary = {
        "tracks": len(res),
        "total": fmt_time(total),
        "avg_tempo": round(sum(r["tempo_bpm"] for r in res) / max(1, len(res)), 1),
        "minor_ratio": round(sum(r["key"].endswith("minor") for r in res) / max(1, len(res)), 2),
    }
    videos = []
    for it in args.files:
        if Path(it).is_dir():
            for k in sorted(Path(it).iterdir(), key=lambda x: x.name.lower()):
                if k.suffix.lower() in VIDEO_EXT:
                    try:
                        d, w, h, _ = probe_video(k)
                        videos.append({"file": k.name, "duration": round(d, 1), "w": w, "h": h,
                                       "huong": "ngang" if w / h >= 1.45 else ("doc" if w < h else "vuong")})
                    except Exception:
                        videos.append({"file": k.name, "duration": 0, "huong": "khong doc duoc"})
    out = {"summary": summary, "tracks": res, "images": images, "videos": videos}
    Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.ai_text:
        write_ai_text(out, args.ai_text)
        print(f"Da ghi file cho AI: {args.ai_text}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


# ----------------------------------------------------------------------------- drawing
def font(name, size, weight=None):
    from PIL import ImageFont
    files = {"serif": "PlayfairDisplay[wght].ttf", "serif_italic": "PlayfairDisplay-Italic[wght].ttf",
             "script": "GreatVibes-Regular.ttf", "garamond": "CormorantGaramond[wght].ttf",
             "sans": "Montserrat[wght].ttf", "cond": "Oswald[wght].ttf", "brush": "KaushanScript-Regular.ttf"}
    f = ImageFont.truetype(str(FONTS / files[name]), int(size))
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def cover_fit(img, w, h, zoom=1.0, ax=0.5, ay=0.5):
    """Phu kin khung. zoom>1 phong to them; ax/ay = diem neo khi cat (0 = trai/tren, 0.5 = giua, 1 = phai/duoi).
    Vd: nhan vat lan vao vung chu ben trai -> zoom 1.2, ax 0 de day nhan vat sang phai."""
    from PIL import Image
    iw, ih = img.size
    s = max(w / iw, h / ih) * max(1.0, float(zoom))
    img = img.resize((max(w, round(iw * s)), max(h, round(ih * s))), Image.LANCZOS)
    x = int(round((img.width - w) * min(1.0, max(0.0, float(ax)))))
    y = int(round((img.height - h) * min(1.0, max(0.0, float(ay)))))
    return img.crop((x, y, x + w, y + h))


def bg_fit(img, cfg):
    return cover_fit(img, W, H, cfg.get("bg_zoom", 1.0), cfg.get("bg_anchor_x", 0.5), cfg.get("bg_anchor_y", 0.5))


def text_layer(size, xy, text, fnt, anchor, stroke=0):
    from PIL import Image, ImageDraw, features
    m = Image.new("L", size, 0)
    kw = {"features": ["lnum"]} if ("Playfair" in str(getattr(fnt, "path", "")) and features.check("raqm")) else {}
    ImageDraw.Draw(m).text(xy, text, font=fnt, fill=255, anchor=anchor, stroke_width=stroke, stroke_fill=255, **kw)
    return m


def paste_color(canvas, mask, color, alpha=1.0):
    from PIL import Image
    layer = Image.new("RGBA", canvas.size, color + (0,))
    if alpha < 1:
        mask = mask.point(lambda v: int(v * alpha))
    layer.putalpha(mask)
    canvas.alpha_composite(layer)


def paste_gradient(canvas, mask, top, bottom, bbox):
    import numpy as np
    from PIL import Image
    x0, y0, x1, y1 = bbox
    hgt = max(1, y1 - y0)
    arr = np.zeros((canvas.size[1], canvas.size[0], 4), dtype=np.uint8)
    t = np.clip((np.arange(canvas.size[1]) - y0) / hgt, 0, 1)[:, None]
    stops = [(0.0, np.array(top[0])), (0.55, np.array(top[1])), (1.0, np.array(bottom))]
    col = np.zeros((canvas.size[1], 3))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        seg = (t[:, 0] >= a) & (t[:, 0] <= b)
        k = ((t[seg, 0] - a) / (b - a))[:, None]
        col[seg] = ca * (1 - k) + cb * k
    arr[..., :3] = col[:, None, :].astype(np.uint8)
    arr[..., 3] = np.array(mask)
    canvas.alpha_composite(Image.fromarray(arr, "RGBA"))


def fancy_text(canvas, xy, text, fnt, anchor, fill, shadow=0.75, stroke=0, stroke_color=(20, 12, 4),
               glow=None, alpha=1.0):
    """fill: (r,g,b) hoac ('gold',) cho chu vang gradient."""
    from PIL import ImageFilter, ImageChops
    size = canvas.size
    base = text_layer(size, xy, text, fnt, anchor)
    if shadow:
        sh = text_layer(size, (xy[0] + 3, xy[1] + 5), text, fnt, anchor, stroke=max(2, stroke))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        paste_color(canvas, sh, (0, 0, 0), shadow * alpha)
    if glow:
        g = base.filter(ImageFilter.GaussianBlur(glow[1]))
        paste_color(canvas, g, glow[0], glow[2] * alpha)
    if stroke:
        st = text_layer(size, xy, text, fnt, anchor, stroke=stroke)
        paste_color(canvas, ImageChops.subtract(st, base), stroke_color, alpha)
    if fill == "gold":
        bb = base.getbbox() or (0, 0, 1, 1)
        m = base if alpha >= 1 else base.point(lambda v: int(v * alpha))
        paste_gradient(canvas, m, ((255, 244, 200), (236, 190, 92)), (176, 118, 36), bb)
    else:
        paste_color(canvas, base, fill, alpha)


def heart_points(cx, cy, size):
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 34, cy - y * size / 34))
    return pts


def draw_heart(canvas, cx, cy, size, color=(226, 32, 58), glow=True):
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(m).polygon(heart_points(cx, cy, size), fill=255)
    if glow:
        paste_color(canvas, m.filter(ImageFilter.GaussianBlur(size * 0.35)), color, 0.6)
    sh = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(sh).polygon(heart_points(cx + 2, cy + 3, size), fill=255)
    paste_color(canvas, sh.filter(ImageFilter.GaussianBlur(3)), (0, 0, 0), 0.5)
    paste_color(canvas, m, color)
    hl = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(hl).ellipse((cx - size * 0.32, cy - size * 0.30, cx - size * 0.12, cy - size * 0.14), fill=255)
    paste_color(canvas, hl.filter(ImageFilter.GaussianBlur(size * 0.06)), (255, 255, 255), 0.55)


def fade_line(canvas, x0, x1, y, color, alpha=0.55, width=2):
    import numpy as np
    from PIL import Image
    w = int(x1 - x0)
    if w <= 0:
        return
    t = np.linspace(0, 1, w)
    a = np.clip(np.minimum(t, 1 - t) * 6, 0, 1) * alpha * 255
    arr = np.zeros((width, w, 4), dtype=np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a[None, :].astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(arr, "RGBA"), (int(x0), int(y)))


def pulse_marker(canvas, x0, cy, w, color=(255, 92, 150)):
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    hh = w * 0.16
    pts = [(x0, cy), (x0 + w * .18, cy), (x0 + w * .24, cy - hh), (x0 + w * .30, cy + hh * .9),
           (x0 + w * .36, cy - hh * .5), (x0 + w * .40, cy)]
    pts2 = [(x0 + w * .80, cy), (x0 + w * .84, cy - hh * .6), (x0 + w * .88, cy + hh * .5),
            (x0 + w * .92, cy), (x0 + w, cy)]
    d.line(pts, fill=255, width=3, joint="curve")
    d.line(pts2, fill=255, width=3, joint="curve")
    paste_color(canvas, m.filter(ImageFilter.GaussianBlur(5)), color, 0.9)
    paste_color(canvas, m, (255, 230, 240))
    draw_heart(canvas, x0 + w * 0.60, cy, w * 0.30, color=color)


def background_layer(cfg):
    import numpy as np
    from PIL import Image, ImageEnhance
    bg = Image.open(cfg["background"]).convert("RGB")
    bg = bg_fit(bg, cfg)
    bg = ImageEnhance.Brightness(bg).enhance(cfg.get("bg_brightness", 0.92))
    arr = np.asarray(bg).astype(np.float32)
    x = np.linspace(0, 1, W)[None, :]
    y = np.linspace(0, 1, H)[:, None]
    side = cfg.get("side", "right")
    xs = x if side == "right" else 1 - x
    panel = np.clip((xs - 0.36) / 0.30, 0, 1) ** 1.3 * cfg.get("panel_darkness", 0.62)
    bottom = np.clip((y - 0.80) / 0.20, 0, 1) ** 1.5 * 0.55
    vign = np.clip(((x - .5) ** 2 + (y - .5) ** 2) * 1.2 - 0.15, 0, 1) * 0.35
    dark = 1 - np.clip(panel + bottom + vign - panel * bottom, 0, 0.85)
    arr *= dark[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def layout(cfg):
    side = cfg.get("side", "right")
    if side == "right":
        x0, x1 = int(W * 0.535), W - 70
    else:
        x0, x1 = 70, int(W * 0.465)
    return x0, x1


def fit_font(name, text, max_w, start, weight=None, min_size=20):
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    s = start
    while s > min_size:
        f = font(name, s, weight)
        if d.textlength(text, font=f) <= max_w:
            return f
        s -= 2
    return font(name, min_size, weight)


def ellipsize(text, fnt, max_w):
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    if d.textlength(text, font=fnt) <= max_w:
        return text
    while text and d.textlength(text + "…", font=fnt) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def static_layer(cfg):
    """Nen + tieu de + ten kenh (giong nhau o moi khung)."""
    from PIL import ImageDraw
    canvas = background_layer(cfg)
    x0, x1 = layout(cfg)
    cx = (x0 + x1) // 2
    pw = x1 - x0
    accent = hex_rgb(cfg.get("accent", "#E9C46A"))
    l1 = cfg["title_line1"].strip()
    l2 = (cfg.get("title_line2") or "").strip()
    heart = cfg.get("title_heart", True)

    f1 = fit_font("serif", l1, pw * 0.98, 150, weight=700, min_size=60)
    y1 = 205 if l2 else 260
    fancy_text(canvas, (cx, y1), l1, f1, "ms", "gold", stroke=3, shadow=0.8)
    y_div = y1 + 70
    if l2:
        f2 = fit_font("script", l2, pw * (0.80 if heart else 0.95), 125, min_size=50)
        d = ImageDraw.Draw(canvas)
        tw = d.textlength(l2, font=f2)
        hs = f2.size * 0.42 if heart else 0
        tx = cx - (hs * 1.1) / 2
        y2 = y1 + int(f2.size * 0.95)
        fancy_text(canvas, (tx, y2), l2, f2, "ms", (255, 255, 255), shadow=0.85, stroke=2,
                   stroke_color=(30, 18, 8))
        if heart:
            draw_heart(canvas, tx + tw / 2 + hs * 0.75, y2 - f2.size * 0.30, hs)
        y_div = y2 + 45
    # divider
    half = pw * 0.36
    fade_line(canvas, cx - half, cx - 16, y_div, accent, 0.9, 2)
    fade_line(canvas, cx + 16, cx + half, y_div, accent, 0.9, 2)
    draw_heart(canvas, cx, y_div + 1, 16, color=accent, glow=False)
    handle = (cfg.get("handle") or "").strip()
    if handle:
        fh = font("serif_italic", 40, 700)
        hx, anc = (x1, "rs") if cfg.get("side", "right") == "right" else (x0, "ls")
        fancy_text(canvas, (hx, H - 48), handle, fh, anc, (255, 255, 255), stroke=3,
                   stroke_color=(25, 25, 25), shadow=0.7)
    return canvas, y_div + 40


def track_frame(cfg, static, list_top, current):
    from PIL import ImageDraw
    canvas = static.copy()
    x0, x1 = layout(cfg)
    accent = hex_rgb(cfg.get("accent", "#E9C46A"))
    titles = [t["title"] for t in cfg["tracks"]]
    n = len(titles)
    bottom = H - 150
    cols = 1 if n <= 10 else 2
    rows = math.ceil(n / cols)
    row_h = min(88, (bottom - list_top) / rows)
    fs = int(min(50, row_h * 0.58))
    col_w = (x1 - x0) / cols
    # thu nho co chu chung cho ca danh sach de ten dai nhat (in dam) van vua, toi thieu 26px
    from PIL import Image as _I, ImageDraw as _D
    _d = _D.Draw(_I.new("L", (10, 10)))
    while fs > 26:
        mw = int(fs * 2.3) if cols == 1 else int(fs * 1.7)
        nw = _d.textlength(f"{n}.", font=font("serif", fs, 700)) + fs * 0.45
        avail = col_w - mw - 8 - nw - (10 if cols == 1 else 18)
        fb = font("serif", fs, 600)
        if max(_d.textlength(t, font=fb) for t in titles) <= avail:
            break
        fs -= 1
    marker_w = int(fs * 2.3) if cols == 1 else int(fs * 1.7)
    for i, title in enumerate(titles):
        col, r = divmod(i, rows)
        cx0 = x0 + col * col_w
        cy = list_top + r * row_h + row_h * 0.55
        num_x = cx0 + marker_w + 8
        cur = (i == current)
        fnum = font("serif", fs, 700)
        fnum_txt = f"{i + 1}."
        d = ImageDraw.Draw(canvas)
        num_w = d.textlength(f"{n}.", font=fnum) + fs * 0.45
        ftitle = font("serif", fs, 600 if cur else 400)
        tx = num_x + num_w
        maxw = cx0 + col_w - tx - (10 if cols == 1 else 18)
        t = ellipsize(title, ftitle, maxw)
        if cur:
            pulse_marker(canvas, cx0 + 2, cy - fs * 0.08, marker_w - 6)
        fancy_text(canvas, (num_x, cy), fnum_txt, fnum, "lm", "gold" if cur else accent, shadow=0.7,
                   alpha=1.0 if cur else 0.85)
        fancy_text(canvas, (tx, cy), t, ftitle, "lm", (255, 250, 238) if cur else (240, 236, 228),
                   shadow=0.8, alpha=1.0 if cur else 0.82,
                   glow=((255, 210, 120), 10, 0.35) if cur else None)
        if r < rows - 1 and i < n - 1:
            fade_line(canvas, num_x - 6, cx0 + col_w - 10, list_top + (r + 1) * row_h + 2, accent, 0.45, 1)
    return canvas.convert("RGB")


# ----------------------------------------------------------------------------- mau (preset) v2
# "tim_vang" = mau goc (Canciones Para Dedicar) ve bang static_layer/track_frame o tren.
# Cac mau duoi day hoc tu video mau nguoi dung gui:
#   album_co_dien : Voces del Corazon / Baladas Mexicanas / Coleccion de Oro  (nen toi, chu HOA serif kem-vang)
#   sang_lang_man : Tocan el Alma / Recuerdos de Amor (nen sang, chu do ruou, dia than danh dau bai)
#   gospel_banner : Empieza Tu Dia Con Dios (HOA trang+vang, bang ron vien vang, 2 cot, cau trich dan, SUBSCRIBE)
PRESETS = {
    "tim_vang": {"spectrum": "bars", "spectrum_pos": "bottom-center", "side": "right"},
    "album_co_dien": {
        "theme": "dark", "side": "left", "title_style": "caps", "align": "center",
        "title1_color": [243, 233, 210], "title2_color": "gold", "subtitle_color": [233, 196, 106],
        "kicker_color": [235, 228, 214], "num_format": "{:02d}", "num_color": [233, 196, 106],
        "text_color": [243, 236, 222], "current_color": "gold", "list_font": "serif", "list_upper": False,
        "marker": "arrow", "max_single": 15, "row_max": 78, "separators": False,
        "spectrum": "thin", "spectrum_pos": "bottom-subject", "spectrum_color": "#FFFFFF",
        "spectrum_width": 980, "spectrum_height": 120, "panel_darkness": 0.66,
    },
    "sang_lang_man": {
        "theme": "light", "side": "left", "title_style": "script_mix", "align": "center",
        "title1_color": [92, 30, 26], "title2_color": [122, 20, 38], "subtitle_color": [110, 52, 40],
        "kicker_color": [92, 30, 26], "num_format": "{}.", "num_color": [110, 30, 30],
        "text_color": [86, 24, 24], "current_color": [168, 18, 40], "sub_color": [92, 52, 42],
        "list_font": "serif", "list_upper": True, "marker": "vinyl", "max_single": 12, "row_max": 64,
        "separators": False, "spectrum": "thin", "spectrum_pos": "bottom-subject",
        "spectrum_color": "#FFFFFF", "spectrum_width": 900, "spectrum_height": 110, "panel_veil": 0.5,
        "quote_color": [255, 255, 255],
    },
    "gospel_banner": {
        "theme": "dark", "side": "right", "title_style": "caps", "align": "center",
        "title1_color": [255, 255, 255], "title2_color": "gold", "subtitle_color": [255, 255, 255],
        "kicker_color": [235, 228, 214], "num_format": "{:02d}.", "num_color": [233, 196, 106],
        "text_color": [255, 255, 255], "current_color": "gold", "list_font": "sans", "list_upper": False,
        "marker": "heart", "max_single": 10, "row_max": 70, "separators": False, "banner_style": True,
        "panel_ratio": 0.52,
        "spectrum": "thin", "spectrum_pos": "bottom-full", "spectrum_color": "#FFFFFF",
        "spectrum_height": 90, "panel_darkness": 0.6, "badge": "subscribe",
        "quote_color": [255, 255, 255],
    },
}


def resolve_cfg(cfg):
    """Gop mac dinh cua mau (preset) voi cau hinh nguoi dung (cau hinh nguoi dung uu tien)."""
    style = cfg.get("style", "tim_vang")
    if style not in PRESETS:
        raise SystemExit(f"Khong co mau '{style}'. Cac mau: {', '.join(PRESETS)}")
    merged = dict(PRESETS[style])
    merged.update({k: v for k, v in cfg.items() if v is not None})
    merged["style"] = style
    return merged


def col(v):
    return "gold" if v == "gold" else tuple(v)


def spaced_mask(size, x, y, text, fnt, tracking, anchor="ms"):
    """Mask chu gian khoang (letter-spacing). anchor 'ms' = giua-baseline, 'ls' = trai-baseline."""
    from PIL import Image, ImageDraw, features
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    kw = {"features": ["lnum"]} if ("Playfair" in str(getattr(fnt, "path", "")) and features.check("raqm")) else {}
    widths = [d.textlength(c, font=fnt, **kw) for c in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    cx = x - total / 2 if anchor == "ms" else (x - total if anchor == "rs" else x)
    for c, w in zip(text, widths):
        d.text((cx, y), c, font=fnt, fill=255, anchor="ls", **kw)
        cx += w + tracking
    return m, total


def fx_mask(canvas, mask, fill, shadow=0.7, glow=None, alpha=1.0, light=False):
    from PIL import ImageFilter, ImageChops
    if shadow:
        sh = ImageChops.offset(mask, 2, 4).filter(ImageFilter.GaussianBlur(6))
        paste_color(canvas, sh, (255, 248, 235) if light else (0, 0, 0), shadow * alpha)
    if glow:
        paste_color(canvas, mask.filter(ImageFilter.GaussianBlur(glow[1])), glow[0], glow[2] * alpha)
    if fill == "gold":
        bb = mask.getbbox() or (0, 0, 1, 1)
        m = mask if alpha >= 1 else mask.point(lambda v: int(v * alpha))
        paste_gradient(canvas, m, ((255, 244, 200), (236, 190, 92)), (176, 118, 36), bb)
    else:
        paste_color(canvas, mask, tuple(fill), alpha)


def spaced_text(canvas, x, y, text, fnt, tracking, fill, anchor="ms", shadow=0.7, light=False):
    m, w = spaced_mask(canvas.size, x, y, text, fnt, tracking, anchor)
    fx_mask(canvas, m, fill, shadow=shadow, light=light)
    return w


def draw_vinyl(canvas, cx, cy, r, label=(200, 30, 45)):
    from PIL import Image, ImageDraw, ImageFilter
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - r + 2, cy - r + 4, cx + r + 2, cy + r + 4), fill=(0, 0, 0, 110))
    lay = lay.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(18, 18, 20, 255))
    for k in range(4, int(r * 0.62), 3):
        rr = r - k
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(48, 48, 54, 255), width=1)
    d.arc((cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8), 200, 250, fill=(140, 140, 150, 255), width=2)
    d.arc((cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8), 20, 70, fill=(110, 110, 120, 255), width=2)
    lr = r * 0.36
    d.ellipse((cx - lr, cy - lr, cx + lr, cy + lr), fill=label + (255,))
    d.ellipse((cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5), fill=(240, 230, 220, 255))
    canvas.alpha_composite(lay)


def draw_arrow(canvas, x, cy, s, fill):
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(m).polygon([(x, cy - s * .55), (x + s * .9, cy), (x, cy + s * .55)], fill=255)
    fx_mask(canvas, m, fill, shadow=0.6)


def draw_badge(canvas, kind, x=34, y=30):
    from PIL import Image, ImageDraw
    f = font("sans", 30, 800)
    txt = "LIVE" if kind == "live" else "SUBSCRIBE"
    d = ImageDraw.Draw(canvas)
    tw = d.textlength(txt, font=f)
    icon = 34
    w, h = tw + icon + 44, 54
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((x + 2, y + 4, x + w + 2, y + h + 4), radius=12, fill=(0, 0, 0, 90))
    ld.rounded_rectangle((x, y, x + w, y + h), radius=12, fill=(228, 30, 36, 255))
    ix, iy = x + 18, y + h / 2
    if kind == "live":
        ld.ellipse((ix, iy - 9, ix + 18, iy + 9), fill=(255, 255, 255, 255))
    else:  # bieu tuong nut play
        ld.rounded_rectangle((ix - 2, iy - 13, ix + 30, iy + 13), radius=7, fill=(255, 255, 255, 255))
        ld.polygon([(ix + 11, iy - 7), (ix + 21, iy), (ix + 11, iy + 7)], fill=(228, 30, 36, 255))
    ld.text((x + icon + 28, y + h / 2 + 1), txt, font=f, fill=(255, 255, 255, 255), anchor="lm")
    canvas.alpha_composite(lay)


def draw_banner(canvas, cx, y, text, max_w, accent):
    """Bang ron vien vang (kieu '20 CANCIONES GOSPEL')."""
    from PIL import Image, ImageDraw
    fs = 44
    while fs > 24:
        f = font("serif", fs, 700)
        m, w = spaced_mask(canvas.size, cx, 0, text, f, fs * 0.12)
        if w + 90 <= max_w:
            break
        fs -= 2
    h = int(fs * 1.7)
    bw = w + 90
    x0, x1 = cx - bw / 2, cx + bw / 2
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle((x0, y, x1, y + h), fill=(20, 12, 6, 150))
    ld.rectangle((x0, y, x1, y + h), outline=accent + (255,), width=3)
    ld.rectangle((x0 + 7, y + 7, x1 - 7, y + h - 7), outline=accent + (170,), width=1)
    for sx in (x0, x1):  # dau thoi trang tri hai ben
        ld.polygon([(sx, y + h / 2 - 9), (sx + (9 if sx == x0 else -9), y + h / 2), (sx, y + h / 2 + 9)],
                   fill=accent + (255,))
    canvas.alpha_composite(lay)
    spaced_text(canvas, cx, y + h / 2 + fs * 0.36, text, f, fs * 0.12, (255, 255, 255), shadow=0.6)
    return y + h


def ornament_rule(canvas, cx, y, half, accent, text=None, text_font=None, text_color=None, light=False):
    """Duong ke trang tri, co the kem chu gian khoang o giua: ——◆ TEXT ◆——"""
    if text:
        m, w = spaced_mask(canvas.size, cx, y + text_font.size * 0.35, text, text_font, text_font.size * 0.22)
        fx_mask(canvas, m, text_color, shadow=0.0 if light else 0.6)
        gap = w / 2 + 26
        fade_line(canvas, cx - half, cx - gap, y, accent, 0.95, 2)
        fade_line(canvas, cx + gap, cx + half, y, accent, 0.95, 2)
        for sx in (cx - gap + 8, cx + gap - 8):
            from PIL import Image, ImageDraw
            mm = Image.new("L", canvas.size, 0)
            ImageDraw.Draw(mm).polygon([(sx - 6, y + 1), (sx, y - 5), (sx + 6, y + 1), (sx, y + 7)], fill=255)
            paste_color(canvas, mm, accent)
    else:
        fade_line(canvas, cx - half, cx - 14, y, accent, 0.95, 2)
        fade_line(canvas, cx + 14, cx + half, y, accent, 0.95, 2)
        from PIL import Image, ImageDraw
        mm = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(mm).polygon([(cx - 8, y + 1), (cx, y - 7), (cx + 8, y + 1), (cx, y + 9)], fill=255)
        paste_color(canvas, mm, accent)


def background_v2(o):
    import numpy as np
    from PIL import Image, ImageEnhance
    bg = Image.open(o["background"]).convert("RGB")
    bg = bg_fit(bg, o)
    x = np.linspace(0, 1, W)[None, :]
    y = np.linspace(0, 1, H)[:, None]
    xs = x if o.get("side", "right") == "right" else 1 - x
    if o.get("theme") == "light":
        bg = ImageEnhance.Brightness(bg).enhance(o.get("bg_brightness", 1.0))
        arr = np.asarray(bg).astype(np.float32)
        veil = (np.clip((xs - 0.30) / 0.30, 0, 1) ** 1.2 * o.get("panel_veil", 0.5))[..., None] * np.ones((1, 1, 1))
        cream = np.array([252, 244, 232], dtype=np.float32)
        arr = arr * (1 - veil) + cream * veil
        bottom = np.clip((y - 0.82) / 0.18, 0, 1) ** 1.5 * 0.35 * (1 - np.clip((xs - 0.30) / 0.3, 0, 1))
        arr *= (1 - bottom)[..., None]
    else:
        bg = ImageEnhance.Brightness(bg).enhance(o.get("bg_brightness", 0.92))
        arr = np.asarray(bg).astype(np.float32)
        panel = np.clip((xs - 0.32) / 0.30, 0, 1) ** 1.3 * o.get("panel_darkness", 0.62)
        bottom = np.clip((y - 0.80) / 0.20, 0, 1) ** 1.5 * 0.5
        vign = np.clip(((x - .5) ** 2 + (y - .5) ** 2) * 1.2 - 0.15, 0, 1) * 0.35
        arr *= (1 - np.clip(panel + bottom + vign - panel * bottom, 0, 0.85))[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def layout_v2(o):
    r = float(o.get("panel_ratio", 0.50))  # ti le chieu rong vung chu
    if o.get("side", "right") == "right":
        return int(W * (1 - r)) - 20, W - 60
    return 60, int(W * r) + 20


def static_v2(o):
    """Nen + khoi tieu de + phan trang tri chung. Tra ve (canvas, list_top, list_bottom)."""
    canvas = background_v2(o)
    x0, x1 = layout_v2(o)
    cx, pw = (x0 + x1) // 2, x1 - x0
    light = o.get("theme") == "light"
    accent = hex_rgb(o.get("accent", "#E9C46A" if not light else "#8C2A2A"))
    l1, l2 = o["title_line1"].strip(), (o.get("title_line2") or "").strip()
    y = 70
    if o.get("badge"):
        draw_badge(canvas, o["badge"])
    if o.get("kicker"):
        fk = font("serif", 30, 500)
        spaced_text(canvas, cx, y + 34, o["kicker"].upper(), fk, 7, col(o["kicker_color"]), shadow=0 if light else .6)
        y += 52
    if o.get("title_style") == "script_mix":
        f1 = fit_font("serif", l1, pw * 0.8, 74, weight=500, min_size=40)
        fancy_text(canvas, (cx, y + 70), l1, f1, "ms", col(o["title1_color"]), shadow=0 if light else .7)
        if l2:
            f2 = fit_font("script", l2, pw * 0.95, 170, min_size=70)
            y2 = y + 70 + int(f2.size * 0.95)
            fancy_text(canvas, (cx, y2), l2, f2, "ms", col(o["title2_color"]), shadow=0.25 if light else .8)
            y = y2 + 40
        else:
            y = y + 110
    else:  # caps
        f1 = fit_font("serif", l1.upper(), pw * 0.96, 132, weight=800, min_size=56)
        y1 = y + int(f1.size * 0.85)
        fancy_text(canvas, (cx, y1), l1.upper(), f1, "ms", col(o["title1_color"]), shadow=.8,
                   stroke=0 if light else 2)
        y = y1 + 18
        if l2:
            f2 = fit_font("serif", l2.upper(), pw * 0.92, int(f1.size * 0.82), weight=800, min_size=48)
            y2 = y + int(f2.size * 0.9)
            fancy_text(canvas, (cx, y2), l2.upper(), f2, "ms", col(o["title2_color"]), shadow=.8,
                       stroke=0 if light else 2)
            y = y2 + 22
    sub = (o.get("subtitle") or "").strip()
    fsub = font("serif", 30, 600)
    if o.get("banner_style") and sub:
        y = draw_banner(canvas, cx, y + 10, sub.upper(), pw * 0.9, accent) + 28
    else:
        ornament_rule(canvas, cx, y + 18, pw * 0.42, accent, sub.upper() if sub else None, fsub,
                      col(o["subtitle_color"]), light=light)
        y += 58
    # cau trich dan (phia nhan vat, goc duoi)
    q = o.get("quote") or {}
    if q.get("script") or q.get("caps"):
        qx = int(W * 0.75) if o.get("side", "right") == "left" else int(W * 0.25)
        qy = H - (205 if o.get("spectrum_pos") in ("bottom-subject", "bottom-full") else 95)
        qc = col(o.get("quote_color", [255, 255, 255]))
        if q.get("caps"):
            fq2 = font("serif", 46, 700)
            fancy_text(canvas, (qx, qy), q["caps"].upper(), fq2, "ms", "gold", shadow=.8, stroke=2)
            qy -= 62
        if q.get("script"):
            for line in reversed(q["script"].split("\n")):
                fq = fit_font("script", line, W * 0.42, 64, min_size=36)
                fancy_text(canvas, (qx, qy), line, fq, "ms", qc, shadow=.85, stroke=2, stroke_color=(30, 18, 10))
                qy -= int(fq.size * 0.95)
    handle = (o.get("handle") or "").strip()
    if handle:
        fh = font("serif_italic", 38, 700)
        hx, anc = (x1, "rs") if o.get("side", "right") == "right" else (x0, "ls")
        fancy_text(canvas, (hx, H - 42), handle, fh, anc, (255, 255, 255), stroke=3, stroke_color=(25, 25, 25),
                   shadow=0.7)
    bottom = H - (110 if handle else 60)
    return canvas, y + 6, bottom


def list_metrics(o, list_top, list_bottom):
    from PIL import Image, ImageDraw
    x0, x1 = layout_v2(o)
    tracks = o["tracks"]
    n = len(tracks)
    has_sub = any(t.get("subtitle") for t in tracks) and n <= 8
    cols = 1 if n <= o.get("max_single", 12) else 2
    rows = math.ceil(n / cols)
    row_h = min(o.get("row_max", 60) * (1.45 if has_sub else 1), (list_bottom - list_top) / rows)
    fs = int(row_h * (0.40 if has_sub else 0.60))
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    fam = o.get("list_font", "serif")
    pw = x1 - x0
    col_gap = 50
    col_w_max = (pw - (col_gap if cols == 2 else 0)) / cols - 10
    titles = [(t["title"].upper() if o.get("list_upper") else t["title"]) for t in tracks]
    marker_w_f = 1.3 if o.get("marker") in ("arrow",) else 0.0
    min_fs = 27 if cols == 2 else 30
    while True:
        fnum = font("serif", fs, 700)
        num_w = max(d.textlength(o["num_format"].format(i + 1), font=fnum) for i in range(n)) + fs * 0.6
        ft = font(fam, fs, 800 if o.get("list_upper") else 700)  # do theo kieu chu cua bai dang phat (dam nhat)
        tail = fs * 1.6 if o.get("marker") in ("vinyl", "heart") else 0
        widest = max(d.textlength(t, font=ft) for t in titles)
        need = fs * marker_w_f + num_w + widest + tail
        if need <= col_w_max or fs <= min_fs:
            break
        fs -= 1
    row_h = min(row_h, fs * (3.0 if has_sub else 2.0))
    col_w = min(col_w_max, need + 10)
    block_w = col_w * cols + (col_gap if cols == 2 else 0)
    bx = (x0 + x1) / 2 - block_w / 2
    tail_w = fs * 1.6 if o.get("marker") in ("vinyl", "heart") else 0
    title_max = col_w - fs * marker_w_f - num_w - tail_w - 4
    return dict(n=n, cols=cols, rows=rows, row_h=row_h, fs=fs, num_w=num_w, col_w=col_w, bx=bx, title_max=title_max,
                has_sub=has_sub, titles=titles, marker_w=fs * marker_w_f, col_gap=col_gap)


def track_frame_v2(o, static, list_top, list_bottom, current):
    from PIL import ImageDraw
    canvas = static.copy()
    m = list_metrics(o, list_top, list_bottom)
    light = o.get("theme") == "light"
    fam = o.get("list_font", "serif")
    rows_h = m["rows"] * m["row_h"]
    top = list_top + max(0, (list_bottom - list_top - rows_h) * 0.25)
    fs = m["fs"]
    for i, title in enumerate(m["titles"]):
        c, r = divmod(i, m["rows"])
        x = m["bx"] + c * (m["col_w"] + m["col_gap"])
        cy = top + r * m["row_h"] + (m["row_h"] * (0.36 if m["has_sub"] else 0.52))
        cur = i == current
        if cur and o.get("marker") == "arrow":
            draw_arrow(canvas, x, cy - fs * 0.05, fs * 0.6, "gold" if not light else col(o["current_color"]))
        nx = x + m["marker_w"]
        fnum = font("serif", fs, 700)
        fancy_text(canvas, (nx, cy), o["num_format"].format(i + 1), fnum, "lm",
                   col(o["current_color"]) if cur else col(o["num_color"]),
                   shadow=0 if light else .7, alpha=1 if cur else .92)
        tx = nx + m["num_w"]
        ft = font(fam, fs, (800 if o.get("list_upper") else 700) if cur else (700 if o.get("list_upper") else 500))
        title = ellipsize(title, ft, m["title_max"])
        fancy_text(canvas, (tx, cy), title, ft, "lm",
                   col(o["current_color"]) if cur else col(o["text_color"]),
                   shadow=0 if light else .75, alpha=1 if cur else (.95 if light else .88),
                   glow=((255, 210, 120), 10, 0.3) if cur and not light else None)
        if m["has_sub"] and o["tracks"][i].get("subtitle"):
            fsub = font("serif_italic", int(fs * 0.76), 500)
            fancy_text(canvas, (tx, cy + fs * 0.95), o["tracks"][i]["subtitle"], fsub, "lm",
                       col(o.get("sub_color", [220, 210, 195])), shadow=0 if light else .6, alpha=.95)
        if cur and o.get("marker") in ("vinyl", "heart"):
            tw = ImageDraw.Draw(canvas).textlength(title, font=ft)
            if o["marker"] == "vinyl":
                draw_vinyl(canvas, tx + tw + fs * 0.95, cy, fs * 0.62)
            else:
                draw_heart(canvas, tx + tw + fs * 0.7, cy, fs * 0.55)
    return canvas.convert("RGB")


# ----------------------------------------------------------------------------- filter graph
def spectrum_on(cfg):
    return cfg.get("spectrum", "bars") not in (None, False, "none", "tat", "khong")


def spectrum_box(cfg):
    """Kich thuoc + vi tri thanh am thanh cua mau danh sach (dung chung cho filter va kiem tra de len loi)."""
    style = cfg.get("spectrum", "bars")
    sw, sh = int(cfg.get("spectrum_width", 880)), int(cfg.get("spectrum_height", 70))
    side = cfg.get("side", "right")
    pos = cfg.get("spectrum_pos", "bottom-center")
    lay = layout_v2 if cfg.get("style", "tim_vang") != "tim_vang" else layout
    if pos == "bottom-full":  # trai het chieu ngang, chua cho ten kenh o goc phia khung chu
        sw = W - 120 - (480 if (cfg.get("handle") or "").strip() else 0)
    g = dict(style=style, sh=sh)
    if style == "wave":
        g.update(sw=sw, sy=H - 60 - sh * 2, h=sh * 2)
    elif style == "thin":  # vach trang manh moc tu mep duoi (kieu album)
        step = int(cfg.get("spectrum_step", 7))
        bars = max(20, sw // step)
        g.update(step=step, bars=bars, sw=step * bars, gap=max(2, step * 3 // 7), gen_h=int(sh / 0.5),
                 sy=H - sh - 4, h=sh)
    else:  # bars: cot vang co phan chieu (mau tim_vang)
        bars = int(cfg.get("spectrum_bars", 48))
        step = max(6, sw // bars)
        g.update(step=step, bars=bars, sw=step * bars, gap=max(2, step // 3), gen_h=int(sh / 0.47),
                 sy=H - 60 - sh * 2, h=sh * 2)
    sw = g["sw"]
    if pos == "bottom-center":
        sx = (W - sw) // 2
    elif pos == "bottom-full":
        sx = 60 if side == "right" or not (cfg.get("handle") or "").strip() else W - 60 - sw
    elif pos == "bottom-subject":  # duoi chan nhan vat (phia khong co chu)
        sx = 70 if side == "right" else W - 70 - sw
    elif pos == "bottom-right":
        sx = W - 70 - sw
    elif pos == "bottom-left":
        sx = 110 if side == "right" else W - 110 - sw
    else:  # under-list
        x0, x1 = lay(cfg)
        sx = (x0 + x1 - sw) // 2
    if cfg.get("spectrum_y") is not None:  # vi tri doc tuy chinh (mep tren cua thanh cot)
        g["sy"] = int(cfg["spectrum_y"])
    g["sx"] = sx
    g["rect"] = (sx, g["sy"], sx + sw, g["sy"] + g["h"])
    return g


def spectrum_filter(n, cfg, fps, trims=None, vin="[0:v]", aidx=None, vfmt="rgb24", lop=None, post=None, ik=None):
    """vin: nhan hinh nen (mac dinh chuoi khung PNG o dau vao 0); aidx: chi so dau vao cua tung bai nhac.
    lop: chi so dau vao lop theo thoi gian (nut dang ky...); post: filter ve sau cung (vd ass= loi bai hat).
    ik: {'idx': intro_kenh.mov, 'giay': float, 'bg_idx': nen_intro.jpg|None}."""
    aidx = aidx or list(range(1, n + 1))
    on = spectrum_on(cfg)
    parts = []
    ins = "".join(f"[a{i}]" for i in range(1, n + 1))
    trims = trims or [0.0] * n
    for i in range(1, n + 1):
        tr = trims[i - 1]
        cut = f"atrim=start={tr:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.4," if tr > 0 else ""
        parts.append(f"[{aidx[i - 1]}:a]{cut}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
    parts.append(f"{ins}concat=n={n}:v=0:a=1[acat]")
    parts.append("[acat]asplit=2[a][avis]" if on else "[acat]anull[a]")
    parts.append(f"{vin}fps={fps},scale={W}:{H},setsar=1,format={vfmt}[bg]")
    cur = "bg"
    if on:
        g = spectrum_box(cfg)
        sw, sh = g["sw"], g["sh"]
        r, gg, b = (v / 255 for v in hex_rgb(cfg.get("spectrum_color", cfg.get("accent", "#E9C46A"))))
        tint = f"colorchannelmixer=rr={r:.3f}:gg={gg:.3f}:bb={b:.3f}"
        overlap = 1 - (48000 / fps) / 4096
        pre = "highpass=f=80,treble=g=24:f=800,volume=-8dB"
        if g["style"] == "wave":
            parts.append(f"[avis]showwaves=s={sw}x{sh * 2}:mode=cline:rate={fps}:colors=white:scale=cbrt:draw=full,"
                         f"format=rgba,{tint},split[s1][s2]")
        elif g["style"] == "thin":
            parts.append(f"[avis]{pre},"
                         f"showfreqs=s={g['bars'] + 12}x{g['gen_h']}:mode=bar:ascale=log:fscale=log:win_size=4096:"
                         f"rate={fps}:overlap={overlap:.6f}:averaging=2:cmode=combined:colors=white,"
                         f"crop={g['bars']}:{sh}:8:0,scale={sw}x{sh}:flags=neighbor,"
                         f"drawgrid=w={g['step']}:h=1000:t={g['gap']}:c=black@1,"
                         f"colorkey=black:0.05:0,{tint},colorchannelmixer=aa=0.92,split[s1][s2]")
        else:
            parts.append(f"[avis]{pre},"
                         f"showfreqs=s={g['bars'] + 12}x{g['gen_h']}:mode=bar:ascale=log:fscale=log:win_size=4096:"
                         f"rate={fps}:overlap={overlap:.6f}:"
                         f"averaging=2:cmode=combined:colors=white,crop={g['bars']}:{sh}:8:0,"
                         f"scale={sw}x{sh}:flags=neighbor,drawgrid=w={g['step']}:h=1000:t={g['gap']}:c=black@1,"
                         f"colorkey=black:0.05:0,{tint},split[b1][b2]")
            parts.append("[b2]vflip,colorchannelmixer=aa=0.25[bref]")
            parts.append("[b1][bref]vstack,split[s1][s2]")
        parts.append("[s2]boxblur=6:1[glow]")
        parts.append(f"[bg][glow]overlay=x={g['sx']}:y={g['sy']}[bg1]")
        parts.append(f"[bg1][s1]overlay=x={g['sx']}:y={g['sy']}[bg2]")
        cur = "bg2"
    if lop is not None:
        parts.append(f"[{lop}:v]format=yuva420p[lop]")
        parts.append(f"[{cur}][lop]overlay=x=0:y=0[bg3]")
        cur = "bg3"
    if post:
        parts.append(f"[{cur}]{post}[bg4]")
        cur = "bg4"
    if ik is not None:
        if ik.get("bg_idx") is not None:
            parts += _intro_blur_parts(cur, "bg_ik", ik["giay"], fps, static_bg_idx=ik["bg_idx"])
            cur = "bg_ik"
        parts.append(f"[{ik['idx']}:v]format=yuva420p[ikv]")
        parts.append(f"[{cur}][ikv]overlay=x=0:y=0:eof_action=pass[bg5]")
        cur = "bg5"
    parts.append(f"[{cur}]format=yuv420p[v]")
    return ";".join(parts)


def write_ffconcat(path, frames, durations):
    """Moi anh duoc lap lai theo tung doan 1 giay. Neu de 1 anh keo dai ca bai, luong hinh 'nhay coc'
    hang tram giay va FFmpeg don hang nghin khung 1080p cho am thanh -> tran RAM (da gap o giay ~628)."""
    lines = ["ffconcat version 1.0"]
    for f, d in zip(frames, durations):
        n = int(d)
        for _ in range(n):
            lines += [f"file '{f}'", "duration 1"]
        rem = d - n
        if rem > 1e-6:
            lines += [f"file '{f}'", f"duration {rem:.6f}"]
    lines.append(f"file '{frames[-1]}'")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")



# ----------------------------------------------------------------------------- video bai le (nen dong AI)
# 1 bai nhac + 1 clip nen chuyen dong (khung dau = khung cuoi de lap lien mach).
# Claude tao overlay.png (tieu de, ten kenh, thanh tien trinh) + render_plan.json; may nguoi dung tai clip,
# lap clip suot bai, chong overlay + spectrum + thanh tien trinh chay + dong ho thoi gian.
SINGLE_DEFAULTS = {
    "layout": "left", "accent": "#E9C46A", "veil": 0.72, "fps": 30, "crf": 20, "preset": "veryfast",
    "spectrum_width": 560, "spectrum_height": 64, "spectrum_bars": 40, "motion_loop": "seamless",
    "bg_brightness": 1.0, "fade_in": 1.5, "fade_out": 3.0,
}
TIME_FONT = "Montserrat-SemiBold-tinh.ttf"   # ban tinh (khong phai variable) cho drawtext cua FFmpeg


def load_single(path):
    pj = Path(path).resolve()
    cfg = dict(SINGLE_DEFAULTS)
    cfg.update(json.loads(pj.read_text(encoding="utf-8-sig")))
    base = pj.parent
    for k in ("background", "audio", "motion_file"):
        if cfg.get(k) and not Path(cfg[k]).is_absolute():
            cfg[k] = str(base / cfg[k])
    for c in cfg.get("motion_clips") or []:
        if c.get("file") and not Path(c["file"]).is_absolute():
            c["file"] = str(base / c["file"])
    if not cfg.get("project_dir"):
        cfg["project_dir"] = str(HERE.parent / ascii_slug(cfg.get("output_name") or cfg["title"]))
    return cfg


def single_geometry(cfg):
    """Toa do cac thanh phan theo layout: left | center | right."""
    lay = cfg.get("layout", "left")
    m = 110
    g = {"bar_x0": m, "bar_x1": W - m, "bar_y": 988, "time_y": 1036}
    sw = int(cfg["spectrum_width"])
    sh = int(cfg["spectrum_height"])
    if lay == "center":
        g.update(text_x=W // 2, anchor="ms", kicker_y=716, title_y=808, sub_y=872,
                 spec_x=(W - sw) // 2, spec_y=958 - sh, max_w=1500)
    elif lay == "right":
        g.update(text_x=W - m, anchor="rs", kicker_y=790, title_y=880, sub_y=944,
                 spec_x=m, spec_y=958 - sh, max_w=1080)
    else:
        g.update(text_x=m, anchor="ls", kicker_y=790, title_y=880, sub_y=944,
                 spec_x=W - m - sw, spec_y=958 - sh, max_w=1080)
    if cfg.get("text_max_w"):
        g["max_w"] = int(cfg["text_max_w"])
    if lay != "center" and cfg.get("spectrum_pos") == "under-text":
        g["spec_x"] = m if lay == "left" else W - m - sw
    return g


def single_overlay(cfg, dur, with_progress=True, show_handle=True):
    """Lop RGBA 1920x1080: lop toi duoi day, tieu de, dong phu, ten kenh, ranh thanh tien trinh, tong thoi gian."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    g = single_geometry(cfg)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # lop toi: tu 52% chieu cao xuong day, them 1 chut o goc tren co ten kenh
    a = np.zeros((H, W), dtype=np.float32)
    y = np.arange(H, dtype=np.float32)
    t = np.clip((y - H * 0.50) / (H * 0.50), 0, 1) ** 1.6
    a += (t * float(cfg["veil"]))[:, None]
    top = np.clip((150 - y) / 150, 0, 1) ** 2 * 0.45
    a = np.maximum(a, top[:, None])
    if cfg.get("layout", "left") != "center":     # toi them phia co chu
        x = np.arange(W, dtype=np.float32)
        side = np.clip((W * 0.62 - x) / (W * 0.62), 0, 1) if cfg.get("layout", "left") == "left" \
            else np.clip((x - W * 0.38) / (W * 0.62), 0, 1)
        a = np.maximum(a, (side[None, :] ** 1.4) * (t[:, None] ** 0.6) * float(cfg["veil"]) * 0.9)
    veil = np.zeros((H, W, 4), dtype=np.uint8)
    veil[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    ov.alpha_composite(Image.fromarray(veil, "RGBA"))
    acc = hex_rgb(cfg["accent"])
    cream = (250, 240, 222)
    tx, anc = g["text_x"], g["anchor"]
    if cfg.get("kicker"):
        spaced_text(ov, tx, g["kicker_y"], cfg["kicker"].upper(), font("sans", 26, 600), 7, acc, anchor=anc, shadow=0.8)
    title = cfg["title"]
    tf = fit_font("serif", title, g["max_w"], 104, weight=700, min_size=54)
    fancy_text(ov, (tx, g["title_y"]), title, tf, {"ls": "ls", "ms": "ms", "rs": "rs"}[anc], "gold", shadow=0.85,
               glow=((255, 200, 120), 14, 0.22))
    if cfg.get("subtitle"):
        sf = fit_font("script", cfg["subtitle"], g["max_w"], 62, min_size=34)
        fancy_text(ov, (tx, g["sub_y"]), cfg["subtitle"], sf, anc, cream, shadow=0.8)
    if cfg.get("handle") and show_handle:
        hf = font("sans", 28, 600)
        d = ImageDraw.Draw(Image.new("L", (10, 10)))
        hw = d.textlength(cfg["handle"], font=hf)
        hx = W - 70
        fancy_text(ov, (hx, 78), cfg["handle"], hf, "rs", (255, 255, 255), shadow=0.8, alpha=0.92)
        draw_heart(ov, int(hx - hw - 26), 68, 22)
    if with_progress:
        x0, x1, by = g["bar_x0"], g["bar_x1"], g["bar_y"]
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle((x0, by, x1, by + 6), radius=3, fill=(255, 255, 255, 70))
        tfnt = font("sans", 26, 600)
        fancy_text(ov, (x1, g["time_y"]), fmt_time(dur), tfnt, "rs", (255, 255, 255), shadow=0.7, alpha=0.85)
    return ov


def single_clips(cfg):
    """Danh sach clip nen: [{'url','file','duration','hat','loop'}]. Tuong thich kieu cu motion_url / motion_file."""
    clips = [dict(c) for c in (cfg.get("motion_clips") or [])]
    if not clips and (cfg.get("motion_url") or cfg.get("motion_file")):
        clips = [{"url": cfg.get("motion_url") or "", "file": cfg.get("motion_file"), "hat": True,
                  "loop": cfg.get("motion_loop", "seamless")}]
    for c in clips:
        if c.get("file") and Path(c["file"]).exists() and not c.get("duration"):
            c["duration"] = ffprobe(c["file"])[0]
        c["duration"] = float(c.get("duration") or 8)
    return clips


# ----------------------------------------------------------------------------- lop theo thoi gian + hat bay
# Dung chung cho video bai le (mode bai_le) va playlist nen dong (mode playlist_dong):
#  - lop theo thoi gian: cac anh RGBA 1920x1080 hien trong [bat dau, ket thuc] co mo dan (loi bai hat, ten bai,
#    khung mo dau, nut dang ky, khau hieu). Ghep thanh 1 chuoi PNG doc bang concat demuxer.
#  - hat bay: clip RGBA lap 10 giay (canh hoa roi, lap lanh, dom sang) ve san tren cloud.
SUB_TEXT = {"es": "SUSCRÍBETE", "en": "SUBSCRIBE", "vi": "ĐĂNG KÝ", "pt": "INSCREVA-SE", "it": "ISCRIVITI"}


def _ts_lyr(s):
    s = s.strip().replace(",", ".")
    parts = s.split(":")
    v = 0.0
    for p in parts:
        v = v * 60 + float(p)
    return v


def parse_lyrics(path):
    """.lrc / .srt / .vtt (ca phu de tu dong cua YouTube) -> [(bat dau, ket thuc, cau)]."""
    txt = Path(path).read_text(encoding="utf-8-sig", errors="ignore")
    ext = Path(path).suffix.lower()
    out = []
    junk = re.compile(r"^\s*(\[(m[uú]sica|music|aplausos|applause|risas)\]|♪+|\(m[uú]sica\))\s*$", re.I)
    if ext == ".lrc":
        ents = []
        for line in txt.splitlines():
            tags = re.findall(r"\[(\d{1,2}:\d{2}(?:[.:]\d{1,3})?)\]", line)
            text = re.sub(r"\[[^\]]*\]", "", line).strip()
            for tg in tags:
                ents.append((_ts_lyr(tg), text))
        ents.sort()
        for i, (t, text) in enumerate(ents):
            if not text or junk.match(text):
                continue
            end = ents[i + 1][0] if i + 1 < len(ents) else t + 5
            out.append((t, min(end, t + 9), text))
        return out
    cue = re.compile(r"((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})")
    blocks = re.split(r"\n\s*\n", txt.replace("\r", ""))
    for b in blocks:
        lines = b.strip().split("\n")
        for k, l in enumerate(lines):
            m = cue.search(l)
            if m:
                a, e = _ts_lyr(m.group(1)), _ts_lyr(m.group(2))
                body = [re.sub(r"<[^>]+>", "", x).strip() for x in lines[k + 1:]]
                body = [x for x in body if x and not junk.match(x)]
                if body and e - a >= 0.25:
                    text = body[-1] if ext == ".vtt" else " ".join(body)   # vtt tu dong: dong cuoi la dong moi
                    out.append((a, e, re.sub(r"\s+", " ", text)))
                break
    merged = []
    for a, e, t in sorted(out):
        if merged and merged[-1][2] == t and a - merged[-1][1] < 1.0:
            merged[-1] = (merged[-1][0], max(e, merged[-1][1]), t)
        else:
            merged.append((a, e, t))
    for i in range(len(merged) - 1):                       # khong chong len cau sau
        a, e, t = merged[i]
        merged[i] = (a, min(e, merged[i + 1][0]), t)
    return [m for m in merged if m[1] - m[0] >= 0.3]


def find_lyrics(audio):
    """Tim file loi canh file nhac: <ten>.lrc / .srt / .vtt / <ten>.es.vtt ..."""
    p = Path(audio)
    try:
        files = lyric_files(p)
    except OSError:
        files = []
    rank = {".lrc": 1, ".srt": 2, ".vtt": 3}
    files.sort(key=lambda f: (0 if ".khop." in f.name.lower() else 1, rank.get(f.suffix.lower(), 9), f.name))
    return files[0] if files else None


def glob_escape(s):
    return re.sub(r"([\[\]\*\?])", r"[\1]", s)


def wrap_text(text, fnt, max_w, max_lines=2):
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=fnt) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:                         # can bang lai thanh max_lines dong
        n = len(words)
        per = math.ceil(n / max_lines)
        lines = [" ".join(words[i:i + per]) for i in range(0, n, per)]
    return lines


def _fit_lines(text, family, weight, start, min_size, max_w, max_lines=2):
    size = start
    while True:
        f = font(family, size, weight)
        lines = wrap_text(text, f, max_w, max_lines)
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("L", (8, 8)))
        if all(d.textlength(l, font=f) <= max_w for l in lines) or size <= min_size:
            return f, lines
        size -= 2


def img_lyric(text, style, cfg):
    """1 cau loi bai hat. style 'hop' = CHU HOA trong hop toi (kieu Besame Mucho), 'thuong' = chu thuong trang co bong."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bottom = H - int(cfg.get("lyrics_margin", 62))
    if style == "hop":
        f, lines = _fit_lines(text.upper(), "cond", 600, 62, 40, 1500)
        lh = int(f.size * 1.18)
        d = ImageDraw.Draw(im)
        widths = [d.textlength(l, font=f) for l in lines]
        bw = max(widths) + 56
        bh = lh * len(lines) + 26
        x0, y0 = (W - bw) / 2, bottom - bh
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=12, fill=(0, 0, 0, 150))
        im.alpha_composite(box)
        for i, l in enumerate(lines):
            fancy_text(im, (W / 2, y0 + 13 + lh * i + lh * 0.80), l, f, "ms", (255, 255, 255), shadow=0.5)
    else:
        f, lines = _fit_lines(text, "sans", 500, 54, 38, 1450)
        lh = int(f.size * 1.28)
        y = bottom - lh * (len(lines) - 1) - 8
        for i, l in enumerate(lines):
            fancy_text(im, (W / 2, y + lh * i), l, f, "ms", (255, 255, 255), shadow=1.0, stroke=0)
    return im


def _bell(canvas, cx, cy, s, color=(255, 255, 255)):
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    d.pieslice((cx - s * 0.42, cy - s * 0.48, cx + s * 0.42, cy + s * 0.36), 180, 360, fill=255)
    d.polygon([(cx - s * 0.42, cy - s * 0.06), (cx + s * 0.42, cy - s * 0.06), (cx + s * 0.55, cy + s * 0.30),
               (cx - s * 0.55, cy + s * 0.30)], fill=255)
    d.ellipse((cx - s * 0.12, cy + s * 0.30, cx + s * 0.12, cy + s * 0.52), fill=255)
    paste_color(canvas, m, color)


def img_subscribe(cfg, corner="br"):
    """Nut dang ky do co chuong (goc duoi phai)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    txt = cfg.get("sub_text") or SUB_TEXT.get(cfg.get("lang", "es"), "SUSCRÍBETE")
    f = font("sans", 36, 800)
    d = ImageDraw.Draw(im)
    tw = d.textlength(txt, font=f)
    bw, bh = int(tw + 120), 78
    x1 = W - 70 if corner == "br" else 70 + bw
    x0, y1 = x1 - bw, H - 70
    y0 = y1 - bh
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 4, y0 + 7, x1 + 4, y1 + 7), radius=16, fill=(0, 0, 0, 120))
    from PIL import ImageFilter
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x1, y1), radius=16, fill=(229, 30, 37, 255))
    _bell(im, x0 + 46, y0 + bh / 2 - 2, 40)
    fancy_text(im, (x0 + 84, y0 + bh / 2 + 13), txt, f, "ls", (255, 255, 255), shadow=0)
    return im


def _gradient_text(canvas, xy, text, fnt, anchor, colors, stroke=4, stroke_color=(25, 10, 40), glow=None):
    """Chu to mau chuyen ngang (vd khau hieu nhieu mau kieu Boleros Romanticos)."""
    import numpy as np
    from PIL import Image, ImageChops, ImageFilter
    base = text_layer(canvas.size, xy, text, fnt, anchor)
    bb = base.getbbox()
    if not bb:
        return
    sh = text_layer(canvas.size, (xy[0] + 3, xy[1] + 6), text, fnt, anchor, stroke=stroke + 2).filter(ImageFilter.GaussianBlur(6))
    paste_color(canvas, sh, (0, 0, 0), 0.75)
    if glow:
        paste_color(canvas, base.filter(ImageFilter.GaussianBlur(14)), glow, 0.5)
    if stroke:
        st = text_layer(canvas.size, xy, text, fnt, anchor, stroke=stroke)
        paste_color(canvas, ImageChops.subtract(st, base), stroke_color)
    x0, x1 = bb[0], bb[2]
    xs = np.linspace(0, 1, max(2, x1 - x0))
    cols = np.array(colors, dtype=np.float32)
    seg = (len(cols) - 1) * xs
    i0 = np.clip(seg.astype(int), 0, len(cols) - 2)
    fr = (seg - i0)[:, None]
    row = cols[i0] * (1 - fr) + cols[i0 + 1] * fr
    grad = np.zeros((canvas.size[1], canvas.size[0], 3), dtype=np.uint8)
    grad[:, x0:x1] = row[None, :, :].astype(np.uint8)
    layer = Image.fromarray(grad, "RGB").convert("RGBA")
    layer.putalpha(base)
    canvas.alpha_composite(layer)


def img_slogan(text, cfg):
    im = Image_new()
    f = fit_font("sans", text, 1300, 84, weight=800, min_size=48)
    _gradient_text(im, (W / 2, H - 78), text, f, "ms",
                   cfg.get("slogan_colors") or [(64, 224, 255), (120, 255, 120), (255, 236, 80), (255, 90, 200)],
                   glow=(255, 255, 255))
    return im


def Image_new():
    from PIL import Image
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def _noise1d(n, scale, rng):
    import numpy as np
    k = max(2, int(n / scale))
    pts = rng.uniform(-1, 1, k + 2)
    xs = np.linspace(0, k, n)
    i = xs.astype(int)
    f = xs - i
    f = f * f * (3 - 2 * f)
    return pts[i] * (1 - f) + pts[i + 1] * f


def brush_mask(w, h, seed=1):
    """Vet co (brush stroke) mep xu xi, 2 dau co soi kho."""
    import numpy as np
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), dtype=np.float32)
    top = h * 0.10 + _noise1d(w, 40, rng) * h * 0.07
    bot = h * 0.90 + _noise1d(w, 40, rng) * h * 0.07
    yy = np.arange(h)[:, None]
    m[(yy >= top[None, :]) & (yy <= bot[None, :])] = 1.0
    # dau trai / phai: tung soi co dai ngan khac nhau
    for side in (0, 1):
        for y in range(h):
            L = int(abs(rng.normal(0, 0.05)) * w + rng.uniform(0, 0.03) * w)
            if side == 0:
                m[y, :L] = 0
            else:
                m[y, w - L:] = 0
    streak = rng.uniform(0, 1, (h, 1)) < 0.12                     # vai soi kho mo hon
    m = np.where(streak, m * 0.55, m)
    img = Image.fromarray((m * 255).astype("uint8"), "L").filter(ImageFilter.GaussianBlur(1.2))
    return img


def img_callout(text, variant, side, cfg, idx=0):
    """Ten bai hien luc dau moi bai (kieu '10 Boleros'): vet co trang + chu viet tay, vet co xanh chuoi + CHU HOA,
    hoac chu vang co lap lanh."""
    from PIL import Image, ImageDraw
    im = Image_new()
    d = ImageDraw.Draw(im)
    y_base = H - int(cfg.get("callout_day", 170))
    if variant == "vang":
        f = fit_font("cond", text.upper(), 1000, 88, weight=600, min_size=48)
        x = 90 if side == "left" else W - 90
        anc = "ls" if side == "left" else "rs"
        fancy_text(im, (x, y_base + 20), text.upper(), f, anc, "gold", shadow=0.9, stroke=3, glow=((255, 200, 90), 16, 0.35))
        tw = d.textlength(text.upper(), font=f)
        sx = x - 20 if side == "left" else x - tw - 20
        for k in range(4):
            draw_sparkle(im, int(sx + (k + 0.5) * tw / 4 + 20), int(y_base - 70 - (k % 2) * 18), 10 + (k % 2) * 5)
        return im
    if variant == "trang":
        f = fit_font("brush", text, 900, 80, min_size=44)
        if not font_has(f, text):
            f = fit_font("serif_italic", text, 900, 66, weight=600, min_size=40)
        ink, color = (34, 26, 22), (252, 250, 246)
    else:   # xanh: but da quang xanh chuoi + CHU HOA
        text = text.upper()
        f = fit_font("cond", text, 900, 74, weight=600, min_size=42)
        ink, color = (20, 40, 10), (196, 236, 96)
    tw = d.textlength(text, font=f)
    bw, bh = int(tw + 110), int(f.size * 1.55)
    mask = brush_mask(bw, bh, seed=31 + idx)
    x0 = 60 if side == "left" else W - 60 - bw
    y0 = y_base - bh + 22
    layer = Image.new("RGBA", (bw, bh), color + (0,))
    layer.putalpha(mask)
    sh = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    sh.putalpha(mask.point(lambda v: int(v * 0.45)))
    im.alpha_composite(sh, (x0 + 6, y0 + 8))
    im.alpha_composite(layer, (x0, y0))
    fancy_text(im, (x0 + bw / 2, y0 + bh * 0.70), text, f, "ms", ink, shadow=0)
    return im


def font_has(f, text):
    try:
        from fontTools.ttLib import TTFont  # noqa: F401
    except Exception:
        pass
    try:
        missing = [c for c in set(text) if c.strip() and f.getmask(c).getbbox() is None]
        return not missing
    except Exception:
        return True


def draw_sparkle(canvas, cx, cy, r, color=(255, 246, 220), alpha=1.0):
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    d.polygon([(cx, cy - r), (cx + r * 0.18, cy), (cx, cy + r), (cx - r * 0.18, cy)], fill=255)
    d.polygon([(cx - r, cy), (cx, cy - r * 0.18), (cx + r, cy), (cx, cy + r * 0.18)], fill=255)
    paste_color(canvas, m.filter(ImageFilter.GaussianBlur(r * 0.5)), color, 0.8 * alpha)
    paste_color(canvas, m, color, alpha)


def img_intro_card(cfg):
    """The mo dau kieu 'Grandes BOLEROS de Mexico': ten kenh + dong viet tay + CHU TO vang noi khoi + dong 3 (co the 3 mau)
    + khau hieu co tim. Dat o phia `side` (mac dinh phai)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    im = Image_new()
    side = cfg.get("side", "right")
    cx = int(W * 0.72) if side == "right" else int(W * 0.28)
    # lop toi tron sau chu
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - cx) / 620) ** 2 + ((yy - H * 0.50) / 470) ** 2)
    a = np.clip(1.15 - r, 0, 1) ** 1.4 * 0.62
    veil = np.zeros((H, W, 4), np.uint8)
    veil[..., 3] = (a * 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(veil, "RGBA"))
    y = 190
    if cfg.get("handle") or cfg.get("brand"):
        bt = cfg.get("brand") or cfg["handle"].lstrip("@")
        bf = fit_font("serif", bt, 640, 46, weight=700, min_size=28)
        fancy_text(im, (cx, y), bt, bf, "ms", "gold", shadow=0.8)
        d = ImageDraw.Draw(im)
        bw = d.textlength(bt, font=bf)
        for sgn in (-1, 1):
            x_a = cx + sgn * (bw / 2 + 24)
            d.line((x_a, y - 14, x_a + sgn * 120, y - 14), fill=(236, 196, 110, 230), width=2)
        y += 40
    l1 = cfg.get("title_line1", "")
    l2 = cfg.get("title_line2", "")
    l3 = cfg.get("title_line3", "")
    if l1:
        f1 = fit_font("script", l1, 720, 170, min_size=90)
        fancy_text(im, (cx, y + 150), l1, f1, "ms", "gold", shadow=0.9, glow=((255, 210, 120), 22, 0.35))
        y += 150
    if l2:
        t2 = l2.upper()
        f2 = fit_font("serif", t2, 820, 220, weight=900, min_size=100)
        for k in range(10, 0, -1):                                      # khoi 3D nau sam
            fancy_text(im, (cx + k * 0.6, y + 200 + k), t2, f2, "ms", (70 + k * 4, 38 + k * 2, 10), shadow=0)
        fancy_text(im, (cx, y + 200), t2, f2, "ms", "gold", shadow=0.9, stroke=3, stroke_color=(60, 34, 8),
                   glow=((255, 214, 130), 26, 0.3))
        y += 205
    if l3:
        t3 = l3.upper()
        f3 = fit_font("serif", t3, 760, 112, weight=800, min_size=60)
        cols = cfg.get("line3_colors")
        if cols:
            _gradient_text(im, (cx, y + 115), t3, f3, "ms", [tuple(c) for c in cols], stroke=4, stroke_color=(20, 14, 10))
        else:
            fancy_text(im, (cx, y + 115), t3, f3, "ms", (250, 244, 232), shadow=0.9, stroke=3, stroke_color=(30, 20, 10))
        y += 120
    if cfg.get("tagline"):
        tf = font("sans", 34, 700)
        spaced_text(im, cx, y + 70, cfg["tagline"].upper(), tf, 4, (250, 240, 222), anchor="ms", shadow=0.8)
        d = ImageDraw.Draw(Image.new("L", (8, 8)))
        tw = d.textlength(cfg["tagline"].upper(), font=tf) + 4 * len(cfg["tagline"])
        draw_heart(im, int(cx - tw / 2 - 40), y + 58, 30)
        draw_heart(im, int(cx + tw / 2 + 40), y + 58, 30)
        d2 = ImageDraw.Draw(im)
        d2.line((cx - 200, y + 108, cx + 200, y + 108), fill=(236, 196, 110, 220), width=2)
        draw_sparkle(im, cx, y + 108, 12)
    return im


def img_title_card(cfg):
    """Tieu de mo dau kieu videoclip dien anh: ten bai nghieng lon + duong ke + ten ca si gian chu."""
    from PIL import ImageDraw
    im = Image_new()
    y = int(H * 0.80)
    f = fit_font("serif_italic", cfg["title"], 1400, 96, weight=500, min_size=54)
    fancy_text(im, (W / 2, y), cfg["title"], f, "ms", (255, 250, 242), shadow=1.0)
    if cfg.get("artist"):
        d = ImageDraw.Draw(im)
        d.line((W / 2 - 160, y + 34, W / 2 + 160, y + 34), fill=(255, 255, 255, 170), width=2)
        spaced_text(im, W / 2, y + 86, cfg["artist"].upper(), font("sans", 28, 600), 8, (240, 232, 220), anchor="ms",
                    shadow=0.9)
    return im


def img_badge_round(cfg):
    """Huy hieu tron goc tren trai (kieu Renato Valdes / Dios es mi Aliento): anh chan dung tron hoac nen toi,
    chu ky (chu cai dau) vang, ten ca si."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    im = Image_new()
    r = int(cfg.get("badge_radius", 104))
    cx, cy = 40 + r, 34 + r
    size = 2 * r
    disc = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if cfg.get("badge_image") and Path(cfg["badge_image"]).exists():
        ph = cover_fit(Image.open(cfg["badge_image"]).convert("RGB"), size, size,
                       cfg.get("badge_zoom", 1.0), cfg.get("badge_anchor_x", 0.5), cfg.get("badge_anchor_y", 0.3))
        disc = ph.convert("RGBA")
    else:
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        rr = np.sqrt((xx - r) ** 2 + (yy - r * 0.8) ** 2) / r
        c1, c2 = np.array(hex_rgb(cfg.get("badge_color", "#0E4D57"))), np.array((8, 20, 26))
        g = c1[None, None, :] * np.clip(1 - rr * 0.6, 0, 1)[..., None] + c2[None, None, :] * np.clip(rr * 0.6, 0, 1)[..., None]
        disc = Image.fromarray(g.astype("uint8"), "RGB").convert("RGBA")
    # toi phan duoi de chu ten doc ro
    grad = np.zeros((size, size, 4), np.uint8)
    grad[..., 3] = (np.clip((np.arange(size) / size - 0.45) / 0.55, 0, 1) ** 1.2 * 210).astype(np.uint8)[:, None]
    disc.alpha_composite(Image.fromarray(grad, "RGBA"))
    name = cfg.get("artist") or cfg.get("handle", "").lstrip("@")
    words = name.split()
    if words:
        f1 = fit_font("serif", words[0].upper(), size * 0.78, int(r * 0.36), weight=600, min_size=14)
        fancy_text(disc, (r, int(size * 0.80)), words[0].upper(), f1, "ms", (246, 238, 224), shadow=0.7)
        if len(words) > 1:
            rest = " ".join(words[1:]).upper()
            spaced_text(disc, r, int(size * 0.92), rest, font("sans", max(10, int(r * 0.15)), 600), 3,
                        (230, 220, 200), anchor="ms", shadow=0.6)
        ini = "".join(w_[0] for w_ in words[:2]).upper()
        fi = font("script", int(r * 0.62))
        fancy_text(disc, (int(r * 0.36), int(size * 0.40)), ini, fi, "ms", "gold", shadow=0.7)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    disc.putalpha(ImageChops_multiply(disc.split()[3], mask))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - r + 3, cy - r + 6, cx + r + 3, cy + r + 6), fill=(0, 0, 0, 130))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    im.alpha_composite(disc, (cx - r, cy - r))
    ImageDraw.Draw(im).ellipse((cx - r, cy - r, cx + r, cy + r), outline=(232, 196, 120, 255), width=4)
    return im


def ImageChops_multiply(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def img_logo_bug(cfg):
    """Logo goc tren phai kieu 'Besame Mucho': dia than + ten kenh + nhan do dang ky."""
    from PIL import Image, ImageDraw
    im = Image_new()
    name = cfg.get("handle", "").lstrip("@") or cfg.get("artist", "")
    f = font("sans", 32, 700)
    d = ImageDraw.Draw(im)
    tw = d.textlength(name, font=f)
    r = 34
    x1 = W - 56
    tx = x1 - tw
    cx, cy = int(tx - 22 - r), 86
    d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=(255, 255, 255, 235))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(16, 16, 18, 255))
    for rr in range(r - 4, 12, -5):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(70, 70, 74, 255), width=1)
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(214, 40, 48, 255))
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(250, 250, 250, 255))
    fancy_text(im, (tx, cy - 4), name, f, "ls", (255, 255, 255), shadow=0.8)
    st = cfg.get("sub_text") or SUB_TEXT.get(cfg.get("lang", "es"), "SUSCRÍBETE")
    sf = font("sans", 16, 800)
    sw = d.textlength(st, font=sf) + 18
    ImageDraw.Draw(im).rounded_rectangle((tx, cy + 10, tx + sw, cy + 34), radius=4, fill=(222, 30, 38, 255))
    fancy_text(im, (tx + 9, cy + 28), st, sf, "ls", (255, 255, 255), shadow=0)
    return im


# ----------------------------------------------------------------------------- loi bai hat (phu de ASS)
# Loi bai hat cho MOI mau duoc ve bang phu de ASS (libass co san trong FFmpeg cua may nguoi dung) thay vi hang
# tram anh PNG: 1 file loi.ass nho, mo dan muot o 30 hinh/giay, khong lam phinh so file phai chuyen ve may.
# Bo cuc hoc tu cac kenh dan dau:
#   duoi          : giua, sat day (Renato Valdes, Golden Heart Ballads, Botuna)
#   duoi_nhan_vat : 4 mau danh sach - giua nua khung phia nhan vat, sat day (Golden Heart: danh sach + loi)
#   cho_spectrum  : nghe_nhac - loi chiem cho thanh am thanh, doi xung voi tieu de (thanh am thanh tu tat)
#   canh          : giua chieu cao, canh trai/phai, chu nghieng lon (Naile)
#   hop           : CHU HOA trong hop toi bo goc (Besame Mucho)
# Font tinh (tao tu font bien thien, doi ten ho font theo OFL) - libass doi co chu theo usWinAscent+usWinDescent:
# co chu ASS S <=> em = S * ti_le (da do: do rong chu libass == PIL tung pixel).
LOI_FONT = {   # khoa: (file, ten ho font, ti le em/co ASS, phan duoi dong (descent), chieu cao chu HOA)
    "serif": ("LoiSerif-SemiBold.ttf", "Loi Serif", 0.70922, 0.178, 0.5021),
    "serif_i": ("LoiSerif-Italic.ttf", "Loi Serif Italic", 0.70922, 0.178, 0.5021),
    "cond": ("LoiCond-SemiBold.ttf", "Loi Cond", 0.58754, 0.2215, 0.4759),
    "sans": ("LoiSans-SemiBold.ttf", "Loi Sans", 0.6402, 0.29, 0.4481),
}
LOI_LAYOUTS = ("duoi", "duoi_nhan_vat", "cho_spectrum", "canh", "hop", "ost")
LOI_ALIAS = {"thuong": "duoi", "giua_duoi": "duoi", "trai": "canh", "phai": "canh"}


def lyric_offset(audio, lyr):
    """Loi tai tu YouTube (chua .khop) cua bai da bi lam-sach cat doan noi dau: lech dung doan da cat."""
    orig = Path(audio).parent / "_ban_goc" / Path(audio).name
    if orig.exists() and ".khop." not in Path(lyr).name.lower():
        return ffprobe(orig)[0] - ffprobe(audio)[0]
    return 0.0


def clean_lyric(s):
    s = re.sub(r"(>>|♪|♫|\[[^\]]*\])", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—")
    if s[:1].islower():
        s = s[0].upper() + s[1:]
    return s


def song_cues(t, trim, dur):
    """Loi 1 bai -> ([(bat dau, ket thuc, cau)] theo thoi gian TRONG video cua bai (da tru trim_start), file loi)."""
    lyr = t.get("lyrics") or find_lyrics(t["audio"])
    if not lyr or not Path(lyr).exists():
        return [], None
    off = t.get("lyrics_offset")
    if off is None:
        off = lyric_offset(t["audio"], lyr)
    sh = float(trim or 0) + float(off)
    out = []
    for a, e, text in parse_lyrics(lyr):
        a, e, text = a - sh, e - sh, clean_lyric(text)
        if not text or e <= 0.3 or a >= dur - 0.3:
            continue
        out.append((max(0.0, a), min(e, dur - 0.1), text))
    return out, str(lyr)


def lyric_layout(cfg, default):
    v = cfg.get("loi", cfg.get("lyrics_style"))
    if v is False or v in ("tat", "khong", "none"):
        return None
    v = LOI_ALIAS.get(v, v) if isinstance(v, str) else None
    return v if v in LOI_LAYOUTS else default


def _loi_font(fam, ass_size):
    from PIL import ImageFont
    fn, _, ratio, _, _ = LOI_FONT[fam]
    return ImageFont.truetype(str(FONTS / fn), ass_size * ratio)


def _loi_wrap(text, fam, size, min_size, max_w, max_lines):
    """Chia dong theo do rong that (2 dong thi chia can bang), thu nho chu toi min_size neu van tran."""
    words = text.split()
    while True:
        f = _loi_font(fam, size)
        wd = lambda s: f.getlength(s)
        if wd(text) <= max_w or len(words) < 2:
            lines = [text]
        else:
            lines = wrap_text(text, f, max_w, max_lines)
            if len(lines) == 2:          # can bang 2 dong: chon diem cat cho dong dai nhat ngan nhat
                best = min(range(1, len(words)),
                           key=lambda k: max(wd(" ".join(words[:k])), wd(" ".join(words[k:]))))
                lines = [" ".join(words[:best]), " ".join(words[best:])]
        widths = [wd(l) for l in lines]
        if (len(lines) <= max_lines and max(widths) <= max_w) or size <= min_size:
            return size, lines, widths
        size -= 2


def loi_geometry(cfg, bo_cuc):
    """Vi tri + co chu cua loi theo bo cuc. an = can le ASS (1..9), (x, y) = diem neo."""
    g = dict(fam="serif", size=int(cfg.get("loi_co", 58)), min_size=40, lines=2, upper=False, box=False)
    if bo_cuc == "duoi_nhan_vat":            # mau danh sach: nua khung phia nhan vat
        x0, x1 = layout(cfg) if cfg.get("style", "tim_vang") == "tim_vang" else layout_v2(cfg)
        a, b = (0, x0) if cfg.get("side", "right") == "right" else (x1, W)
        g.update(an=2, x=(a + b) // 2, y=H - int(cfg.get("loi_le_duoi", 62)), max_w=(b - a) - 120,
                 size=int(cfg.get("loi_co", 54)), min_size=36)
    elif bo_cuc == "cho_spectrum":           # nghe_nhac: doi xung voi khoi tieu de
        sg = single_geometry(cfg)
        lay = cfg.get("layout", "left")
        if lay == "center":
            g.update(an=2, x=W // 2, y=sg["kicker_y"] - 58, max_w=1500)
        else:
            from PIL import Image, ImageDraw
            d = ImageDraw.Draw(Image.new("L", (8, 8)))
            tf = fit_font("serif", cfg.get("title", ""), sg["max_w"], 104, weight=700, min_size=54)
            tw = d.textlength(cfg.get("title", ""), font=tf)
            if cfg.get("subtitle"):
                sf = fit_font("script", cfg["subtitle"], sg["max_w"], 62, min_size=34)
                tw = max(tw, d.textlength(cfg["subtitle"], font=sf))
            room = W - 110 - max(110 + tw + 70, W * 0.46)
            g.update(an=3 if lay == "left" else 1, x=W - 110 if lay == "left" else 110, y=958,
                     max_w=int(max(560, room)))
        g.update(size=int(cfg.get("loi_co", 54)), min_size=38)
    elif bo_cuc == "canh":                   # Naile: giua chieu cao, 1 ben
        phai = cfg.get("loi_phia", "trai") in ("phai", "right")
        g.update(an=6 if phai else 4, x=W - 120 if phai else 120, y=int(H * float(cfg.get("loi_y", 0.52))),
                 max_w=int(cfg.get("loi_rong", 820)), fam="serif_i", size=int(cfg.get("loi_co", 68)),
                 min_size=46, lines=3)
    elif bo_cuc == "hop":                    # Besame Mucho: CHU HOA trong hop toi
        g.update(an=2, x=W // 2, y=H - int(cfg.get("lyrics_margin", 62)) - 14, max_w=1440, fam="cond",
                 size=int(cfg.get("loi_co", 62)), min_size=40, upper=True, box=True)
    elif bo_cuc == "ost":                    # ost_bac: duoi dong phu, can trai, chu khong chan
        th = cfg.get("ost_thanh")
        has_th = isinstance(th, (list, tuple)) and len(th) == 2
        y_def = 856 if has_th else 878
        max_w = int(cfg.get("loi_rong", 800))
        if has_th and "loi_rong" not in cfg.get("_raw_keys", ()):
            max_w = min(max_w, max(360, int(th[1]) - 124 - 16))
        g.update(an=1, x=124, y=int(cfg.get("loi_y_ost", y_def)), max_w=max_w, fam="sans",
                 size=int(cfg.get("loi_co", 46)), min_size=32)
    else:                                    # duoi
        g.update(an=2, x=W // 2, y=H - int(cfg.get("loi_le_duoi", 66)), max_w=1500)
    return g


def loi_rect(g):
    """Hop bao gan dung (2-3 dong o co chu goc) de kiem tra de len thanh am thanh."""
    h = g["lines"] * g["size"] + 16
    mw, x, y = g["max_w"], g["x"], g["y"]
    xs = {1: (x, x + mw), 4: (x, x + mw), 7: (x, x + mw), 3: (x - mw, x), 6: (x - mw, x), 9: (x - mw, x)}
    a, b = xs.get(g["an"], (x - mw / 2, x + mw / 2))
    if g["an"] in (4, 5, 6):
        return (a, y - h / 2, b, y + h / 2)
    return (a, y - h, b, y + 10)


def rect_hit(r1, r2, pad=12):
    return not (r1[2] + pad <= r2[0] or r2[2] + pad <= r1[0] or r1[3] + pad <= r2[1] or r2[3] + pad <= r1[1])


def lyric_veil(bo_cuc, cfg):
    """Lop toi rat nhe sau vung loi (video nen dong/anh sang van doc ro). None neu bo cuc khong can."""
    import numpy as np
    from PIL import Image
    a = float(cfg.get("loi_nen_toi", 0.42))
    if a <= 0 or bo_cuc not in ("duoi", "canh"):
        return None
    if bo_cuc == "duoi":
        y = np.arange(H, dtype=np.float32)
        m = (np.clip((y - H * 0.70) / (H * 0.30), 0, 1) ** 1.4 * a)[:, None] * np.ones((1, W), np.float32)
    else:
        x = np.arange(W, dtype=np.float32)
        t = np.clip((W * 0.50 - x) / (W * 0.50), 0, 1) if cfg.get("loi_phia", "trai") not in ("phai", "right") \
            else np.clip((x - W * 0.50) / (W * 0.50), 0, 1)
        y = np.arange(H, dtype=np.float32)
        v = 1 - np.clip(np.abs(y - H * float(cfg.get("loi_y", 0.52))) / (H * 0.42), 0, 1)
        m = (t[None, :] ** 1.3) * (v[:, None] ** 0.8) * a * 0.85
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 3] = (np.clip(m, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _ass_t(t):
    cs = int(round(max(0.0, t) * 100))
    h, r = divmod(cs, 360000)
    m, r = divmod(r, 6000)
    s, c = divmod(r, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def _ass_txt(s):
    return s.replace("\\", "/").replace("{", "(").replace("}", ")")


def _ass_col(rgb, a=0):            # &HAABBGGRR, a: 0 = dac, 255 = trong suot
    r, g, b = rgb
    return f"&H{int(a):02X}{b:02X}{g:02X}{r:02X}"


def _ass_round_rect(x0, y0, x1, y1, r):
    x0, y0, x1, y1, r = (int(round(v)) for v in (x0, y0, x1, y1, r))
    return (f"m {x0 + r} {y0} l {x1 - r} {y0} b {x1} {y0} {x1} {y0} {x1} {y0 + r} l {x1} {y1 - r} "
            f"b {x1} {y1} {x1} {y1} {x1 - r} {y1} l {x0 + r} {y1} b {x0} {y1} {x0} {y1} {x0} {y1 - r} "
            f"l {x0} {y0 + r} b {x0} {y0} {x0} {y0} {x0 + r} {y0}")


def write_lyrics_ass(out, cues, cfg, bo_cuc):
    """cues: [(bat dau, ket thuc, cau)] theo thoi gian VIDEO -> khung/loi.ass + khung/fonts.
    Tra ve chuoi filter FFmpeg (duong dan tuong doi, khong dau cach) hoac None."""
    if not cues or not bo_cuc:
        return None
    kh = Path(out) / "khung"
    g = loi_geometry(cfg, bo_cuc)
    fam = g["fam"]
    fn, family, ratio, desc, cap = LOI_FONT[fam]
    eff = "thuong" if g["box"] else str(cfg.get("loi_hieu_ung", "karaoke_tan")).lower()
    if eff not in ("karaoke_tan", "tan_mo", "thuong"):
        eff = "karaoke_tan"
    default_col = "#FFEAC8" if (bo_cuc == "ost" and eff != "thuong") else "#FFFAF0"
    color = _ass_col(hex_rgb(cfg.get("loi_mau", default_col)))
    sec_color = _ass_col(hex_rgb(cfg.get("loi_mau_cho", "#DCDCDC")), int(cfg.get("loi_mo_cho", 0x6A))) \
        if eff == "karaoke_tan" else color
    halo = _ass_col((14, 10, 6), 0x50)
    styles = [f"Style: Loi,{family},{g['size']},{color},{sec_color},{halo},&H96000000,0,0,0,0,100,100,0,0,1,"
              f"{0 if g['box'] else 3},{1 if g['box'] else 1.5},{g['an']},0,0,0,1"]
    if g["box"]:
        styles.append("Style: Hop,Loi Cond,20,&H69000000,&H69000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,"
                      "1,0,0,7,0,0,0,1")
    troi = int(cfg.get("loi_troi", 18))
    nhoe_cuoi = float(cfg.get("loi_nhoe_cuoi", 7))
    ev = []
    cues = sorted(cues)
    for i, (a, e, text) in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else None
        if nxt is not None and 0 < nxt - e < 0.4:      # khe ngan giua 2 cau: noi lien, khong nhap nhay
            e = nxt
        if e - a < 0.5:
            e = a + 0.5 if nxt is None else min(a + 0.5, max(nxt, a + 0.3))
        if g["upper"]:
            text = text.upper()
        size, lines, widths = _loi_wrap(text, fam, g["size"], g["min_size"], g["max_w"], g["lines"])
        dur_ms = int((e - a) * 1000)
        if eff in ("karaoke_tan", "tan_mo"):
            fi = min(240, dur_ms // 4)
            fo = min(480, max(240, dur_ms // 4))
            blur_start = max(0, dur_ms - fo - 40)
            x0_, y0_ = int(g["x"]), int(g["y"])
            pos_tag = f"\\move({x0_},{y0_ + troi // 2},{x0_},{y0_ - (troi - troi // 2)},0,{dur_ms})" \
                if troi else f"\\pos({x0_},{y0_})"
            t_tag = f"\\t({blur_start},{dur_ms},\\blur{nhoe_cuoi:g})" if nhoe_cuoi > 0 else ""
            tag = f"{{\\an{g['an']}{pos_tag}\\fs{size}\\blur1.2\\fad({fi},{fo}){t_tag}}}"
            if eff == "karaoke_tan":
                sweep_cs = min(650, max(15, int((dur_ms / 10.0) * 0.82)))
                line_words = [[w for w in l.split() if w] for l in lines]
                flat = [(li, w) for li, ws in enumerate(line_words) for w in ws]
                if flat:
                    total_ch = sum(max(1, len(w)) for _, w in flat)
                    alloc = [max(1, int(round(sweep_cs * max(1, len(w)) / total_ch))) for _, w in flat]
                    alloc[-1] = max(1, alloc[-1] + (sweep_cs - sum(alloc)))
                    buf = [[] for _ in lines]
                    for (li, w), wcs in zip(flat, alloc):
                        buf[li].append(f"{{\\kf{wcs}}}{_ass_txt(w)}")
                    body = "\\N".join(" ".join(b) for b in buf)
                else:
                    body = "\\N".join(_ass_txt(l) for l in lines)
            else:
                body = "\\N".join(_ass_txt(l) for l in lines)
        else:
            fi, fo = min(220, dur_ms // 4), min(260, dur_ms // 4)
            body = "\\N".join(_ass_txt(l) for l in lines)
            tag = f"{{\\an{g['an']}\\pos({int(g['x'])},{int(g['y'])})\\fs{size}{'' if g['box'] else chr(92) + 'blur3'}" \
                  f"\\fad({fi},{fo})}}"
        ev.append(f"Dialogue: 1,{_ass_t(a)},{_ass_t(e)},Loi,,0,0,0,,{tag}{body}")
        if g["box"]:
            n = len(lines)
            bw = max(widths)
            last_base = g["y"] - desc * size
            top_ = last_base - (n - 1) * size - cap * size
            x0, x1 = g["x"] - bw / 2 - 30, g["x"] + bw / 2 + 30
            path = _ass_round_rect(x0, top_ - 16, x1, last_base + 16, 12)
            ev.append(f"Dialogue: 0,{_ass_t(a)},{_ass_t(e)},Hop,,0,0,0,,{{\\an7\\pos(0,0)\\fad({fi},{fo})\\p1}}"
                      f"{path}{{\\p0}}")
    head = ["[Script Info]", "; Loi bai hat - tao boi dung_video.py", "ScriptType: v4.00+", f"PlayResX: {W}",
            f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding"] + styles + \
           ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    kh.mkdir(parents=True, exist_ok=True)
    (kh / "loi.ass").write_text("\n".join(head + ev) + "\n", encoding="utf-8")
    fdir = kh / "fonts"
    fdir.mkdir(exist_ok=True)
    shutil.copy(FONTS / fn, fdir / fn)
    (kh / "fonts.conf").write_text(          # cau hinh font toi gian: chi doc font trong khung/fonts
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
        '  <dir prefix="relative">fonts</dir>\n  <cachedir prefix="relative">_font_cache</cachedir>\n</fontconfig>\n',
        encoding="utf-8")
    if g["box"]:
        shutil.copy(FONTS / LOI_FONT["cond"][0], fdir / LOI_FONT["cond"][0])
    return "ass=khung/loi.ass:fontsdir=khung/fonts"


# ----------------------------------------------------------------------------- kenh dang dung: logo goc + nut dang ky
# _cong_cu/kenh.json = ho so kenh dang dung (lenh `chon-kenh`), "thu_muc" tro toi thu muc rieng cua kenh trong
# "Bo nhan dien kenh" (anh dai dien, anh bia, logo). Moi lan build tu lay: handle, ngon ngu, logo goc, nut dang ky,
# mo ta YouTube theo giong kenh - khong can ghi lai trong project.json.
def kenh_dir(k):
    if not k:
        return None
    cands = []
    if k.get("thu_muc"):
        p = Path(k["thu_muc"])
        cands.append(p if p.is_absolute() else (HERE / p))
    if k.get("ten"):
        cands += [HERE.parent / "Bo nhan dien kenh" / k["ten"], HERE / "kenh"]
    for c in cands:
        try:
            if c.is_dir():
                return c.resolve()
        except OSError:
            pass
    return None


def kenh_logo_path(k):
    d = kenh_dir(k)
    if not d:
        return None
    for nm in (k.get("logo_video"), "logo.png", "anh_dai_dien.png", "logo_watermark_150.png"):
        if nm and (d / nm).is_file():
            return d / nm
    return None


def apply_kenh(cfg, raw_keys=()):
    """Gan mac dinh tu kenh dang dung: handle, ngon ngu, logo goc, nut dang ky. Khoa ghi trong project.json uu tien."""
    k = kenh_profile(cfg)
    cfg["_kenh"] = k
    if not k:
        return None
    if "handle" not in raw_keys and k.get("handle"):
        cfg["handle"] = k["handle"]
    if "lang" not in raw_keys and k.get("lang"):
        cfg["lang"] = k["lang"]
    return k


def logo_on(cfg):
    k = cfg.get("_kenh")
    return bool(k) and cfg.get("logo_kenh", True) is not False and kenh_logo_path(k) is not None


def sub_on(cfg):
    return bool(cfg.get("_kenh")) and cfg.get("nut_dang_ky", True) is not False


def _logo_disc(path, d):
    from PIL import Image, ImageDraw
    src = Image.open(path).convert("RGBA")
    s = min(src.size)
    src = src.crop(((src.width - s) // 2, (src.height - s) // 2, (src.width + s) // 2, (src.height + s) // 2))
    big = src.resize((d * 4, d * 4), Image.LANCZOS)
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).ellipse((2, 2, d * 4 - 3, d * 4 - 3), fill=255)
    big.putalpha(ImageChops_multiply(big.split()[3], m))
    return big.resize((d, d), Image.LANCZOS)


def img_logo_kenh(cfg, corner, with_handle=True):
    """Logo kenh co dinh o goc (kieu Botuna / Renato Valdes): dia tron anh dai dien + ten kenh + handle.
    Tra ve (lop RGBA WxH, hop bao (x0, y0, x1, y1))."""
    from PIL import Image, ImageDraw, ImageFilter
    k = cfg["_kenh"]
    im = Image_new()
    d = int(cfg.get("logo_co", 108))
    m = int(cfg.get("logo_le", 38))
    disc = _logo_disc(kenh_logo_path(k), d)
    right = corner in ("tr", "br")
    top_ = corner in ("tr", "tl")
    dx = W - m - d if right else m
    dy = m if top_ else H - m - d
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((dx + 2, dy + 5, dx + d + 2, dy + d + 5), fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    im.alpha_composite(disc, (dx, dy))
    box = [dx, dy, dx + d, dy + d]
    if cfg.get("logo_chu", True) is not False:
        name = k.get("ten", "")
        hd = (k.get("handle") or cfg.get("handle") or "") if with_handle else ""
        f1 = fit_font("serif", name, 420, 36, weight=700, min_size=24)
        f2 = font("sans", 21, 600)
        cy = dy + d / 2
        tx, anc = (dx - 18, "rs") if right else (dx + d + 18, "ls")
        y1 = cy + (2 if not hd else -3)
        fancy_text(im, (tx, y1), name, f1, anc, (255, 248, 232), shadow=0.9, stroke=2, stroke_color=(20, 14, 8))
        if hd:
            fancy_text(im, (tx, cy + 28), hd, f2, anc, (236, 206, 140), shadow=0.9, stroke=1,
                       stroke_color=(20, 14, 8))
        dr = ImageDraw.Draw(Image.new("L", (8, 8)))
        tw = max(dr.textlength(name, font=f1), dr.textlength(hd, font=f2) if hd else 0)
        if right:
            box[0] = int(tx - tw)
        else:
            box[2] = int(tx + tw)
    a = float(cfg.get("logo_mo", 0.96))
    if a < 1:
        im.putalpha(im.split()[3].point(lambda v: int(v * a)))
    return im, tuple(box)


def logo_corner(cfg, default):
    c = cfg.get("logo_goc") or default
    return {"tren_phai": "tr", "tren_trai": "tl", "duoi_phai": "br", "duoi_trai": "bl"}.get(c, c)


def _sub_button(im, x0, y0, s=1.0, cfg=None):
    from PIL import Image, ImageDraw, ImageFilter
    txt = (cfg or {}).get("sub_text") or SUB_TEXT.get((cfg or {}).get("lang", "es"), "SUSCRÍBETE")
    f = font("sans", int(31 * s), 800)
    tw = ImageDraw.Draw(im).textlength(txt, font=f)
    bh = int(64 * s)
    bw = int(tw + 98 * s)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 3, y0 + 6, x0 + bw + 3, y0 + bh + 6), radius=int(14 * s),
                                         fill=(0, 0, 0, 130))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=int(14 * s), fill=(229, 30, 37, 255))
    _bell(im, x0 + 40 * s, y0 + bh / 2 - 2 * s, 34 * s)
    fancy_text(im, (x0 + 72 * s, y0 + bh / 2 + 11 * s), txt, f, "ls", (255, 255, 255), shadow=0)
    return bw, bh


def img_sub_popup(cfg, corner, box):
    """Nut SUSCRIBETE (do, chuong) hien ngay duoi (hoac tren) logo kenh, canh cung mep."""
    from PIL import ImageDraw
    im = Image_new()
    probe = Image_new()
    bw, bh = _sub_button(probe, 0, 0, cfg=cfg)
    gap = 16
    x0 = box[2] - bw if corner in ("tr", "br") else box[0]
    y0 = box[3] + gap if corner in ("tr", "tl") else box[1] - gap - bh
    _sub_button(im, x0, y0, cfg=cfg)
    return im


def sub_times(D, multi, cfg):
    """Thoi diem hien nut dang ky: lan dau ~12% (20-45 s), sau do moi 150 s (bai le) / 300 s (playlist)."""
    every = float(cfg.get("dang_ky_moi") or (300 if multi else 150))
    t = float(cfg.get("dang_ky_dau") or min(45.0, max(20.0, D * 0.12)))
    out = []
    while t < D - 20:
        out.append(t)
        t += every
    return out


def sub_events(cfg, corner, box, D, multi):
    img = img_sub_popup(cfg, corner, box)
    sec = float(cfg.get("dang_ky_giay", 6))
    return [{"start": t, "end": t + sec, "img": img, "fi": 0.35, "fo": 0.45} for t in sub_times(D, multi, cfg)]


def build_timed_layer(events, folder, total, step=0.1, chunk=5.0):
    """events: [{'start','end','img' (RGBA WxH), 'fi','fo'}] -> folder/lop.ffconcat (anh PNG trong suot).
    Tra ve so anh da ghi. Cac su kien chong nhau duoc ghep chung 1 anh."""
    from PIL import Image
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    evs = []
    for e in events:
        s, en = max(0.0, float(e["start"])), min(total, float(e["end"]))
        if en - s >= 0.2:
            evs.append(dict(e, start=s, end=en, fi=min(float(e.get("fi", 0.4)), (en - s) / 2),
                            fo=min(float(e.get("fo", 0.4)), (en - s) / 2)))
    times = {0.0, total}
    for e in evs:
        for side, base, dur in (("in", e["start"], e["fi"]), ("out", e["end"], e["fo"])):
            n = max(1, round(dur / step)) if dur > 0 else 0
            for k in range(n + 1):
                times.add(round(base + (k * dur / n if n else 0) * (1 if side == "in" else -1), 3))
    ts = sorted(t for t in times if 0 <= t <= total)
    segs = []
    for a, b in zip(ts, ts[1:]):
        if b - a < 1e-3:
            continue
        mid = (a + b) / 2
        act = []
        for i, e in enumerate(evs):
            if e["start"] <= mid < e["end"]:
                al = 1.0
                if e["fi"] > 0:
                    al = min(al, (mid - e["start"]) / e["fi"])
                if e["fo"] > 0:
                    al = min(al, (e["end"] - mid) / e["fo"])
                al = round(max(0.0, min(1.0, al)) * 10) / 10
                if al > 0:
                    act.append((id(e["img"]), al))
        key = tuple(act)
        if segs and segs[-1][2] == key:
            segs[-1][1] = b
        else:
            segs.append([a, b, key])
    names, n_img = {}, 0
    imgs = {id(e["img"]): e["img"] for e in evs}
    for a, b, key in segs:
        if key in names:
            continue
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for i, al in key:
            img = imgs[i]
            if al < 1:
                img = img.copy()
                img.putalpha(img.split()[3].point(lambda v: int(v * al)))
            canvas.alpha_composite(img)
        fn = f"{n_img:04d}.png"
        canvas.save(folder / fn, compress_level=3)
        names[key] = fn
        n_img += 1
    lines = ["ffconcat version 1.0"]
    for a, b, key in segs:
        d = b - a
        while d > 1e-6:
            c = min(chunk, d)
            lines += [f"file '{names[key]}'", f"duration {c:.6f}"]
            d -= c
    lines.append(f"file '{names[segs[-1][2]]}'")
    (folder / "lop.ffconcat").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return n_img


def make_particles(kinds, out_path, seconds=10, fps=25, w=960, h=540, seed=7):
    """Clip RGBA lap lien mach `seconds` giay: 'canh_hoa' (canh hoa hong roi), 'lap_lanh' (sao lap lanh),
    'dom_sang' (dom sang mo bay len). Moi chuyen dong tuan hoan dung chu ky `seconds`."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(seed)
    T = float(seconds)
    sprites = {}

    def petal(size, col):
        key = ("p", size, col)
        if key not in sprites:
            s = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
            d = ImageDraw.Draw(s)
            d.ellipse((size * 0.45, size * 0.7, size * 1.55, size * 1.3), fill=col + (235,))
            d.ellipse((size * 0.7, size * 0.82, size * 1.3, size * 1.1), fill=tuple(min(255, c + 40) for c in col) + (160,))
            sprites[key] = s.filter(ImageFilter.GaussianBlur(0.6))
        return sprites[key]

    def star(size):
        key = ("s", size)
        if key not in sprites:
            c = size * 2
            s = Image.new("RGBA", (c * 2, c * 2), (0, 0, 0, 0))
            m = Image.new("L", (c * 2, c * 2), 0)
            d = ImageDraw.Draw(m)
            d.polygon([(c, c - size * 1.6), (c + size * 0.16, c), (c, c + size * 1.6), (c - size * 0.16, c)], fill=255)
            d.polygon([(c - size * 1.6, c), (c, c - size * 0.16), (c + size * 1.6, c), (c, c + size * 0.16)], fill=255)
            d.ellipse((c - size * 0.3, c - size * 0.3, c + size * 0.3, c + size * 0.3), fill=255)
            glow = m.filter(ImageFilter.GaussianBlur(size * 0.6))
            a = Image.fromarray(np.maximum(np.array(m), (np.array(glow) * 0.9).astype("uint8")), "L")
            s = Image.new("RGBA", (c * 2, c * 2), (255, 248, 226, 0))
            s.putalpha(a)
            sprites[key] = s
        return sprites[key]

    def bokeh(rad, col):
        key = ("b", rad, col)
        if key not in sprites:
            s = Image.new("RGBA", (rad * 4, rad * 4), (0, 0, 0, 0))
            m = Image.new("L", (rad * 4, rad * 4), 0)
            ImageDraw.Draw(m).ellipse((rad, rad, rad * 3, rad * 3), fill=255)
            m = m.filter(ImageFilter.GaussianBlur(rad * 0.35))
            s = Image.new("RGBA", (rad * 4, rad * 4), col + (0,))
            s.putalpha(m)
            sprites[key] = s
        return sprites[key]

    def comp(fr, sp, x, y):
        x, y = int(x), int(y)
        cx0, cy0 = max(0, -x), max(0, -y)
        cx1, cy1 = min(sp.width, w - x), min(sp.height, h - y)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        fr.alpha_composite(sp.crop((cx0, cy0, cx1, cy1)), (x + cx0, y + cy0))

    parts = []
    if "canh_hoa" in kinds:
        cols = [(214, 60, 92), (236, 120, 150), (190, 30, 60), (244, 170, 190)]
        for _ in range(int(26 * w / 960)):
            parts.append(("p", dict(x0=rng.uniform(0, w), ph=rng.uniform(0, 1), k=int(rng.integers(1, 3)),
                                    amp=rng.uniform(12, 40), m=int(rng.integers(1, 4)), rq=int(rng.integers(-2, 3)) or 1,
                                    size=int(rng.integers(9, 17)), col=cols[int(rng.integers(0, len(cols)))],
                                    sph=rng.uniform(0, 6.28))))
    if "lap_lanh" in kinds:
        for _ in range(int(24 * w / 960)):
            parts.append(("s", dict(x=rng.uniform(0, w), y=rng.uniform(0, h * 0.85), p=int(rng.integers(1, 4)),
                                    ph=rng.uniform(0, 1), size=int(rng.integers(3, 8)))))
    if "dom_sang" in kinds:
        for _ in range(int(14 * w / 960)):
            parts.append(("b", dict(x0=rng.uniform(0, w), ph=rng.uniform(0, 1), rad=int(rng.integers(8, 26)),
                                    a=rng.uniform(0.10, 0.25), m=int(rng.integers(1, 3)), amp=rng.uniform(10, 30),
                                    col=[(255, 236, 190), (255, 255, 255), (255, 214, 150)][int(rng.integers(0, 3))])))
    out_path = Path(out_path)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(fps),
           "-i", "-", "-c:v", "png", "-pix_fmt", "rgba", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nfr = int(round(T * fps))
    for fi in range(nfr):
        t = fi / fps
        u = t / T
        fr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for kind, p in parts:
            if kind == "p":
                span = h + 60
                y = ((p["ph"] + p["k"] * u) % 1.0) * span - 30
                x = p["x0"] + p["amp"] * math.sin(2 * math.pi * p["m"] * u + p["sph"])
                ang = (360 * p["rq"] * u + p["sph"] * 57) % 360
                sp = petal(p["size"], p["col"]).rotate(ang, resample=Image.BICUBIC, expand=False)
                # canh hoa lat (do day thay doi) cho tu nhien
                sq = 0.55 + 0.45 * abs(math.cos(2 * math.pi * p["m"] * u + p["sph"]))
                sp = sp.resize((sp.width, max(2, int(sp.height * sq))))
                comp(fr, sp, (x % w) - sp.width // 2, y - sp.height // 2)
            elif kind == "s":
                a = max(0.0, math.sin(math.pi * ((p["p"] * u + p["ph"]) % 1.0))) ** 3
                if a < 0.05:
                    continue
                sz = max(2, int(p["size"] * (0.6 + 0.4 * a)))
                sp = star(sz).copy()
                sp.putalpha(sp.split()[3].point(lambda v, a=a: int(v * a)))
                comp(fr, sp, p["x"] - sp.width // 2, p["y"] - sp.height // 2)
            else:
                span = h + 4 * p["rad"]
                y = h + 2 * p["rad"] - ((p["ph"] + u) % 1.0) * span
                x = p["x0"] + p["amp"] * math.sin(2 * math.pi * p["m"] * u + p["ph"] * 6.28)
                sp = bokeh(p["rad"], p["col"]).copy()
                sp.putalpha(sp.split()[3].point(lambda v, a=p["a"]: int(v * a)))
                comp(fr, sp, x - sp.width // 2, y - sp.height // 2)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()
    return out_path


# ----------------------------------------------------------------------------- intro_kenh (mo dau 10s gioi thieu kenh & chu de)
# Hoc bo cuc 10s dau cua xKito Music ("Alex Skrindo - Ease"):
#   nen mo + bieu trung kenh/chu de o giua (co 4 tia cheo) -> lay net dan (rack-focus) -> the bai o goc duoi trai.
# Da CHUYEN HOA hoan toan sang tham my co dien lang man (Bolero / Balada):
#   vang champagne, trang nga, chu viet tay Great Vibes, serif Playfair/Garamond, nhung toi vien vang (khong neon/glitch EDM).
def _ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1.0 - ((-2 * t + 2) ** 3) / 2.0


def _intro_palette(tong):
    if tong == "bac":
        return {
            "vig": (16, 15, 28), "vig_a": 0.52,
            "top": (246, 248, 255), "topic": (206, 214, 246),
            "brand": "silver", "brand_rgb": (242, 245, 255), "brand_glow": (186, 198, 255),
            "arc": (214, 222, 248), "ray": (222, 228, 255),
            "dust": (228, 234, 255), "light": False,
            "card_bg": (18, 20, 38, 192), "card_border": (202, 212, 248),
            "card_bar": (224, 230, 255), "card_txt": (248, 250, 255),
            "card_sub": (206, 216, 248), "card_sub_bg": (16, 18, 34, 175),
            "disc_label": (118, 128, 196),
            "ring": (210, 218, 248),
        }
    if tong == "sang":
        return {
            "vig": (248, 238, 222), "vig_a": 0.68,
            "top": (118, 22, 34), "topic": (132, 82, 26),
            "brand": "wine", "brand_rgb": (112, 20, 32), "brand_glow": (255, 246, 228),
            "arc": (122, 74, 26), "ray": (176, 124, 42),
            "dust": (208, 158, 72), "light": True,
            "card_bg": (252, 246, 236, 212), "card_border": (176, 124, 42),
            "card_bar": (126, 26, 38), "card_txt": (92, 18, 28),
            "card_sub": (116, 72, 24), "card_sub_bg": (248, 240, 226, 200),
            "disc_label": (146, 32, 46),
            "ring": (176, 124, 42),
        }
    # mac dinh: "co_dien" (vang champagne / trang nga / nhung toi am)
    return {
        "vig": (14, 9, 6), "vig_a": 0.54,
        "top": (255, 248, 232), "topic": (246, 224, 168),
        "brand": "gold", "brand_rgb": (248, 222, 148), "brand_glow": (255, 210, 118),
        "arc": (236, 212, 156), "ray": (238, 198, 112),
        "dust": (255, 222, 142), "light": False,
        "card_bg": (18, 12, 10, 194), "card_border": (232, 194, 108),
        "card_bar": (238, 198, 108), "card_txt": (255, 248, 232),
        "card_sub": (242, 214, 142), "card_sub_bg": (18, 12, 10, 182),
        "disc_label": (186, 46, 54),
        "ring": (234, 196, 108),
    }


def _intro_kenh_opts(cfg, default_the_bai=False):
    raw = cfg.get("intro_kenh")
    if not raw:
        return None
    o = raw if isinstance(raw, dict) else {}
    k = cfg.get("_kenh") or {}
    tracks = cfg.get("tracks") or []
    if o.get("tong"):
        tong = o["tong"]
    elif cfg.get("kieu") == "ost_bac":
        pal_ = cfg.get("_ost_pal_chinh") or {}
        if cfg.get("ost_vet_sang") == "am" or pal_.get("ten") in ("vang", "cam", "do"):
            tong = "co_dien"
        else:
            tong = "bac"
    elif cfg.get("style") == "sang_lang_man":
        tong = "sang"
    else:
        tong = "co_dien"
    giay = max(3.0, float(o.get("giay", 5.5)))
    the_bai = bool(o.get("the_bai", default_the_bai))
    first_title = tracks[0]["title"] if tracks else (cfg.get("title") or "")
    logo_path = kenh_logo_path(k) if k else None
    bt = o.get("bieu_tuong", "tu_dong")
    if bt == "tu_dong":
        bt = "logo" if (logo_path and Path(logo_path).exists()) else "tim_not"
    elif bt == "logo" and not (logo_path and Path(logo_path).exists()):
        bt = "tim_not"
    dong_tren = (o.get("dong_tren") if o.get("dong_tren") is not None else
                 (cfg.get("title_line1") or "Baladas"))
    chu_de = (o.get("chu_de") if o.get("chu_de") is not None else
              (cfg.get("title_line2") or cfg.get("subtitle") or k.get("phu_de") or "ROMÁNTICAS"))
    if o.get("ten_kenh") is not None:
        ten_kenh = o["ten_kenh"]
    elif k.get("ten"):
        ten_kenh = k["ten"]
    elif (cfg.get("handle") or "").strip():
        hd_clean = (cfg.get("handle") or "").lstrip("@").strip()
        ten_kenh = re.sub(r"([a-zà-ỹ])([A-ZÀ-Ỹ])", r"\1 \2", hd_clean)
    else:
        ten_kenh = "MÚSICA DEL ALMA"
    vong_cung = (o.get("vong_cung") if o.get("vong_cung") is not None else
                 (k.get("phu_de") or "MÚSICA CON ALMA"))
    the_bai_chinh = o.get("the_bai_chinh") if o.get("the_bai_chinh") is not None else first_title
    the_bai_phu = o.get("the_bai_phu") if o.get("the_bai_phu") is not None else (
        k.get("ten") or cfg.get("subtitle") or "")
    if the_bai and not str(the_bai_chinh).strip():
        the_bai = False
    total = (giay + 4.5) if the_bai else (giay + 0.3)
    return {
        "dong_tren": str(dong_tren).strip(),
        "chu_de": str(chu_de).strip().upper(),
        "ten_kenh": str(ten_kenh).strip().upper(),
        "vong_cung": str(vong_cung).strip().upper(),
        "bieu_tuong": bt,
        "logo_path": str(logo_path) if (logo_path and Path(logo_path).exists()) else None,
        "tong": tong,
        "giay": giay,
        "the_bai": the_bai,
        "the_bai_chinh": str(the_bai_chinh).strip(),
        "the_bai_phu": str(the_bai_phu).strip().upper(),
        "total": total,
    }


def _arc_text_mask(size, cx, cy, r, text, fnt, start_deg=90, tracking=6):
    """Mask chu chay theo vong cung duoi (tra ve anh L de to mau tuy y)."""
    from PIL import Image, ImageDraw
    m = Image.new("L", size, 0)
    if not text:
        return m
    widths = [_txt_w(c, fnt) + tracking for c in text]
    total = sum(widths)
    ang = math.radians(start_deg) + (total / 2) / r
    gsize = int(fnt.size * 2.2)
    for c, w in zip(text, widths):
        a = ang - (w / 2) / r
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        g = Image.new("L", (gsize, gsize), 0)
        ImageDraw.Draw(g).text((gsize / 2, gsize / 2), c, font=fnt, fill=255, anchor="mm")
        g = g.rotate(90 - math.degrees(a), resample=Image.BICUBIC)
        m.paste(255, (int(x - gsize / 2), int(y - gsize / 2)), g)
        ang -= w / r
    return m


def _intro_crop_layer(im):
    """Cat lop RGBA ve bbox de ghep tung khung nhanh hon nhieu."""
    bb = im.getbbox()
    if not bb:
        return None
    return (im.crop(bb), bb[0], bb[1])


def _intro_paste_crop(canvas, item, alpha=1.0, dx=0, dy=0):
    if item is None or alpha <= 0.005:
        return
    im, x, y = item
    if alpha < 0.995:
        im = im.copy()
        im.putalpha(im.split()[3].point(lambda v, a=alpha: int(v * a)))
    canvas.alpha_composite(im, (int(x + dx), int(y + dy)))


def _intro_build_rays(cx, cy, r_in, r_out, color, alpha=1.0):
    """Ve 4 tia cheo thanh manh (thu nho dan ve phia ngoai) kem hat thoi vang nho o dau trong."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image_new()
    if alpha <= 0.01 or r_out <= r_in + 4:
        return im
    d = ImageDraw.Draw(im)
    # 4 goc cheo 42 do quanh tam (om lay bieu trung kieu xKito nhung thanh manh co dien)
    angles_deg = (-138, -42, 42, 138)
    for deg in angles_deg:
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx, ny = -sa, ca
        steps = 20
        for s in range(steps):
            u0, u1 = s / steps, (s + 1) / steps
            rr0 = r_in + (r_out - r_in) * u0
            rr1 = r_in + (r_out - r_in) * u1
            # mo dan 2 dau, dam o phan trong gan bieu trung
            seg_a = math.sin(math.pi * min(1.0, u0 * 1.15)) ** 0.7 * (1.0 - 0.65 * u0)
            a_val = int(235 * alpha * max(0.0, seg_a))
            if a_val < 3:
                continue
            d.line((cx + ca * rr0, cy + sa * rr0, cx + ca * rr1, cy + sa * rr1),
                   fill=color + (a_val,), width=2)
        # Hat thoi nho tinh te o dau trong tia
        dx, dy = cx + ca * (r_in - 6), cy + sa * (r_in - 6)
        ds = 4.5
        d.polygon([(dx + ca * ds, dy + sa * ds), (dx + nx * ds * 0.7, dy + ny * ds * 0.7),
                   (dx - ca * ds, dy - sa * ds), (dx - nx * ds * 0.7, dy - ny * ds * 0.7)],
                  fill=color + (int(240 * alpha),))
    glow = im.filter(ImageFilter.GaussianBlur(3))
    out = Image_new()
    out.alpha_composite(glow)
    out.alpha_composite(im)
    return out


def _intro_lower_third(opts, pal):
    """The bai goc duoi trai phong cach nhung toi vien vang co dien (thay cho thanh trang EDM)."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image_new()
    x0, y0, bh = 74, 856, 70
    title = opts["the_bai_chinh"]
    sub = opts["the_bai_phu"]
    is_bac = (opts["tong"] == "bac")
    f_title = (fit_font("sans", title, 640, 32, weight=600, min_size=22) if is_bac
               else fit_font("serif", title, 640, 36, weight=700, min_size=24))
    tw = _txt_w(title, f_title, 0)
    disc_d = 42
    bw = int(max(360, min(840, tw + 46 + disc_d + 36)))
    # Bong mem duoi thanh chinh
    sh = Image_new()
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x0 + 3, y0 + 6, x0 + bw + 3, y0 + bh + 6), radius=6, fill=(0, 0, 0, 110 if not pal["light"] else 55))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    # Thanh chinh: nen nhung kinh + vien vang manh + thanh nhan ben trai
    lay = Image_new()
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=5, fill=pal["card_bg"],
                         outline=pal["card_border"] + (215,), width=2)
    ld.rectangle((x0, y0 + 4, x0 + 6, y0 + bh - 4), fill=pal["card_bar"] + (255,))
    # Duong ke chi trang tri ben trong vien
    ld.rectangle((x0 + 10, y0 + 6, x0 + bw - 6, y0 + bh - 6), outline=pal["card_border"] + (55,), width=1)
    im.alpha_composite(lay)
    # Chu ten bai
    m_t = text_layer((W, H), (x0 + 28, y0 + bh / 2), title, f_title, "lm")
    fx_mask(im, m_t, pal["card_txt"], shadow=0.0 if pal["light"] else 0.55, light=pal["light"])
    # Dia than nho o mep phai thanh
    dcx, dcy = x0 + bw - 22 - disc_d / 2, y0 + bh / 2
    draw_vinyl(im, dcx, dcy, disc_d / 2, label=pal["disc_label"])
    # The phu phia duoi mep trai (ten kenh / chu de)
    sub_box = None
    if sub:
        f_sub = _fit("garamond" if not is_bac else "sans", sub, 520, 24 if not is_bac else 19,
                     weight=600, tracking=3.5, min_size=15)
        sw = _txt_w(sub, f_sub, f_sub.size * 0.16)
        sx0, sy0, sh_h = x0, y0 + bh + 10, 36
        sbw = int(sw + 36)
        s_lay = Image_new()
        sld = ImageDraw.Draw(s_lay)
        sld.rounded_rectangle((sx0, sy0, sx0 + sbw, sy0 + sh_h), radius=4, fill=pal["card_sub_bg"],
                              outline=pal["card_border"] + (190,), width=1)
        im.alpha_composite(s_lay)
        m_s, _ = spaced_mask((W, H), sx0 + 18, sy0 + sh_h / 2 + f_sub.size * 0.34,
                             sub, f_sub, f_sub.size * 0.16, anchor="ls")
        fx_mask(im, m_s, pal["card_sub"], shadow=0.0 if pal["light"] else 0.4, light=pal["light"])
        sub_box = (sx0, sy0, sx0 + sbw, sy0 + sh_h)
    return im, (x0, y0, x0 + bw, y0 + bh), sub_box


def make_intro_kenh(cfg, out_path, opts, fps=30):
    """Tao clip RGBA trong suot intro_kenh.mov (dong nhat 1920x1080, PNG alpha).
    Pha A (0 .. giay): bieu trung kenh & chu de o giua kem 4 tia cheo vang & bui sang am.
    Pha B (giay+0.25 .. total, tuy chon): the bai o goc duoi trai."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    pal = _intro_palette(opts["tong"])
    is_bac = (opts["tong"] == "bac")
    cx, cy = W // 2, 520
    # 1) Vignette am mem phia sau chu (lam noi bieu trung giua nen mo)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rn = np.sqrt(((xx - cx) / (W * 0.56)) ** 2 + ((yy - cy) / (H * 0.58)) ** 2)
    vig_k = np.clip(0.55 + 0.55 * (rn ** 1.4), 0.0, 1.0) * pal["vig_a"]
    if pal["light"]:
        vig_k = np.clip(0.75 - 0.12 * rn, 0.35, 0.85) * pal["vig_a"]
    vig_arr = np.zeros((H, W, 4), dtype=np.uint8)
    vig_arr[..., :3] = pal["vig"]
    vig_arr[..., 3] = (vig_k * 255).astype(np.uint8)
    vig_full = Image.fromarray(vig_arr, "RGBA")

    # 2) Dung tung lop chu tinh (chi dung 1 lan, sau do cat bbox de ghep sieu nhanh)
    # Dong 1: chu viet tay / thanh manh
    lay_top = None
    if opts["dong_tren"]:
        l1 = Image_new()
        if is_bac:
            f1 = fit_font("serif_italic", opts["dong_tren"], 720, 62, weight=500, min_size=36)
        else:
            f1 = fit_font("script", opts["dong_tren"], 760, 82, min_size=46)
        m1 = text_layer((W, H), (cx, 358), opts["dong_tren"], f1, "ms")
        fx_mask(l1, m1, pal["top"], shadow=0.0 if pal["light"] else 0.72,
                glow=(pal["brand_glow"], 12, 0.22 if not pal["light"] else 0.0), light=pal["light"])
        lay_top = _intro_crop_layer(l1)

    # Dong 2: chu de gian rong (Garamond nhe / sans manh)
    lay_topic = None
    if opts["chu_de"]:
        l2 = Image_new()
        fam2 = "sans" if is_bac else "garamond"
        w2 = 300 if is_bac else 500
        f2 = _fit(fam2, opts["chu_de"], 900, 52 if is_bac else 58, weight=w2, tracking=14, min_size=26)
        tr2 = f2.size * (0.28 if is_bac else 0.26)
        m2, _ = spaced_mask((W, H), cx, 434, opts["chu_de"], f2, tr2, "ms")
        fx_mask(l2, m2, pal["topic"], shadow=0.0 if pal["light"] else 0.7, light=pal["light"])
        lay_topic = _intro_crop_layer(l2)

    # Dong 3: ten kenh (tam diem, Playfair Bold vang kim / bac / do ruou)
    lay_brand = None
    if opts["ten_kenh"]:
        l3 = Image_new()
        fam3 = "serif"
        f3 = _fit(fam3, opts["ten_kenh"], 1080, 88, weight=700, tracking=6, min_size=40)
        tr3 = f3.size * 0.07
        m3, _ = spaced_mask((W, H), cx, 530, opts["ten_kenh"], f3, tr3, "ms")
        if pal["brand"] == "gold":
            _gold_mask(l3, m3, glow=pal["brand_glow"], glow_r=14, glow_a=0.36, shadow=0.82)
        elif pal["brand"] == "silver":
            fx_mask(l3, m3, pal["brand_rgb"], shadow=0.78, glow=(pal["brand_glow"], 14, 0.35))
        else:
            fx_mask(l3, m3, pal["brand_rgb"], shadow=0.25, glow=(pal["brand_glow"], 10, 0.45), light=True)
        lay_brand = _intro_crop_layer(l3)

    # Bieu trung o duoi ten kenh (logo tron vien vang hoac _emblem tim_not / dia_than / micro)
    lay_icon = None
    bt = opts["bieu_tuong"]
    icy = 640
    if bt != "khong":
        li = Image_new()
        if bt == "logo" and opts["logo_path"]:
            d = 108
            disc = _logo_disc(opts["logo_path"], d)
            sh = Image_new()
            ImageDraw.Draw(sh).ellipse((cx - d / 2 + 2, icy - d / 2 + 5, cx + d / 2 + 2, icy + d / 2 + 5),
                                       fill=(0, 0, 0, 145))
            li.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
            li.alpha_composite(disc, (int(cx - d / 2), int(icy - d / 2)))
            # Vong vien vang doi quanh dia tron
            rm = Image.new("L", (W, H), 0)
            rd = ImageDraw.Draw(rm)
            rd.ellipse((cx - d / 2 - 2, icy - d / 2 - 2, cx + d / 2 + 2, icy + d / 2 + 2), outline=255, width=2)
            rd.ellipse((cx - d / 2 - 9, icy - d / 2 - 9, cx + d / 2 + 9, icy + d / 2 + 9), outline=175, width=1)
            paste_color(li, rm, pal["ring"], 0.92)
        else:
            kind = bt if bt in ("tim_not", "micro", "dia_than") else "tim_not"
            if pal["brand"] == "gold":
                _emblem(li, kind, cx, icy, 84)
            else:
                em = Image_new()
                _emblem(em, kind, cx, icy, 84)
                em_a = em.split()[3]
                fx_mask(li, em_a, pal["brand_rgb"], shadow=0.0 if pal["light"] else 0.55,
                        glow=(pal["brand_glow"], 12, 0.30 if not pal["light"] else 0.0), light=pal["light"])
        lay_icon = _intro_crop_layer(li)

    # Vong cung duoi (vd "BOLEROS Y BALADAS")
    lay_arc = None
    if opts["vong_cung"]:
        la = Image_new()
        f_arc = _fit("garamond" if not is_bac else "sans", opts["vong_cung"], 520,
                     27 if not is_bac else 22, weight=600, tracking=8, min_size=16)
        m_arc = _arc_text_mask((W, H), cx, 505, 252, opts["vong_cung"], f_arc, start_deg=90, tracking=11)
        fx_mask(la, m_arc, pal["arc"], shadow=0.0 if pal["light"] else 0.65,
                glow=(pal["brand_glow"], 6, 0.20 if not pal["light"] else 0.0), light=pal["light"])
        lay_arc = _intro_crop_layer(la)

    # The bai o goc duoi trai (Pha B)
    lay_card = None
    card_box = sub_box = None
    if opts["the_bai"]:
        card_im, card_box, sub_box = _intro_lower_third(opts, pal)
        lay_card = _intro_crop_layer(card_im)

    # Hat bui sang am bay cham (co dinh seed cho dep)
    rng = np.random.default_rng(2026)
    motes = [{"x": float(rng.uniform(220, W - 220)), "y": float(rng.uniform(200, H - 160)),
              "r": float(rng.uniform(1.4, 3.8)), "vy": float(rng.uniform(14, 32)),
              "amp": float(rng.uniform(8, 22)), "ph": float(rng.uniform(0, 6.28)),
              "a": float(rng.uniform(0.28, 0.72))} for _ in range(20)]

    giay = opts["giay"]
    total = opts["total"]
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "png", "-pix_fmt", "rgba", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nfr = int(round(total * fps))
    fade_out_st = giay - 1.45
    fade_out_en = giay - 0.15

    # Cache tia cheo theo do dai da lam tron de khoi ve lai lien tuc
    ray_cache = {}
    for fi in range(nfr):
        t = fi / fps
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # ---- Pha A: Vignette + bieu trung + tia cheo + bui sang
        if t < giay + 0.1:
            if t < 0.60:
                va = _ease_out_cubic(t / 0.60)
            elif t < fade_out_st:
                va = 1.0
            else:
                va = 1.0 - _ease_in_out_cubic((t - fade_out_st) / max(0.2, fade_out_en - fade_out_st))
            if va > 0.005:
                if va < 0.995:
                    vf = vig_full.copy()
                    vf.putalpha(vf.split()[3].point(lambda v, a=va: int(v * a)))
                    fr.alpha_composite(vf)
                else:
                    fr.alpha_composite(vig_full)

            # He so tat chung khi lay net (rack-focus)
            ex = 1.0 if t < fade_out_st else (
                1.0 - _ease_in_out_cubic((t - fade_out_st) / max(0.2, fade_out_en - fade_out_st)))

            # Bui sang vang am troi nhe
            if ex > 0.01 and t > 0.2:
                da = min(1.0, (t - 0.2) / 0.7) * ex
                dl = Image_new()
                dd = ImageDraw.Draw(dl)
                for mt in motes:
                    mx = mt["x"] + mt["amp"] * math.sin(t * 0.9 + mt["ph"])
                    my = mt["y"] - mt["vy"] * t
                    rr = mt["r"]
                    ma = int(255 * mt["a"] * da * (0.55 + 0.45 * math.sin(t * 2.2 + mt["ph"])))
                    if ma > 4:
                        dd.ellipse((mx - rr * 2.2, my - rr * 2.2, mx + rr * 2.2, my + rr * 2.2),
                                   fill=pal["dust"] + (int(ma * 0.30),))
                        dd.ellipse((mx - rr, my - rr, mx + rr, my + rr), fill=pal["dust"] + (ma,))
                fr.alpha_composite(dl)

            # 4 tia cheo thanh manh vươn ra roi thu ve
            if 0.45 < t < fade_out_en:
                rp_in = _ease_out_cubic((t - 0.45) / 0.95)
                rp_out = 1.0 if t < fade_out_st else (1.0 - _ease_in_out_cubic((t - fade_out_st) / max(0.2, fade_out_en - fade_out_st)))
                rp = rp_in * rp_out
                if rp > 0.02:
                    r_key = round(rp, 2)
                    if r_key not in ray_cache:
                        r_out = 304 + 175 * r_key
                        ray_cache[r_key] = _intro_crop_layer(
                            _intro_build_rays(cx, cy, 298, r_out, pal["ray"], min(1.0, r_key * 1.15)))
                    _intro_paste_crop(fr, ray_cache[r_key], 1.0)

            # Ten kenh + bieu trung + dong tren + chu de + vong cung (truot nhe & mo dan am ap)
            p_brand = _ease_out_cubic((t - 0.65) / 0.80) * ex
            p_icon = _ease_out_cubic((t - 0.80) / 0.80) * ex
            p_top_in = _ease_out_cubic((t - 0.85) / 0.80)
            p_top = p_top_in * ex
            p_topic = _ease_out_cubic((t - 0.95) / 0.75) * ex
            p_arc = _ease_out_cubic((t - 1.05) / 0.75) * ex

            _intro_paste_crop(fr, lay_top, p_top, dy=(1.0 - p_top_in) * 14)
            _intro_paste_crop(fr, lay_topic, p_topic, dy=(1.0 - _ease_out_cubic((t - 0.95) / 0.75)) * 10)
            _intro_paste_crop(fr, lay_brand, p_brand)
            _intro_paste_crop(fr, lay_icon, p_icon, dy=(1.0 - _ease_out_cubic((t - 0.80) / 0.80)) * -8)
            _intro_paste_crop(fr, lay_arc, p_arc)

        # ---- Pha B: The bai o goc duoi trai (hien em sau khi nen da lay net)
        if lay_card is not None:
            t0 = giay + 0.15
            t_end = total
            if t0 <= t < t_end:
                # Duong ke chi vang ve tu trai sang phai ngay tren thanh chinh
                if card_box:
                    lp = _ease_out_cubic((t - t0) / 0.55)
                    l_ex = 1.0 if t < t_end - 0.85 else (1.0 - _ease_in_out_cubic((t - (t_end - 0.85)) / 0.85))
                    lx0, ly0, lx1, _ = card_box
                    cur_lx1 = lx0 + (lx1 - lx0) * lp
                    if cur_lx1 > lx0 + 2 and l_ex > 0.01:
                        ld = ImageDraw.Draw(fr)
                        ld.line((lx0, ly0 - 9, cur_lx1, ly0 - 9),
                                fill=pal["card_border"] + (int(215 * l_ex),), width=2)
                # The bai mo & truot nhe trai -> phai
                t_card = t0 + 0.25
                if t >= t_card:
                    cp = _ease_out_cubic((t - t_card) / 0.75)
                    c_ex = 1.0 if t < t_end - 0.85 else (1.0 - _ease_in_out_cubic((t - (t_end - 0.85)) / 0.85))
                    ca = min(1.0, cp * 1.25) * c_ex
                    if ca > 0.005:
                        cim, cx0, cy0 = lay_card
                        cw = max(1, int(cim.width * (0.08 + 0.92 * cp)))
                        sub_im = cim.crop((0, 0, cw, cim.height))
                        if ca < 0.995:
                            sub_im = sub_im.copy()
                            sub_im.putalpha(sub_im.split()[3].point(lambda v, a=ca: int(v * a)))
                        fr.alpha_composite(sub_im, (cx0, cy0))
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg loi khi tao intro_kenh.mov (ma {rc})")
    return out_path


def _intro_blur_parts(src_lab, out_lab, giay, fps, static_bg_idx=None):
    """Doan filter lam mo nen 1/4 do phan giai -> lay net dan (rack-focus) khop Pha A cua intro_kenh.
    Khong chua dau cach hoac ngoac kep (an toan cho PowerShell 5.1)."""
    st = max(0.5, float(giay) - 1.40)
    d = 1.25
    if static_bg_idx is not None:
        return [
            f"[{static_bg_idx}:v]fps={fps},scale=480:270,gblur=sigma=8,scale={W}:{H},"
            f"format=yuva420p,fade=t=out:st={st:.2f}:d={d:.2f}:alpha=1[ikb]",
            f"[{src_lab}][ikb]overlay=x=0:y=0:eof_action=pass[{out_lab}]",
        ]
    return [
        f"[{src_lab}]split[ikm][iksrc]",
        f"[iksrc]trim=0:{float(giay) + 0.25:.2f},setpts=PTS-STARTPTS,scale=480:270,gblur=sigma=8,"
        f"scale={W}:{H},format=yuva420p,fade=t=out:st={st:.2f}:d={d:.2f}:alpha=1[ikb]",
        f"[ikm][ikb]overlay=x=0:y=0:eof_action=pass[{out_lab}]",
    ]



# ----------------------------------------------------------------------------- mau "ost_bac" (+ chuyen dong nhe)
# Hoc tu "Punishing: Gray Raven | Ascending - Liv: Empyrea OST" (JC6Qi6ofShE):
#   - tong bac / tim nhat, nhan vat o nua phai CHUYEN DONG NHE (bong benh, tho, toc - vai lay theo gio)
#   - trai: ten bai CHU HOA khong chan rat to, tren la hoa van "gach - tim do - gach", duoi la 1 dong phu chu manh
#   - chu khong lo mo phia sau (duoi trai, tren phai), van song cong mong troi cham khap khung,
#     luoi dau "+" o goc tren trai / duoi phai, not nhac bay len cham o cho trong (09/12: bo sao 4 canh va
#     3 tam giac play kieu game - khong hop tinh ca Tay Ban Nha)
#   - mau van / "+" / not nhac / spectrum theo nen: nen sang -> trang; nen toi -> vang / cam / do (ost_bang_mau)
#   - day giua: duong ke mong (thanh tien trinh, trai tim chay theo bai) + nhan chu gian rong; spectrum vach mong
#   - mo dau: chu hien dan; cuoi: mo den. Trang tri dong nam san trong clip lap (khung/canh_01.mp4).
OST_DEFAULTS = {"spectrum_width": 990, "spectrum_height": 30, "spectrum_bars": 110, "spectrum_gap": 6,
                "spectrum_color": "#EEF0FF", "spectrum_alpha": 0.55, "accent": "#EEF0FF", "fade_in": 1.2}
OST_FONT = {"dam": "FiraSans-Bold.ttf", "vua": "FiraSans-Medium.ttf", "manh": "FiraSans-Light.ttf"}
OST_X = 120                      # le trai cua khoi chu
OST_PHIEN_BAN = 5                # doi khi trang tri doi -> tao lai clip lap
OST_MAU = {"trang": (242, 244, 255), "vang": (236, 194, 112), "cam": (242, 152, 82), "do": (228, 88, 92)}
OST_TIM = (226, 62, 82)          # tim do hong (nhu thumbnail balada / bolero)
OST_BASE = 612                   # baseline dong ten bai cuoi


def ost_font(kind, size):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / OST_FONT[kind]), int(size))


def ost_x(cfg):
    """Khoang ngang cua cum day (duong tien trinh, tim chay, spectrum, nhan). Mac dinh 465..1455 (giua).
    "ost_thanh": [x0, x1] (10/12) -> doi ca cum sang cho trong khi nhan vat / chan mic dung giua day."""
    v = (cfg or {}).get("ost_thanh")
    if isinstance(v, (list, tuple)) and len(v) == 2 and int(v[1]) - int(v[0]) >= 200:
        return int(v[0]), int(v[1])
    return 465, 1455


def ost_geometry(cfg):
    sw, sh = int(cfg["spectrum_width"]), int(cfg["spectrum_height"])
    x0, x1 = ost_x(cfg)
    sw = min(sw, x1 - x0)
    return {"bar_x0": x0, "bar_x1": x1, "bar_y": 955, "spec_x": (x0 + x1 - sw) // 2, "spec_y": 955 - 12 - sh}


def ost_compose_bg(img, cfg):
    """Anh goc -> nen 1920x1080. Anh hep hon ~16:10 (vd 4:5, 1:1, 5:4): dat anh sat ben PHAI theo chieu cao,
    phan trai la chinh anh do phong to + lam mo, noi mem (nhan vat o nua phai, chua cho chu nhu video goc).
    ost_vi_tri: "tu_dong" | "phai" | "phu_kin" (phu kin khung, dung bg_zoom / bg_anchor_x / bg_anchor_y)."""
    from PIL import Image, ImageFilter
    import numpy as np
    img = img.convert("RGB")
    iw, ih = img.size
    mode = cfg.get("ost_vi_tri", "tu_dong")
    if mode == "tu_dong":
        mode = "phai" if iw / ih < 1.6 else "phu_kin"
    if mode != "phai":
        return bg_fit(img, cfg)
    pw = int(round(iw * H / ih))
    if pw >= W - 80:
        return bg_fit(img, cfg)
    photo = img.resize((pw, H), Image.LANCZOS)
    base = cover_fit(img, W, H).filter(ImageFilter.GaussianBlur(38))
    x0 = W - pw
    feather = min(260, pw // 3)
    m = np.zeros((H, pw), np.float32)
    m[:, :] = np.clip(np.arange(pw, dtype=np.float32) / feather, 0, 1)[None, :] ** 1.2
    base.paste(photo, (x0, 0), Image.fromarray((m * 255).astype(np.uint8), "L"))
    return base


def ost_bang_mau(img, cfg):
    """Bang mau trang tri theo nen anh (phia chu, 55% ben trai):
    - nen sang / trung binh -> duong van, dau "+", not nhac mau TRANG (tong bac nhu cu);
    - nen toi -> doi sang VANG / CAM / DO, chon theo mau am noi bat trong anh (den nen, den san khau).
    cfg["ost_mau_vien"]: "tu_dong" (mac dinh) | "trang" | "vang" | "cam" | "do" | "#RRGGBB"."""
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    lum = a[:, :int(W * 0.55)] @ np.array([0.299, 0.587, 0.114], np.float32)
    med = float(np.median(lum))
    toi = med < float(cfg.get("ost_nguong_toi", 0.24))
    chon = str(cfg.get("ost_mau_vien") or "tu_dong").strip().lower()
    if chon == "tu_dong":
        chon = "trang"
        if toi:
            hsv = np.asarray(img.convert("RGB").resize((240, 135)).convert("HSV")).astype(np.float32)
            hh, ss, vv = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
            warm = (ss > 0.35) & (vv > 0.35) & ((hh < 60) | (hh > 330))
            chon = "vang"
            if warm.sum() >= 30:
                hw = np.where(hh[warm] > 180, hh[warm] - 360, hh[warm])
                wt = ss[warm] * vv[warm]
                m = float((hw * wt).sum() / wt.sum())
                chon = "vang" if m >= 33 else ("cam" if m >= 14 else "do")
    line = hex_rgb(chon) if chon.startswith("#") else OST_MAU.get(chon, OST_MAU["trang"])
    return {"toi": toi, "ten": chon, "duong": tuple(int(c) for c in line), "tim": OST_TIM,
            "a_duong": 0.16 if chon == "trang" else 0.24, "do_sang_nen": round(med, 3)}


def ost_pal(cfg):
    return cfg.get("_ost_pal") or {"toi": False, "ten": "trang", "duong": OST_MAU["trang"], "tim": OST_TIM,
                                   "a_duong": 0.16}


def ost_tim_mask(size, s=4):
    """Mat na trai tim (duong cong tham so), size px, khu rang cua."""
    import numpy as np
    from PIL import Image, ImageDraw
    n = int(size * s)
    t = np.linspace(0, 2 * math.pi, 240)
    x = 16 * np.sin(t) ** 3
    y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    x = (x - x.min()) / (x.max() - x.min()) * (n - 2) + 1
    y = (y - y.min()) / (y.max() - y.min()) * (n * 0.92 - 2) + 1 + n * 0.04
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(list(zip(x.tolist(), y.tolist())), fill=255)
    return m.resize((int(size), int(size)), Image.LANCZOS)


def ost_not_mask(size, kieu=0, s=4):
    """Mat na not nhac ve tay (khong can font): kieu 0 = not don co co (mot moc), 1 = hai not noi gach."""
    import numpy as np
    from PIL import Image, ImageDraw
    n = int(size * s)
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)

    def dau(cx, cy, rx, ry):
        t = np.linspace(0, 2 * math.pi, 60)
        c, si = math.cos(-0.38), math.sin(-0.38)
        px = cx + rx * np.cos(t) * c - ry * np.sin(t) * si
        py = cy + rx * np.cos(t) * si + ry * np.sin(t) * c
        d.polygon(list(zip(px.tolist(), py.tolist())), fill=255)
    sw = max(2, int(n * 0.055))
    if kieu == 0:
        cx, cy, rx, ry = n * 0.34, n * 0.80, n * 0.20, n * 0.135
        dau(cx, cy, rx, ry)
        x1 = cx + rx * 0.86
        d.rectangle((x1 - sw, n * 0.07, x1, cy - n * 0.02), fill=255)
        pts = []
        for k in range(21):                       # co cong (hai duong bezier) tu dinh than
            tt = k / 20
            pts.append((x1 + (1 - tt) ** 2 * 0 + 2 * (1 - tt) * tt * n * 0.40 + tt * tt * n * 0.22,
                        n * 0.07 + 2 * (1 - tt) * tt * n * 0.20 + tt * tt * n * 0.50))
        for k in range(20, -1, -1):
            tt = k / 20
            pts.append((x1 + 2 * (1 - tt) * tt * n * 0.26 + tt * tt * n * 0.16,
                        n * 0.16 + 2 * (1 - tt) * tt * n * 0.16 + tt * tt * n * 0.30))
        d.polygon(pts, fill=255)
    else:
        h1, h2 = (n * 0.24, n * 0.83), (n * 0.72, n * 0.75)
        rx, ry = n * 0.15, n * 0.105
        dau(*h1, rx, ry)
        dau(*h2, rx, ry)
        xa, xb = h1[0] + rx * 0.86, h2[0] + rx * 0.86
        ya, yb = n * 0.16, n * 0.08
        d.rectangle((xa - sw, ya, xa, h1[1] - n * 0.02), fill=255)
        d.rectangle((xb - sw, yb, xb, h2[1] - n * 0.02), fill=255)
        bh = n * 0.12
        d.polygon([(xa - sw, ya), (xb, yb), (xb, yb + bh), (xa - sw, ya + bh)], fill=255)
    return m.resize((int(size), int(size)), Image.LANCZOS)


def ost_grade(img, cfg):
    """Tong bac - tim nhat: giam bao hoa, nghieng xanh tim, nang vung toi; man suong lavender phia chu
    (chu trang doc ro tren ca nen toi lan nen sang). ost_mau: 0 (giu mau goc) .. 1 (mac dinh)."""
    import numpy as np
    from PIL import Image
    k = float(cfg.get("ost_mau", 1.0))
    pal = ost_bang_mau(img, cfg)
    cfg["_ost_pal"] = pal
    cfg.setdefault("_ost_pal_chinh", pal)
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    if pal["toi"]:                   # nen toi: giu mau am cua anh, man toi am nhe phia chu (khong phu tim)
        line = np.array(pal["duong"], np.float32)
        g = lum + (a - lum) * (1 - 0.12 * k)
        g = g * np.array([1 + 0.02 * k, 1.0, 1 - 0.04 * k], np.float32) + 4 * k
        x = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        veil = (np.clip((0.62 - x) / 0.62, 0, 1) ** 1.2) * 0.32 * k
        g = g * (1 - veil) + (line * 0.12 + 5) * veil
        bottom = np.clip((y - 0.80) / 0.20, 0, 1) ** 1.6 * 0.35 * k
        g = g * (1 - bottom) + (line * 0.08 + 3) * bottom
        return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    g = lum + (a - lum) * (1 - 0.38 * k)
    g = g * np.array([1 - 0.06 * k, 1 - 0.04 * k, 1 + 0.06 * k], np.float32)
    g = g * (1 - 0.12 * k) + 26 * k
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    veil = (np.clip((0.66 - x) / 0.66, 0, 1) ** 1.15) * 0.5 * k
    veil = veil * (0.75 + 0.25 * np.clip(1 - np.abs(y - 0.55) / 0.55, 0, 1))
    lav = np.array([146, 152, 196], np.float32)
    g = g * (1 - veil) + lav * veil
    bottom = np.clip((y - 0.80) / 0.20, 0, 1) ** 1.6 * 0.30 * k
    g = g * (1 - bottom) + np.array([70, 74, 112], np.float32) * bottom
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))


def ost_free_width(mask_l, y0=420, y1=730, x0=OST_X, margin=70):
    """Do rong con trong cho ten bai (tu le trai toi vien nhan vat trong dai y0..y1), theo mat na nhan vat."""
    import numpy as np
    if mask_l is None:
        return None
    m = np.asarray(mask_l)[y0:y1] > 128
    cols = np.where(m.any(0))[0]
    cols = cols[cols > x0 + 200]
    if not len(cols):
        return None
    return int(cols[0] - margin - x0)


def ost_title_lines(text, max_w):
    """Ten bai CHU HOA: 1 dong co 140..96 px; dai qua thi tach 2 dong can bang (<= 122 px)."""
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    t = (text or "").strip().upper()
    for sz in range(140, 95, -4):
        if d.textlength(t, font=ost_font("dam", sz)) <= max_w:
            return [t], sz
    words = t.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        wmax = max(d.textlength(a, font=ost_font("dam", 100)), d.textlength(b, font=ost_font("dam", 100)))
        if best is None or wmax < best[0]:
            best = (wmax, [a, b])
    if best is None:
        lines = [t]
    else:
        lines = best[1]
    for sz in range(122, 55, -3):
        if max(d.textlength(x, font=ost_font("dam", sz)) for x in lines) <= max_w:
            return lines, sz
    return lines, 56


def ost_trang_tri_tim(canvas, x, y, pal=None, dai=74, co=30):
    """Hoa van tren ten bai: gach manh - trai tim - gach manh (kieu thumbnail balada / bolero)."""
    from PIL import Image, ImageDraw, ImageFilter
    pal = pal or ost_pal({})
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    d.line((x, y, x + dai, y), fill=255, width=2)
    d.line((x + dai + co + 20, y, x + 2 * dai + co + 20, y), fill=255, width=2)
    paste_color(canvas, m, pal["duong"], 0.85)
    hm = Image.new("L", canvas.size, 0)
    hm.paste(ost_tim_mask(co), (int(x + dai + 10), int(y - co * 0.52)))
    paste_color(canvas, hm.filter(ImageFilter.GaussianBlur(7)), pal["tim"], 0.55)
    paste_color(canvas, hm, pal["tim"], 1.0)


def ost_text_block(canvas, title, sub, max_w, sub_on_canvas=True, pal=None):
    """Ve ten bai + hoa van tim + (dong phu). Tra ve y dong phu (baseline) de ve dong phu rieng theo bai."""
    from PIL import Image, ImageDraw, ImageFilter
    lines, sz = ost_title_lines(title, max_w)
    f = ost_font("dam", sz)
    lh = int(sz * 0.98)
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    base_last = OST_BASE
    for i, ln in enumerate(lines):
        d.text((OST_X, base_last - (len(lines) - 1 - i) * lh), ln, font=f, fill=255, anchor="ls")
    bb = m.getbbox() or (OST_X, base_last - sz, OST_X + 10, base_last)
    sh = Image.new("L", canvas.size, 0)
    sh.paste(m, (3, 6))
    paste_color(canvas, sh.filter(ImageFilter.GaussianBlur(9)), (24, 28, 64), 0.42)
    paste_color(canvas, m.filter(ImageFilter.GaussianBlur(14)), (235, 238, 255), 0.22)
    paste_color(canvas, m, (243, 245, 255), 1.0)
    ost_trang_tri_tim(canvas, OST_X + 6, bb[1] - 44, pal=pal)
    sub_y = base_last + int(max(70, sz * 0.62)) + 16
    if sub and sub_on_canvas:
        ost_sub(canvas, sub, sub_y, max_w)
    return sub_y


def ost_sub(canvas, text, y, max_w):
    from PIL import Image, ImageDraw, ImageFilter
    sz = 48
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    while sz > 28 and d.textlength(text, font=ost_font("manh", sz)) > max_w + 120:
        sz -= 2
    m = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(m).text((OST_X + 4, y), text, font=ost_font("manh", sz), fill=255, anchor="ls")
    sh = Image.new("L", canvas.size, 0)
    sh.paste(m, (2, 4))
    paste_color(canvas, sh.filter(ImageFilter.GaussianBlur(6)), (24, 28, 64), 0.40)
    paste_color(canvas, m, (238, 240, 255), 0.93)


def ost_bottom(canvas, label, pal=None, cfg=None):
    """Duong ke day (thanh tien trinh nen) + nhan chu gian rong o giua cum day (mac dinh giua khung)."""
    from PIL import Image, ImageDraw
    pal = pal or ost_pal({})
    bx0, bx1 = ost_x(cfg)
    g = {"bar_x0": bx0, "bar_x1": bx1, "bar_y": 955}
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    d.line((g["bar_x0"], g["bar_y"] + 1, g["bar_x1"], g["bar_y"] + 1), fill=255, width=2)
    for x in (g["bar_x0"], g["bar_x1"]):
        d.ellipse((x - 3, g["bar_y"] - 2, x + 3, g["bar_y"] + 4), fill=255)
    paste_color(canvas, m, pal["duong"], 0.5 if pal["ten"] == "trang" else 0.65)
    if label:
        mk, _w = spaced_mask(canvas.size, (bx0 + bx1) // 2, 1032, label.upper(), ost_font("vua", 25), 13, anchor="ms")
        paste_color(canvas, mk, (240, 242, 255) if pal["ten"] == "trang" else (250, 238, 222), 0.85)


def ost_overlay(cfg, title, sub, label, max_w):
    from PIL import Image
    pal = cfg.get("_ost_pal_chinh") or ost_pal(cfg)
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ost_text_block(c, title, sub, max_w, pal=pal)
    ost_bottom(c, label, pal=pal, cfg=cfg)
    return c


def ost_sub_layer(text, max_w, title, title_max_w):
    """Lop dong phu rieng cho 1 bai (playlist): cung vi tri dong phu cua khoi ten."""
    from PIL import Image
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = ost_text_block(tmp, title, None, title_max_w, sub_on_canvas=False)
    ost_sub(c, text, y, max_w)
    return c


def ost_cursor_png(path, pal=None):
    """Dau chay tren thanh tien trinh: trai tim do hong co quang (thay sao 4 canh)."""
    from PIL import Image, ImageFilter
    pal = pal or ost_pal({})
    c = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    hm = Image.new("L", (64, 64), 0)
    hm.paste(ost_tim_mask(26), (19, 20))
    paste_color(c, hm.filter(ImageFilter.GaussianBlur(6)), (255, 214, 220), 0.75)
    paste_color(c, hm, pal["tim"], 1.0)
    c.save(path)


def ost_decor(cfg, mask_l=None):
    """Trang tri dong nam trong clip lap. Tra ve (lop_nen, lop_truoc) cho chuyen_dong.tao_vong_lap.
    lop_nen: chu khong lo mo, van song cong troi cham, luoi "+", not nhac bay len cham (SAU nhan vat).
    lop_truoc: 2 quang sang am (vang hong / mau vien) troi nhe (TRUOC nhan vat, cong sang).
    Mau van, dau "+", not nhac theo bang mau ost_bang_mau (nen toi -> vang / cam / do)."""
    import colorsys
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    tau = 2 * math.pi

    def premul(img, a_scale=1.0):
        arr = np.asarray(img).astype(np.float32)
        a = arr[..., 3:4] / 255.0 * a_scale
        return (arr[..., :3] * a).astype(np.float32), a.astype(np.float32)

    pal = ost_pal(cfg)
    lc = tuple(int(c) for c in pal["duong"])
    trang = pal["ten"] == "trang"
    # chu khong lo mo
    w1 = (cfg.get("ost_chu_nen") or "THEME").upper()
    w2 = (cfg.get("ost_chu_nen_2") or "").upper()
    L1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mk, _ = spaced_mask((W, H), -14, 1000, w1, ost_font("dam", 250), 6, anchor="ls")
    if pal["toi"]:
        paste_color(L1, mk, tuple(int(c * 0.55) for c in lc), 0.20)
    else:
        paste_color(L1, mk, (36, 44, 104), 0.34)
    C1, A1 = premul(L1)
    C2 = A2 = None
    if w2:
        L2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        mk2b, _tw = spaced_mask((W, H), W + 70, 270, w2, ost_font("dam", 300), 8, anchor="rs")
        paste_color(L2, mk2b, (236, 240, 255) if trang else lc, 0.13 if trang else 0.10)
        C2, A2 = premul(L2)
    # luoi dau "+" (2 goc), mo dan ve phia trong
    G = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(G)
    for (xa, xb, ya, step_y, fade_dir) in ((10, 520, 16, 47, 1), (1420, 1910, 990, 33, -1)):
        rows = 3
        for r in range(rows):
            yy = ya + r * step_y
            for xx in range(xa, xb, 33):
                t = (xx - xa) / max(1, xb - xa)
                al = (1 - t) if fade_dir == 1 else t
                al = int(255 * 0.78 * max(0.0, al) ** 0.8)
                if al < 8:
                    continue
                gd.line((xx - 5, yy, xx + 5, yy), fill=lc + (al,), width=2)
                gd.line((xx, yy - 5, xx, yy + 5), fill=lc + (al,), width=2)
    CG, AG = premul(G)
    # not nhac (don + noi gach) bay len cham, lac nhe, hien/mo dan; chi dat o cho trong (khong sau nhan vat,
    # khong de len khoi ten bai). Moi not bay 1 luot / vong lap -> lien mach.
    mk_np = (np.asarray(mask_l) > 100) if mask_l is not None else np.zeros((H, W), bool)
    cand = []
    for yb in (900, 640, 380):
        for x_ in range(1880 - 70, 960, -86):
            cand.append((x_, yb))
    for x_ in (240, 430, 620):
        cand.append((x_, 330))
    hanh_trinh = 250
    chon_ = []
    for (x_, yb) in cand:
        y_top = max(0, yb - hanh_trinh - 60)
        if x_ < 900 and yb > 340:
            continue
        if mk_np[y_top:yb + 10, max(0, x_ - 30):min(W, x_ + 90)].mean() > 0.02:
            continue
        if any(abs(x_ - a_) < 150 and abs(yb - b_) < 200 for a_, b_ in chon_):
            continue
        chon_.append((x_, yb))
        if len(chon_) >= int(cfg.get("ost_so_not", 5)):
            break
    not_ = []
    for i_, (x_, yb) in enumerate(chon_):
        sz = (54, 42, 60, 46, 38, 50)[i_ % 6]
        mkn = ost_not_mask(sz, i_ % 2)
        spr = Image.new("RGBA", (sz + 24, sz + 24), (0, 0, 0, 0))
        mm = Image.new("L", spr.size, 0)
        mm.paste(mkn, (12, 12))
        paste_color(spr, mm.filter(ImageFilter.GaussianBlur(5)), lc, 0.45)
        paste_color(spr, mm, lc, 1.0)
        Cn, An = premul(spr, 0.62 if trang else 0.78)
        not_.append(dict(C=Cn, A=An, x=x_ - 12, yb=yb, ph=(i_ * 0.37) % 1.0, sway=10 + 4 * (i_ % 3)))

    # van song cong (vong tron dong tam o duoi - phai khung), troi cham 1 khoang van moi chu ky
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.sqrt((xx - 1350) ** 2 + (yy - 1350) ** 2).astype(np.float32)
    del yy, xx
    sp, lw = 16.0, 1.7
    shade = np.ones((H, W), np.float32)
    if mask_l is not None:                       # van mo di tren vung nhan vat (nhan vat che phia truoc)
        mk_ = np.asarray(mask_l).astype(np.float32) / 255.0
        shade = 1 - 0.7 * mk_
    a_line = float(cfg.get("ost_van", 0.0))
    col_line = np.array(lc, np.float32)

    def lop_nen(u):
        if a_line > 0:
            off = -sp * u
            dd = np.abs(np.mod(dist - off + sp / 2, sp) - sp / 2)
            al = np.clip(1 - dd / (lw / 2 + 0.5), 0, 1) * a_line * shade
        else:
            al = None
        k1 = 0.85 + 0.15 * math.sin(tau * u)
        C = C1 * k1 + CG
        A = A1 * k1 + AG
        if C2 is not None:
            k2 = 0.8 + 0.2 * math.sin(tau * u + 2.0)
            C = C + C2 * k2
            A = A + A2 * k2
        if not_:
            C = C.copy()
            A = A.copy()
        for nt in not_:
            f_ = (u + nt["ph"]) % 1.0
            kf = math.sin(math.pi * f_) ** 1.3
            if kf < 0.02:
                continue
            hh, ww = nt["A"].shape[:2]
            xx_ = int(round(nt["x"] + nt["sway"] * math.sin(tau * (u + nt["ph"]))))
            yy_ = int(round(nt["yb"] - hanh_trinh * f_)) - hh
            xa, ya = max(0, xx_), max(0, yy_)
            xb, yb_ = min(W, xx_ + ww), min(H, yy_ + hh)
            if xb <= xa or yb_ <= ya:
                continue
            sl = (slice(ya - yy_, yb_ - yy_), slice(xa - xx_, xb - xx_))
            C[ya:yb_, xa:xb] += nt["C"][sl] * kf
            A[ya:yb_, xa:xb] += nt["A"][sl] * kf
        A = np.clip(A, 0, 1)
        if al is not None:
            a3 = al[..., None]
            C = col_line * a3 + C * (1 - a3)
            A = a3 + A * (1 - a3)
        return C, A

    # quang sang am (tuy bien theo nen anh va ost_vet_sang: False | True | "am" | "tu_dong" | "vang" | "hong" | "lanh" | "bokeh" | dict)
    vs = cfg.get("ost_vet_sang", True)

    def _glow_rgb(mau):
        if isinstance(mau, (list, tuple)) and len(mau) == 3:
            return np.array(mau, np.float32)
        m = str(mau or "am").strip().lower()
        if m.startswith("#"):
            return np.array(hex_rgb(m), np.float32)
        if m == "tu_dong":
            return np.array(lc, np.float32) if not trang else np.array((245, 212, 198), np.float32)
        bang = {"am": (255, 204, 178) if trang else lc, "vang": (255, 215, 130),
                "hong": (255, 175, 205), "lanh": (185, 210, 255)}
        return np.array(bang.get(m, bang["am"]), np.float32)

    def prism(wd, ht, mau_rgb, round_orb=False):
        yy_, xx_ = np.mgrid[0:ht, 0:wd].astype(np.float32)
        if round_orb:
            a = np.exp(-(((xx_ - wd / 2) / (wd * 0.36)) ** 2 + ((yy_ - ht / 2) / (ht * 0.36)) ** 2) * 2.4)
        else:
            a = np.exp(-(((xx_ - wd / 2) / (wd * 0.42)) ** 2 + ((yy_ - ht / 2) / (ht * 0.36)) ** 2) * 2.2)
        return mau_rgb[None, None, :] * a[..., None]

    flares = []
    if vs is not False:
        opts = vs if isinstance(vs, dict) else {}
        kieu = str(opts.get("kieu") or ("bokeh" if str(vs).strip().lower() == "bokeh" else "dai")).strip().lower()
        manh = float(opts.get("manh", 1.0))
        mau_key = opts.get("mau") if isinstance(vs, dict) else (vs if isinstance(vs, str) and vs.strip().lower() != "bokeh" else "am")
        mau_quang = _glow_rgb(mau_key)
        vi_tri = opts.get("vi_tri")
        if isinstance(vi_tri, list) and vi_tri:
            for item in vi_tri:
                wd, ht = int(item.get("w", 240)), int(item.get("h", 80))
                flares.append(dict(spr=prism(wd, ht, mau_quang, kieu == "bokeh"),
                                   x=int(item.get("x", 360)), y=int(item.get("y", 720)),
                                   ph=float(item.get("ph", 0.0)), k=float(item.get("k", 0.24)) * manh))
        elif kieu == "bokeh":
            so = max(1, min(8, int(opts.get("so", 4))))
            mau_bokeh = [(340, 820, 140, 0.22, 0.0), (980, 520, 110, 0.18, 1.7),
                         (620, 260, 96, 0.15, 3.1), (1560, 740, 120, 0.16, 4.4)]
            for bx, by, sz, bk, bph in mau_bokeh[:so]:
                flares.append(dict(spr=prism(sz, sz, mau_quang, round_orb=True),
                                   x=bx, y=by, ph=bph, k=bk * manh))
        elif kieu == "nhe":
            flares = [dict(spr=prism(260, 70, mau_quang), x=380, y=820, ph=0.0, k=0.20 * manh)]
        else:
            flares = [dict(spr=prism(300, 80, mau_quang), x=360, y=850, ph=0.0, k=0.30 * manh),
                      dict(spr=prism(220, 60, mau_quang), x=1010, y=540, ph=2.1, k=0.20 * manh)]

    def lop_truoc(u):
        if not flares:
            return None
        out = np.zeros((H, W, 3), np.float32)
        for f in flares:
            spr = f["spr"]
            x = int(f["x"] + 45 * math.sin(tau * u + f["ph"]))
            y = int(f["y"] + 8 * math.sin(tau * 2 * u + f["ph"]))
            k = f["k"] * (0.55 + 0.45 * math.sin(tau * 2 * u + f["ph"]))
            if k <= 0:
                continue
            hh, ww = spr.shape[:2]
            xa, ya = max(0, x), max(0, y)
            xb, yb_ = min(W, x + ww), min(H, y + hh)
            if xb <= xa or yb_ <= ya:
                continue
            out[ya:yb_, xa:xb] += spr[ya - y:yb_ - y, xa - x:xb - x] * k
        return out

    return lop_nen, lop_truoc


def tao_chuyen_dong(cfg, img, out_mp4, kh, decor=None, mask_path=None):
    """Tao (hoac dung lai neu anh + tuy chon khong doi) clip lap chuyen dong nhe cho 1 anh nen.
    cfg["chuyen_dong"]: true | {"muc": 1.0, "giay": 12, "loai": "anh_that"|"ve", "hat": 1.0, "quang": 0.07}."""
    import hashlib
    sys.path.insert(0, str(HERE))
    import chuyen_dong as cdm
    opts = chuyen_dong_opts(cfg)
    hat = opts.get("hat", 1.0)
    kw = {"giay": float(opts.get("giay", 8 if opts.get("bo_phan") else 12)),
          "muc": float(opts.get("muc", 0.45 if opts.get("bo_phan") else 1.0)),
          "loai": opts.get("loai", "anh_that"), "hat": 1.0 if isinstance(hat, dict) else float(hat),
          "quang": float(opts.get("quang", 0.07)), "fps": int(cfg.get("fps", 30))}
    for k_ in ("bo_phan", "den", "khoi", "zoom", "troi", "nhan_vat_them", "nhan_vat_bot", "nen_troi", "anh_phu"):
        if opts.get(k_) is not None:
            kw[k_] = opts[k_]
    if isinstance(hat, dict):
        kw["hat_cfg"] = hat
    if decor:
        kw["mau_hat"] = (246, 247, 255)
    out_mp4 = Path(out_mp4)
    h = hashlib.md5(img.tobytes())
    for v_ in (kw.get("anh_phu") or {}).values():          # anh phu doi -> tao lai clip
        try:
            h.update(hashlib.md5(Path(v_).read_bytes()).digest())
        except OSError:
            pass
    for bp_ in (kw.get("bo_phan") or []):
        if isinstance(bp_, dict) and bp_.get("anh_lop"):
            try:
                h.update(hashlib.md5(Path(bp_["anh_lop"]).read_bytes()).digest())
            except OSError:
                pass
    h.update(json.dumps([kw, bool(decor), cdm.PHIEN_BAN, OST_PHIEN_BAN, {k: cfg.get(k) for k in sorted(cfg) if k.startswith("ost_")}],
                        sort_keys=True, default=str).encode())
    key = h.hexdigest()
    meta = out_mp4.with_suffix(".json")
    try:
        if out_mp4.exists() and json.loads(meta.read_text(encoding="utf-8")).get("key") == key:
            return json.loads(meta.read_text(encoding="utf-8"))
    except Exception:
        pass
    lop_nen = lop_truoc = None
    if decor:
        lop_nen, lop_truoc = decor
    print(f"Tao clip chuyen dong nhe {kw['giay']:.0f} s (muc {kw['muc']})...", file=sys.stderr, flush=True)
    info = cdm.tao_vong_lap(img, out_mp4, mat_na=mask_path, lop_nen=lop_nen, lop_truoc=lop_truoc, **kw)
    info["key"] = key
    meta.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def chuyen_dong_opts(cfg):
    """cfg["chuyen_dong"]: true | false | {tuy chon} | "khung_xuong.json" | {"rig": "khung_xuong.json", ...}.
    File khung xuong (bo_phan, den, khoi, hat...) tinh tu thu muc chua project.json."""
    cd = cfg.get("chuyen_dong")
    if cd is False or cd == 0:
        return {"muc": 0}
    if isinstance(cd, str):
        cd = {"rig": cd}
    opts = dict(cd) if isinstance(cd, dict) else {}
    goc = Path(cfg.get("_project_base") or ".")
    if opts.get("rig"):
        rp = Path(opts.pop("rig"))
        if not rp.is_absolute():
            rp = goc / rp
        base = json.loads(rp.read_text(encoding="utf-8-sig"))
        if isinstance(base.get("anh_phu"), dict):          # duong dan anh phu tinh tu thu muc file khung xuong
            base["anh_phu"] = {k: (str(v) if Path(v).is_absolute() else str(rp.parent / v))
                               for k, v in base["anh_phu"].items() if v}
        if isinstance(base.get("bo_phan"), list):
            for bp_ in base["bo_phan"]:
                if isinstance(bp_, dict) and bp_.get("anh_lop") and not Path(bp_["anh_lop"]).is_absolute():
                    bp_["anh_lop"] = str(rp.parent / bp_["anh_lop"])
        base.update(opts)
        opts = base
    if isinstance(opts.get("anh_phu"), dict):
        opts["anh_phu"] = {k: (str(v) if Path(v).is_absolute() else str(goc / v))
                           for k, v in opts["anh_phu"].items() if v}
    return opts


def tach_mat_na(img, path, cfg):
    """Mat na nhan vat (luu PNG de dung lai). None neu khong tach duoc / tat chuyen dong."""
    from PIL import Image
    import hashlib
    cd = chuyen_dong_opts(cfg)
    if float(cd.get("muc", 1)) <= 0 and not cd.get("bo_phan"):
        return None
    sys.path.insert(0, str(HERE))
    import chuyen_dong as cdm
    import numpy as np
    path = Path(path)
    key = hashlib.md5(img.tobytes()).hexdigest()
    kp = path.with_suffix(".key")
    if path.exists() and kp.exists() and kp.read_text() == key:
        return Image.open(path).convert("L")
    loai = cd.get("loai", "anh_that")
    try:
        a = cdm.tach_nhan_vat(img, loai)
    except Exception as e:
        print(f"Khong tach duoc nhan vat: {e}", file=sys.stderr)
        return None
    m = Image.fromarray((a * 255).astype(np.uint8), "L")
    m.save(path)
    kp.write_text(key)
    return m


# ----------------------------------------------------------------------------- bo dung video nen dong (chung)
DONG_STYLES = {
    # video 1 bai
    "nghe_nhac":   dict(static="nghe_nhac", spectrum=True, progress=True, loi="cho_spectrum", particles=[]),
    "mv_loi_hop":  dict(static="logo_bug", spectrum=False, progress=False, loi="hop", particles=[]),
    "mv_hoa_nhac": dict(static="badge_round", spectrum=False, progress=False, loi="duoi", particles=[],
                        subscribe=[0.22, 0.68]),
    "dien_anh":    dict(static=None, spectrum=False, progress=False, loi="duoi", particles=[], title_card=True),
    # hoc tu "Ascending - Liv: Empyrea OST" (Punishing: Gray Raven): 1 bai hoac playlist, nhan vat chuyen dong nhe
    "ost_bac":     dict(static="ost", spectrum=True, progress=True, loi="ost", particles=[], ost=True),
    # playlist nen dong (khong danh sach bai)
    "bolero_tieu_de": dict(static=None, spectrum=False, progress=False, loi="duoi",
                           particles=["canh_hoa", "lap_lanh"], callouts=True, subscribe_every=420),
    "bolero_mo_dau":  dict(static=None, spectrum=False, progress=False, loi="duoi",
                           particles=["lap_lanh", "dom_sang"], intro_card=True, slogans_every=170, subscribe_every=330),
}


def dong_style(cfg):
    st = cfg.get("kieu") or ("bolero_tieu_de" if cfg.get("mode") == "playlist_dong" else "nghe_nhac")
    s = dict(DONG_STYLES[st])
    for k in ("spectrum", "progress", "particles", "subscribe", "title_card", "callouts", "intro_card",
              "slogans_every", "subscribe_every"):
        if k in cfg:
            s[k] = cfg[k]
    s["name"] = st
    return s


# ----------------------------------------------------------------------------- nen video cua nguoi dung
# Nguoi dung tha file video (.mp4/.mov/...) vao _dau_vao thay cho anh tinh -> "nen_video" trong project.json.
# Dung cho MOI che do (4 mau danh sach + bai_le + playlist_dong). Khong ton credit AI.
#   - 1 clip du dai: dung thang. Clip ngan / nhieu clip: render_video.ps1 ghep 1 lan thanh khung/chuoi.mp4
#     (chuan hoa 1920x1080, chuyen canh mem giua cac clip, hoa duoi vao dau de lap lien mach) roi lap den het bai.
#   - nen_video_lap = "ca_chuoi" (mac dinh: lap lai ca chuoi) | "clip_cuoi" (chay chuoi 1 lan roi lap clip
#     danh dau "hat": true, khong danh dau thi clip cuoi - vd clip ca si hat).
#   - Clip doc (9:16) / vuong: tu dat giua tren nen mo cua chinh no (fit "blur"); "cover" = phong kin + cat.
#   - Am thanh cua clip bi bo, chi dung MP3.
#   - src_device: duong dan file goc tren may -> render_video.ps1 tu chep vao khung\ (khong can commit video).
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")


def probe_video(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height:stream_side_data=rotation",
                          "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", check=True).stdout
    j = json.loads(out)
    vs = next((x for x in j.get("streams", []) if x.get("codec_type") == "video"), {})
    w, h = int(vs.get("width") or W), int(vs.get("height") or H)
    rot = 0
    for sd in vs.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    if abs(rot) % 180 == 90:                  # video dien thoai quay doc: ffmpeg tu xoay khi giai ma
        w, h = h, w
    has_a = any(x.get("codec_type") == "audio" for x in j.get("streams", []))
    return float(j["format"]["duration"]), w, h, has_a


def video_clips_cfg(cfg):
    """Chuan hoa cfg['nen_video'] -> [{file, src_device, start, duration, w, h, fit, zoom, anchor_x, anchor_y, hat}]."""
    items = cfg.get("nen_video") or []
    if isinstance(items, (str, dict)):
        items = [items]
    out = []
    for c in items:
        c = {"file": c} if isinstance(c, str) else dict(c)
        f = c.get("file")
        if f and Path(f).exists():
            d, w, h, _ = probe_video(f)
            c.setdefault("w", w)
            c.setdefault("h", h)
            full = d - float(c.get("start") or 0)
            c["duration"] = min(float(c["duration"]), full) if c.get("duration") else full
        if not c.get("duration"):
            raise SystemExit(f"nen_video: khong doc duoc thoi luong cua {f or c.get('src_device')} "
                             "(stage file len cloud, hoac ghi \"duration\" bang tay)")
        c["duration"] = float(c["duration"])
        out.append(c)
    return out


def _vnorm(k, lab, fps, c, pre=""):
    """Chuan hoa 1 clip [k:v] -> [lab] 1920x1080, fps co dinh. Clip doc/vuong: dat giua tren nen mo cua chinh no."""
    fit = c.get("fit", "auto")
    w, h = float(c.get("w") or W), float(c.get("h") or H)
    if fit == "auto":
        fit = "blur" if w / h < 1.45 else "cover"
    if fit != "blur":
        return [f"[{k}:v]{pre}{_norm(fps, c.get('zoom', 1.0), c.get('anchor_x', 0.5), c.get('anchor_y', 0.5))}[{lab}]"]
    p = f"vn{k}"
    return [f"[{k}:v]{pre}fps={fps},setsar=1,split[{p}a][{p}b]",
            f"[{p}a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,"
            f"scale={W}:{H},eq=brightness=-0.10:saturation=0.85[{p}m]",
            f"[{p}b]scale={W}:{H}:force_original_aspect_ratio=decrease,setsar=1[{p}f]",
            f"[{p}m][{p}f]overlay=x=(W-w)/2:y=(H-h)/2,format=yuv420p[{lab}]"]


def video_bg(cfg, D, fps, kh, base_idx=0):
    """Ke hoach nen video. Tra ve dict: inputs (dau vao cua lenh render chinh, bat dau tu chi so base_idx),
    bg_parts (filter tao nhan [bgv]), copy (file can chep tu may nguoi dung), prep (lenh ghep chuoi chay 1 lan),
    still (anh PIL 1920x1080 lay tu clip dau: thumbnail + du phong), info."""
    from PIL import Image
    clips = video_clips_cfg(cfg)
    kh = Path(kh)
    copy, prep, inputs, parts = [], [], [], []
    for i, c in enumerate(clips):
        ext = Path(c.get("src_device") or c.get("file") or "x.mp4").suffix.lower() or ".mp4"
        c["rel"] = f"khung/canh_{i + 1:02d}{ext if ext in VIDEO_EXT else '.mp4'}"
        if c.get("src_device"):
            copy.append({"file": c["rel"], "src": c["src_device"], "idx": i})
        elif c.get("file") and Path(c["file"]).exists():          # video dinh kem trong chat -> chep vao du an
            if Path(c["file"]).resolve() != (kh.parent / c["rel"]).resolve():
                shutil.copy(c["file"], kh.parent / c["rel"])
        else:
            raise SystemExit(f"nen_video: clip {i + 1} khong co file tren cloud lan src_device")
    lap = cfg.get("nen_video_lap", "ca_chuoi")
    xf = float(cfg.get("nen_video_chuyen", cfg.get("transition_duration", 1.0)))
    xf = max(0.3, min(xf, min(c["duration"] for c in clips) / 3))
    tr = cfg.get("transition", "fade")
    total_raw = sum(c["duration"] for c in clips) - (len(clips) - 1) * xf
    single_direct = (len(clips) == 1 and not clips[0].get("start") and clips[0]["duration"] >= D + 0.5)
    if len(clips) == 1 and clips[0].get("loop") == "seamless" and not clips[0].get("start") and not single_direct:
        c = clips[0]                              # clip lap lien mach (chuyen dong nhe): lap thang, khong ghep
        inputs.append({"type": "video", "file": c["rel"], "loop": True})
        parts += _vnorm(base_idx, "bgv", fps, c)
        info = f"clip lap lien mach {c['duration']:.0f} s"
    elif single_direct:
        c = clips[0]
        inputs.append({"type": "video", "file": c["rel"], "loop": False, "t": round(D + 1, 3)})
        parts += _vnorm(base_idx, "bgv", fps, c)
        info = "1 clip du dai, dung thang"
    else:
        need_loop = total_raw < D + 0.5
        use = clips
        if not need_loop:                        # chuoi da dai hon bai: chi lay so clip can thiet
            acc, use = 0.0, []
            for c in clips:
                use.append(dict(c))
                acc += c["duration"] - (xf if len(use) > 1 else 0)
                if acc >= D + 1:
                    use[-1]["duration"] -= acc - (D + 1)
                    break
        seam = need_loop and lap != "clip_cuoi"
        pin, pparts = [], []
        for k, c in enumerate(use):
            pin.append({"file": c["rel"], "ss": float(c.get("start") or 0), "t": round(c["duration"], 3)})
            pparts += _vnorm(k, f"c{k}", fps, c)
        prev, off = "c0", 0.0
        for k in range(1, len(use)):
            off += use[k - 1]["duration"] - xf
            pparts.append(f"[{prev}][c{k}]xfade=transition={tr}:duration={xf:.3f}:offset={off:.3f}[x{k}]")
            prev = f"x{k}"
        L = sum(c["duration"] for c in use) - (len(use) - 1) * xf
        if seam:                                  # hoa duoi chuoi vao dau chuoi -> lap khong giat
            pparts += [f"[{prev}]split[sa][sb]",
                       f"[sa]trim=start={xf:.3f},setpts=PTS-STARTPTS[body]",
                       f"[sb]trim=end={xf:.3f},setpts=PTS-STARTPTS[head]",
                       f"[body][head]xfade=transition=fade:duration={xf:.3f}:offset={L - 2 * xf:.3f}[sq]"]
            prev, L = "sq", L - xf
        pparts.append(f"[{prev}]format=yuv420p[v]")
        pf = ";".join(pparts)
        assert " " not in pf and '"' not in pf
        prep.append({"label": f"Ghép {len(use)} clip nền thành 1 chuỗi (chạy 1 lần)", "out": "khung/chuoi.mp4",
                     "inputs": pin, "filter": pf,
                     "args": ["-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                              "-pix_fmt", "yuv420p", "-r", str(fps), "-t", f"{L:.3f}"]})
        if need_loop and lap == "clip_cuoi":
            h = next((c for c in clips if c.get("hat")), clips[-1])
            inputs.append({"type": "video", "file": "khung/chuoi.mp4", "loop": False, "t": round(L, 3)})
            inputs.append({"type": "video", "file": h["rel"], "loop": True, "crossfade": h.get("loop") != "seamless"})
            parts.append(f"[{base_idx}:v]setsar=1,format=yuv420p,fps={fps}[q0]")
            parts += _vnorm(base_idx + 1, "q1", fps, h)
            parts.append(f"[q0][q1]xfade=transition={tr}:duration={xf:.3f}:offset={L - xf:.3f}[bgv]")
            info = f"{len(clips)} clip noi nhau ({L:.0f} s) roi lap clip '{Path(h['rel']).name}'"
        else:
            inputs.append({"type": "video", "file": "khung/chuoi.mp4", "loop": need_loop})
            parts.append(f"[{base_idx}:v]setsar=1,format=yuv420p,fps={fps}[bgv]")
            info = (f"{len(use)} clip noi thanh chuoi {L:.0f} s" + (", lap lai ca chuoi den het bai" if need_loop else ""))
    # khung tinh lay tu clip dau (thumbnail, anh du phong, kiem tra bo cuc)
    still = None
    c0 = clips[0]
    if c0.get("file") and Path(c0["file"]).exists():
        tmp = kh / "_khung_tu_clip.png"
        t = float(c0.get("start") or 0) + min(c0["duration"] * 0.3, float(cfg.get("thumb_at", 2.0)))
        vf = ";".join(_vnorm(0, "o", fps, c0))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", c0["file"], "-filter_complex", vf,
                        "-map", "[o]", "-frames:v", "1", str(tmp)], check=True)
        still = Image.open(tmp).convert("RGB")
        still.load()
        tmp.unlink()
    return {"inputs": inputs, "bg_parts": parts, "copy": copy, "prep": prep, "still": still, "info": info,
            "clips": clips}


def matte_rgba(img_on_black, img_on_white):
    """Tu 2 ban ve cung 1 khung tren nen den va nen trang -> lop RGBA chinh xac (phan toi, chu, vien sang)
    de dat len video nen. Moi phep tron trong khung deu tuyen tinh theo nen nen cach nay khop tung diem anh."""
    import numpy as np
    from PIL import Image
    b = np.asarray(img_on_black.convert("RGB")).astype(np.float32)
    w = np.asarray(img_on_white.convert("RGB")).astype(np.float32)
    keep = np.clip((w - b).mean(axis=2) / 255.0, 0, 1)        # ti le nen con lo ra
    a = 1 - keep
    col = np.where(a[..., None] > 1 / 255, b / np.maximum(a[..., None], 1e-3), 0)
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def dong_filter(cfg, D, st, inp, bg_parts, trims, seg_fade_audio=True):
    """inp: chi so dau vao {'ov','lop','hat','audio':[...]}. bg_parts: cac lenh filter tao [bg]."""
    fps = int(cfg["fps"])
    Ds = f"{D:.3f}"
    fo = float(cfg.get("fade_out", 3.0))
    fo_st = max(0.0, D - fo)
    parts = []
    # am thanh: cat dau tung bai, ghep, mo dan cuoi
    al = []
    for k, (ia, tr) in enumerate(zip(inp["audio"], trims)):
        cut = f"atrim=start={tr:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.4," if tr > 0 else ""
        parts.append(f"[{ia}:a]{cut}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{k}]")
        al.append(f"[a{k}]")
    if len(al) > 1:
        parts.append(f"{''.join(al)}concat=n={len(al)}:v=0:a=1[acat]")
        src = "[acat]"
    else:
        src = "[a0]"
    split = st["spectrum"]
    parts.append(f"{src}afade=t=out:st={fo_st:.2f}:d={fo:.2f}" + (",asplit=2[a][avis]" if split else "[a]"))
    parts += bg_parts
    cur = "bg"
    if inp.get("intro_kenh") is not None:
        parts += _intro_blur_parts("bg", "bg_ik", inp["intro_giay"], fps)
        cur = "bg_ik"
    n = 0

    def ov(src_lab, x=0, y=0, extra=""):
        nonlocal cur, n
        n += 1
        parts.append(f"[{cur}][{src_lab}]overlay=x={x}:y={y}{extra}[w{n}]")
        cur = f"w{n}"

    if inp.get("hat") is not None:
        parts.append(f"[{inp['hat']}:v]format=yuva420p,scale={W}:{H}[hat]")
        ov("hat", extra=":shortest=0:eof_action=repeat")
    if inp.get("ov") is not None:
        if inp.get("intro_kenh") is not None:   # cho bieu trung giua tan han roi moi hien tieu de / logo goc
            ov_st = max(0.8, float(inp["intro_giay"]) - 0.20)
            parts.append(f"[{inp['ov']}:v]format=rgba,fps={fps},fade=t=in:st={ov_st:.2f}:d=1.1:alpha=1[ovf]")
            ov("ovf", extra=":format=yuv420")
        elif st.get("ost"):            # chu hien dan sau khi hinh len (nhu video goc)
            parts.append(f"[{inp['ov']}:v]format=rgba,fps={fps},fade=t=in:st=0.8:d=1.4:alpha=1[ovf]")
            ov("ovf", extra=":format=yuv420")
        else:
            ov(f"{inp['ov']}:v", extra=":format=yuv420")
    if inp.get("lop") is not None:
        parts.append(f"[{inp['lop']}:v]format=yuva420p[lop]")
        ov("lop")
    if st["spectrum"]:
        g = ost_geometry(cfg) if st.get("ost") else single_geometry(cfg)
        sw, sh, bars = int(cfg["spectrum_width"]), int(cfg["spectrum_height"]), int(cfg["spectrum_bars"])
        step = max(6, sw // bars)
        sw = step * bars
        gap = int(cfg.get("spectrum_gap") or max(3, step * 2 // 5))
        if st.get("ost"):
            bw_ = g["bar_x1"] - g["bar_x0"]
            if sw > bw_:                             # cum day hep hon (ost_thanh): bot vach, giu do rong vach
                bars = max(16, bars * bw_ // sw)
                step = max(6, bw_ // bars)
                sw = step * bars
            g["spec_x"] = (g["bar_x0"] + g["bar_x1"] - sw) // 2
        gen_h = int(sh / 0.47)
        overlap = 1 - (48000 / fps) / 4096
        r, gg, b = (v / 255 for v in hex_rgb(cfg.get("spectrum_color", cfg["accent"])))
        ik_fade = ""
        if inp.get("intro_kenh") is not None:
            ik_st = max(0.5, float(inp["intro_giay"]) - 0.20)
            ik_fade = f"fade=t=in:st={ik_st:.2f}:d=1.0:alpha=1,"
        parts.append(f"[avis]highpass=f=80,treble=g=24:f=800,volume=-8dB,"
                     f"showfreqs=s={bars + 12}x{gen_h}:mode=bar:ascale=log:fscale=log:win_size=4096:rate={fps}:"
                     f"overlap={overlap:.6f}:averaging=2:cmode=combined:colors=white,crop={bars}:{sh}:8:0,"
                     f"scale={sw}x{sh}:flags=neighbor,drawgrid=w={step}:h=1000:t={gap}:c=black@1,"
                     f"colorkey=black:0.05:0,colorchannelmixer=rr={r:.3f}:gg={gg:.3f}:bb={b:.3f},"
                     f"colorchannelmixer=aa={float(cfg.get('spectrum_alpha', 0.9)):.2f},{ik_fade}split[s1][s2]")
        parts.append("[s2]boxblur=6:1[glow]")
        ov("glow", g["spec_x"], g["spec_y"])
        ov("s1", g["spec_x"], g["spec_y"])
    if st["progress"] and st.get("ost"):
        g = ost_geometry(cfg)
        x0, x1, by = g["bar_x0"], g["bar_x1"], g["bar_y"]
        bw = x1 - x0
        ik_en = ""
        if inp.get("intro_kenh") is not None:
            ik_st = max(0.5, float(inp["intro_giay"]) - 0.20)
            ik_en = f":enable='gte(t,{ik_st:.2f})'"
        parts.append(f"color=c=white:s={bw}x3:r={fps}:d={Ds},format=rgba,"
                     f"geq=r='245':g='247':b='255':a='235*lt(X,W*T/{Ds})'[pb]")
        ov("pb", x0, by, extra=ik_en)
        if inp.get("sao") is not None:
            ov(f"{inp['sao']}:v", f"'{x0}+{bw}*t/{Ds}-32'", by + 1 - 32, extra=ik_en)
    elif st["progress"]:
        g = single_geometry(cfg)
        x0, x1, by = g["bar_x0"], g["bar_x1"], g["bar_y"]
        bw = x1 - x0
        rr, g2, bb = hex_rgb(cfg["accent"])
        parts.append(f"color=c=0x{rr:02X}{g2:02X}{bb:02X}:s={bw}x6:r={fps}:d={Ds},format=rgba,"
                     f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*lt(X,W*T/{Ds})'[pb]")
        ov("pb", x0, by)
        parts.append(f"color=c=white:s=18x18:r={fps}:d={Ds},format=rgba,"
                     f"geq=r='255':g='255':b='255':a='255*lt(hypot(X-8.5,Y-8.5),8.6)'[kn]")
        ov("kn", f"'{x0}+{bw}*t/{Ds}-9'", by - 6)
        n += 1
        parts.append(f"[{cur}]drawtext=fontfile=khung/so.ttf:fontsize=26:fontcolor=white@0.85:"
                     f"shadowcolor=black@0.6:shadowx=2:shadowy=3:x={x0}:y={g['time_y']}-ascent:"
                     f"text='%{{pts\\:gmtime\\:0\\:%M\\\\\\:%S}}'[w{n}]")
        cur = f"w{n}"
    if inp.get("ass"):
        n += 1
        parts.append(f"[{cur}]{inp['ass']}[w{n}]")
        cur = f"w{n}"
    if inp.get("intro_kenh") is not None:
        parts.append(f"[{inp['intro_kenh']}:v]format=yuva420p[ikv]")
        ov("ikv", extra=":eof_action=pass")
    parts.append(f"[{cur}]fade=t=in:st=0:d={float(cfg.get('fade_in', 1.5)):.2f},"
                 f"fade=t=out:st={fo_st:.2f}:d={fo:.2f},format=yuv420p[v]")
    f = ";".join(parts)
    assert " " not in f and '"' not in f, "filter khong duoc co dau cach / ngoac kep (PowerShell 5.1)"
    return f


def _norm(fps, zoom=1.0, ax=0.5, ay=0.5):
    # fps dat CUOI: anh tinh chi giai ma 1 khung/giay (-framerate 1) roi moi nhan len 30 -> nhanh gap ~2,5 lan
    # zoom/ax/ay: phong to + diem neo khi cat (ax=0 giu phan trai -> nhan vat dich sang phai)
    z = max(1.0, float(zoom or 1.0))
    if z == 1.0 and float(ax) == 0.5 and float(ay) == 0.5:
        return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p,fps={fps}"
    zw, zh = int(round(W * z / 2) * 2), int(round(H * z / 2) * 2)
    return (f"scale={zw}:{zh}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:(iw-{W})*{float(ax):.3f}:(ih-{H})*{float(ay):.3f},setsar=1,format=yuv420p,fps={fps}")


def load_dong(path):
    pj = Path(path).resolve()
    cfg = dict(SINGLE_DEFAULTS)
    raw = json.loads(pj.read_text(encoding="utf-8-sig"))
    cfg.update(raw)
    base = pj.parent

    def fix(v):
        return str(base / v) if v and not Path(v).is_absolute() else v
    for k in ("background", "audio", "motion_file", "lyrics", "badge_image"):
        if cfg.get(k):
            cfg[k] = fix(cfg[k])
    for c in cfg.get("motion_clips") or []:
        for k in ("file", "image"):
            if c.get(k):
                c[k] = fix(c[k])
    nv = cfg.get("nen_video")
    if nv:
        nv = [nv] if isinstance(nv, (str, dict)) else nv
        cfg["nen_video"] = [{"file": fix(c)} if isinstance(c, str) else dict(c, file=fix(c.get("file"))) for c in nv]
    for t in cfg.get("tracks") or []:
        for k in ("audio", "background", "clip_file", "lyrics"):
            if t.get(k):
                t[k] = fix(t[k])
    if not cfg.get("project_dir"):
        cfg["project_dir"] = str(HERE.parent / ascii_slug(cfg.get("output_name") or cfg.get("title", "video")))
    cfg["_raw_keys"] = tuple(k for k, v in raw.items() if v is not None)
    cfg["_project_base"] = str(base)
    apply_kenh(cfg, cfg["_raw_keys"])
    return cfg


def cmd_build_dong(cfg, args):
    """mode bai_le (1 bai) va playlist_dong (nhieu bai, nen tung bai, khong danh sach)."""
    from PIL import Image
    out = Path(cfg["project_dir"])
    kh = out / "khung"
    kh.mkdir(parents=True, exist_ok=True)
    st = dong_style(cfg)
    if st.get("ost"):
        for k_, v_ in OST_DEFAULTS.items():
            if k_ not in cfg.get("_raw_keys", ()):
                cfg[k_] = v_
    fps = int(cfg["fps"])
    multi = cfg.get("mode") == "playlist_dong"
    # ---- bai nhac
    if multi:
        tracks = cfg["tracks"]
    else:
        tracks = [{"audio": cfg["audio"], "src_device": cfg.get("src_device"), "title": cfg["title"],
                   "trim_start": cfg.get("trim_start", 0), "lyrics": cfg.get("lyrics"),
                   "lyrics_offset": cfg.get("lyrics_offset")}]
    trims = [float(t.get("trim_start") or 0) for t in tracks]
    durs = [max(1.0, ffprobe(t["audio"])[0] - tr) for t, tr in zip(tracks, trims)]
    starts = [sum(durs[:i]) for i in range(len(durs))]
    D = sum(durs)
    # ---- anh nen chung (du phong + thumbnail)
    have_bg = bool(cfg.get("background")) and Path(cfg["background"]).exists()
    if have_bg:
        if st.get("ost"):
            bg = ost_grade(ost_compose_bg(Image.open(cfg["background"]), cfg), cfg)
            pal_ = cfg.get("_ost_pal_chinh")
            if pal_ and pal_["ten"] != "trang" and "spectrum_color" not in cfg.get("_raw_keys", ()):
                cfg["spectrum_color"] = "#%02X%02X%02X" % tuple(pal_["duong"])     # song nhac cung mau vien
        else:
            bg = cover_fit(Image.open(cfg["background"]).convert("RGB"), W, H, cfg.get("bg_zoom", 1.0),
                           cfg.get("bg_anchor_x", 0.5), cfg.get("bg_anchor_y", 0.5))
        bg.save(kh / "nen.jpg", quality=93)
    still = "khung/nen.jpg" if have_bg else "khung/nen_tu_clip.jpg"
    inputs = []          # mo ta dau vao cho render_video.ps1 (theo dung thu tu)
    bg_parts = []
    norm = _norm(fps)
    eq = ""
    bright = float(cfg.get("bg_brightness", 1.0))
    if abs(bright - 1) > 1e-3:
        eq = f",eq=brightness={bright - 1:.3f}"
    xf_song = float(cfg.get("song_transition", 1.5))
    vid = None
    # ---- chuyen dong nhe cho nhan vat (anh tinh -> clip lap lien mach, khong ton credit)
    motion = bool(st.get("ost")) or bool(cfg.get("chuyen_dong"))
    mask_img = None
    rieng = multi and any(t.get("background") or t.get("clip_url") or t.get("clip_file") for t in tracks)
    if motion and have_bg and not cfg.get("nen_video") and not rieng and (multi or not single_clips(cfg)):
        mask_img = tach_mat_na(bg, kh / "mat_na.png", cfg)
        decor = ost_decor(cfg, mask_img) if st.get("ost") else None
        tao_chuyen_dong(cfg, bg, kh / "canh_01.mp4", kh, decor, kh / "mat_na.png" if mask_img is not None else None)
        cfg["nen_video"] = [{"file": str(kh / "canh_01.mp4"), "loop": "seamless", "fit": "cover"}]
        if decor:                       # khung dau co trang tri -> thumbnail + anh du phong
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(kh / "canh_01.mp4"), "-frames:v", "1",
                            "-q:v", "2", str(kh / "nen.jpg")], check=True)
            bg = Image.open(kh / "nen.jpg").convert("RGB")
            bg.load()
    if cfg.get("nen_video"):
        # nguoi dung dua video lam nen: thay cho anh tinh / clip AI (motion_clips, nen tung bai)
        vid = video_bg(cfg, D, fps, kh)
        inputs += vid["inputs"]
        bg_parts += vid["bg_parts"] + [f"[bgv]null{eq}[bg]"]
        clips_info = vid["info"]
        if vid["still"] is not None and not have_bg:
            bg = vid["still"]
            bg.save(kh / "nen.jpg", quality=93)
            have_bg, still = True, "khung/nen.jpg"
    elif multi:
        # nen tung bai (anh hoac clip), gop cac bai lien tiep dung cung 1 nen, hoa vao nhau o ranh gioi bai
        groups = []
        for i, t in enumerate(tracks):
            key = t.get("clip_url") or t.get("clip_file") or t.get("background") or cfg.get("background") or ""
            if groups and groups[-1]["key"] == key:
                groups[-1]["dur"] += durs[i]
            else:
                groups.append({"key": key, "dur": durs[i], "t": t, "i": i})
        for gi, g in enumerate(groups):
            L = g["dur"] + (xf_song if gi < len(groups) - 1 else 0)
            t = g["t"]
            img_rel = still
            if t.get("background") and Path(t["background"]).exists():
                img_rel = f"khung/nen_{gi + 1:02d}.jpg"
                cover_fit(Image.open(t["background"]).convert("RGB"), W, H, t.get("bg_zoom", cfg.get("bg_zoom", 1.0)),
                          t.get("bg_anchor_x", 0.5), t.get("bg_anchor_y", 0.5)).save(out / img_rel, quality=92)
            if t.get("clip_url") or t.get("clip_file"):
                f_rel = f"khung/canh_{gi + 1:02d}.mp4"
                if t.get("clip_file") and Path(t["clip_file"]).exists():
                    shutil.copy(t["clip_file"], out / f_rel)
                inputs.append({"type": "video", "file": f_rel, "url": t.get("clip_url") or "", "loop": True,
                               "t": round(L, 3), "fallback": img_rel, "crossfade": t.get("loop") == "crossfade"})
            elif motion and (out / img_rel).exists():
                src_p = t.get("background") if t.get("background") and Path(t["background"]).exists() \
                    else cfg.get("background")
                src_img = Image.open(out / img_rel).convert("RGB")
                if st.get("ost") and src_p:
                    src_img = ost_grade(ost_compose_bg(Image.open(src_p), cfg), cfg)
                f_rel = f"khung/canh_{gi + 1:02d}.mp4"
                mp_ = kh / f"mat_na_{gi + 1:02d}.png"
                mi = tach_mat_na(src_img, mp_, cfg)
                if mask_img is None:
                    mask_img = mi
                tao_chuyen_dong(cfg, src_img, out / f_rel, kh, ost_decor(cfg, mi) if st.get("ost") else None,
                                mp_ if mi is not None else None)
                inputs.append({"type": "video", "file": f_rel, "loop": True, "t": round(L, 3), "fallback": img_rel})
            else:
                inputs.append({"type": "image", "file": img_rel, "t": round(L, 3), "framerate": 1})
        for k in range(len(groups)):
            bg_parts.append(f"[{k}:v]{norm}[c{k}]")
        prev, off = "c0", 0.0
        for k in range(1, len(groups)):
            off += groups[k - 1]["dur"]
            bg_parts.append(f"[{prev}][c{k}]xfade=transition={cfg.get('transition', 'fade')}:duration={xf_song:.2f}:"
                            f"offset={off:.3f}[x{k}]")
            prev = f"x{k}"
        bg_parts.append(f"[{prev}]null{eq}[bg]")
        clips_info = len(groups)
    else:
        clips = single_clips(cfg)
        hat = next((i for i, c in enumerate(clips) if c.get("hat")), 0)

        def cnorm(c):    # moi clip co the co zoom/anchor rieng (vd day ca si sang phai de chua cho chu)
            return _norm(fps, c.get("zoom", 1.0), c.get("anchor_x", 0.5), c.get("anchor_y", 0.5))
        for i, c in enumerate(clips):
            c["dst"] = f"khung/canh_{i + 1:02d}.mp4"
            if c.get("file") and Path(c["file"]).exists():
                shutil.copy(c["file"], out / c["dst"])
            c["fb"] = still
            if c.get("image") and Path(c["image"]).exists():          # anh goc cua clip -> du phong rieng
                c["fb"] = f"khung/anh_{i + 1}.jpg"
                if Path(c["image"]).resolve() != (out / c["fb"]).resolve():
                    cover_fit(Image.open(c["image"]).convert("RGB"), W, H).save(out / c["fb"], quality=93)
        if not clips:
            inputs.append({"type": "image", "file": still, "framerate": 1})
            bg_parts.append(f"[0:v]{norm}{eq}[bg]")
        elif len(clips) == 1:
            inputs.append({"type": "video", "file": clips[0]["dst"], "url": clips[0].get("url") or "", "loop": True,
                           "fallback": clips[0]["fb"], "crossfade": clips[0].get("loop") == "crossfade"})
            bg_parts.append(f"[0:v]{cnorm(clips[0])}{eq}[bg]")
        else:
            for c in clips:
                inputs.append({"type": "video", "file": c["dst"], "url": c.get("url") or "", "loop": False,
                               "fallback": c["fb"], "t": round(c["duration"], 3)})
            h = clips[hat]
            inputs.append({"type": "video", "file": h["dst"], "url": h.get("url") or "", "loop": True,
                           "fallback": h["fb"], "crossfade": h.get("loop") == "crossfade"})
            xf = min(float(cfg.get("transition_duration", 1.2)), min(c["duration"] for c in clips) / 3)
            for k in range(len(clips) + 1):
                bg_parts.append(f"[{k}:v]{cnorm(clips[k] if k < len(clips) else h)}[c{k}]")
            prev, off = "c0", 0.0
            for k in range(1, len(clips) + 1):
                off += clips[k - 1]["duration"] - xf
                bg_parts.append(f"[{prev}][c{k}]xfade=transition={cfg.get('transition', 'fade')}:duration={xf:.2f}:"
                                f"offset={off:.3f}[x{k}]")
                prev = f"x{k}"
            bg_parts.append(f"[{prev}]null{eq}[bg]")
        clips_info = len(clips)
    inp = {}
    # ---- hat bay
    if st["particles"]:
        make_particles(st["particles"], kh / "hat.mov", seed=int(cfg.get("seed", 7)))
        inp["hat"] = len(inputs)
        inputs.append({"type": "video", "file": "khung/hat.mov", "loop": True})
    # ---- loi bai hat (phu de ASS), logo kenh, nut dang ky
    bo_cuc = lyric_layout(cfg, st.get("loi"))
    cues = []
    lyr_found = []
    if bo_cuc:
        for i, t in enumerate(tracks):
            c, f = song_cues(t, trims[i], durs[i])
            cues += [(starts[i] + a, starts[i] + e, s) for a, e, s in c]
            lyr_found.append(bool(c))
        if not cues:
            print("CANH BAO: chua co file loi (.lrc/.srt/.vtt) canh file nhac -> video khong co loi.", file=sys.stderr)
    busy = []                                       # khung mo dau / the tieu de: loi khong de len
    ik_opts = _intro_kenh_opts(cfg, default_the_bai=(not st.get("ost")))
    if ik_opts:
        busy.append((0.0, ik_opts["total"]))
        make_intro_kenh(cfg, kh / "intro_kenh.mov", ik_opts, fps=fps)
        inp["intro_kenh"] = len(inputs)
        inp["intro_giay"] = ik_opts["giay"]
        inputs.append({"type": "video", "file": "khung/intro_kenh.mov", "loop": False})
    if st.get("intro_card"):
        busy.append((0.8, float(cfg.get("intro_seconds", 14))))
    if st.get("title_card"):
        busy.append((2.0, 8.5))
    cues = [c for c in cues if not any(c[0] < b and c[1] > a for a, b in busy)]
    spec_note = "khong dung"
    if st["spectrum"]:
        spec_note = "giu nguyen"
        mode = cfg.get("spectrum_khi_co_loi", "tu_dong")
        if cues and mode != "giu":
            sg = single_geometry(cfg)
            srect = (sg["spec_x"], sg["spec_y"], sg["spec_x"] + int(cfg["spectrum_width"]),
                     sg["spec_y"] + int(cfg["spectrum_height"]))
            if mode == "bo" or bo_cuc == "cho_spectrum" or rect_hit(srect, loi_rect(loi_geometry(cfg, bo_cuc))):
                st["spectrum"] = False
                spec_note = "tat (loi bai hat chiem cho)"
    corner = logo_corner(cfg, "tr")
    logo_img, logo_box = (img_logo_kenh(cfg, corner) if logo_on(cfg) else (None, None))
    # ---- lop tinh
    static = None
    if st["static"] == "nghe_nhac":
        static = single_overlay(cfg, D, show_handle=logo_img is None)
        shutil.copy(FONTS / TIME_FONT, kh / "so.ttf")
    elif st["static"] == "ost":
        fw = ost_free_width(mask_img)
        mw = int(cfg.get("ost_chu_rong") or (max(420, min(860, fw)) if fw else 820))
        k_ = cfg.get("_kenh") or {}
        if multi:
            ttl = cfg.get("ost_tieu_de") or " ".join(
                x for x in [cfg.get("title_line1", ""), cfg.get("title_line2", "")] if x).strip() or cfg.get("title", "")
            sub_txt = None
        else:
            ttl = cfg["title"]
            sub_txt = cfg.get("subtitle") or cfg.get("kicker") or cfg.get("artist")
        label = cfg.get("ost_nhan") or (None if multi else cfg.get("kicker")) or k_.get("ten") or ""
        static = ost_overlay(cfg, ttl, sub_txt, label, mw)
        ost_cursor_png(kh / "sao.png", cfg.get("_ost_pal_chinh"))
        cfg["_ost"] = {"title": ttl, "mw": mw}
    elif st["static"] == "logo_bug":
        static = None if logo_img is not None else img_logo_bug(cfg)
    elif st["static"] == "badge_round":     # huy hieu ca si; khong co ten/anh ca si thi logo kenh da du
        if logo_img is None or cfg.get("artist") or cfg.get("badge_image"):
            static = img_badge_round(cfg)
    veil = lyric_veil(bo_cuc, cfg) if cues else None
    if veil is not None:               # lop toi nhe nam DUOI cac lop chu khac
        base = Image_new()
        base.alpha_composite(veil)
        if static is not None:
            base.alpha_composite(static)
        static = base
    if logo_img is not None:
        if static is None:
            static = Image_new()
        static.alpha_composite(logo_img)
    thumb_ov = None
    if static is not None:
        static.save(kh / "overlay.png", compress_level=6)
        inp["ov"] = len(inputs)
        inputs.append({"type": "image", "file": "khung/overlay.png", "framerate": 1})
        thumb_ov = static
        if st.get("ost") and st["progress"]:
            inp["sao"] = len(inputs)
            inputs.append({"type": "image", "file": "khung/sao.png", "framerate": 1})
        if st["static"] == "nghe_nhac":
            thumb_ov = single_overlay(cfg, D, with_progress=False, show_handle=logo_img is None)
            if logo_img is not None:
                thumb_ov.alpha_composite(logo_img)
    # ---- lop theo thoi gian
    events = []
    if st.get("title_card"):
        events.append({"start": 2.0, "end": 8.5, "img": img_title_card(cfg), "fi": 1.0, "fo": 1.0})
    if st.get("intro_card"):
        ik_st = ik_opts["total"] + 0.3 if ik_opts else 0.8
        ik_en = max(ik_st + 4.0, float(cfg.get("intro_seconds", 14)))
        events.append({"start": ik_st, "end": ik_en, "img": img_intro_card(cfg),
                       "fi": 1.0, "fo": 1.2})
    if st.get("callouts") and multi:
        if cues and "callout_day" not in cfg:   # co loi o sat day -> dua ten bai len cao hon
            cfg["callout_day"] = 265
        vars_ = cfg.get("callout_variants") or ["xanh", "trang", "vang"]
        for i, t in enumerate(tracks):
            side = "left" if i % 2 == 0 else "right"
            if cfg.get("callout_side"):
                side = cfg["callout_side"]
            img = img_callout(t["title"], vars_[i % len(vars_)], side, cfg, idx=i)
            cs = starts[i] + 1.8
            if i == 0 and ik_opts and cs < ik_opts["total"] + 0.5:
                cs = ik_opts["total"] + 0.5
            events.append({"start": cs, "end": cs + float(cfg.get("callout_seconds", 9)),
                           "img": img, "fi": 0.5, "fo": 0.6})
    if st.get("ost") and multi and cfg.get("_ost"):
        o_ = cfg["_ost"]
        for i, t in enumerate(tracks):
            img = ost_sub_layer(f"{i + 1:02d} · {t['title']}", o_["mw"], o_["title"], o_["mw"])
            ev_st = (ik_opts["giay"] + 0.3 if (i == 0 and ik_opts) else starts[i] + (2.2 if i == 0 else 0.4))
            events.append({"start": ev_st, "end": starts[i] + durs[i] - 0.3,
                           "img": img, "fi": 0.6, "fo": 0.5})
    n_sub = 0
    if sub_on(cfg):
        box = logo_box or ((W - 40, 40, W - 40, 40) if corner in ("tr", "br") else (40, 40, 40, 40))
        se = sub_events(cfg, corner, box, D, multi)
        events += se
        n_sub = len(se)
    else:
        if st.get("subscribe"):
            sub = img_subscribe(cfg)
            for fr in st["subscribe"]:
                events.append({"start": D * fr, "end": D * fr + 5, "img": sub, "fi": 0.3, "fo": 0.4})
        if st.get("subscribe_every"):
            sub = img_subscribe(cfg)
            t0 = float(st["subscribe_every"]) * 0.6
            while t0 < D - 20:
                events.append({"start": t0, "end": t0 + 5, "img": sub, "fi": 0.3, "fo": 0.4})
                t0 += float(st["subscribe_every"])
    if st.get("slogans_every") and cfg.get("slogans"):
        t0, k = float(cfg.get("intro_seconds", 14)) + 25, 0
        imgs = [img_slogan(s, cfg) for s in cfg["slogans"]]
        while t0 < D - 15:
            if not any(t0 - 0.5 < e and t0 + 7.5 > a for a, e, _ in cues):    # khong de len loi bai hat
                events.append({"start": t0, "end": t0 + 7, "img": imgs[k % len(imgs)], "fi": 0.5, "fo": 0.6})
                k += 1
            t0 += float(st["slogans_every"])
    inp["ass"] = write_lyrics_ass(out, cues, cfg, bo_cuc)
    if not inp["ass"]:
        for f in ("loi.ass", "fonts.conf"):
            if (kh / f).exists():
                (kh / f).unlink()
    if events:
        lop_dir = kh / "lop"
        if lop_dir.exists():
            shutil.rmtree(lop_dir)
        n_img = build_timed_layer(events, lop_dir, D)
        inp["lop"] = len(inputs)
        inputs.append({"type": "concat", "file": "khung/lop/lop.ffconcat"})
    else:
        n_img = 0
    # ---- nhac
    inp["audio"] = []
    plan_tracks = []
    for i, t in enumerate(tracks):
        inp["audio"].append(len(inputs))
        f_rel = f"nhac/{i + 1:02d}.mp3"
        inputs.append({"type": "audio", "file": f_rel})
        plan_tracks.append({"file": f_rel, "src": t.get("src_device"), "title": t["title"],
                            "duration": f"{durs[i]:.3f}", "trim_start": f"{trims[i]:.2f}"})
        if not t.get("src_device"):
            (out / "nhac").mkdir(exist_ok=True)
            shutil.copy(t["audio"], out / f_rel)
    filt = dong_filter(cfg, D, st, inp, bg_parts, trims)
    # ---- thumbnail
    if have_bg:
        th = bg.convert("RGBA")
        if thumb_ov is not None:
            th.alpha_composite(thumb_ov)
        if st.get("intro_card"):
            th.alpha_composite(img_intro_card(cfg))
        elif st.get("title_card"):
            th.alpha_composite(img_title_card(cfg))
        th.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out / "thumbnail.jpg", quality=92)
    if thumb_ov is not None:
        thumb_ov.save(kh / "overlay_thumb.png", compress_level=6)
    elif st.get("intro_card") or st.get("title_card"):
        (img_intro_card(cfg) if st.get("intro_card") else img_title_card(cfg)).save(kh / "overlay_thumb.png")
    out_name = safe_filename(cfg.get("output_name") or cfg.get("title") or "video") + ".mp4"
    first_video = next((x for x in inputs if x["type"] == "video" and x["file"].startswith("khung/canh")), None)
    plan = {
        "mode": cfg.get("mode", "bai_le"),
        "style": st["name"],
        "title": cfg.get("title") or out_name,
        "output": out_name,
        "fps": str(fps), "crf": str(cfg["crf"]), "preset": cfg["preset"],
        "audio_bitrate": cfg.get("audio_bitrate", "192k"),
        "total_duration": f"{D:.3f}",
        "inputs": inputs,
        "filter": filt,
        "still_image": still,
        "overlay_thumb": "khung/overlay_thumb.png" if (kh / "overlay_thumb.png").exists() else "",
        "thumb_from_motion": (not have_bg) and first_video is not None,
        "thumb_source": first_video["file"] if first_video else "",
        "tracks": plan_tracks,
    }
    if vid:
        plan["copy"], plan["prep"] = vid["copy"], vid["prep"]
    (out / "render_plan.json").write_text(json.dumps(plan, ensure_ascii=True, indent=2), encoding="utf-8")
    for fn in ("render_video.ps1", "Render video.bat"):
        if (HERE / fn).exists():
            shutil.copy(HERE / fn, out / fn)
    # mo ta YouTube (+ moc thoi gian khi nhieu bai)
    write_youtube_desc(out, cfg, [(starts[i], t["title"]) for i, t in enumerate(tracks)] if multi else None)
    k = cfg.get("_kenh") or {}
    print(json.dumps({"project_dir": str(out), "mode": plan["mode"], "style": st["name"], "total": fmt_time(D),
                      "output": out_name, "backgrounds": clips_info, "timed_images": n_img,
                      "events": len(events), "pc_folder_name": ascii_slug(cfg.get("output_name") or cfg.get("title", "")),
                      "kenh": k.get("ten"), "logo": corner if logo_img is not None else None, "nut_dang_ky": n_sub,
                      "intro_kenh": bool(ik_opts),
                      "loi_bo_cuc": bo_cuc if cues else None, "loi_cau": len(cues),
                      "bai_co_loi": f"{sum(lyr_found)}/{len(tracks)}" if bo_cuc else "tat", "spectrum": spec_note,
                      "bang_mau": ({k_: v_ for k_, v_ in cfg["_ost_pal_chinh"].items() if k_ in ("ten", "toi", "do_sang_nen")}
                                   if st.get("ost") and cfg.get("_ost_pal_chinh") else None)},
                     ensure_ascii=False))


def preview_dong(cfg, sec, start=None):
    multi = cfg.get("mode") == "playlist_dong"
    cloud_audio = [t["audio"] for t in cfg["tracks"]] if multi else [cfg["audio"]]
    return preview_plan(cfg, cloud_audio, sec, start)


def preview_plan(cfg, cloud_audio, sec, start=None):
    """Xem truoc tren cloud tu render_plan.json co 'inputs': `sec` giay tu `start` (mac dinh giua).
    Video nen cua nguoi dung (copy) lay tu ban da stage; buoc ghep chuoi (prep) chay vao thu muc tam."""
    out = Path(cfg["project_dir"])
    plan = json.loads((out / "render_plan.json").read_text(encoding="utf-8"))
    D = float(plan["total_duration"])
    t0 = max(0.0, D / 2 - sec / 2) if start is None else max(0.0, float(start))
    tmp = out / "_xem_truoc_tam"
    tmp.mkdir(exist_ok=True)
    cmap = {}
    clips = video_clips_cfg(cfg) if cfg.get("nen_video") else []
    for c in plan.get("copy") or []:
        cmap[c["file"]] = clips[c["idx"]]["file"]
    for p in plan.get("prep") or []:
        po = tmp / Path(p["out"]).name
        pa = ["ffmpeg", "-v", "error", "-y"]
        for i in p["inputs"]:
            pa += (["-ss", str(i["ss"])] if i.get("ss") else []) + (["-t", str(i["t"])] if i.get("t") else [])
            pa += ["-i", cmap.get(i["file"], i["file"])]
        a2 = list(p["args"])
        a2[a2.index("-crf") + 1] = "26"
        subprocess.run(pa + ["-filter_complex", p["filter"]] + a2 + [str(po)], check=True, cwd=str(out))
        cmap[p["out"]] = str(po)
    args = []
    for x in plan["inputs"]:
        f = cmap.get(x["file"], x["file"])
        typ = x["type"]
        if typ == "video" and not (out / f).exists():
            f, typ = x.get("fallback") or plan["still_image"], "image"
        if typ == "image":
            args += ["-loop", "1", "-framerate", "1"] + (["-t", str(x["t"])] if x.get("t") else []) + ["-i", f]
        elif typ == "video":
            args += (["-stream_loop", "-1"] if x.get("loop") else []) + (["-t", str(x["t"])] if x.get("t") else []) + ["-i", f]
        elif typ == "concat":
            args += ["-f", "concat", "-safe", "0", "-i", f]
        else:
            k = [t["file"] for t in plan["tracks"]].index(x["file"])
            args += ["-i", f if (out / f).exists() else cloud_audio[k]]
    cmd = ["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", plan["filter"], "-map", "[v]", "-map", "[a]",
           "-ss", f"{t0:.2f}", "-t", str(sec), "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", str(out / "xem_truoc.mp4")]
    subprocess.run(cmd, check=True, cwd=str(out))
    shutil.rmtree(tmp, ignore_errors=True)
    return out / "xem_truoc.mp4"


# ----------------------------------------------------------------------------- build
def load_project(path):
    """Doc project.json (chap nhan BOM cua Notepad). Ten file tuong doi tinh tu thu muc chua project.json;
    thieu project_dir thi tao thu muc du an canh _cong_cu (khi chay tren may nguoi dung)."""
    pj = Path(path).resolve()
    raw = json.loads(pj.read_text(encoding="utf-8-sig"))
    cfg = resolve_cfg(raw)
    cfg["_raw_keys"] = tuple(k for k, v in raw.items() if v is not None)
    base = pj.parent
    def _abs(x):
        return str(x) if not x or Path(x).is_absolute() else str(base / x)
    cfg["background"] = _abs(cfg.get("background"))
    cfg["_project_base"] = str(base)
    for t in cfg["tracks"]:
        t["audio"] = _abs(t["audio"])
    nv = cfg.get("nen_video")
    if nv:
        nv = [nv] if isinstance(nv, (str, dict)) else nv
        cfg["nen_video"] = [{"file": _abs(c)} if isinstance(c, str) else dict(c, file=_abs(c.get("file"))) for c in nv]
    for t in cfg["tracks"]:
        if t.get("lyrics"):
            t["lyrics"] = _abs(t["lyrics"])
    if not cfg.get("project_dir"):
        ttl = cfg.get("output_name") or " ".join(x for x in [cfg["title_line1"], cfg.get("title_line2", "")] if x)
        cfg["project_dir"] = str(HERE.parent / ascii_slug(ttl))
    apply_kenh(cfg, cfg["_raw_keys"])
    return cfg


def _is_single(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig")).get("mode") in ("bai_le", "playlist_dong")
    except Exception:
        return False


def list_end_y(cfg):
    """Day thuc te cua danh sach bai (mau danh sach). cfg phai co 'background' doc duoc."""
    if cfg.get("style", "tim_vang") == "tim_vang":
        _, top = static_layer(cfg)
        n = len(cfg["tracks"])
        cols = 1 if n <= 10 else 2
        rows = math.ceil(n / cols)
        return top + rows * min(88, (H - 150 - top) / rows)
    _, top, bottom = static_v2(cfg)
    m = list_metrics(cfg, top, bottom)
    rows_h = m["rows"] * m["row_h"]
    return top + max(0, (bottom - top - rows_h) * 0.25) + rows_h


def fit_spectrum_with_lyrics(cfg, lyr_rect, list_end):
    """Loi bai hat de len thanh am thanh -> doi thanh am thanh xuong khoang trong duoi danh sach; khong du cho thi
    tat. spectrum_khi_co_loi: tu_dong (mac dinh) | giu | bo. Tra ve cau mo ta quyet dinh."""
    mode = cfg.get("spectrum_khi_co_loi", "tu_dong")
    if not spectrum_on(cfg):
        return "khong dung"
    if mode == "giu":
        return "giu nguyen (theo cai dat)"
    if mode == "bo":
        cfg["spectrum"] = "none"
        return "tat (theo cai dat)"
    g = spectrum_box(cfg)
    if not rect_hit(g["rect"], lyr_rect):
        return "giu nguyen"
    x0, x1 = (layout_v2 if cfg.get("style", "tim_vang") != "tim_vang" else layout)(cfg)
    band_top = list_end + 28
    band_bot = H - (96 if (cfg.get("handle") or "").strip() else 40)
    avail, need = band_bot - band_top, g["h"]
    if avail >= need * 0.6:
        trial = dict(cfg, spectrum_height=int(g["sh"] * min(1.0, avail / need)), spectrum_pos="under-list",
                     spectrum_width=min(int(cfg.get("spectrum_width", 880)), (x1 - x0) - 80), spectrum_y=None)
        trial["spectrum_y"] = int(band_bot - spectrum_box(trial)["h"])
        if not rect_hit(spectrum_box(trial)["rect"], lyr_rect):
            for k in ("spectrum_height", "spectrum_pos", "spectrum_width", "spectrum_y"):
                cfg[k] = trial[k]
            if cfg.get("theme") == "light":     # vach trang se chim tren nen kem cua khung chu -> doi mau chu
                cc = cfg.get("current_color", [168, 18, 40])
                cfg["spectrum_color"] = "#%02X%02X%02X" % tuple(cc) if isinstance(cc, (list, tuple)) else "#A81228"
            return "doi xuong duoi danh sach"
    cfg["spectrum"] = "none"
    return "tat (khong du cho)"


def cmd_build(args):
    if _is_single(args.project):
        return cmd_build_dong(load_dong(args.project), args)
    cfg = load_project(args.project)
    out = Path(cfg["project_dir"])
    (out / "khung").mkdir(parents=True, exist_ok=True)
    fps = int(cfg.get("fps", 30))
    n = len(cfg["tracks"])
    raw_keys = cfg.get("_raw_keys", ())
    vid = None
    from PIL import Image
    durations = []
    for t in cfg["tracks"]:
        d = t.get("duration") or ffprobe(t["audio"])[0]
        durations.append(max(1.0, float(d) - float(t.get("trim_start") or 0)))  # bo doan loi thoai dau bai
    trims = [float(t.get("trim_start") or 0) for t in cfg["tracks"]]
    starts = [sum(durations[:i]) for i in range(n)]
    total = sum(durations)
    # ---- loi bai hat (phu de ASS) + kenh: logo goc, nut dang ky + intro_kenh
    ik_opts = _intro_kenh_opts(cfg, default_the_bai=False)
    bo_cuc = lyric_layout(cfg, "duoi_nhan_vat")
    cues, lyr_found = [], []
    if bo_cuc:
        for i, t in enumerate(cfg["tracks"]):
            c, f = song_cues(t, trims[i], durations[i])
            cues += [(starts[i] + a, starts[i] + e, s) for a, e, s in c]
            lyr_found.append(bool(c))
    if ik_opts and cues:
        cues = [c for c in cues if not (c[0] < ik_opts["total"] and c[1] > 0.0)]
    if cues and bo_cuc == "duoi_nhan_vat" and not cfg.get("quote_khi_co_loi"):
        cfg["quote"] = None                     # cau trich dan nam dung cho cua loi
    corner = logo_corner(cfg, "tl" if cfg.get("side", "right") == "right" else "tr")
    if (logo_on(cfg) or sub_on(cfg)) and cfg.get("badge") and ("badge" not in raw_keys or corner == "tl"):
        cfg["badge"] = None                     # nhan SUBSCRIBE/LIVE goc trai -> thay bang logo + nut dang ky
    flat = {}
    if cfg.get("chuyen_dong") and not cfg.get("nen_video") and cfg.get("background") \
            and Path(cfg["background"]).exists():
        # chuyen dong nhe cho nhan vat: anh nen -> clip lap lien mach, roi dung nhu nen video
        kh_ = out / "khung"
        bimg = bg_fit(Image.open(cfg["background"]).convert("RGB"), cfg)
        mi = tach_mat_na(bimg, kh_ / "mat_na.png", cfg)
        tao_chuyen_dong(cfg, bimg, kh_ / "canh_01.mp4", kh_, None, kh_ / "mat_na.png" if mi is not None else None)
        cfg["nen_video"] = [{"file": str(kh_ / "canh_01.mp4"), "loop": "seamless", "fit": "cover"}]
    if cfg.get("nen_video"):
        # nen la video: ve khung 2 lan (tren nen den + nen trang) -> lop RGBA dat len video
        for nm, v in (("den", 0), ("trang", 255)):
            p = out / "khung" / f"_nen_{nm}.png"
            Image.new("RGB", (W, H), (v, v, v)).save(p)
            flat[nm] = p

        def maker(c):
            if c["style"] == "tim_vang":
                st_, lt_ = static_layer(c)
                return lambda i: track_frame(c, st_, lt_, i)
            st_, lt_, lb_ = static_v2(c)
            return lambda i: track_frame_v2(c, st_, lt_, lb_, i)
        mk_b = maker(dict(cfg, background=str(flat["den"])))
        mk_w = maker(dict(cfg, background=str(flat["trang"])))
        make = lambda i: matte_rgba(mk_b(i), mk_w(i))
    elif cfg["style"] == "tim_vang":
        static, list_top = static_layer(cfg)
        make = lambda i: track_frame(cfg, static, list_top, i)
    else:
        static, list_top, list_bottom = static_v2(cfg)
        make = lambda i: track_frame_v2(cfg, static, list_top, list_bottom, i)
    spec_note = "khong dung" if not spectrum_on(cfg) else "giu nguyen"
    if cues:
        lend = list_end_y(dict(cfg, background=str(flat["den"])) if flat else cfg)
        spec_note = fit_spectrum_with_lyrics(cfg, loi_rect(loi_geometry(cfg, bo_cuc)), lend)
    logo_img, logo_box = None, None
    if logo_on(cfg):        # mau danh sach da in handle o goc duoi -> logo chi ghi ten kenh
        logo_img, logo_box = img_logo_kenh(cfg, corner, with_handle=not (cfg.get("handle") or "").strip())
    frames = []
    first = None
    for i in range(n):
        img = make(i)
        if logo_img is not None:
            if img.mode == "RGBA":
                img.alpha_composite(logo_img)
            else:
                img = img.convert("RGBA")
                img.alpha_composite(logo_img)
                img = img.convert("RGB")
        if i == 0:
            first = img
        name = f"{i + 1:02d}.png"
        img.save(out / "khung" / name, optimize=False, compress_level=6)
        frames.append(name)
        print("khung", name, file=sys.stderr)
    # thumbnail
    if cfg.get("nen_video"):
        for p in flat.values():
            p.unlink()
        vid = video_bg(cfg, total, fps, out / "khung")
        if vid["still"] is not None:
            vid["still"].save(out / "khung" / "nen.jpg", quality=92)
            th = vid["still"].convert("RGBA")
            th.alpha_composite(first)
            th.convert("RGB").resize((1280, 720)).save(out / "thumbnail.jpg", quality=92)
    else:
        first.resize((1280, 720)).save(out / "thumbnail.jpg", quality=92)
    write_ffconcat(out / "khung" / "khung.ffconcat", frames, durations)
    # lop theo thoi gian: nut dang ky dinh ky canh logo
    events = []
    if sub_on(cfg):
        box = logo_box or ((W - 40, 40, W - 40, 40) if corner in ("tr", "br") else (40, 40, 40, 40))
        events = sub_events(cfg, corner, box, total, True)
    lop_dir = out / "khung" / "lop"
    if lop_dir.exists():
        shutil.rmtree(lop_dir)
    n_img = build_timed_layer(events, lop_dir, total) if events else 0
    ass = write_lyrics_ass(out, cues, cfg, bo_cuc)
    if not ass:
        for f in ("loi.ass", "fonts.conf"):
            if (out / "khung" / f).exists():
                (out / "khung" / f).unlink()
    title_full = " ".join(x for x in [cfg["title_line1"], cfg.get("title_line2", "")] if x).strip()
    out_name = safe_filename(cfg.get("output_name") or title_full) + ".mp4"
    plan = {
        "title": title_full,
        "output": out_name,
        "fps": str(fps),
        "crf": str(cfg.get("crf", 20)),
        "preset": cfg.get("preset", "veryfast"),
        "audio_bitrate": cfg.get("audio_bitrate", "192k"),
        "total_duration": f"{total:.3f}",
        "frames_concat": "khung/khung.ffconcat",
        "filter": spectrum_filter(n, cfg, fps, trims),
        "tracks": [{"file": f"nhac/{i + 1:02d}.mp3", "src": t.get("src_device"), "title": t["title"],
                    "duration": f"{durations[i]:.3f}", "trim_start": f"{trims[i]:.2f}"}
                   for i, t in enumerate(cfg["tracks"])],
    }
    if ik_opts:
        make_intro_kenh(cfg, out / "khung" / "intro_kenh.mov", ik_opts, fps=fps)
        if not vid and cfg.get("background") and Path(cfg["background"]).exists():
            bg_fit(Image.open(cfg["background"]).convert("RGB"), cfg).save(out / "khung" / "nen_intro.jpg", quality=92)
    if vid or n_img or ass or ik_opts:
        # dau vao: [nen video...] [khung PNG] [lop nut dang ky] [intro_kenh] [nen_intro] [nhac...]
        inputs = list(vid["inputs"]) if vid else []
        fi = len(inputs)
        inputs.append({"type": "concat", "file": "khung/khung.ffconcat"})
        lop_i = None
        if n_img:
            lop_i = len(inputs)
            inputs.append({"type": "concat", "file": "khung/lop/lop.ffconcat"})
        ik_spec = None
        if ik_opts:
            ik_i = len(inputs)
            inputs.append({"type": "video", "file": "khung/intro_kenh.mov", "loop": False})
            bg_ik_i = None
            if not vid and (out / "khung" / "nen_intro.jpg").exists():
                bg_ik_i = len(inputs)
                inputs.append({"type": "image", "file": "khung/nen_intro.jpg", "t": round(ik_opts["giay"] + 0.4, 3)})
            ik_spec = {"idx": ik_i, "giay": ik_opts["giay"], "bg_idx": bg_ik_i}
        aidx = []
        for i in range(n):
            aidx.append(len(inputs))
            inputs.append({"type": "audio", "file": f"nhac/{i + 1:02d}.mp3"})
        if vid:
            bri = ""
            if float(cfg.get("video_brightness", 1.0)) != 1.0:
                bri = f",eq=brightness={float(cfg['video_brightness']) - 1:.3f}"
            vparts = vid["bg_parts"] + [f"[bgv]null{bri}[bgv2]"]
            if ik_spec is not None:
                vparts += _intro_blur_parts("bgv2", "bgv2_ik", ik_spec["giay"], fps)
                fr_st = max(0.5, float(ik_spec["giay"]) - 1.1)
                vparts += [f"[{fi}:v]format=yuva420p,fps={fps},fade=t=in:st={fr_st:.2f}:d=1.1:alpha=1[fr]",
                           "[bgv2_ik][fr]overlay=x=0:y=0:format=yuv420[base]"]
            else:
                vparts += [f"[{fi}:v]format=yuva420p[fr]",
                           "[bgv2][fr]overlay=x=0:y=0:format=yuv420[base]"]
            filt = ";".join(vparts) + ";" + spectrum_filter(n, cfg, fps, trims, vin="[base]", aidx=aidx,
                                                            vfmt="yuv420p", lop=lop_i, post=ass, ik=ik_spec)
        else:
            filt = spectrum_filter(n, cfg, fps, trims, vin=f"[{fi}:v]", aidx=aidx, lop=lop_i, post=ass, ik=ik_spec)
        assert " " not in filt and '"' not in filt
        plan.pop("frames_concat")
        plan.update({"mode": "danh_sach_video" if vid else "danh_sach", "inputs": inputs, "filter": filt,
                     "still_image": "khung/nen.jpg" if vid else "khung/01.png", "overlay_thumb": "",
                     "thumb_from_motion": False, "thumb_source": ""})
        if vid:
            plan.update({"copy": vid["copy"], "prep": vid["prep"]})
            print("nen video:", vid["info"], file=sys.stderr)
    (out / "render_plan.json").write_text(json.dumps(plan, ensure_ascii=True, indent=2), encoding="utf-8")
    # script render cho may nguoi dung + nhac dinh kem trong chat (khong co src_device)
    for fn in ("render_video.ps1", "Render video.bat"):
        if (HERE / fn).exists():
            shutil.copy(HERE / fn, out / fn)
    for i, t in enumerate(cfg["tracks"]):
        if not t.get("src_device"):
            (out / "nhac").mkdir(exist_ok=True)
            shutil.copy(t["audio"], out / "nhac" / f"{i + 1:02d}.mp3")
    # mo ta YouTube
    chap = [(starts[i], t["title"]) for i, t in enumerate(cfg["tracks"])]
    write_youtube_desc(out, dict(cfg, youtube_title=cfg.get("youtube_title", title_full)), chap)
    if getattr(args, "open", False) and hasattr(os, "startfile"):
        os.startfile(str(out))
    k = cfg.get("_kenh") or {}
    print(json.dumps({"project_dir": str(out), "frames": len(frames), "total": fmt_time(total),
                      "output": out_name, "pc_folder_name": ascii_slug(cfg.get("output_name") or title_full),
                      "kenh": k.get("ten"), "logo": corner if logo_img is not None else None,
                      "nut_dang_ky": len(events), "intro_kenh": bool(ik_opts), "loi_bo_cuc": bo_cuc if cues else None,
                      "loi_cau": len(cues), "bai_co_loi": f"{sum(lyr_found)}/{n}" if bo_cuc else "tat",
                      "spectrum": spec_note, "anh_lop": n_img},
                     ensure_ascii=False))


def cmd_preview(args):
    """Render doan xem truoc: moi bai lay `sec` giay o giua bai."""
    if _is_single(args.project):
        cfg = load_dong(args.project)
        print(preview_dong(cfg, args.sec, getattr(args, "start", None)))
        return
    cfg = load_project(args.project)
    out = Path(cfg["project_dir"])
    plan = json.loads((out / "render_plan.json").read_text(encoding="utf-8"))
    if plan.get("inputs"):                     # mau danh sach + nen video: xem truoc 1 doan lien tuc
        print(preview_plan(cfg, [t["audio"] for t in cfg["tracks"]], args.sec * max(1, min(len(cfg["tracks"]), 4)),
                           getattr(args, "start", None)))
        return
    tmp = out / "_preview"
    tmp.mkdir(exist_ok=True)
    clips, durs = [], []
    for i, t in enumerate(cfg["tracks"]):
        d = float(plan["tracks"][i]["duration"])
        tr = float(plan["tracks"][i].get("trim_start") or 0)
        c = tmp / f"{i + 1:02d}.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tr + max(0, d / 2 - args.sec / 2):.2f}", "-t",
                        str(args.sec), "-i", t["audio"], "-c:a", "libmp3lame", "-q:a", "2", str(c)], check=True)
        clips.append(c)
        durs.append(ffprobe(c)[0])
    frames = [f"{i + 1:02d}.png" for i in range(len(clips))]
    for f in frames:
        shutil.copy(out / "khung" / f, tmp / f)
    write_ffconcat(tmp / "khung.ffconcat", frames, durs)
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "khung.ffconcat")]
    for c in clips:
        cmd += ["-i", str(c)]
    cmd += ["-filter_complex", plan["filter"], "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset",
            "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", plan["fps"], "-c:a", "aac", "-b:a", "160k",
            "-t", f"{sum(durs):.3f}", "-movflags", "+faststart", str(out / "xem_truoc.mp4")]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    print(str(out / "xem_truoc.mp4"))


# ----------------------------------------------------------------------------- lam sach am thanh
# 1) Tach loi thoai o dau bai: tim diem "nhac that su bat dau" (am ngan dai, co cao do on dinh) va do luong
#    giong noi truoc diem do. Loi noi: am tiet ngan, cao do truot, it am ngan -> "do ngan" (R) thap.
#    Nhac: not ngan dai qua >=0.4 s -> R cao, it nhieu (flatness thap).
# 2) Loc ban trung: so duong bao am luong (20 ms) giua cac file, ke ca ban bi cat ngan / clip #shorts.
INTRO_MAX_SEC = 90


def decode_mono(path, sr, seconds=None, start=None):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start:
        cmd += ["-ss", f"{start:.2f}"]
    if seconds:
        cmd += ["-t", str(seconds)]
    cmd += ["-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


SIDECAR_RE = re.compile(r"^(?:\.[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)?\.(?:vtt|srt|lrc)$", re.I)


def sidecars(p):
    """File loi bai hat di kem 1 bai: <ten>.es-orig.vtt / <ten>.srt / <ten>.khop.srt / <ten>.lrc."""
    p = Path(p)
    if not p.parent.is_dir():
        return []
    return [f for f in p.parent.iterdir()
            if f.is_file() and f != p and f.name.startswith(p.stem + ".")
            and SIDECAR_RE.match(f.name[len(p.stem):])]


def lyric_files(p):
    return [f for f in sidecars(p) if f.suffix.lower() in (".vtt", ".srt", ".lrc")]


# ----------------------------------------------------------------------------- bo nhan dien kenh YouTube
# Hoc tu cac kenh balada/bolero tieng TBN tang nhanh 2025-2026 (Renato Valdes, Naile, Nam Nova, Valentino Montiel,
# Golden Heart Ballads, Boleros Eternos, Alma Latina, Veloura, Botuna...): anh dai dien = huy hieu TRON nen den,
# vien vang, chu vang serif CHU HOA gian chu + vach ngan co tim; 4 kieu: chan dung ca si, monogram 2 chu cai,
# bieu tuong (tim/micro/dia than) chu chay vong cung, ten viet tay vang tren nen bokeh.
GOLD = ((255, 244, 200), (236, 190, 92))
GOLD_DARK = (176, 118, 36)
KENH_TXT = {
    "es": {"welcome": "❤️ Bienvenido a {ten} — {slogan}.",
           "find": "Aquí encontrarás {loai} para escuchar, recordar y sentir.",
           "persona": "{nv} da voz a historias de amor, desamor, nostalgia y recuerdos que el tiempo no consigue borrar.",
           "foryou": "Si alguna vez amaste, extrañaste o guardaste un recuerdo en el corazón, este canal es para ti.",
           "sub": "🔔 Suscríbete y activa la campanita para no perderte ningún estreno.",
           "share": "💌 Comparte estas canciones con alguien especial.",
           "ai": "ℹ️ Las canciones y las imágenes de este canal se crean con ayuda de herramientas de "
                 "inteligencia artificial (IA).",
           "mail": "📩 Contacto: {email}", "sched": "Nuevas canciones cada semana",
           "today": "🎧 Canción de hoy: {t}", "list": "🎵 LISTA DE CANCIONES:",
           "like": "👍 Dale Me Gusta si esta música tocó tu corazón.",
           "ask": "💬 Cuéntanos en los comentarios: ¿a quién te recordó esta canción?",
           "ask_multi": "💬 Cuéntanos en los comentarios: ¿cuál de estas canciones te recordó a alguien especial?",
           "subv": "🔔 Suscríbete a {ten} y activa la campanita para más canciones que tocan el alma.",
           "credits": "🎼 Créditos:"},
    "en": {"welcome": "❤️ Welcome to {ten} — {slogan}.",
           "find": "Here you'll find {loai} to listen, remember and feel.",
           "persona": "{nv} sings stories of love, heartbreak, nostalgia and memories that time can't erase.",
           "foryou": "If you have ever loved, missed someone or kept a memory in your heart, this channel is for you.",
           "sub": "🔔 Subscribe and turn on notifications so you never miss a new song.",
           "share": "💌 Share these songs with someone special.",
           "ai": "ℹ️ The songs and visuals on this channel are created with the help of AI tools.",
           "mail": "📩 Contact: {email}", "sched": "New songs every week",
           "today": "🎧 Today's song: {t}", "list": "🎵 TRACKLIST:",
           "like": "👍 Like the video if this music touched your heart.",
           "ask": "💬 Tell us in the comments: who did this song remind you of?",
           "ask_multi": "💬 Tell us in the comments: which song reminded you of someone special?",
           "subv": "🔔 Subscribe to {ten} for more songs that touch the soul.",
           "credits": "🎼 Credits:"},
}


def kenh_profile(cfg=None):
    """Ho so kenh: cfg['kenh'] (dict) hoac _cong_cu/kenh.json (tao boi lenh `kenh`). None neu chua co."""
    k = (cfg or {}).get("kenh")
    if isinstance(k, dict):
        return k
    p = HERE / "kenh.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            return None
    return None


def write_youtube_desc(out, cfg, chapters=None):
    """mo_ta_youtube.txt theo cong thuc cac kenh dan dau: lap lai tieu de -> 1-3 cau moc cam xuc -> chao mung + khau
    hieu kenh -> bai hom nay / danh sach co moc gio (chapter: 00:00, >=3 moc, moi moc >=10 s) -> cau hoi binh luan +
    like/sub/chia se -> credit tac gia (ban cover) -> ghi chu AI -> chu ky kenh -> hashtag (<=15; 3 cai dau hien tren
    tieu de). Khong co ho so kenh thi giu dang ngan cu."""
    k = kenh_profile(cfg)
    title = cfg.get("youtube_title") or cfg.get("title") or ""
    tags = (cfg.get("hashtags") or "").split()
    if k and k.get("hashtag") and k["hashtag"] not in tags:
        tags = [k["hashtag"]] + tags
    seen, tg = set(), []
    for t in tags:
        if t.lower() not in seen:
            seen.add(t.lower())
            tg.append(t)
    tags = tg[:15]
    lines = [title, ""]
    if not k:
        if cfg.get("youtube_description"):
            lines += [cfg["youtube_description"], ""]
        if chapters:
            lines.append("Tracklist:")
            lines += [f"{fmt_time(t)} {i + 1}. {n}" for i, (t, n) in enumerate(chapters)]
            lines.append("")
        if tags:
            lines.append(" ".join(tags))
    else:
        tx = KENH_TXT.get(k.get("lang", cfg.get("lang", "es")), KENH_TXT["es"])
        sep = "━━━━━━━━━━━━━━━━━━━━━━"
        if cfg.get("youtube_description"):
            lines += [cfg["youtube_description"], ""]
        lines += [tx["welcome"].format(ten=k["ten"], slogan=k.get("slogan", "")), "", sep, ""]
        if chapters and len(chapters) > 1:
            lines.append(tx["list"])
            lines += [f"{fmt_time(t)} {i + 1:02d}. {n}" for i, (t, n) in enumerate(chapters)]
        else:
            lines.append(tx["today"].format(t=(cfg.get("title") or title).upper()))
        if cfg.get("cau_chuyen"):
            lines += ["", cfg["cau_chuyen"]]
        lines += ["", sep, "", cfg.get("cau_hoi") or (tx["ask_multi"] if chapters and len(chapters) > 1 else tx["ask"]),
                  tx["like"], tx["subv"].format(ten=k["ten"]), tx["share"]]
        cr = cfg.get("credits") or []
        if isinstance(cr, str):
            cr = [cr]
        if cr:
            lines += ["", tx["credits"]] + list(cr)
        if k.get("ai", True):
            lines += ["", tx["ai"]]
        lines += ["", f"{k['ten']} — {k.get('slogan', '')}"]
        if tags:
            lines += ["", " ".join(tags)]
    Path(out, "mo_ta_youtube.txt").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8-sig")


def _gold_mask(canvas, mask, glow=(255, 214, 120), glow_r=10, glow_a=0.35, shadow=0.8):
    from PIL import ImageFilter, ImageChops
    if shadow:
        paste_color(canvas, ImageChops.offset(mask, 3, 5).filter(ImageFilter.GaussianBlur(6)), (0, 0, 0), shadow)
    if glow:
        paste_color(canvas, mask.filter(ImageFilter.GaussianBlur(glow_r)), glow, glow_a)
    bb = mask.getbbox() or (0, 0, 1, 1)
    paste_gradient(canvas, mask, GOLD, GOLD_DARK, bb)


def _ring(canvas, cx, cy, r, width, alpha=1.0):
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), outline=int(255 * alpha), width=width)
    _gold_mask(canvas, m, glow_r=6, glow_a=0.25, shadow=0)


def _divider(canvas, cx, y, half, heart=True, alpha=1.0):
    """Vach ngan vang: ---- ♥ ---- (hoac ◆)."""
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    gap = 22 if heart else 14
    d.line((cx - half, y, cx - gap, y), fill=int(220 * alpha), width=2)
    d.line((cx + gap, y, cx + half, y), fill=int(220 * alpha), width=2)
    for s in (-1, 1):
        x = cx + s * half
        d.polygon([(x, y - 4), (x + 4 * s, y), (x, y + 4), (x - 4 * s, y)], fill=int(255 * alpha))
    if heart:
        d.polygon(heart_points(cx, y, 22), fill=255)
    else:
        d.polygon([(cx, y - 8), (cx + 8, y), (cx, y + 8), (cx - 8, y)], fill=255)
    _gold_mask(canvas, m, glow_r=4, glow_a=0.3, shadow=0.5)


def _dark_bg(w, h, warm=(46, 30, 10), seed=7, dust=True):
    """Nen den am kieu huy hieu sang trong: toa sang am o giua + bui vang lap lanh."""
    import numpy as np
    from PIL import Image
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w * 0.55)) ** 2 + ((yy - h * 0.42) / (h * 0.55)) ** 2)
    k = np.clip(1 - r, 0, 1) ** 1.6
    base = np.array([8, 7, 8], np.float32)
    arr = base + k[..., None] * np.array(warm, np.float32)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if dust:
        rng = np.random.default_rng(seed)
        for _ in range(int(w * h / 4000)):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            rr = rng.uniform(0.6, 2.2)
            a = rng.uniform(0.15, 0.7) * (0.35 + k[int(min(h - 1, y)), int(min(w - 1, x))])
            draw_sparkle(img, x, y, rr * 2.2, (255, 222, 150), min(1.0, a)) if rr > 2.0 else \
                img.alpha_composite(_dot(w, h, x, y, rr, (255, 226, 160), a))
    return img


def _dot(w, h, x, y, r, col, a):
    from PIL import Image, ImageDraw
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * min(1, a)),))
    return lay


def _bokeh_bg(w, h, palette=((190, 40, 70), (120, 30, 110), (255, 160, 80)), seed=3):
    """Nen bokeh do-tim kieu 'Naile Baladas con Alma' khi khong co anh."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    img = _dark_bg(w, h, warm=(40, 8, 26), dust=False)
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(int(w * h / 9000)):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(w * 0.01, w * 0.05)
        c = palette[rng.integers(len(palette))]
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(rng.uniform(25, 90)),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(w / 250)))
    return img


def _fit(name, text, max_w, start, weight=None, tracking=0, min_size=14):
    s = int(start)
    while s > min_size:
        f = font(name, s, weight)
        if _txt_w(text, f, tracking) <= max_w:
            return f
        s -= 2
    return font(name, min_size, weight)


def _txt_w(text, f, tracking=0):
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    return d.textlength(text, font=f) + tracking * max(0, len(text) - 1)


def _caps(canvas, cx, y, text, max_w, start, tracking_ratio=0.12, name="serif", weight=600):
    """Chu HOA vang gian chu, tu thu nho cho vua max_w. Tra ve co chu."""
    from PIL import Image
    f = _fit(name, text, max_w, start, weight, tracking=start * tracking_ratio)
    m, _ = spaced_mask(canvas.size, cx, y, text, f, f.size * tracking_ratio, "ms")
    _gold_mask(canvas, m)
    return f.size


def _script(canvas, cx, y, text, max_w, start, anchor="ms"):
    f = _fit("script", text, max_w, start)
    m = text_layer(canvas.size, (cx, y), text, f, anchor)
    _gold_mask(canvas, m, glow=(255, 225, 150), glow_r=16, glow_a=0.45)
    return f.size


def _arc_text(canvas, cx, cy, r, text, fnt, start_deg=90, tracking=4):
    """Chu chay theo vong cung phia duoi (kieu 'GOLDEN HEART BALLADS'). start_deg 90 = chinh giua day."""
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    widths = [_txt_w(c, fnt) + tracking for c in text]
    total = sum(widths)
    ang = math.radians(start_deg) + (total / 2) / r          # bat dau ben trai (goc lon hon), di ve ben phai
    for c, w in zip(text, widths):
        a = ang - (w / 2) / r
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        g = Image.new("L", (fnt.size * 2, fnt.size * 2), 0)
        ImageDraw.Draw(g).text((fnt.size, fnt.size), c, font=fnt, fill=255, anchor="mm")
        g = g.rotate(90 - math.degrees(a), resample=Image.BICUBIC)
        m.paste(255, (int(x - fnt.size), int(y - fnt.size)), g)
        ang -= w / r
    _gold_mask(canvas, m, glow_r=6, glow_a=0.3)


def _emblem(canvas, kind, cx, cy, s):
    """Bieu tuong vang: 'tim_not' (tim + not nhac), 'micro' (micro co dien), 'dia_than' (dia than nhan tim)."""
    from PIL import Image, ImageDraw
    m = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(m)
    if kind == "micro":
        w, hh = s * 0.42, s * 0.62
        top = cy - s * 0.55
        d.rounded_rectangle((cx - w / 2, top, cx + w / 2, top + hh), radius=w / 2, fill=255)
        for i in range(1, 7):                                  # luoi micro
            yy = top + hh * i / 7
            d.line((cx - w / 2 + 6, yy, cx + w / 2 - 6, yy), fill=0, width=max(2, int(s * 0.018)))
        d.line((cx, top + 8, cx, top + hh - 8), fill=0, width=max(2, int(s * 0.016)))
        d.rectangle((cx - w * 0.62, top + hh * 0.45, cx + w * 0.62, top + hh * 0.55), fill=255)
        d.arc((cx - w * 0.75, top + hh * 0.2, cx + w * 0.75, top + hh + w * 0.35), 0, 180, fill=255, width=int(s * 0.04))
        d.rectangle((cx - s * 0.03, top + hh + w * 0.18, cx + s * 0.03, cy + s * 0.42), fill=255)
        d.rounded_rectangle((cx - s * 0.2, cy + s * 0.40, cx + s * 0.2, cy + s * 0.47), radius=8, fill=255)
    elif kind == "dia_than":
        d.ellipse((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), fill=255)
        for k in range(1, 9):
            rr = s / 2 - k * s * 0.035
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=0, width=2)
        d.polygon(heart_points(cx, cy, s * 0.30), fill=0)
        d.polygon(heart_points(cx, cy, s * 0.22), fill=255)
    else:                                                     # tim_not
        d.polygon(heart_points(cx, cy, s), fill=255)
        d.polygon(heart_points(cx, cy + s * 0.02, s * 0.84), fill=0)
        # not nhac doi (♫) ben trong
        hx, hy, hr = cx - s * 0.16, cy + s * 0.12, s * 0.085
        for dx in (0, s * 0.30):
            d.ellipse((hx + dx - hr * 1.3, hy - hr + (0 if dx == 0 else -s * 0.06), hx + dx + hr * 1.3,
                       hy + hr + (0 if dx == 0 else -s * 0.06)), fill=255)
            d.line((hx + dx + hr * 1.15, hy + (0 if dx == 0 else -s * 0.06), hx + dx + hr * 1.15,
                    cy - s * 0.25 + (0 if dx == 0 else -s * 0.06)), fill=255, width=max(3, int(s * 0.03)))
        d.polygon([(hx + hr * 1.15, cy - s * 0.25), (hx + s * 0.30 + hr * 1.15, cy - s * 0.31),
                   (hx + s * 0.30 + hr * 1.15, cy - s * 0.24), (hx + hr * 1.15, cy - s * 0.18)], fill=255)
    _gold_mask(canvas, m, glow_r=18, glow_a=0.45)


def _circle_clip(img, keep_ring=True):
    """Ban xem thu kieu YouTube: cat tron, ngoai vong trong suot."""
    from PIL import Image, ImageDraw
    w = img.size[0]
    m = Image.new("L", (w * 4, w * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, w * 4 - 1, w * 4 - 1), fill=255)
    m = m.resize((w, w), Image.LANCZOS)
    out = img.convert("RGBA").copy()
    out.putalpha(m)
    return out


def _initials(ten):
    words = [w for w in re.split(r"[\s&|\-]+", ten) if w and w[0].isalpha() and w.lower() not in
             ("de", "del", "la", "las", "los", "el", "y", "con", "en", "e", "of", "the", "and")]
    return "".join(w[0].upper() for w in words[:2]) or ten[:1].upper()


def make_avatar(k, kdir):
    """Anh dai dien 800x800 (YouTube cat tron). kieu: chan_dung | monogram | bieu_tuong | chu_ky."""
    from PIL import Image, ImageDraw, ImageFilter
    av = dict(k.get("avatar") or {})
    kind = av.get("kieu") or ("chan_dung" if av.get("anh") else "monogram")
    S, C = 800, 400
    ten = k["ten"]
    sub = av.get("phu_de", k.get("phu_de", ""))
    if kind == "chan_dung":
        img = cover_fit(Image.open(av["anh"]).convert("RGB"), S, S, av.get("zoom", 1.0), av.get("anchor_x", 0.5),
                        av.get("anchor_y", 0.25)).convert("RGBA")
        import numpy as np
        yy = np.arange(S, dtype=np.float32)[:, None]
        a = np.clip((yy - 380) / 330, 0, 1) ** 1.2 * 0.93
        veil = np.zeros((S, S, 4), np.uint8)
        veil[..., 3] = np.repeat((a * 255).astype(np.uint8), S, axis=1)
        img.alpha_composite(Image.fromarray(veil, "RGBA"))
        words = ten.split()
        name_max = 2 * math.sqrt(max(1, 385 ** 2 - (610 - C) ** 2)) - 60
        if len(words) >= 2 and not av.get("mot_dong"):
            l1, l2 = words[0].upper(), " ".join(words[1:]).upper()
            _caps(img, C, 612, l1, name_max, 96, 0.10)
            _divider(img, C, 640, 120)
            _caps(img, C, 700, l2, 2 * math.sqrt(385 ** 2 - (700 - C) ** 2) - 90, 58, 0.22)
        else:
            _caps(img, C, 640, ten.upper(), name_max, 92, 0.10)
            _divider(img, C, 672, 120)
        if av.get("chu_cai"):
            f = font("serif", 190, 500)
            m = text_layer(img.size, (150, 330), av["chu_cai"], f, "mm")
            _gold_mask(img, m)
    else:
        if kind == "chu_ky":
            if av.get("anh"):
                img = cover_fit(Image.open(av["anh"]).convert("RGB"), S, S, av.get("zoom", 1.0),
                                av.get("anchor_x", 0.5), av.get("anchor_y", 0.5)).convert("RGBA")
                img.alpha_composite(Image.new("RGBA", (S, S), (0, 0, 0, 120)))
            else:
                img = _bokeh_bg(S, S)
        else:
            img = _dark_bg(S, S, seed=len(ten))
        if kind == "monogram":
            ini = av.get("chu_cai") or _initials(ten)
            f = font("serif", 330 if len(ini) == 1 else 300, 500)
            if len(ini) >= 2:
                m1 = text_layer(img.size, (C - 70, 330), ini[0], f, "mm")
                m2 = text_layer(img.size, (C + 70, 360), ini[1], f, "mm")
                _gold_mask(img, m1)
                # chu thu 2 de len chu 1, co vien toi mong de tach lop (kieu monogram dan xen)
                from PIL import ImageChops
                edge = ImageChops.subtract(m2.filter(ImageFilter.MaxFilter(9)), m2)
                paste_color(img, edge, (10, 8, 6), 0.9)
                _gold_mask(img, m2, shadow=0.4)
            else:
                _gold_mask(img, text_layer(img.size, (C, 340), ini, f, "mm"))
            if av.get("bieu_tuong"):
                _emblem(img, av["bieu_tuong"], C + 235, 360, 150)
            _caps(img, C, 590, ten.upper(), 560, 72, 0.08)
            _divider(img, C, 622, 150)
            if sub:
                _caps(img, C, 672, sub.upper(), 440, 34, 0.22, name="sans", weight=500)
            if av.get("dong_cuoi"):
                _script(img, C, 728, av["dong_cuoi"], 380, 50)
        elif kind == "bieu_tuong":
            _emblem(img, av.get("bieu_tuong", "tim_not"), C, 330, 300)
            f = _fit("serif", ten.upper(), 1000, 58, 600)
            _arc_text(img, C, C, 318, ten.upper(), f, tracking=int(f.size * 0.12))
            _divider(img, C, 735, 70)
        else:                                                   # chu_ky
            _script(img, C, 430, ten, 640, 170)
            if sub:
                _caps(img, C, 520, sub.upper(), 520, 46, 0.14, weight=700)
            if av.get("bieu_tuong"):
                _emblem(img, av["bieu_tuong"], C, 230, 120)
    inner = Image.new("L", (S * 2, S * 2), 0)                # anh/nen chi nam trong vong vang
    ImageDraw.Draw(inner).ellipse((2 * (C - 390), 2 * (C - 390), 2 * (C + 390), 2 * (C + 390)), fill=255)
    inner = inner.resize((S, S), Image.LANCZOS)
    dark = Image.new("RGBA", (S, S), (6, 6, 7, 255))
    dark.paste(img, (0, 0), inner)
    img = dark
    _ring(img, C, C, 388, 10)
    _ring(img, C, C, 368, 2, alpha=0.7)
    out = Image.new("RGB", (S, S), (6, 6, 7))
    circ = _circle_clip(img)
    out.paste(circ, (0, 0), circ)
    out.save(kdir / "anh_dai_dien.png")
    _circle_clip(out).save(kdir / "anh_dai_dien_tron_xem_thu.png")
    wm = _circle_clip(out).resize((150, 150), Image.LANCZOS)
    wm.save(kdir / "logo_watermark_150.png")
    return out


BANNER_SAFE = (507, 508, 2053, 931)         # vung an toan 1546x423: hien tren moi thiet bi


def make_banner(k, kdir, avatar=None):
    """Anh bia 2560x1440 (YouTube): nen phu kin ca khung TV; chu + logo nam trong vung an toan 1546x423 o giua.
    bo_cuc: giua (ten giua) | logo_trai (avatar tron ben trai, chu ben phai) | nhan_vat (anh nguoi 1 ben, chu ben kia)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    bn = dict(k.get("banner") or {})
    BW, BH = 2560, 1440
    x0, y0, x1, y1 = BANNER_SAFE
    cy = (y0 + y1) // 2
    if bn.get("anh"):
        bg = cover_fit(Image.open(bn["anh"]).convert("RGB"), BW, BH, bn.get("zoom", 1.0), bn.get("anchor_x", 0.5),
                       bn.get("anchor_y", 0.5))
        if bn.get("mo"):                       # lam mo nen (vd dung chinh anh ca si lam nen bokeh sau khung nhan vat)
            bg = bg.filter(ImageFilter.GaussianBlur(float(bn["mo"])))
        bg = bg.convert("RGBA")
        bg.alpha_composite(Image.new("RGBA", (BW, BH), (0, 0, 0, int(255 * bn.get("toi", 0.45)))))
    elif (k.get("avatar") or {}).get("kieu") == "chu_ky":
        bg = _bokeh_bg(BW, BH)
    else:
        bg = _dark_bg(BW, BH, seed=11)
    layout = bn.get("bo_cuc", "logo_trai" if avatar is not None else "giua")
    # dai toi mem sau chu (doc tot tren nen anh)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    tcx = {"giua": BW / 2, "logo_trai": BW / 2 + 160, "nhan_vat": (x0 + 1180) if bn.get("phia_chu", "trai") == "phai"
           else (x0 + 560)}.get(layout, BW / 2)
    r = np.sqrt(((xx - tcx) / 900) ** 2 + ((yy - cy) / 330) ** 2)
    a = np.clip(1.2 - r, 0, 1) ** 1.3 * bn.get("dai_toi", 0.55)
    veil = np.zeros((BH, BW, 4), np.uint8)
    veil[..., 3] = (a * 255).astype(np.uint8)
    bg.alpha_composite(Image.fromarray(veil, "RGBA"))
    ten = k["ten"]
    slogan = k.get("slogan", "")
    info = bn.get("dong_thong_tin") or " • ".join([x for x in [k.get("lich_dang") or KENH_TXT.get(
        k.get("lang", "es"), KENH_TXT["es"])["sched"]] + (k.get("the_loai") or [])[:2] if x]).upper()
    if layout == "nhan_vat" and bn.get("anh_nhan_vat"):
        side_txt = bn.get("phia_chu", "trai")
        pw = 620
        px = x1 - pw if side_txt == "trai" else x0
        pimg = cover_fit(Image.open(bn["anh_nhan_vat"]).convert("RGB"), pw, y1 - y0 + 60, bn.get("nv_zoom", 1.0),
                         bn.get("nv_anchor_x", 0.5), bn.get("nv_anchor_y", 0.3)).convert("RGBA")
        g = np.ones((pimg.height, pw), np.float32)
        ramp = np.clip(np.arange(pw, dtype=np.float32) / 180, 0, 1)
        g *= ramp[None, :] if side_txt == "trai" else ramp[::-1][None, :]
        g *= np.clip(np.arange(pimg.height, dtype=np.float32)[::-1] / 60, 0, 1)[:, None]
        g *= np.clip(np.arange(pimg.height, dtype=np.float32) / 50, 0, 1)[:, None]         # mem mep tren
        edge = np.clip(np.arange(pw, dtype=np.float32) / 50, 0, 1)
        g *= edge[::-1][None, :] if side_txt == "trai" else edge[None, :]
        pimg.putalpha(Image.fromarray((g * 255).astype(np.uint8), "L"))
        bg.alpha_composite(pimg, (px, y0 - 30))
        tcx = (x0 + px) // 2 if side_txt == "trai" else (px + pw + x1) // 2
        tw = (px - x0 - 60) if side_txt == "trai" else (x1 - (x0 + pw) - 60)
    elif layout == "logo_trai" and avatar is not None:
        size = 380
        circ = _circle_clip(avatar.resize((size, size), Image.LANCZOS))
        sh = Image.new("L", (BW, BH), 0)
        ImageDraw.Draw(sh).ellipse((x0 + 40 + 6, cy - size // 2 + 12, x0 + 40 + size + 6, cy + size // 2 + 12), fill=255)
        paste_color(bg, sh.filter(ImageFilter.GaussianBlur(18)), (0, 0, 0), 0.7)
        bg.alpha_composite(circ, (x0 + 40, cy - size // 2))
        tcx = (x0 + 40 + size + x1) // 2
        tw = x1 - (x0 + 40 + size) - 90
    else:
        tcx, tw = BW // 2, (x1 - x0) - 120
    tcx = int(tcx)
    script_name = (k.get("avatar") or {}).get("kieu") == "chu_ky" or bn.get("ten_viet_tay")
    if script_name:
        _script(bg, tcx, cy - 20, ten, tw, 180)
        ytag = cy + 55
    else:
        words = ten.upper()
        _caps(bg, tcx, cy - 5, words, tw, 128, 0.10)
        ytag = cy + 40
    _divider(bg, tcx, ytag, min(300, tw // 3))
    if slogan:
        f = _fit("garamond", slogan, tw, 62, 500)
        fancy_text(bg, (tcx, ytag + 70), slogan, font("garamond", f.size, 500), "ms", (246, 236, 214), shadow=0.8)
    if info:
        m, _ = spaced_mask(bg.size, tcx, min(y1 - 22, ytag + 135), info,
                           _fit("sans", info, tw, 30, 600, tracking=6), 6, "ms")
        fx_mask(bg, m, "gold", shadow=0.7)
    out = bg.convert("RGB")
    out.save(kdir / "anh_bia_2560x1440.jpg", quality=93)
    # ban xem thu co khung vung hien thi
    pv = out.copy()
    d = ImageDraw.Draw(pv)
    d.rectangle((0, y0, BW - 1, y1), outline=(80, 200, 255), width=6)
    d.rectangle(BANNER_SAFE, outline=(255, 80, 80), width=6)
    f = font("sans", 34, 600)
    d.text((20, y0 - 44), "May tinh: chi hien dai 2560x423 nay", font=f, fill=(80, 200, 255))
    d.text((x0 + 10, y1 + 10), "Dien thoai + vung an toan 1546x423 (chu/logo phai nam trong khung do)", font=f,
           fill=(255, 110, 110))
    d.text((20, 20), "TV: hien ca anh 2560x1440", font=f, fill=(255, 255, 255))
    pv.resize((1280, 720), Image.LANCZOS).save(kdir / "anh_bia_xem_thu.jpg", quality=88)
    return out


def write_about(k, kdir):
    tx = KENH_TXT.get(k.get("lang", "es"), KENH_TXT["es"])
    loai = k.get("the_loai") or ["baladas románticas", "boleros", "canciones de amor en español"]
    loai_s = ", ".join(loai[:-1]) + (" y " if k.get("lang", "es") == "es" else " and ") + loai[-1] if len(loai) > 1 else loai[0]
    L = [tx["welcome"].format(ten=k["ten"], slogan=k.get("slogan", "")), "", tx["find"].format(loai=loai_s)]
    if k.get("nhan_vat"):
        L.append(k.get("gioi_thieu_nhan_vat") or tx["persona"].format(nv=k["nhan_vat"]))
    L += ["", tx["foryou"], "", "🎵 " + (k.get("lich_dang") or tx["sched"]), tx["sub"], tx["share"]]
    if k.get("ai", True):
        L += ["", tx["ai"]]
    if k.get("email"):
        L += ["", tx["mail"].format(email=k["email"])]
    L += ["", f"{k['ten']} — {k.get('slogan', '')}"]
    tags = [k.get("hashtag")] + list(k.get("hashtag_kenh") or [])
    tags = [t for t in tags if t][:6]
    if tags:
        L += ["", " ".join(tags)]
    text = "\n".join(L)
    kw = k.get("tu_khoa") or []
    extra = ["", "=" * 40, f"Ten kenh: {k['ten']}  ({len(k['ten'])} ky tu - nen ngan, de doc, de nho)",
             f"Handle: {k.get('handle', '')}  (3-30 ky tu, chi chu/so/._-)",
             f"Do dai gioi thieu: {len(text)} / 1000 ky tu"]
    if kw:
        extra.append("Tu khoa kenh (Studio > Cai dat > Kenh): " + ", ".join(kw))
    (kdir / "gioi_thieu_kenh.txt").write_text(text + "\n" + "\n".join(extra) + "\n", encoding="utf-8-sig")
    return text


def cmd_kenh(args):
    """kenh <kenh.json>: tao bo nhan dien kenh (anh dai dien, anh bia, watermark, gioi thieu) + ho so kenh.json
    de cac lan build sau tu viet mo ta video theo giong kenh."""
    k = json.loads(Path(args.project).read_text(encoding="utf-8-sig"))
    base = Path(args.project).parent

    def fix(p):
        return str(p) if not p or Path(p).is_absolute() else str((base / p).resolve())
    for blk in ("avatar", "banner"):
        if isinstance(k.get(blk), dict):
            for key in ("anh", "anh_nhan_vat"):
                if k[blk].get(key):
                    k[blk][key] = fix(k[blk][key])
    kdir = Path(k.get("project_dir") or (base / ("Kenh_" + ascii_slug(k["ten"]))))
    kdir.mkdir(parents=True, exist_ok=True)
    if not k.get("hashtag"):
        plain = unicodedata.normalize("NFKD", k["ten"]).encode("ascii", "ignore").decode()
        k["hashtag"] = "#" + re.sub(r"[^0-9A-Za-z]", "", " ".join(w[:1].upper() + w[1:] for w in plain.split()))
    av = make_avatar(k, kdir)
    make_banner(k, kdir, av if (k.get("banner") or {}).get("bo_cuc", "logo_trai") == "logo_trai" else None)
    about = write_about(k, kdir)
    prof = {x: k[x] for x in ("ten", "handle", "slogan", "lang", "ai", "hashtag", "the_loai", "lich_dang", "nhan_vat")
            if x in k}
    (kdir / "kenh.json").write_text(json.dumps(prof, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"thu_muc": str(kdir), "files": sorted(p.name for p in kdir.iterdir()),
                      "gioi_thieu_ky_tu": len(about)}, ensure_ascii=False))


def cmd_render(args):
    """render <thu muc du an>: ban Python cua render_video.ps1 (chay tren cloud hoac may co Python + FFmpeg).
    Dung cho che do "gui ket qua trong chat": Claude render xong gui MP4 ngay trong chat."""
    import subprocess as sp
    import urllib.request
    root = Path(args.project_dir).resolve()
    plan = json.loads((root / "render_plan.json").read_text(encoding="utf-8-sig"))
    os.chdir(root)
    env = dict(os.environ)
    if (root / "khung" / "fonts.conf").exists():
        env["FONTCONFIG_FILE"] = str(root / "khung" / "fonts.conf")
    run = lambda a: sp.run(a, env=env)
    q = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y"]
    # 1) nhac
    (root / "nhac").mkdir(exist_ok=True)
    for t in plan.get("tracks") or []:
        if not Path(t["file"]).exists():
            if t.get("src") and Path(t["src"]).exists():
                shutil.copy(t["src"], t["file"])
            else:
                raise SystemExit(f"Thieu file nhac cho bai: {t.get('title')} (can {t['file']} hoac {t.get('src')})")
    ff = list(q)
    if plan.get("inputs"):
        # a) video nen cua nguoi dung
        for c in plan.get("copy") or []:
            if c and not Path(c["file"]).exists():
                if c.get("src") and Path(c["src"]).exists():
                    shutil.copy(c["src"], c["file"])
                else:
                    raise SystemExit(f"Thieu video nen: {c['file']} (can file goc {c.get('src')})")
        # b) ghep chuoi nen (1 lan)
        for p in plan.get("prep") or []:
            if not p or Path(p["out"]).exists():
                continue
            print("==>", p.get("label", "ghep video nen"), file=sys.stderr)
            pa = list(q)
            for i in p["inputs"]:
                if i.get("ss"):
                    pa += ["-ss", f"{float(i['ss']):.3f}"]
                if i.get("t"):
                    pa += ["-t", f"{float(i['t']):.3f}"]
                pa += ["-i", i["file"]]
            r = run(pa + ["-filter_complex", p["filter"]] + list(p["args"]) + ["_dang_ghep_nen.mp4"])
            if r.returncode != 0 or not Path("_dang_ghep_nen.mp4").exists():
                raise SystemExit("Ghep video nen bi loi.")
            os.replace("_dang_ghep_nen.mp4", p["out"])
        # c) clip co url: thu tai, khong duoc thi dung anh du phong
        for x in plan["inputs"]:
            if x.get("type") == "video" and x.get("url") and not Path(x["file"]).exists():
                try:
                    urllib.request.urlretrieve(x["url"], x["file"])
                except Exception as e:
                    print(f"Khong tai duoc {x['file']}: {e} -> dung anh nen tinh", file=sys.stderr)
                    if Path(x["file"]).exists():
                        Path(x["file"]).unlink()
                if Path(x["file"]).exists() and Path(x["file"]).stat().st_size < 10000:
                    Path(x["file"]).unlink()
        if plan.get("thumb_from_motion") and plan.get("thumb_source") and Path(plan["thumb_source"]).exists() \
                and not Path(plan["still_image"]).exists():
            run(q + ["-i", plan["thumb_source"], "-frames:v", "1", "-vf",
                     "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-q:v", "2",
                     plan["still_image"]])
            if plan.get("overlay_thumb"):
                run(q + ["-i", plan["still_image"], "-i", plan["overlay_thumb"], "-filter_complex",
                         "[0:v]scale=1920:1080[b];[b][1:v]overlay=0:0,scale=1280:720", "-frames:v", "1", "-q:v", "2",
                         "thumbnail.jpg"])
            else:
                run(q + ["-i", plan["still_image"], "-vf", "scale=1280:720", "-frames:v", "1", "-q:v", "2",
                         "thumbnail.jpg"])
        for x in plan["inputs"]:
            f, typ = x["file"], x["type"]
            if typ == "video" and not Path(f).exists():
                fb = x.get("fallback") or plan.get("still_image")
                if not fb or not Path(fb).exists():
                    raise SystemExit(f"Thieu {f} va khong co anh du phong.")
                f, typ = fb, "image"
            if typ == "video" and x.get("crossfade"):
                lap = re.sub(r"\.[A-Za-z0-9]+$", "", x["file"]) + "_lap.mp4"
                if not Path(lap).exists():
                    L = ffprobe(x["file"])[0]
                    xf = min(1.0, L / 4)
                    flt = (f"[0:v]split[a][b];[a]trim=start={xf:.3f},setpts=PTS-STARTPTS[body];[b]trim=end={xf:.3f},"
                           f"setpts=PTS-STARTPTS[head];[body][head]xfade=transition=fade:duration={xf:.3f}:"
                           f"offset={L - 2 * xf:.3f},format=yuv420p[v]")
                    run(q + ["-i", x["file"], "-filter_complex", flt, "-map", "[v]", "-an", "-c:v", "libx264",
                             "-crf", "18", "-preset", "veryfast", lap])
                if Path(lap).exists():
                    f = lap
            tt = ["-t", f"{float(x['t']):.3f}"] if x.get("t") else []
            if typ == "image":
                ff += ["-loop", "1", "-framerate", "1"] + tt + ["-i", f]
            elif typ == "video":
                ff += (["-stream_loop", "-1"] if x.get("loop") else []) + tt + ["-i", f]
            elif typ == "concat":
                ff += ["-f", "concat", "-safe", "0", "-i", f]
            else:
                ff += ["-i", f]
    else:
        ff += ["-f", "concat", "-safe", "0", "-i", plan["frames_concat"]]
        for t in plan["tracks"]:
            ff += ["-i", t["file"]]
    crf = str(args.crf if args.crf is not None else plan.get("crf", 20))
    preset = args.preset or plan.get("preset", "veryfast")
    dur = f"{min(float(plan['total_duration']), float(args.t)):.3f}" if args.t else plan["total_duration"]
    ff += ["-filter_complex", plan["filter"], "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", preset,
           "-crf", crf, "-pix_fmt", "yuv420p", "-r", str(plan["fps"])]
    if args.p720:
        ff += ["-s", "1280x720"]
    ff += ["-c:a", "aac", "-b:a", plan.get("audio_bitrate", "192k"), "-t", dur, "-movflags", "+faststart"]
    if args.progress:
        ff += ["-progress", args.progress, "-stats_period", "5"]
    out = args.out or plan["output"]
    ff += ["_dang_render.mp4"]
    if Path("_dang_render.mp4").exists():
        Path("_dang_render.mp4").unlink()
    print(f"==> Dang render: {plan.get('title')} ({fmt_time(float(dur))})", file=sys.stderr)
    t0 = time.time()
    r = run(ff)
    if r.returncode != 0 or not Path("_dang_render.mp4").exists() or Path("_dang_render.mp4").stat().st_size == 0:
        raise SystemExit(f"Render bi loi (ma {r.returncode}).")
    os.replace("_dang_render.mp4", out)
    print(json.dumps({"video": str(root / out), "mb": round((root / out).stat().st_size / 1e6, 1),
                      "giay_render": round(time.time() - t0), "do_dai": fmt_time(float(dur))}, ensure_ascii=False))


def cmd_chon_kenh(args):
    """chon-kenh <thu muc kenh>: dat kenh dang dung -> _cong_cu/kenh.json (ho so + duong dan thu muc kenh).
    Tu do moi lan build tu lay ten kenh, handle, logo goc, nut dang ky, mo ta theo giong kenh."""
    d = Path(args.thu_muc).resolve()
    if not (d / "kenh.json").exists():
        raise SystemExit(f"Khong thay kenh.json trong {d}")
    k = json.loads((d / "kenh.json").read_text(encoding="utf-8-sig"))
    try:
        rel = os.path.relpath(d, HERE)
    except ValueError:                     # khac o dia
        rel = str(d)
    k["thu_muc"] = rel.replace("\\", "/")
    (HERE / "kenh.json").write_text(json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"kenh": k.get("ten"), "handle": k.get("handle"), "thu_muc": k["thu_muc"],
                      "logo": str(kenh_logo_path(k)) if kenh_logo_path(k) else None}, ensure_ascii=False))


def cmd_chuyen_dong(args):
    from PIL import Image
    sys.path.insert(0, str(HERE))
    import chuyen_dong as cdm
    src = Path(args.anh)
    img = cover_fit(Image.open(src).convert("RGB"), W, H, args.zoom, args.ax, args.ay)
    out = Path(args.output) if args.output else src.with_name(src.stem + "_chuyen_dong.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)  # 10/12: -o vao thu muc chua co -> FFmpeg chet (BrokenPipe)
    kw = dict(giay=args.giay, muc=args.muc, loai=args.loai, hat=args.hat)
    if args.soi:
        from PIL import Image as _I, ImageDraw, ImageFont
        x0, y0, x1, y1 = [int(float(v)) for v in args.soi.split(",")]
        k = max(1, min(8, int(900 / max(1, x1 - x0))))
        f = ImageFont.truetype(str(FONTS / "FiraSans-Medium.ttf"), 14)
        c = img.crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), _I.LANCZOS)
        g = _I.new("RGB", (c.width + 46, c.height + 24), (20, 20, 20))
        g.paste(c, (46, 24))
        d = ImageDraw.Draw(g)
        st = 10 if k >= 4 else 20
        for x in range((x0 // st + 1) * st, x1, st):
            X = 46 + (x - x0) * k
            d.line((X, 24, X, g.height), fill=(255, 255, 0) if x % 100 == 0 else (120, 120, 120), width=1)
            if x % (2 * st) == 0:
                d.text((X - 12, 4), str(x), font=f, fill=(255, 255, 255))
        for y in range((y0 // st + 1) * st, y1, st):
            Y = 24 + (y - y0) * k
            d.line((46, Y, g.width, Y), fill=(255, 255, 0) if y % 100 == 0 else (120, 120, 120), width=1)
            d.text((2, Y - 8), str(y), font=f, fill=(255, 255, 255))
        gp = out.with_name(out.stem + f"_soi_{x0}_{y0}.jpg")
        g.save(gp, quality=90)
        print(gp)
        return
    if args.luoi:
        from PIL import ImageDraw, ImageFont
        g = img.copy()
        d = ImageDraw.Draw(g)
        f = ImageFont.truetype(str(FONTS / "FiraSans-Medium.ttf"), 18)
        for x in range(0, W, 80):
            d.line((x, 0, x, H), fill=(255, 255, 0) if x % 400 == 0 else (255, 255, 255), width=2 if x % 400 == 0 else 1)
        for y in range(0, H, 80):
            d.line((0, y, W, y), fill=(255, 255, 0) if y % 400 == 0 else (255, 255, 255), width=2 if y % 400 == 0 else 1)
        for x in range(0, W, 160):
            for y in range(0, H, 160):
                d.text((x + 3, y + 2), f"{x},{y}", font=f, fill=(255, 60, 60))
        gp = out.with_name(out.stem + "_luoi.jpg")
        g.resize((1440, 810)).save(gp, quality=88)
        print(gp)
        return
    if args.rig:
        rig = chuyen_dong_opts({"chuyen_dong": {"rig": str(Path(args.rig).resolve())}})
        if args.xem_vung:
            print(cdm.ve_khung_xuong(img, rig.get("bo_phan"), str(out.with_name(out.stem + "_vung.jpg"))))
            return
        for k_ in ("giay", "muc", "loai", "quang", "bo_phan", "den", "khoi", "zoom", "troi", "nhan_vat_them", "nhan_vat_bot", "nen_troi", "anh_phu"):
            if rig.get(k_) is not None:
                kw[k_] = rig[k_]
        if "giay" not in rig and args.giay == 12:
            kw["giay"] = 8
        if isinstance(rig.get("hat"), dict):
            kw["hat_cfg"] = rig["hat"]
    t0 = time.time()
    info = cdm.tao_vong_lap(img, out, xem_truoc=str(out.with_suffix(".jpg")), **kw)
    info["giay_tao"] = round(time.time() - t0, 1)
    print(json.dumps(info, ensure_ascii=False))


def cmd_intro_kenh(args):
    """intro-kenh <anh>: tao nhanh video xem thu 10s hieu ung mo dau gioi thieu kenh & chu de."""
    from PIL import Image
    src = Path(args.anh).resolve()
    out = Path(args.output or src.with_name(src.stem + "_intro_kenh.mp4")).resolve()
    fps = 30
    cfg = {"intro_kenh": {
        "dong_tren": args.dong_tren, "chu_de": args.chu_de, "ten_kenh": args.ten_kenh,
        "vong_cung": args.vong_cung, "tong": args.tong, "giay": args.giay,
        "bieu_tuong": args.bieu_tuong, "the_bai": bool(args.the_bai),
        "the_bai_chinh": args.the_bai_chinh, "the_bai_phu": args.the_bai_phu,
    }}
    apply_kenh(cfg)
    opts = _intro_kenh_opts(cfg, default_the_bai=bool(args.the_bai))
    tmp_bg = out.with_name(out.stem + "_bg.jpg")
    tmp_mov = out.with_name(out.stem + "_ov.mov")
    try:
        cover_fit(Image.open(src).convert("RGB"), W, H).save(tmp_bg, quality=93)
        make_intro_kenh(cfg, tmp_mov, opts, fps=fps)
        bp = _intro_blur_parts("bg0", "bg_ik", opts["giay"], fps)
        filt = f"[0:v]fps={fps},format=yuv420p[bg0];" + ";".join(bp) + \
               ";[1:v]format=yuva420p[ikv];[bg_ik][ikv]overlay=x=0:y=0:eof_action=pass,format=yuv420p[v]"
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y",
                        "-loop", "1", "-framerate", "1", "-t", f"{opts['total']:.3f}", "-i", str(tmp_bg),
                        "-i", str(tmp_mov), "-filter_complex", filt, "-map", "[v]",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-r", str(fps), "-t", f"{opts['total']:.3f}", str(out)], check=True)
    finally:
        for p in (tmp_bg, tmp_mov):
            if p.exists():
                p.unlink()
    print(json.dumps({"video": str(out), "total": round(opts["total"], 2), "tong": opts["tong"]}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", action="version", version=f"dung_video.py {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze"); a.add_argument("files", nargs="+"); a.add_argument("-o", "--output", default="analysis.json")
    a.add_argument("--ai-text", default=None, help="ghi them file van ban de dan vao AI")
    b = sub.add_parser("build"); b.add_argument("project"); b.add_argument("--open", action="store_true")
    p = sub.add_parser("preview"); p.add_argument("project"); p.add_argument("--sec", type=float, default=6)
    p.add_argument("--motion", default=None, help="bai le: clip nen dong de xem thu (mac dinh: anh tinh)")
    p.add_argument("--start", type=float, default=None, help="bai le: giay bat dau xem truoc (mac dinh giua bai)")
    sl = sub.add_parser("slug"); sl.add_argument("text")
    kn = sub.add_parser("kenh", help="tao anh dai dien, anh bia, watermark, gioi thieu kenh"); kn.add_argument("project")
    ck = sub.add_parser("chon-kenh", help="dat kenh dang dung (thu muc trong Bo nhan dien kenh)")
    ck.add_argument("thu_muc")
    rd = sub.add_parser("render", help="render video tu render_plan.json (ban Python cua render_video.ps1)")
    rd.add_argument("project_dir")
    rd.add_argument("--crf", type=int, default=None)
    rd.add_argument("--preset", default=None)
    rd.add_argument("--t", type=float, default=None, help="chi render N giay dau (thu)")
    rd.add_argument("--out", default=None, help="ten file ra (mac dinh theo render_plan)")
    rd.add_argument("--720p", dest="p720", action="store_true", help="xuat 1280x720 cho nhe")
    rd.add_argument("--progress", default=None, help="ghi tien do FFmpeg vao file nay")
    cd = sub.add_parser("chuyen-dong", help="anh tinh -> clip lap chuyen dong nhe cho nhan vat (xem thu)")
    cd.add_argument("anh"); cd.add_argument("-o", "--output", default=None)
    cd.add_argument("--giay", type=float, default=12); cd.add_argument("--muc", type=float, default=1.0)
    cd.add_argument("--loai", default="anh_that", help="anh_that | ve (anime)")
    cd.add_argument("--hat", type=float, default=1.0, help="mat do bui sang (0 = tat)")
    cd.add_argument("--zoom", type=float, default=1.0); cd.add_argument("--ax", type=float, default=0.5)
    cd.add_argument("--ay", type=float, default=0.5)
    cd.add_argument("--rig", default=None, help="file khung xuong .json (bo_phan, den, khoi, hat...)")
    cd.add_argument("--xem-vung", action="store_true", help="chi ve vung bo phan len anh de kiem tra")
    cd.add_argument("--luoi", action="store_true", help="chi ve luoi toa do 1920x1080 len anh (de khoanh vung)")
    cd.add_argument("--soi", default=None, help="x0,y0,x1,y1: phong to 1 vung kem thuoc do (khoanh tay, mat chinh xac)")
    ik = sub.add_parser("intro-kenh", help="tao thu clip intro 10s gioi thieu kenh & chu de")
    ik.add_argument("anh"); ik.add_argument("-o", "--output", default=None)
    ik.add_argument("--dong-tren", default=None); ik.add_argument("--chu-de", default=None)
    ik.add_argument("--ten-kenh", default=None); ik.add_argument("--vong-cung", default=None)
    ik.add_argument("--bieu-tuong", default="tu_dong", help="tu_dong | logo | tim_not | dia_than | micro | khong")
    ik.add_argument("--tong", default=None, help="co_dien | bac | sang")
    ik.add_argument("--giay", type=float, default=5.5)
    ik.add_argument("--the-bai", action="store_true")
    ik.add_argument("--the-bai-chinh", default=None); ik.add_argument("--the-bai-phu", default=None)
    args = ap.parse_args()
    {"analyze": cmd_analyze, "build": cmd_build, "preview": cmd_preview, "slug": lambda a: print(ascii_slug(a.text)),
     "kenh": cmd_kenh, "chon-kenh": cmd_chon_kenh,
     "render": cmd_render, "chuyen-dong": cmd_chuyen_dong, "intro-kenh": cmd_intro_kenh}[args.cmd](args)


if __name__ == "__main__":
    main()
