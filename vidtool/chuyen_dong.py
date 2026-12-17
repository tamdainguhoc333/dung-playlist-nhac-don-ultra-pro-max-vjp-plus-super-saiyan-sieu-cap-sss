# -*- coding: utf-8 -*-
"""Chuyen dong nhe cho nhan vat tu 1 anh tinh -> 1 clip lap lien mach (mac dinh 12 s, 1920x1080, 30 fps).

Hoc tu video "Punishing: Gray Raven | Ascending - Liv: Empyrea OST": nhan vat bong benh + tho,
toc / ruy bang / canh lay nhe nhu co gio, nen troi nhe nguoc chieu (parallax), quang sang sau lung
nhip nhe, bui sang bay len. Moi chuyen dong tuan hoan dung chu ky clip nen lap vo han khong giat.

Cach lam (khong ton credit, chay duoc tren cloud lan may nguoi dung):
  1. Tach nhan vat bang mo hinh IS-Net (onnxruntime): "anh_that" (anh chup / AI ta thuc) hoac "ve" (anime).
     Mo hinh ~170 MB, tai 1 lan tu GitHub ve thu muc mo_hinh\\ (canh _cong_cu) hoac ~/.u2net.
  2. Va nen sau nhan vat (inpaint) de khi nhan vat nhuc nhich khong lo "bong ma".
  3. Moi khung: 1 truong dich chuyen cho nhan vat = nang/ha (neo o chan) + lac ngang (manh o dinh) +
     song gio o vien (toc, vai, canh). Vung nhan vat cham mep khung duoc giu yen de khong ho mep.
  4. Nen: phong nhe + troi nguoc chieu vai pixel. Quang sang sau lung, bui sang bay len.
"""
import math
import subprocess
import urllib.request
from pathlib import Path

MO_HINH = {"anh_that": "isnet-general-use", "ve": "isnet-anime"}
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/{}.onnx"
HERE = Path(__file__).resolve().parent
PHIEN_BAN = 5          # doi khi thuat toan doi -> du an tao lai clip (5: anh_lop RGBA, thu_tu, ngoai_nhan_vat)


def _smooth(x):
    import numpy as np
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def tim_mo_hinh(loai="anh_that", thu_muc=None, tai=True):
    ten = MO_HINH.get(loai, loai) + ".onnx"
    cho = [Path(thu_muc)] if thu_muc else []
    cho += [HERE / "mo_hinh", HERE.parent / "mo_hinh", Path.home() / ".u2net"]
    for d in cho:
        if (d / ten).exists() and (d / ten).stat().st_size > 1_000_000:
            return d / ten
    if not tai:
        return None
    d = cho[0] if thu_muc else HERE / "mo_hinh"
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / (ten + ".tai")
    print(f"Tai mo hinh tach nhan vat {ten} (~170 MB, chi 1 lan)...", flush=True)
    urllib.request.urlretrieve(URL.format(MO_HINH.get(loai, loai)), tmp)
    tmp.replace(d / ten)
    return d / ten


def tach_nhan_vat(img, loai="anh_that", thu_muc=None):
    """Anh PIL RGB -> mat na float32 [0..1] cung kich thuoc (1 = nhan vat)."""
    import numpy as np
    import onnxruntime as ort
    from PIL import Image
    import cv2
    p = tim_mo_hinh(loai, thu_muc)
    so = ort.SessionOptions()
    so.log_severity_level = 3
    sess = ort.InferenceSession(str(p), so, providers=["CPUExecutionProvider"])
    im = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a /= max(float(a.max()), 1e-6)
    a = a - np.array([0.485, 0.456, 0.406], dtype=np.float32)
    x = a.transpose(2, 0, 1)[None].astype(np.float32)
    pred = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    pred = (pred - pred.min()) / max(float(pred.max() - pred.min()), 1e-6)
    m = np.asarray(Image.fromarray((pred * 255).astype(np.uint8)).resize(img.size, Image.LANCZOS))
    m = m.astype(np.float32) / 255.0
    m = np.clip((m - 0.18) / 0.64, 0, 1)
    # bo cac manh vun (giu cac vung >= 4% vung lon nhat)
    hard = (m > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    if n > 2:
        big = stats[1:, cv2.CC_STAT_AREA].max()
        keep = np.zeros(n, bool)
        keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= 0.04 * big
        bad = (~keep[lab]) & (hard > 0)
        bad = cv2.dilate(bad.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        m[bad] = 0
    return m


def vung_nhan_vat(alpha, sc=1.0):
    """Mat na mo hinh -> vung nhan vat R (nhi phan: alpha >= 0.12, da dong khe, lap lo hong, bo manh vun,
    noi rong 2 px de om ca vien lan mau nen) va alpha cat mem 1 px.
    Nhan vat duoc cat "dac" theo R: luc dung yen khung hinh trung khop 100% anh goc (khong vet mo, khong
    lo mau o cho mo hinh khong chac nhu ban tay); khi nhuc nhich chi phan nen ngay sau vien duoc va."""
    import numpy as np
    import cv2
    R = (alpha >= 0.12).astype(np.uint8)
    R = cv2.morphologyEx(R, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    h, w = R.shape
    n, lab, stats, _ = cv2.connectedComponentsWithStats(R, 8)
    if n > 2:
        big = stats[1:, cv2.CC_STAT_AREA].max()
        keep = np.zeros(n, bool)
        keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= 0.04 * big
        R = keep[lab].astype(np.uint8)
    inv = (1 - R).astype(np.uint8)                     # lap lo hong: vung nen khong noi ra mep khung
    _n2, lab2 = cv2.connectedComponents(inv, connectivity=4)
    vien = np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]]))
    R[(inv > 0) & ~np.isin(lab2, vien)] = 1
    R = cv2.dilate(R, np.ones((3, 3), np.uint8))
    a_s = cv2.GaussianBlur(R.astype(np.float32), (0, 0), 1.0)      # vien mem ~2 px: khong lo duong vien toi
    a_s = np.maximum(a_s, cv2.erode(R, np.ones((5, 5), np.uint8)).astype(np.float32))
    return R, a_s.astype(np.float32)


def _va_nen(arr, R):
    """Xoa nhan vat khoi nen: chi vung R duoc va (inpaint o do phan giai thap, du dung vi chi lo vai pixel
    ngay sau vien khi nhan vat nhuc nhich); ngoai R giu nguyen anh goc."""
    import numpy as np
    import cv2
    h, w = R.shape
    sw, sh = w // 4, h // 4
    small = cv2.resize(arr, (sw, sh), interpolation=cv2.INTER_AREA)
    msmall = (cv2.resize(R.astype(np.float32), (sw, sh), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8) * 255
    msmall = cv2.dilate(msmall, np.ones((3, 3), np.uint8))
    inp = cv2.inpaint(small, msmall, 9, cv2.INPAINT_TELEA)
    inp = cv2.GaussianBlur(inp, (0, 0), 2)
    inp = cv2.resize(inp, (w, h), interpolation=cv2.INTER_CUBIC)
    f = R.astype(np.float32)[..., None]
    return arr.astype(np.float32) * (1 - f) + inp.astype(np.float32) * f


def _doc_anh(x):
    """Duong dan / PIL / mang -> mang RGB uint8."""
    import numpy as np
    from PIL import Image
    if isinstance(x, np.ndarray):
        return x[..., :3].astype(np.uint8)
    if not isinstance(x, Image.Image):
        x = Image.open(str(x))
    return np.asarray(x.convert("RGB")).copy()


def _can_khop(arr, B, che=None):
    """Anh phu B (sua tu cung anh goc, co the lech vai px / khac co / bi cat) -> can dung vao khung arr
    bang SIFT + homography (RANSAC). che: mat na uint8 cua arr (255 = vung duoc lay diem dac trung)."""
    import numpy as np
    import cv2
    h, w = arr.shape[:2]
    k = w / float(B.shape[1])
    Bs = cv2.resize(B, (w, int(round(B.shape[0] * k))), interpolation=cv2.INTER_AREA)
    try:
        sift = cv2.SIFT_create(6000)
        ga = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        gb = cv2.cvtColor(Bs, cv2.COLOR_RGB2GRAY)
        ka, da = sift.detectAndCompute(ga, che)
        kb, db = sift.detectAndCompute(gb, None)
        m = cv2.BFMatcher().knnMatch(db, da, k=2)
        good = [x for x, y in (mm for mm in m if len(mm) == 2) if x.distance < 0.7 * y.distance]
        if len(good) >= 12:
            src = np.float32([kb[g.queryIdx].pt for g in good])
            dst = np.float32([ka[g.trainIdx].pt for g in good])
            H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 2.0)
            if H is not None and int(inl.sum()) >= 12:
                return cv2.warpPerspective(Bs, H, (w, h), flags=cv2.INTER_LANCZOS4,
                                           borderMode=cv2.BORDER_REFLECT), int(inl.sum())
    except Exception as e:
        print(f"Khong can khop duoc anh phu ({e}) -> dung kich thuoc khung.", flush=True)
    return cv2.resize(B, (w, h), interpolation=cv2.INTER_LANCZOS4), 0


def _khop_mau(goc, moi, V, sigma):
    """Chinh tong mau anh moi cho khop anh goc: lech mau (goc - moi) do o vung V (cung noi dung) duoc lan
    mem ra ca anh (tich chap chuan hoa, lam o 1/4 do phan giai)."""
    import numpy as np
    import cv2
    h, w = goc.shape[:2]
    f = 4 if min(h, w) > 200 else 1
    sw, sh = max(1, w // f), max(1, h // f)
    V = V.astype(np.float32)
    D = (goc.astype(np.float32) - moi.astype(np.float32)) * V[..., None]
    Ds = cv2.resize(D, (sw, sh), interpolation=cv2.INTER_AREA)
    Vs = cv2.resize(V, (sw, sh), interpolation=cv2.INTER_AREA)
    sg = max(1.0, sigma / f)
    num = cv2.GaussianBlur(Ds, (0, 0), sg)
    den = cv2.GaussianBlur(Vs, (0, 0), sg)[..., None]
    corr = num / np.maximum(den, 1e-3)
    corr = cv2.resize(corr, (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip(moi.astype(np.float32) + corr, 0, 255)


def _sprite(r):
    import numpy as np
    s = int(math.ceil(r * 3))
    yy, xx = np.mgrid[-s:s + 1, -s:s + 1].astype(np.float32)
    d = np.sqrt(xx * xx + yy * yy) / max(r, 0.5)
    return np.clip(np.exp(-d * d * 1.6) + 0.6 * np.clip(1 - d, 0, 1) ** 2, 0, 1)


# ----------------------------------------------------------------------------- bo phan (khung xuong kieu Live2D)
# Hoc tu "Lucia: Crimson Weave Gacha Lobby OST" (PGR): moi bo phan chuyen dong theo kieu rieng.
#   toc / vai : song chay tu cho GHIM (chan toc, vai, eo) ra mep tu do; bien do lon dan ve phia ngon / gau
#   xoay      : xoay cung quanh 1 tam (tay + mic, dau, mat day chuyen); "ghim" -> manh dan tu cho ghim
#   tho       : phong / co nhe quanh 1 tam (nguc)
#   den       : (khoa rieng "den") den / dom sang o nen nhap nhay, tu do
#   khoi      : (khoa rieng "khoi") suong khoi troi nhe
#   lop "nen" : bo phan nam o nen (nguoi choi dan phia sau, tia den) -> bien dang lop nen thay vi nhan vat
#   tach_lop  : cat bo phan thanh lop rieng nam tren (tay + mic che mat / rau): di chuyen khong keo meo phan sau
#               (tu 10/12: truong dich chuyen phu ra ngoai da giac -> vat di tron khoi, khong bi xen o mep da giac cu)
#   ghim_xa   : (px, tuy chon) chi phan cach ghim < ghim_xa moi mem dan (co tay); xa hon thi cung nhu vat that
# Toa do theo khung 1920x1080 (sau khi cat anh). Chu ky tu lam tron de chia het do dai vong lap.
MAC_DINH_PHAN = {
    "toc": dict(mem=16, mu=1.5, tre=1.4, phat=0.30, bien_do=8, chu_ky=4, huong=[1, 0]),
    "vai": dict(mem=22, mu=1.3, tre=1.8, phat=0.35, bien_do=6, chu_ky=4, huong=[1, 0]),
    "xoay": dict(mem=10, mu=1.0, bien_do=0.8, chu_ky=4, nhun=0),
    "tho": dict(mem=40, bien_do=0.008, chu_ky=4),
}


def _poly_mask(poly, h, w):
    import numpy as np
    import cv2
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(poly, np.float32)).astype(np.int32)], 1)
    return m


def _seg_dist(X, Y, a, b):
    import numpy as np
    ax, ay = float(a[0]), float(a[1])
    vx, vy = float(b[0]) - ax, float(b[1]) - ay
    L2 = vx * vx + vy * vy
    if L2 < 1e-6:
        return np.hypot(X - ax, Y - ay)
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
    return np.hypot(X - (ax + t * vx), Y - (ay + t * vy))


def _pin_dist(X, Y, ghim):
    import numpy as np
    pts = ghim if isinstance(ghim[0], (list, tuple)) else [ghim]
    if len(pts) == 1:
        return np.hypot(X - pts[0][0], Y - pts[0][1])
    d = None
    for a, b in zip(pts[:-1], pts[1:]):
        di = _seg_dist(X, Y, a, b)
        d = di if d is None else np.minimum(d, di)
    return d


def _chuan_bi_phan(p, h, w, L, sc):
    """Tinh san trong khung bao cua bo phan: trong so (mem vien, manh dan tu cho ghim), pha song..."""
    import numpy as np
    import cv2
    loai = p.get("loai", "vai")
    if loai == "nguoi_nen":
        p = dict({"lop": "nen", "mem": 30, "bien_do": 0.7, "chu_ky": 2}, **p)
        loai = "xoay"
    if loai == "tia_sang":
        p = dict({"lop": "nen", "mem": 40, "bien_do": 1.5, "chu_ky": 8, "sang": 0.12}, **p)
        loai = "xoay"
    q = dict(MAC_DINH_PHAN.get(loai, MAC_DINH_PHAN["vai"]))
    q.update(p)
    q["loai"] = loai
    lop_arr = None
    if q.get("anh_lop"):
        from PIL import Image
        im_lop = Image.open(q["anh_lop"]).convert("RGBA")
        if im_lop.size != (w, h):
            im_lop = im_lop.resize((w, h), Image.LANCZOS)
        lop_arr = np.asarray(im_lop)
    if q.get("vung") is not None:
        poly = np.asarray(q["vung"], np.float32) * sc
    elif lop_arr is not None:
        ys_a, xs_a = np.where(lop_arr[..., 3] > 12)
        if len(xs_a):
            poly = np.array([[xs_a.min(), ys_a.min()], [xs_a.max(), ys_a.min()],
                             [xs_a.max(), ys_a.max()], [xs_a.min(), ys_a.max()]], np.float32)
        else:
            poly = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    else:
        raise ValueError(f"Bo phan '{q.get('ten', '')}' thieu vung va anh_lop")
    amp_px = float(q.get("bien_do", 0)) * (1 if loai in ("toc", "vai") else 0) * sc
    if loai == "xoay":
        tam_s = np.asarray(q["tam"], np.float32) * sc if q.get("tam") is not None else poly.mean(0)
        r_max = float(np.max(np.hypot(poly[:, 0] - tam_s[0], poly[:, 1] - tam_s[1])))
        amp_px = math.radians(abs(float(q["bien_do"]))) * r_max + abs(float(q.get("nhun", 0))) * sc
    mem = float(q["mem"]) * sc
    pad = int(mem * 3 + amp_px * 2 + 12)
    x0 = max(0, int(poly[:, 0].min()) - pad)
    y0 = max(0, int(poly[:, 1].min()) - pad)
    x1 = min(w, int(math.ceil(poly[:, 0].max())) + pad)
    y1 = min(h, int(math.ceil(poly[:, 1].max())) + pad)
    q["bbox"] = (x0, y0, x1, y1)
    if lop_arr is not None:
        a_crop = (lop_arr[y0:y1, x0:x1, 3].astype(np.float32) / 255.0)
        if q.get("vung") is not None:
            pm = _poly_mask(poly - np.array([x0, y0], np.float32), y1 - y0, x1 - x0).astype(np.float32)
            m = a_crop * pm
        else:
            m = a_crop
        q["_lop_rgb"] = lop_arr[y0:y1, x0:x1, :3].copy()
        q["_lop_a"] = m.copy()
    else:
        m = _poly_mask(poly - np.array([x0, y0], np.float32), y1 - y0, x1 - x0).astype(np.float32)
    q["cung"] = m.copy()
    if mem > 0.5:
        m = cv2.GaussianBlur(m, (0, 0), mem / 2)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    q["X"], q["Y"] = X, Y
    m_f = m                                        # trong so truong dich chuyen
    if q.get("tach_lop") and not q.get("dung_yen"):
        # 10/12: lop tach la 1 khoi rieng -> truong dich chuyen phai phu RA NGOAI da giac it nhat bang bien do,
        # neu khong phan vat di qua mep da giac cu bi xen mat (mic bi cat 1 mep moi lan lac).
        r_ = int(math.ceil(amp_px)) + 4
        k_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1, 2 * r_ + 1))
        m_f = cv2.GaussianBlur(cv2.dilate(q["cung"], k_), (0, 0), 2.0)
    S = None
    if q.get("ghim") is not None:
        gh = np.asarray(q["ghim"], np.float32) * sc
        d = _pin_dist(X, Y, gh.tolist())
        inside = q["cung"] > 0.5
        dmax = float(d[inside].max()) if inside.any() else 1.0
        if q.get("ghim_xa"):                       # 10/12: chi cho gan ghim uon, phan con lai cung (tay + mic)
            S = _smooth(d / max(float(q["ghim_xa"]) * sc, 1.0)).astype(np.float32)
        else:
            S = np.clip(d / max(dmax, 1.0), 0, 1).astype(np.float32)
    q["S"] = S
    n = max(1, int(round(L / max(0.2, float(q["chu_ky"])))))
    q["omega"] = 2 * math.pi * n / L
    q["pha"] = float(q.get("pha", 0.0))
    if loai in ("toc", "vai"):
        hx, hy = q["huong"]
        nn = math.hypot(hx, hy) or 1.0
        q["hx"], q["hy"] = hx / nn, hy / nn
        Sv = S if S is not None else np.ones_like(m)
        wv = m_f * (Sv ** float(q["mu"]))
        tre = float(q["tre"])
        q["c1"], q["s1"] = wv * np.cos(tre * Sv), wv * np.sin(tre * Sv)
        q["c2"], q["s2"] = wv * np.cos(2 * tre * Sv), wv * np.sin(2 * tre * Sv)
        q["A"] = float(q["bien_do"]) * sc
    elif loai in ("xoay", "tho"):
        wv = m_f * ((S ** float(q["mu"])) if (S is not None and loai == "xoay") else 1.0)
        q["w"] = wv.astype(np.float32)
        tam = np.asarray(q.get("tam", poly.mean(0) / sc), np.float32) * sc
        q["rx"], q["ry"] = X - tam[0], Y - tam[1]
    q["lop"] = q.get("lop", "nhan_vat")
    return q


def _dich_phan(q, t):
    """Truong dich chuyen (dx, dy) cua 1 bo phan trong khung bao tai thoi diem t."""
    import numpy as np
    ph = q["omega"] * t + q["pha"]
    loai = q["loai"]
    if loai in ("toc", "vai"):
        s1, c1 = math.sin(ph), math.cos(ph)
        m1 = s1 * q["c1"] - c1 * q["s1"]                 # = w * sin(ph - tre*S)
        s2, c2 = math.sin(2 * ph + 0.9), math.cos(2 * ph + 0.9)
        m2 = s2 * q["c2"] - c2 * q["s2"]
        A, B = q["A"], q["A"] * float(q["phat"])
        dx = A * m1 * q["hx"] - B * m2 * q["hy"]
        dy = A * m1 * q["hy"] + B * m2 * q["hx"]
        return dx, dy
    if loai == "xoay":
        th = math.radians(float(q["bien_do"])) * math.sin(ph)
        c, s = math.cos(th) - 1, math.sin(th)
        dx = q["w"] * (c * q["rx"] - s * q["ry"])
        dy = q["w"] * (s * q["rx"] + c * q["ry"])
        if q.get("nhun"):
            dy = dy + q["w"] * float(q["nhun"]) * math.sin(ph + 0.6)
        return dx, dy
    if loai == "tho":
        k = float(q["bien_do"]) * math.sin(ph)
        return q["w"] * k * q["rx"], q["w"] * k * 0.7 * q["ry"]
    return None


def _chuan_bi_mat(p, sc, L):
    """Mat chop: truc noi 2 khoe mat (tam, goc), nua_rong, mi_tren / mi_duoi = do cao mi tren / duoi tinh tu truc."""
    q = dict(nua_rong=36, mi_tren=15, mi_duoi=6, da_mi=None, goc=0.0, thoi_gian=0.22, chop=[1.7, 5.9])
    q.update(p)
    cx, cy = float(q["tam"][0]) * sc, float(q["tam"][1]) * sc
    r = float(q["nua_rong"]) * sc
    au, al = float(q["mi_tren"]) * sc, float(q["mi_duoi"]) * sc
    dm = float(q["da_mi"]) * sc if q.get("da_mi") else au + 6 * sc
    ext = r + 8 * sc
    hv = au + dm + al * 2 + 8 * sc
    x0, y0 = max(0, int(cx - ext - hv)), max(0, int(cy - ext - hv))
    x1, y1 = int(cx + ext + hv) + 1, int(cy + ext + hv) + 1
    q.update(cx=cx, cy=cy, r=r, au=au, al=al, dm=dm, bbox=(x0, y0, x1, y1), loai="mat", _sc=sc)
    q["chop"] = [float(t) % L for t in (q["chop"] or [])]
    return q


def _mat_dong(q, t):
    """Do nham 0..1 tai thoi diem t (nham nhanh 0.07 s, giu, mo 0.11 s)."""
    d = float(q["thoi_gian"])
    for t0 in q["chop"]:
        x = t - t0
        if 0 <= x <= d:
            a, hold = d * 0.32, d * 0.18
            if x < a:
                k = x / a
                return k * k
            if x < a + hold:
                return 1.0
            k = 1 - (x - a - hold) / max(1e-3, d - a - hold)
            return k * (2 - k)
    return 0.0


def _mat_chuan_bi_ve(q, arr):
    """Tinh san cho 1 mat: toa do (u, v) theo truc mat trong khung bao, mi tren / duoi, da mi nham
    (va tu da xung quanh, toi dan ve phia mi tren) va mau long mi."""
    import numpy as np
    import cv2
    x0, y0, x1, y1 = q["bbox"]
    h, w = arr.shape[:2]
    x1, y1 = min(x1, w), min(y1, h)
    q["bbox"] = (x0, y0, x1, y1)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    th = math.radians(float(q["goc"]))
    ca, sa = math.cos(th), math.sin(th)
    dx, dy = X - q["cx"], Y - q["cy"]
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    pr = np.sqrt(np.clip(1 - (u / q["r"]) ** 2, 0, 1))
    vu, vl = -q["au"] * pr, q["al"] * pr
    q.update(u=u, v=v, pr=pr, vu=vu, vl=vl)
    sub = arr[y0:y1, x0:x1].copy()
    if q.get("kieu") == "anh":                     # anh nham mat that: lo dan tu tren xuong (nhu mi ha xuong)
        sc_ = float(q.get("_sc", 1.0))
        pr2 = np.sqrt(np.clip(1 - (u / (q["r"] + 9 * sc_)) ** 2, 0, 1))
        top = -(q["au"] + q["dm"]) * pr2 - 2 * sc_
        bot = (q["al"] + 5 * sc_) * pr2 + 2 * sc_
        E = np.clip((v - top) / (3 * sc_) + 0.5, 0, 1) * np.clip((bot - v) / (3 * sc_) + 0.5, 0, 1) \
            * np.clip(pr2 / 0.25, 0, 1)
        E = cv2.GaussianBlur(E.astype(np.float32), (0, 0), 1.2 * sc_)
        V = cv2.dilate((E > 0.02).astype(np.uint8), np.ones((7, 7), np.uint8)) == 0
        q["nham"] = _khop_mau(sub, q["_nham"][y0:y1, x0:x1], V, 10 * sc_)
        q.update(E=E, top=top, bot=bot)
        q.pop("_nham", None)
        return
    if q.get("kieu") == "keo":                     # vien long mi THAT truot xuong, da mi lo ra lay mau nep mi
        sc_ = float(q.get("_sc", 1.0))
        Lb = float(q.get("day_mi", 4.0)) * sc_ * pr
        q["sub"] = sub.astype(np.float32)
        q["Lb"] = Lb

        def lay(vv):
            Xs = (q["cx"] + u * ca - vv * sa - x0).astype(np.float32)
            Ys = (q["cy"] + u * sa + vv * ca - y0).astype(np.float32)
            return cv2.remap(sub, Xs, Ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        fold = sum(lay(vu - Lb - k * sc_) for k in (1.5, 2.5, 3.5, 4.5)) / 4.0
        low = sum(lay(vl + k * sc_) for k in (2.5, 3.5, 4.5)) / 3.0
        fold = cv2.GaussianBlur(fold, (0, 0), 2.5 * sc_)
        low = cv2.GaussianBlur(low, (0, 0), 2.5 * sc_)
        k = np.clip((v - (vu - Lb)) / np.maximum(vl - vu + Lb, 1.0), 0, 1)
        tex = fold * (1 - 0.3 * k[..., None]) + low * (0.3 * k[..., None])
        vm = vl + (vl - v) * 0.9 + 2.0                                  # van da soi guong tu da duoi mi duoi
        Xm = (q["cx"] + u * ca - vm * sa - x0).astype(np.float32)
        Ym = (q["cy"] + u * sa + vm * ca - y0).astype(np.float32)
        mir = cv2.remap(sub, Xm, Ym, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        tex += 0.7 * (mir - cv2.GaussianBlur(mir, (0, 0), 2.0))
        q["tex"] = tex
        return
    hole = ((v >= vu - 4.5) & (v <= vl + 1.5) & (pr > 0.02)).astype(np.uint8)
    hole = cv2.dilate(hole, np.ones((3, 3), np.uint8))
    tex = cv2.inpaint(sub, hole * 255, 6, cv2.INPAINT_TELEA).astype(np.float32)
    tex = cv2.GaussianBlur(tex, (0, 0), 1.6)
    # van da: lay chi tiet nho cua da duoi mi duoi (soi guong qua mi duoi) cho da mi khong bi tron lang
    vm = vl + (vl - v) * 0.9 + 2.0
    Xm = (q["cx"] + u * ca - vm * sa - x0).astype(np.float32)
    Ym = (q["cy"] + u * sa + vm * ca - y0).astype(np.float32)
    mir = cv2.remap(sub, Xm, Ym, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    tex += 0.8 * (mir - cv2.GaussianBlur(mir, (0, 0), 2.0))
    k = np.clip((v - vu) / np.maximum(vl - vu, 1.0), 0, 1)               # 0 o mi tren .. 1 o mi duoi
    tex *= (0.86 + 0.14 * k)[..., None]                                   # da mi toi hon o phia tren
    q["tex"] = tex
    band = (np.abs(v - vu) < 1.6) & (pr > 0.3)
    px = sub[band].reshape(-1, 3).astype(np.float32)
    if len(px):
        lum = px.mean(1)
        q["mau_mi"] = px[lum <= np.percentile(lum, 30)].mean(0)
    else:
        q["mau_mi"] = np.array([30, 22, 20], np.float32)


def _mat_ve(q, reg, c):
    """Ve mi mat nham c (0..1) len vung anh nguon (RGB da nhan alpha, alpha = 255 o mat): mi tren truot xuong
    phu khe mat (da mi), vien long mi chay theo mep mi, bong mo ngay duoi mep."""
    import numpy as np
    v, vu, vl, pr = q["v"], q["vu"], q["vl"], q["pr"]
    ve = vu + c * (vl - vu)
    if q.get("kieu") == "keo":
        _mat_keo(q, reg, ve)
        return
    if q.get("kieu") == "anh":
        top, bot = q["top"], q["bot"]
        soft = np.maximum((bot - top) * 0.45, 1.0)
        front = top - 0.5 * soft + c * (bot - top + soft)
        wgt = q["E"] * np.clip((front - v) / soft + 0.5, 0, 1)
        rgb = reg[..., :3]
        rgb[:] = rgb * (1 - wgt[..., None]) + q["nham"] * wgt[..., None]
        return
    top = vu - 4.5 * min(1.0, c * 4)                                       # phu ca vien long mi cu
    cover = np.clip((ve - v) / 1.2 + 0.5, 0, 1) * np.clip((v - top) / 1.5, 0, 1) * (pr > 0.02)
    rgb = reg[..., :3]
    rgb[:] = rgb * (1 - cover[..., None]) + q["tex"] * cover[..., None]
    if c < 0.98:                                                           # bong mi tren do xuong mat
        sh = np.clip(1 - (v - ve) / 3.0, 0, 1) * (v >= ve) * (v <= vl) * (pr > 0.02) * 0.35
        rgb *= (1 - sh[..., None])
    thick = 0.6 + 1.1 * np.sqrt(pr)
    lash = np.clip(1 - np.abs(v - ve - 0.3) / thick, 0, 1) ** 1.2 * (pr > 0.05) * min(1.0, c * 3) * 0.8
    rgb[:] = rgb * (1 - lash[..., None]) + q["mau_mi"] * lash[..., None]


def _mat_keo(q, reg, ve):
    """Chop kieu 'keo': dai long mi that (day Lb o mep mi tren) truot xuong theo mep mi ve; phan da mi moi lo ra
    phia tren dai long mi to bang mau nep mi ngay tren + van da; nhan cau ben duoi co bong mo cua mi."""
    import numpy as np
    import cv2
    v, vu, vl, pr, u, Lb = q["v"], q["vu"], q["vl"], q["pr"], q["u"], q["Lb"]
    th = math.radians(float(q["goc"]))
    ca, sa = math.cos(th), math.sin(th)
    x0, y0 = q["bbox"][0], q["bbox"][1]
    d = ve - vu
    a = vu - Lb                                                             # mep tren dai long mi (goc)
    vs = v - d                                                              # dai long mi dich xuong d
    Xs = (q["cx"] + u * ca - vs * sa - x0).astype(np.float32)
    Ys = (q["cy"] + u * sa + vs * ca - y0).astype(np.float32)
    lash = cv2.remap(q["sub"], Xs, Ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    on = np.clip((pr - 0.03) / 0.1, 0, 1)
    m_all = np.clip((ve - v) / 0.8 + 0.5, 0, 1) * np.clip((v - a) / 1.2 + 0.5, 0, 1) * on
    m_skin = np.clip((a + d - v) / 1.0 + 0.5, 0, 1)                          # 1 trong phan da mi moi lo
    content = q["tex"] * m_skin[..., None] + lash * (1 - m_skin[..., None])
    rgb = reg[..., :3]
    rgb[:] = rgb * (1 - m_all[..., None]) + content * m_all[..., None]
    sh = np.clip(1 - (v - ve) / 3.5, 0, 1) * np.clip((v - ve) / 0.8 + 0.5, 0, 1) * (v <= vl + 1) * on \
        * 0.3 * np.clip(d / 2.0, 0, 1) * np.clip((vl - ve) / 3.0, 0, 1)
    rgb *= (1 - sh[..., None])


def _tim_den(plate, R, sc, cfg):
    """Tu tim den / dom sang o nen (ngoai nhan vat) -> danh sach (bbox, mat na mem, bien do, tan so, pha)."""
    import numpy as np
    import cv2
    h, w = R.shape
    v = plate.max(axis=2) if plate.ndim == 3 else plate
    v = cv2.GaussianBlur(v.astype(np.float32), (0, 0), 2)
    out_mask = cv2.dilate(R, np.ones((25, 25), np.uint8)) == 0
    vals = v[out_mask]
    if vals.size < 1000:
        return []
    thr = max(float(cfg.get("nguong", 0)) or float(np.percentile(vals, 97.5)), 150.0)
    b = ((v >= thr) & out_mask).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(b, 8)
    rng = np.random.default_rng(int(cfg.get("seed", 11)))
    items = []
    order = np.argsort(-st[1:, cv2.CC_STAT_AREA]) + 1
    for i in order[: int(cfg.get("toi_da", 24))]:
        x, y, ww, hh, area = st[i]
        if area < 25 * sc * sc:
            continue
        pad = int(max(ww, hh) * 0.8 + 10)
        x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(w, x + ww + pad), min(h, y + hh + pad)
        m = (lab[y0:y1, x0:x1] == i).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), max(3.0, max(ww, hh) * 0.35))
        m /= max(float(m.max()), 1e-6)
        items.append(dict(bbox=(x0, y0, x1, y1), m=m, a=float(cfg.get("bien_do", 0.22)) * rng.uniform(0.6, 1.2),
                          f=int(rng.integers(1, 4)), ph=float(rng.uniform(0, 6.28))))
    return items


def _nhieu_vong(hh, ww, seed, sigma):
    """Nhieu mem lap vong (wrap) do phan giai thap, 0..1."""
    import numpy as np
    import cv2
    rng = np.random.default_rng(seed)
    a = rng.random((hh, ww)).astype(np.float32)
    big = np.tile(a, (3, 3))
    big = cv2.GaussianBlur(big, (0, 0), sigma)
    a = big[hh:2 * hh, ww:2 * ww]
    a = (a - a.min()) / max(float(a.max() - a.min()), 1e-6)
    return a


def tao_vong_lap(img, out_mp4, giay=12, fps=30, muc=1.0, loai="anh_that", hat=1.0, quang=0.07,
                 mau_hat=(255, 248, 236), seed=7, crf=14, preset="veryfast", thu_muc_mo_hinh=None,
                 mat_na=None, xem_truoc=None, w=1920, h=1080, lop_nen=None, lop_truoc=None,
                 bo_phan=None, den=None, khoi=None, zoom=0.010, troi=2.0, hat_cfg=None, chi_khung=None,
                 nhan_vat_them=None, nhan_vat_bot=None, nen_troi=1.0, anh_phu=None):
    """img: PIL RGB (da cat dung khung). Ghi out_mp4 (H.264, lap lien mach). Tra ve dict thong tin.
    muc: do manh chuyen dong toan than (0.5 rat nhe .. 2 manh). hat: mat do bui sang (0 = tat). quang: quang sau lung.
    mat_na: anh mat na co san (trang = nhan vat) thay cho mo hinh. xem_truoc: luu anh mat na + khung dau de kiem tra.
    lop_nen(u): lop trang tri SAU nhan vat -> (mau da nhan alpha HxWx3 0..255, alpha HxWx1 0..1); u = 0..1 trong chu ky.
    lop_truoc(u): lop anh sang TRUOC nhan vat -> mau HxWx3 cong them (che do "add"), hoac None.
    bo_phan: danh sach bo phan (xem MAC_DINH_PHAN). den: {"tu_dong": true, "bien_do": 0.22} - den nen nhap nhay.
    khoi: {"manh": 0.10, "mau": [r,g,b], "toc_do": [vx, vy]} - suong khoi troi. zoom: bien do may quay tho (0.01 = 1%; 0 = may quay dung yen).
    nen_troi: 0 = nen khong troi (nguoi / vat phia sau dung yen).
    troi: may quay troi (px). hat_cfg: {"so", "mau", "co": [min,max], "toc_do": [min,max], "sau": 0.4, "lon": 6}.
    chi_khung: danh sach giay -> chi tra ve cac khung do (kiem tra nhanh), khong ghi video.
    anh_phu: anh sua tu CHINH anh goc (tu can khop, chinh mau): {"nen_sach": nen da xoa nhan vat,
      "khong_lop": anh da xoa cac vat tach lop (tay + mic...) -> phan that phia sau, "mat_nham": anh nham mat}.
      Co anh phu thi khong phai va doan -> cho bien do lon hon."""
    import numpy as np
    import cv2
    from PIL import Image
    img = img.convert("RGB")
    if img.size != (w, h):
        img = img.resize((w, h), Image.LANCZOS)
    arr = np.asarray(img).copy()
    sc = h / 1080.0
    L = float(giay)
    if mat_na is not None:
        alpha = np.asarray(Image.open(mat_na).convert("L").resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    elif muc > 0 or bo_phan:
        try:
            alpha = tach_nhan_vat(img, loai, thu_muc_mo_hinh)
        except Exception as e:                    # khong co mo hinh / onnxruntime -> chi nen + bui
            print(f"Khong tach duoc nhan vat ({e}) -> chi chuyen dong nen.", flush=True)
            alpha = np.zeros((h, w), np.float32)
    else:
        alpha = np.zeros((h, w), np.float32)
    for poly in nhan_vat_them or []:              # sua mat na: vung chac chan la nhan vat (vd than dan bi mo hinh bo sot)
        alpha = np.maximum(alpha, _poly_mask(np.asarray(poly, np.float32) * sc, h, w).astype(np.float32))
    for poly in nhan_vat_bot or []:               # ... hoac chac chan la nen
        alpha = np.minimum(alpha, 1 - _poly_mask(np.asarray(poly, np.float32) * sc, h, w).astype(np.float32))
    R, a_s = vung_nhan_vat(alpha, sc)
    hard = R > 0
    co_nv = hard.sum() > 0.01 * w * h
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    info = {"nhan_vat": bool(co_nv), "giay": giay, "muc": muc}
    parts = [_chuan_bi_phan(dict(p), h, w, L, sc) for p in (bo_phan or []) if p.get("loai") != "mat"]
    info["bo_phan"] = [p.get("ten") or p["loai"] for p in parts] + [p.get("ten") or "mat" for p in (bo_phan or [])
                                                                    if p.get("loai") == "mat"]
    p_nv = [q for q in parts if q["loai"] in ("toc", "vai", "xoay", "tho") and q["lop"] != "nen" and not q.get("tach_lop")]
    p_tach = [q for q in parts if q["loai"] in ("toc", "vai", "xoay", "tho") and q["lop"] != "nen" and q.get("tach_lop")]
    p_nen = [q for q in parts if q["loai"] in ("toc", "vai", "xoay", "tho") and q["lop"] == "nen"]
    p_mat = [_chuan_bi_mat(dict(p), sc, L) for p in (bo_phan or []) if p.get("loai") == "mat"]
    f_nang = f_lac = att = None
    anh_phu = {k_: v_ for k_, v_ in (anh_phu or {}).items() if v_ is not None}
    info["anh_phu"] = {}
    if co_nv:
        R_plate = R.copy()
        for q in p_tach:
            if q.get("dung_yen") or q.get("ngoai_nhan_vat") or q.get("anh_lop"):
                x0, y0, x1, y1 = q["bbox"]
                h_q = cv2.GaussianBlur(cv2.dilate((q["cung"] > 0.2).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2.0)
                R_plate[y0:y1, x0:x1] = np.maximum(R_plate[y0:y1, x0:x1], h_q)
        if anh_phu.get("nen_sach") is not None:      # nen that phia sau nhan vat + cac lop ngoai nhan vat
            che = (cv2.dilate((R_plate > 0.2).astype(np.uint8), np.ones((31, 31), np.uint8)) == 0).astype(np.uint8) * 255
            Bn, n_in = _can_khop(arr, _doc_anh(anh_phu["nen_sach"]), che)
            Bn = _khop_mau(arr, Bn, che > 0, 60 * sc)
            f_ = R_plate.astype(np.float32)[..., None]
            plate = arr.astype(np.float32) * (1 - f_) + Bn * f_
            info["anh_phu"]["nen_sach"] = n_in
        else:
            plate = _va_nen(arr, R)
        rows = np.where(hard.any(1))[0]
        cols = np.where(hard.any(0))[0]
        y_top, y_bot, x_l, x_r = int(rows[0]), int(rows[-1]), int(cols[0]), int(cols[-1])
        cham = {"tren": y_top <= 2, "duoi": y_bot >= h - 3, "trai": x_l <= 2, "phai": x_r >= w - 3}
        info["cham_mep"] = [k for k, v in cham.items() if v]
        y_neo = float(h) if cham["duoi"] else float(y_bot)
        span = max(40.0, y_neo - y_top)
        v = np.clip((y_neo - ys) / span, 0, 1)          # 1 o dinh nhan vat, 0 o chan
        att = np.ones((h, w), np.float32)               # giu yen phan cham mep trai / phai / tren
        Ra = 150 * sc
        if cham["trai"]:
            att *= _smooth(xs / Ra)
        if cham["phai"]:
            att *= _smooth((w - 1 - xs) / Ra)
        if cham["tren"]:
            att *= _smooth(ys / Ra)
        f_nang = ((v ** 0.9) * att).astype(np.float32)
        f_lac = ((v ** 1.6) * att).astype(np.float32)
        hu8 = hard.astype(np.uint8)
        din = cv2.distanceTransform(hu8, cv2.DIST_L2, 5)
        dout = cv2.distanceTransform(1 - hu8, cv2.DIST_L2, 5)
        sd = din - dout
        Rv = 38 * sc
        w_e = np.clip(1 - np.abs(sd) / Rv, 0, 1) ** 1.4
        w_e *= (0.4 + 0.6 * v) * att * _smooth((y_neo - ys) / (110 * sc))
        lam1, lam2, lam3 = 260 * sc, 330 * sc, 120 * sc
        k1, k2, k3 = 2 * np.pi / lam1, 2 * np.pi / lam2, 2 * np.pi / lam3
        ph1 = k1 * ys + 0.35 * k1 * xs
        ph2 = k2 * xs + 0.25 * k2 * ys
        ph3 = k3 * ys - 0.5 * k3 * xs
        F = {"x1s": w_e * np.sin(ph1), "x1c": w_e * np.cos(ph1), "y2s": w_e * np.sin(ph2),
             "y2c": w_e * np.cos(ph2), "x3s": w_e * np.sin(ph3), "x3c": w_e * np.cos(ph3)}
        F = {k: v_.astype(np.float32) for k, v_ in F.items()}
        del ph1, ph2, ph3, sd, din, dout
        base_rgb = arr.astype(np.float32)
        base_a = a_s.copy()
        K = aK = None
        if p_tach and anh_phu.get("khong_lop") is not None:   # phan that sau tay / mic (anh da xoa chung)
            K, n_in = _can_khop(arr, _doc_anh(anh_phu["khong_lop"]))
            try:
                aK = vung_nhan_vat(tach_nhan_vat(Image.fromarray(K), loai, thu_muc_mo_hinh), sc)[1]
            except Exception:
                aK = a_s
            info["anh_phu"]["khong_lop"] = n_in
        # bo phan tach lop: cat ra lop rieng (hoac dung anh_lop RGBA), cho trong o lop nhan vat lay tu anh phu
        for q in p_tach:
            x0, y0, x1, y1 = q["bbox"]
            if q.get("_lop_rgb") is not None:
                l_rgb = q.pop("_lop_rgb")
                l_a = q.pop("_lop_a")
                mask_km = l_a > 0.5
                if mask_km.sum() >= 30:
                    l_rgb_f = _khop_mau(arr[y0:y1, x0:x1], l_rgb, mask_km, 40 * sc)
                else:
                    l_rgb_f = l_rgb.astype(np.float32)
                q["rgba"] = np.dstack([l_rgb_f * l_a[..., None], l_a * 255.0]).astype(np.float32)
            else:
                cut = cv2.GaussianBlur(q["cung"], (0, 0), 1.2)
                if not q.get("dung_yen") and not q.get("ngoai_nhan_vat"):
                    cut = cut * a_s[y0:y1, x0:x1]
                q["rgba"] = np.dstack([arr[y0:y1, x0:x1].astype(np.float32) * cut[..., None], cut * 255]).astype(np.float32)
            if K is not None:
                hole = cv2.dilate((q["cung"] > 0.5).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
                hole = cv2.GaussianBlur(hole, (0, 0), 1.5)
                ring = (cv2.dilate((hole > 0.01).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & (hole < 0.01) \
                    & (a_s[y0:y1, x0:x1] > 0.5) & (aK[y0:y1, x0:x1] > 0.5)
                fill = _khop_mau(arr[y0:y1, x0:x1], K[y0:y1, x0:x1], ring, 25 * sc)
                hf = hole[..., None]
                base_rgb[y0:y1, x0:x1] = base_rgb[y0:y1, x0:x1] * (1 - hf) + fill * hf
                base_a[y0:y1, x0:x1] = base_a[y0:y1, x0:x1] * (1 - hole) + aK[y0:y1, x0:x1] * hole
                continue
            hole = (cv2.dilate((q["cung"] > 0.5).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) \
                & (a_s[y0:y1, x0:x1] > 0.5)
            if hole.any():
                fill = cv2.inpaint(arr[y0:y1, x0:x1].copy(), hole.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)
                fill = cv2.GaussianBlur(fill, (0, 0), 3)
                hf = hole.astype(np.float32)[..., None]
                base_rgb[y0:y1, x0:x1] = base_rgb[y0:y1, x0:x1] * (1 - hf) + fill.astype(np.float32) * hf
        if p_mat and anh_phu.get("mat_nham") is not None:
            Mn, n_in = _can_khop(arr, _doc_anh(anh_phu["mat_nham"]))
            info["anh_phu"]["mat_nham"] = n_in
            for q in p_mat:
                q["kieu"], q["_nham"] = "anh", Mn
        for q in p_mat:
            _mat_chuan_bi_ve(q, arr)
        a3 = base_a[..., None]
        subj = np.dstack([base_rgb * a3, base_a * 255]).astype(np.float32)     # tien nhan alpha
        g = cv2.GaussianBlur(a_s, (0, 0), 55 * sc)
        g = (g / max(float(g.max()), 1e-6)).astype(np.float32)
        cy, cx = (y_top + y_neo) / 2, (x_l + x_r) / 2
    else:
        plate = arr.astype(np.float32)
        cy, cx = h / 2, w / 2
    has_nen_sach = bool(anh_phu.get("nen_sach"))
    for q in p_tach:                                   # vat dung yen / ngoai nhan vat / anh_lop: xoa khoi nen neu chua co nen_sach
        if has_nen_sach or not (q.get("dung_yen") or q.get("ngoai_nhan_vat") or q.get("anh_lop")):
            continue
        x0, y0, x1, y1 = q["bbox"]
        hole = cv2.dilate((q["cung"] > 0.5).astype(np.uint8), np.ones((7, 7), np.uint8))
        if hole.any():
            sub_ = np.clip(plate[y0:y1, x0:x1], 0, 255).astype(np.uint8)
            fill = cv2.inpaint(sub_, hole * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
            hf = hole.astype(np.float32)[..., None]
            plate[y0:y1, x0:x1] = plate[y0:y1, x0:x1] * (1 - hf) + fill * hf
    p_tach.sort(key=lambda q: int(q.get("thu_tu", 100 if q.get("dung_yen") else 0)))  # sap xep theo thu_tu (z-order)
    plate_u8 = np.clip(plate, 0, 255).astype(np.uint8)
    lights = _tim_den(plate_u8, R, sc, den) if (den and den.get("tu_dong", True)) else []
    info["den"] = len(lights)
    # suong khoi lap vong (tron 2 ban lech nhau 1 chu ky -> lien mach)
    haze = None
    if khoi:
        hh_, ww_ = h // 4, w // 4
        N1 = _nhieu_vong(hh_, ww_, 21, 18)
        N2 = _nhieu_vong(hh_, ww_, 37, 10)
        vx, vy = khoi.get("toc_do", [30, -8])
        haze = dict(N1=N1, N2=N2, L=L, v=(vx * sc / 4, vy * sc / 4), manh=float(khoi.get("manh", 0.10)),
                    mau=np.array(khoi.get("mau", [200, 210, 255]), np.float32),
                    truoc=float(khoi.get("truoc", 0.3)))
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        haze["vung"] = (np.clip(1.15 - yy * float(khoi.get("doc", 0.8)), 0, 1)).astype(np.float32)
    # bui sang bay len (vong doi = 1 chu ky hoac 1/2 chu ky -> lap lien mach); 1 phan nam SAU nhan vat
    hc = dict(hat_cfg or {})
    rng = np.random.default_rng(seed)
    hats = []
    n_hat = int(round(float(hc.get("so", 34)) * float(hat) * (w / 1920)))
    co = hc.get("co", [1.2, 4.2])
    vv = hc.get("toc_do", [18, 46])
    for _ in range(n_hat):
        life = L / int(rng.integers(1, 3))
        r = float(rng.uniform(*co)) * sc
        hats.append(dict(x0=rng.uniform(0, w), y0=rng.uniform(h * 0.25, h * 1.05), life=life,
                         ph=rng.uniform(0, 1), v=rng.uniform(*vv) * sc, amp=rng.uniform(8, 30) * sc,
                         m=int(rng.integers(1, 3)), a=rng.uniform(0.25, 0.75), spr=_sprite(r),
                         sau=bool(rng.random() < float(hc.get("sau", 0.0)))))
    for _ in range(int(round(float(hc.get("lon", 6)) * float(hat)))):        # vai dom sang mo to
        r = float(rng.uniform(9, 20)) * sc
        hats.append(dict(x0=rng.uniform(0, w), y0=rng.uniform(h * 0.3, h), life=L, ph=rng.uniform(0, 1),
                         v=rng.uniform(8, 18) * sc, amp=rng.uniform(10, 25) * sc, m=1,
                         a=rng.uniform(0.06, 0.13), spr=_sprite(r), sau=True))
    col = np.array(hc.get("mau", mau_hat), np.float32)
    tau = 2 * np.pi

    def ve_hat(frame, fi, sau):
        for p in hats:
            if p["sau"] != sau:
                continue
            age = ((fi / fps) / p["life"] + p["ph"]) % 1.0
            al = p["a"] * math.sin(math.pi * age) ** 1.5
            if al < 0.02:
                continue
            y = p["y0"] - p["v"] * age * p["life"]
            x = p["x0"] + p["amp"] * math.sin(tau * p["m"] * age + p["ph"] * 6.28)
            spr = p["spr"]
            s = spr.shape[0] // 2
            x0, y0 = int(x) - s, int(y) - s
            X0, Y0 = max(0, x0), max(0, y0)
            X1, Y1 = min(w, x0 + spr.shape[1]), min(h, y0 + spr.shape[0])
            if X1 <= X0 or Y1 <= Y0:
                continue
            k = spr[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * al
            reg = frame[Y0:Y1, X0:X1]
            frame[Y0:Y1, X0:X1] = reg * (1 - k) + col * k

    N = int(round(L * fps))
    m = float(muc)
    A_bob, A_br, A_sw, A_fl = 7 * sc * m, 3.5 * sc * m, 5 * sc * m, 3.2 * sc * m
    lay = list(range(N)) if chi_khung is None else [int(round(t * fps)) % N for t in chi_khung]
    proc = tmp = None
    if chi_khung is None:
        out_mp4 = Path(out_mp4)
        tmp = out_mp4.with_name(out_mp4.stem + "_dang_tao.mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
               "-i", "-", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(tmp)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    first = None
    ra_khung = []
    try:
        for fi in lay:
            u = fi / N
            t = fi / fps
            # ---- nen: den nhap nhay, bo phan o nen (nguoi choi dan, tia den), troi nguoc chieu (parallax)
            src = plate_u8
            if lights or p_nen:
                pf = plate.astype(np.float32) if p_nen or lights else None
                for it in lights:
                    x0, y0, x1, y1 = it["bbox"]
                    gk = 1 + it["a"] * math.sin(tau * it["f"] * u + it["ph"]) * it["m"]
                    pf[y0:y1, x0:x1] *= gk[..., None]
                if p_nen:
                    dxn = np.zeros((h, w), np.float32)
                    dyn = np.zeros((h, w), np.float32)
                    for q in p_nen:
                        x0, y0, x1, y1 = q["bbox"]
                        d_ = _dich_phan(q, t)
                        dxn[y0:y1, x0:x1] += d_[0]
                        dyn[y0:y1, x0:x1] += d_[1]
                        if q.get("sang"):
                            gk = 1 + float(q["sang"]) * math.sin(q["omega"] * t + q["pha"] + 1.0) * q["w"]
                            pf[y0:y1, x0:x1] *= gk[..., None]
                    pf = cv2.remap(pf, xs - dxn, ys - dyn, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                src = np.clip(pf, 0, 255).astype(np.uint8)
            kn = float(nen_troi)                          # 0 = nen dung yen hoan toan
            s_bg = 1.0 + 0.004 * m * kn * (0.5 - 0.5 * math.cos(tau * u))
            tx = -3 * sc * m * kn * math.sin(tau * u + 0.5)
            ty = 1.5 * sc * m * kn * math.sin(tau * 2 * u + 0.3)
            M = np.float32([[s_bg, 0, (1 - s_bg) * w / 2 + tx], [0, s_bg, (1 - s_bg) * h / 2 + ty]])
            bg = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            frame = bg.astype(np.float32)
            if haze is not None:
                hz = _khoi_khung(haze, u, w, h)
                frame = frame + (255 - frame) * (hz * haze["manh"])[..., None] * (haze["mau"] / 255.0)
            if lop_nen is not None:
                C, A = lop_nen(u)
                frame = frame * (1 - A) + C
            ve_hat(frame, fi, True)
            if co_nv:
                if quang > 0:          # quang sang sau lung, nhip nhe (che do "screen")
                    qv = quang * (1 + 0.35 * math.sin(tau * 2 * u + 0.8))
                    gl = (g * qv)[..., None] * 255
                    frame = 255 - (255 - frame) * (255 - gl) / 255
                dy = -(A_bob * math.sin(tau * 2 * u) + A_br * math.sin(tau * 3 * u + 1.1)) * f_nang
                dx = A_sw * math.sin(tau * u + 0.5) * f_lac
                c1, s1 = math.cos(tau * 3 * u), math.sin(tau * 3 * u)
                c2, s2 = math.cos(tau * 2 * u + 0.7), math.sin(tau * 2 * u + 0.7)
                c3, s3 = math.cos(tau * 4 * u + 1.9), math.sin(tau * 4 * u + 1.9)
                dx += A_fl * (c1 * F["x1s"] + s1 * F["x1c"]) + 0.45 * A_fl * (c3 * F["x3s"] + s3 * F["x3c"])
                dy += 0.4 * A_fl * (c2 * F["y2s"] + s2 * F["y2c"])
                dxg, dyg = dx.copy(), dy.copy()               # rieng phan toan than (cho lop tach)
                for q in p_nv:
                    x0, y0, x1, y1 = q["bbox"]
                    d_ = _dich_phan(q, t)
                    dx[y0:y1, x0:x1] += d_[0] * att[y0:y1, x0:x1]
                    dy[y0:y1, x0:x1] += d_[1] * att[y0:y1, x0:x1]
                src_s = subj
                mat_dong = [(q, _mat_dong(q, t)) for q in p_mat]
                mat_dong = [(q, c_) for q, c_ in mat_dong if c_ > 0.01]
                if mat_dong:                                   # chop mat: ve mi len anh nguon -> theo dau
                    src_s = subj.copy()
                    for q, c_ in mat_dong:
                        x0, y0, x1, y1 = q["bbox"]
                        _mat_ve(q, src_s[y0:y1, x0:x1], c_)
                sub = cv2.remap(src_s, xs - dx, ys - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                a = sub[..., 3:4] / 255.0
                frame = frame * (1 - a) + sub[..., :3]
                for q in p_tach:                               # lop rieng (tay + mic...) nam tren
                    x0, y0, x1, y1 = q["bbox"]
                    if q.get("dung_yen"):
                        ddx = ddy = None
                    else:
                        d_ = _dich_phan(q, t)
                        ddx = dxg[y0:y1, x0:x1] + d_[0]
                        ddy = dyg[y0:y1, x0:x1] + d_[1]
                    rg = q["rgba"]
                    if ddx is None:
                        lp = rg
                    else:
                        Xl = (q["X"] - x0 - ddx).astype(np.float32)
                        Yl = (q["Y"] - y0 - ddy).astype(np.float32)
                        lp = cv2.remap(rg, Xl, Yl, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                    al = lp[..., 3:4] / 255.0
                    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - al) + lp[..., :3]
            if haze is not None and haze["truoc"] > 0:
                frame = frame + (255 - frame) * (hz * haze["manh"] * haze["truoc"])[..., None] * (haze["mau"] / 255.0)
            if lop_truoc is not None:
                Cf = lop_truoc(u)
                if Cf is not None:
                    frame = frame + Cf
            ve_hat(frame, fi, False)
            # may quay "tho": phong 0..zoom quanh nhan vat + troi vai pixel
            z = 1 + float(zoom) * max(m, 0.4) * (0.5 - 0.5 * math.cos(tau * u))
            ddx_ = float(troi) * sc * math.sin(tau * u + 0.3)
            ddy_ = float(troi) * 0.7 * sc * math.sin(tau * u + 1.7)
            if z > 1.0005 or abs(ddx_) > 0.05:
                Z = np.float32([[z, 0, (1 - z) * cx + ddx_], [0, z, (1 - z) * cy + ddy_]])
                frame = cv2.warpAffine(frame, Z, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            out = np.clip(frame, 0, 255).astype(np.uint8)
            if first is None:
                first = out
            if proc is not None:
                proc.stdin.write(out.tobytes())
            else:
                ra_khung.append(out)
    finally:
        if proc is not None:
            proc.stdin.close()
            proc.wait()
    if chi_khung is not None:
        return ra_khung
    if proc.returncode != 0:
        raise SystemExit("ffmpeg loi khi tao clip chuyen dong")
    tmp.replace(out_mp4)
    if xem_truoc:
        xp = Path(xem_truoc)
        Image.fromarray(((a_s if co_nv else alpha) * 255).astype(np.uint8)).resize((w // 2, h // 2)).save(
            xp.with_name(xp.stem + "_mat_na.png"))
        Image.fromarray(first).resize((w // 2, h // 2)).save(xp, quality=88)
    info["file"] = str(out_mp4)
    return info


def _khoi_khung(hz, u, w, h):
    """Suong khoi tai pha u: tron 2 ban troi lech nhau dung 1 chu ky -> dau = cuoi."""
    import numpy as np
    import cv2
    vx, vy = hz["v"]
    hh_, ww_ = hz["N1"].shape
    L_ = 1.0

    def at(N, t):
        sx = int(round(vx * t * hz["L"])) % ww_
        sy = int(round(vy * t * hz["L"])) % hh_
        return np.roll(np.roll(N, sy, axis=0), sx, axis=1)
    a = (1 - u) * at(hz["N1"], u) + u * at(hz["N1"], u - L_)
    b = (1 - u) * at(hz["N2"], u * 1.0) + u * at(hz["N2"], u - L_)
    n = np.clip((0.65 * a + 0.35 * b - 0.35) / 0.65, 0, 1)
    up = cv2.resize(n.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    return up * hz["vung"]


def ve_khung_xuong(img, bo_phan, out_path):
    """Ve vung + diem ghim + tam xoay cua cac bo phan len anh (de kiem tra khoanh vung)."""
    from PIL import Image, ImageDraw
    im = img.convert("RGB").resize((1920, 1080)).copy()
    d = ImageDraw.Draw(im, "RGBA")
    mau = {"toc": (255, 200, 0), "vai": (0, 220, 255), "xoay": (255, 80, 200), "tho": (120, 255, 120),
           "nguoi_nen": (255, 140, 60), "tia_sang": (160, 160, 255)}
    for p in bo_phan or []:
        c = mau.get(p.get("loai"), (255, 255, 255))
        if p.get("loai") == "mat":
            cx, cy = map(float, p["tam"])
            r = float(p.get("nua_rong", 36))
            th = math.radians(float(p.get("goc", 0)))
            au, al = float(p.get("mi_tren", 15)), float(p.get("mi_duoi", 6))
            pts_u, pts_l = [], []
            for i in range(21):
                u = -r + 2 * r * i / 20
                pr = max(0.0, 1 - (u / r) ** 2) ** 0.5
                for v, lst in ((-au * pr, pts_u), (al * pr, pts_l)):
                    lst.append((cx + u * math.cos(th) - v * math.sin(th), cy + u * math.sin(th) + v * math.cos(th)))
            d.line(pts_u, fill=(0, 255, 0, 255), width=2)
            d.line(pts_l, fill=(255, 0, 255, 255), width=2)
            continue
        if p.get("vung") is not None:
            poly = [tuple(map(float, q)) for q in p["vung"]]
        elif p.get("anh_lop"):
            import numpy as np
            from PIL import Image
            la = np.asarray(Image.open(p["anh_lop"]).convert("RGBA").resize(im.size, Image.LANCZOS))[..., 3]
            ys_a, xs_a = np.where(la > 12)
            poly = ([(float(xs_a.min()), float(ys_a.min())), (float(xs_a.max()), float(ys_a.min())),
                     (float(xs_a.max()), float(ys_a.max())), (float(xs_a.min()), float(ys_a.max()))]
                    if len(xs_a) else [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        else:
            continue
        d.polygon(poly, outline=c + (255,), fill=c + (40,), width=3)
        if p.get("ghim"):
            g = p["ghim"] if isinstance(p["ghim"][0], (list, tuple)) else [p["ghim"]]
            d.line([tuple(map(float, q)) for q in g], fill=(255, 0, 0, 255), width=6)
        if p.get("tam"):
            x, y = p["tam"]
            d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(255, 0, 0, 255), width=4)
        if p.get("duong"):
            d.line([tuple(map(float, q)) for q in p["duong"]], fill=(255, 255, 255, 255), width=3)
        x0 = min(q[0] for q in poly)
        y0 = min(q[1] for q in poly)
        d.text((x0 + 4, y0 + 4), p.get("ten", p.get("loai", "")), fill=c + (255,))
    im.save(out_path, quality=88)
    return out_path
