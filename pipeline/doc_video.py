"""Documentary-style faceless video: real imagery + Ken Burns / b-roll motion, cards, captions, narration, score.
Usage: python pipeline/doc_video.py docs/<id>.json   (set "render": true in the json to produce the mp4)"""
import os, sys, json, math, pathlib, subprocess, shutil, bisect, textwrap
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import doc_assets as A
import doc_audio as AU

W, H, FPS = 1920, 1080, 30
F_MONT = str(ROOT / "assets/fonts/Montserrat.ttf")
F_LORA = str(ROOT / "assets/fonts/Lora.ttf")
AMBER = (255, 184, 64)
OFFLINE = bool(os.environ.get("DOC_OFFLINE"))


def font(path, size, var):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


# ----------------------------------------------------------------------------- overlays
def text_layer(lines, fnt, fill=(255, 255, 255), size_pad=40, shadow=True, spacing=1.15, align="left", stroke=0):
    """Return RGBA uint8 array with soft shadow."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    boxes = [d0.textbbox((0, 0), l, font=fnt) for l in lines]
    lh = int(fnt.size * spacing)
    w = max(b[2] for b in boxes) + 2 * size_pad
    h = lh * len(lines) + 2 * size_pad
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            x = size_pad if align == "left" else (w - (boxes[i][2])) // 2
            sd.text((x + 3, size_pad + i * lh + 4), l, font=fnt, fill=(0, 0, 0, 230))
        lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(7)))
    dd = ImageDraw.Draw(lay)
    for i, l in enumerate(lines):
        x = size_pad if align == "left" else (w - (boxes[i][2])) // 2
        dd.text((x, size_pad + i * lh), l, font=fnt, fill=fill + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return np.array(lay)


class Overlay:
    def __init__(self, t0, t1, rgba, x, y, fin=0.25, fout=0.25, slide=0, full=False, gain=1.0):
        self.t0, self.t1, self.rgba, self.x, self.y = t0, t1, rgba, x, y
        self.fin, self.fout, self.slide, self.gain = fin, fout, slide, gain
        self.h, self.w = rgba.shape[:2]
        self.premul = None

    def alpha(self, t):
        if t < self.t0 or t >= self.t1:
            return 0.0
        a = min(1.0, (t - self.t0) / max(self.fin, 1e-3), (self.t1 - t) / max(self.fout, 1e-3))
        a = a * a * (3 - 2 * a)
        return a * self.gain

    def blit(self, frame, t):
        a = self.alpha(t)
        if a <= 0:
            return
        y = self.y + int(self.slide * (1 - min(1.0, (t - self.t0) / max(self.fin, 1e-3))) ** 2) if self.slide else self.y
        x0, y0 = max(0, self.x), max(0, y)
        x1, y1 = min(W, self.x + self.w), min(H, y + self.h)
        if x1 <= x0 or y1 <= y0:
            return
        sub = self.rgba[y0 - y:y1 - y, x0 - self.x:x1 - self.x]
        al = (sub[:, :, 3:4].astype(np.float32) / 255.0) * a
        reg = frame[y0:y1, x0:x1].astype(np.float32)
        frame[y0:y1, x0:x1] = (reg * (1 - al) + sub[:, :, 2::-1].astype(np.float32) * al).astype(np.uint8)


def full_overlay(arr_rgba, t0, t1, fin=0.5, fout=0.5, gain=1.0):
    return Overlay(t0, t1, arr_rgba, 0, 0, fin, fout, gain=gain)


def left_gradient(alpha_max=0.72):
    x = np.linspace(1, 0, W) ** 1.3
    a = (x * alpha_max * 255).astype(np.uint8)[None, :].repeat(H, 0)
    arr = np.zeros((H, W, 4), np.uint8); arr[:, :, 3] = a
    return arr


def flat_dark(alpha=0.62):
    arr = np.zeros((H, W, 4), np.uint8); arr[:, :, 3] = int(alpha * 255)
    return arr


def chapter_overlays(t0, n, title, dur):
    f1 = font(F_MONT, 30, "Bold"); f2 = font(F_LORA, 118, "Bold")
    ov = [full_overlay(left_gradient(0.78), t0, t0 + dur, 0.6, 0.6)]
    lab = text_layer([" ".join("CHAPTER " + str(n))], f1, AMBER, 6, shadow=False)
    ov.append(Overlay(t0 + 0.25, t0 + dur - 0.1, lab, 150, 400, 0.6, 0.5, slide=26))
    lines = textwrap.wrap(title, 22)
    tl = text_layer(lines, f2, (255, 255, 255), 10)
    ov.append(Overlay(t0 + 0.4, t0 + dur - 0.15, tl, 140, 450, 0.8, 0.5, slide=34))
    bar = np.zeros((6, 220, 4), np.uint8); bar[:, :] = AMBER + (255,)
    ov.append(Overlay(t0 + 0.35, t0 + dur - 0.15, bar, 156, 440, 0.7, 0.5))
    return ov


def stat_overlay(t0, dur, big, small):
    fb = font(F_LORA, 150, "Bold"); fs = font(F_MONT, 38, "SemiBold")
    a = text_layer([big], fb, AMBER, 20); b = text_layer(textwrap.wrap(small, 34), fs, (255, 255, 255), 14)
    hh = a.shape[0] + b.shape[0] + 40; ww = max(a.shape[1], b.shape[1]) + 90
    panel = np.zeros((hh, ww, 4), np.uint8); panel[:, :] = (8, 10, 16, 150)
    panel[:, :6] = AMBER + (255,)
    # paste text
    def paste(dst, src, x, y):
        h, w = src.shape[:2]
        al = src[:, :, 3:4].astype(np.float32) / 255
        dst[y:y + h, x:x + w, :3] = (dst[y:y + h, x:x + w, :3] * (1 - al) + src[:, :, :3] * al).astype(np.uint8)
        dst[y:y + h, x:x + w, 3] = np.maximum(dst[y:y + h, x:x + w, 3], src[:, :, 3])
    paste(panel, a, 50, 10); paste(panel, b, 50, a.shape[0] + 8)
    return Overlay(t0, t0 + dur, panel, 150, 300, 0.5, 0.45, slide=40)


def tag_overlay(t0, dur, text):
    f = font(F_MONT, 30, "SemiBold")
    lay = text_layer([text.upper()], f, (255, 255, 255), 12, spacing=1.0)
    bar = np.zeros((lay.shape[0] - 10, 5, 4), np.uint8); bar[:, :] = AMBER + (255,)
    out = np.zeros((lay.shape[0], lay.shape[1] + 14, 4), np.uint8)
    out[5:5 + bar.shape[0], :5] = bar; out[:, 14:] = lay
    return Overlay(t0, t0 + dur, out, 90, H - 285, 0.4, 0.4, slide=14)


def chip_overlay(t0, dur, text):
    f = font(F_MONT, 22, "Medium")
    lay = text_layer([text], f, (225, 225, 225), 10, spacing=1.0)
    return Overlay(t0, t0 + dur, lay, 70, 36, 0.4, 0.4, gain=0.9)


def brand_overlay(total):
    f = font(F_MONT, 24, "Bold")
    lay = text_layer(["B R I E F W O L F"], f, (255, 255, 255), 10, spacing=1.0)
    return Overlay(0, total, lay, W - lay.shape[1] - 50, 30, 1.5, 1.5, gain=0.45)


def end_card(t0, dur, title, lines):
    ov = [full_overlay(flat_dark(0.74), t0, t0 + dur, 0.8, 0.6)]
    ft = font(F_LORA, 84, "Bold"); fl = font(F_MONT, 34, "Medium")
    a = text_layer([title], ft, AMBER, 10, align="left")
    ov.append(Overlay(t0 + 0.5, t0 + dur, a, 190, 190, 0.8, 0.6, slide=24))
    b = text_layer(lines, fl, (240, 240, 240), 10, spacing=1.45)
    ov.append(Overlay(t0 + 0.9, t0 + dur, b, 190, 330, 0.9, 0.6, slide=24))
    return ov


STOP = {"a","an","the","of","in","on","to","and","or","but","for","with","at","by","as","is","was","it","its","that","from","his","her","their","into","than","not"}


def caption_overlays(words, t_off, size=52):
    f = font(F_MONT, size, "SemiBold")
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        txt = " ".join(x[2] for x in cur)
        end = txt[-1] in ".?!;:" or (txt[-1] == "," and len(cur) >= 3)
        if (len(txt) >= 30 or len(cur) >= 7 or (end and len(cur) >= 2)) and (cur[-1][2].lower().strip(",.;:") not in STOP or len(cur) >= 9):
            chunks.append(cur); cur = []
    if cur:
        if chunks and len(cur) == 1:
            chunks[-1] += cur
        else:
            chunks.append(cur)
    ovs = []
    for i, ch in enumerate(chunks):
        t0 = t_off + ch[0][0]
        t1 = t_off + (chunks[i + 1][0][0] if i + 1 < len(chunks) and chunks[i + 1][0][0] - ch[-1][1] < 0.45 else ch[-1][1] + 0.18)
        txt = " ".join(x[2] for x in ch)
        lay = text_layer([txt], f, (255, 255, 255), 24, align="center", stroke=0)
        ovs.append(Overlay(t0, max(t1, t0 + 0.4), lay, (W - lay.shape[1]) // 2, H - 205, 0.12, 0.1))
    return ovs


# ----------------------------------------------------------------------------- sources
def view_matrix(iw, ih, cx, cy, s):
    return np.array([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]], np.float32)  # src->dst


def smooth(p):
    return p * p * (3 - 2 * p) * 0.55 + p * 0.45


class Still:
    def __init__(self, path, idx, tone=None):
        im = cv2.imread(path, cv2.IMREAD_COLOR)
        if tone == "sepia":
            g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
            g = np.clip((g - 0.04) * 1.15, 0, 1)
            im = np.stack([g * 0.62 + 0.10, g * 0.80 + 0.07, g * 0.98 + 0.03], -1)  # BGR
            im = (np.clip(im, 0, 1) * 255).astype(np.uint8)
        h, w = im.shape[:2]
        if max(h, w) > 2800:
            k = 2800 / max(h, w); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
        if w / h < 1.45:  # portrait / squarish: frame it on a blurred, darkened copy of itself
            im = self.framed(im); h, w = im.shape[:2]; idx = 0 if idx % 2 == 0 else 2
        self.im, self.w, self.h = im, w, h
        self.s0 = max(W / w, H / h)
        self.kind = idx % 4
        if getattr(self, 'is_framed', False): pass
        tall = (h * self.s0) / H > 1.5
        wide = (w * self.s0) / W > 1.5
        rng = np.random.default_rng(idx * 7 + 1)
        if tall:
            self.kind = 10
        elif wide:
            self.kind = 11
        self.sign = 1 if idx % 2 == 0 else -1
        self.ox, self.oy = rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1)

    @staticmethod
    def framed(im):
        h, w = im.shape[:2]
        s = max(W / w, H / h)
        bg = cv2.resize(im, (int(w * s) + 2, int(h * s) + 2), interpolation=cv2.INTER_AREA)
        y0, x0 = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
        bg = bg[y0:y0 + H, x0:x0 + W]
        bg = cv2.GaussianBlur(bg, (0, 0), 38); bg = (bg * 0.38).astype(np.uint8)
        fh = int(H * 0.86); fw = int(w * fh / h)
        if fw > W * 0.8:
            fw = int(W * 0.8); fh = int(h * fw / w)
        fg = cv2.resize(im, (fw, fh), interpolation=cv2.INTER_AREA)
        x, y = (W - fw) // 2, (H - fh) // 2
        sh = np.zeros((H, W), np.float32); sh[y:y + fh, x:x + fw] = 1; sh = cv2.GaussianBlur(sh, (0, 0), 22)
        bg = (bg * (1 - 0.55 * sh[:, :, None])).astype(np.uint8)
        bg[y:y + fh, x:x + fw] = fg
        return bg

    def frame(self, lt, dur):
        p = smooth(min(1.0, max(0.0, lt / max(dur, 0.1))))
        k = self.kind
        if k == 0:
            z0, z1, fx0, fy0, fx1, fy1 = 1.00, 1.14, 0.5 + self.ox, 0.5 + self.oy, 0.5 + self.ox * 0.4, 0.5 + self.oy * 0.4
        elif k == 1:
            z0 = z1 = 1.10; fx0, fx1 = (0.15, 0.85) if self.sign > 0 else (0.85, 0.15); fy0 = fy1 = 0.5 + self.oy
        elif k == 2:
            z0, z1, fx0, fy0, fx1, fy1 = 1.15, 1.01, 0.5 + self.ox * 0.5, 0.5, 0.5, 0.5
        elif k == 3:
            z0, z1 = 1.04, 1.13; fx0, fx1 = (0.35, 0.65) if self.sign > 0 else (0.65, 0.35); fy0, fy1 = 0.6, 0.4
        elif k == 10:  # tall: pan down (or up) along the picture
            z0 = z1 = 1.0; fx0 = fx1 = 0.5; fy0, fy1 = (0.0, 1.0) if self.sign > 0 else (1.0, 0.0)
        else:  # wide: pan across
            z0 = z1 = 1.0; fy0 = fy1 = 0.5; fx0, fx1 = (0.0, 1.0) if self.sign > 0 else (1.0, 0.0)
        z = z0 + (z1 - z0) * p
        s = self.s0 * z
        hw, hh = W / (2 * s), H / (2 * s)
        fx = fx0 + (fx1 - fx0) * p; fy = fy0 + (fy1 - fy0) * p
        # fx,fy in 0..1 mean "position within the free range" for pans; for centered kinds they are relative to image center
        if k in (10, 11):
            cx = hw + fx * max(0, self.w - 2 * hw); cy = hh + fy * max(0, self.h - 2 * hh)
            if k == 10:
                cy = hh + (0.08 + 0.84 * fy) * max(0, self.h - 2 * hh)
            else:
                cx = hw + (0.08 + 0.84 * fx) * max(0, self.w - 2 * hw)
        else:
            cx, cy = fx * self.w, fy * self.h
        cx = min(max(cx, hw), self.w - hw); cy = min(max(cy, hh), self.h - hh)
        M = view_matrix(self.w, self.h, cx, cy, s)
        return cv2.warpAffine(self.im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class Clip:
    def __init__(self, path, idx):
        self.cap = cv2.VideoCapture(path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        self.w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)); self.h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.pos = 0; self.last = None; self.s0 = max(W / self.w, H / self.h)

    def frame(self, lt, dur):
        idx = int(lt * self.fps) % self.n
        if idx < self.pos - 1 or self.last is None and idx > 0:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx); self.pos = idx
        while self.pos <= idx:
            ok, fr = self.cap.read()
            if not ok:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0); self.pos = 0
                ok, fr = self.cap.read()
                if not ok:
                    break
            self.last = fr; self.pos += 1
        z = 1.0 + 0.05 * min(1.0, lt / max(dur, 0.1))
        M = view_matrix(self.w, self.h, self.w / 2, self.h / 2, self.s0 * z)
        return cv2.warpAffine(self.last, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def close(self):
        self.cap.release()


def placeholder_still(path, idx):
    rng = np.random.default_rng(idx)
    base = np.zeros((1400, 2400, 3), np.uint8)
    c1, c2 = rng.integers(30, 200, 3), rng.integers(30, 200, 3)
    t = np.linspace(0, 1, 2400)[None, :, None]
    base[:] = (c1 * (1 - t) + c2 * t).astype(np.uint8)
    for _ in range(40):
        cv2.circle(base, (int(rng.integers(0, 2400)), int(rng.integers(0, 1400))), int(rng.integers(30, 200)), tuple(int(x) for x in rng.integers(0, 255, 3)), -1)
    cv2.putText(base, f"TEST {idx}", (300, 800), cv2.FONT_HERSHEY_SIMPLEX, 12, (255, 255, 255), 14)
    cv2.imwrite(path, base)


# ----------------------------------------------------------------------------- main build
def sec(t):
    t = int(round(t)); return f"{t // 60}:{t % 60:02d}"


def main(doc_path):
    doc = json.loads(pathlib.Path(doc_path).read_text())
    did = doc["id"]; out = pathlib.Path("out"); out.mkdir(exist_ok=True)
    work = pathlib.Path("work") / did; work.mkdir(parents=True, exist_ok=True)
    shots = doc["shots"]
    units = []  # visual units: each shot's main visual plus its optional "cuts"
    for si, sh in enumerate(shots):
        units.append({"si": si, "cut": False, "at": None, "shot": sh})
        for c in sh.get("cuts", []):
            units.append({"si": si, "cut": True, "at": c.get("at"), "on": c.get("on"), "xf": c.get("xf", 0.3),
                          "shot": {"v": c["v"], "alt": c.get("alt", []), "say": "(cut) " + sh["say"]}})
    ushots = [u["shot"] for u in units]
    print(f"== {did}: {len(shots)} shots, {len(units)} visuals")

    # 1. assets
    assets, seen_all = [], []
    for i, sh in enumerate(ushots):
        if OFFLINE:
            p = str(work / f"ph{i}.jpg"); placeholder_still(p, i)
            assets.append({"kind": "still", "path": p, "src": "placeholder", "title": "test", "license": "", "artist": ""}); seen_all.append([]); continue
        c, seen = A.resolve_shot(i, sh)
        seen_all.append(seen)
        print(f"#{i}: {'OK ' + c['src'] + ' ' + c['title'][:60] if c else 'NONE'}   ({sum(len(s[1]) for s in seen)} candidates)")
        assets.append(c)
    # fallback to a previous asset when nothing was found
    last_ok = None
    for i, a in enumerate(assets):
        if a: last_ok = a
        elif last_ok: assets[i] = dict(last_ok, reused=True)
    for i, a in enumerate(assets):
        if not a:
            nxt = next((x for x in assets if x), None); assets[i] = dict(nxt, reused=True) if nxt else None
    if not OFFLINE:
        try:
            sheets = A.contact_sheets(did, ushots, seen_all, out, [(a or {}).get("spec") for a in assets])
            print("sheets:", sheets)
        except Exception as e:
            print("contact sheet failed", e)
    manifest = [{"i": i, **{k: v for k, v in (a or {}).items() if k in ("src", "title", "license", "artist", "page", "reused", "kind")}} for i, a in enumerate(assets)]
    (out / f"{did}_assets.json").write_text(json.dumps(manifest, indent=1))
    for ti, th in enumerate(doc.get("thumbs", [])):
        try:
            make_thumb2(assets, th, out / f"{did}_thumb{ti + 1}.png")
        except Exception as e:
            print("thumb failed", ti, repr(e))
    if not doc.get("render"):
        print("render=false -> assets only"); return
    if any(a is None for a in assets):
        print("missing assets; abort render"); sys.exit(1)

    # 2. narration + timeline
    vo = AU.narrate(shots, doc.get("voice", "en-US-AndrewMultilingualNeural"), doc.get("rate", "-3%"), work) if not os.environ.get("DOC_SILENT") else \
        [(np.zeros(int(len(s["say"].split()) * 0.38 * AU.SR), np.float32), [[j * 0.38, (j + 1) * 0.38, w] for j, w in enumerate(s["say"].split())]) for s in shots]
    starts, durs, leads = [], [], []
    t = 0.0
    for i, (sh, (x, words)) in enumerate(zip(shots, vo)):
        lead = sh.get("lead", 2.2 if sh.get("chapter") else (0.5 if i == 0 else 0.15))
        d = max(3.2, lead + len(x) / AU.SR + sh.get("pause", 0.4))
        starts.append(t); durs.append(d); leads.append(lead); t += d
    outro = doc.get("outro")
    outro_dur = 9.0 if outro else 0.0
    total = t + outro_dur + 2.0
    print(f"narration {t:.1f}s, total {total:.1f}s")

    # voice track + sfx
    nS = int(total * AU.SR) + AU.SR
    voice = np.zeros(nS, np.float32)
    sfx = []
    ovs = []
    for i, (sh, (x, words)) in enumerate(zip(shots, vo)):
        o = int((starts[i] + leads[i]) * AU.SR)
        voice[o:o + len(x)] += x[: nS - o]
        if doc.get("captions", True):
            ovs += caption_overlays(words, starts[i] + leads[i])
        ch = sh.get("chapter")
        if ch:
            ovs += chapter_overlays(starts[i] + 0.1, ch["n"], ch["title"], leads[i] + 1.4)
            sfx += [(max(0, starts[i] + 0.1 - 1.2), AU.riser()), (starts[i] + 0.1, AU.impact())]
        if sh.get("stat"):
            st = sh["stat"]; at = starts[i] + leads[i] + st.get("at", 0.8)
            ovs.append(stat_overlay(at, st.get("dur", 4.2), st["big"], st["small"])); sfx.append((at, AU.whoosh()))
        if sh.get("tag"):
            ovs.append(tag_overlay(starts[i] + leads[i] + 0.3, min(4.5, durs[i] - leads[i] - 0.3), sh["tag"]))
        if sh.get("src"):
            ovs.append(chip_overlay(starts[i] + leads[i] + 0.4, 4.0, "Source: " + sh["src"]))
    if outro:
        ovs += end_card(t + 0.2, outro_dur - 0.2, outro["title"], outro["lines"])
    ovs.append(brand_overlay(total))
    if not os.environ.get("DOC_NOMUSIC"):
        music = AU.score(total + 1)
    else:
        music = np.zeros(nS, np.float32)
    mixwav = AU.mix(voice[:nS], np.resize(music, nS), sfx, str(work / "mix.wav"))

    # 3. visuals timeline (one entry per visual unit, plus the outro)
    ustart = [0.0] * len(units)
    for si in range(len(shots)):
        idxs = [k for k, u in enumerate(units) if u["si"] == si]
        sp0 = starts[si] + leads[si]; end = starts[si] + durs[si]
        for j, k in enumerate(idxs):
            if j == 0:
                ustart[k] = starts[si]
            else:
                at = units[k]["at"]
                if units[k].get("on"):  # cut when the narrator reaches a phrase
                    ws = vo[si][1]; norm = lambda x: "".join(ch for ch in x.lower() if ch.isalnum())
                    ph = [norm(x) for x in units[k]["on"].split() if norm(x)]; toks = [norm(w[2]) for w in ws]
                    hit = next((q for q in range(len(toks) - len(ph) + 1) if toks[q:q + len(ph)] == ph), None)
                    if hit is not None:
                        at = max(0.3, ws[hit][0] - 0.12) + (leads[si] - leads[si])
                        ustart[k] = sp0 + at; continue
                    print("WARN phrase not found:", units[k]["on"])
                ustart[k] = sp0 + at if at is not None else sp0 + (end - sp0) * j / len(idxs)
    n_all = len(units) + (1 if outro else 0)
    vs, xfs = [], []
    for i in range(n_all):
        if i < len(units):
            u = units[i]
            xf = 0.0 if i == 0 else (u["xf"] if u["cut"] else (0.9 if u["shot"].get("chapter") else u["shot"].get("xf", 0.55)))
            st = ustart[i]
        else:
            xf, st = 0.55, t
        xfs.append(xf)
        vs.append(0.0 if i == 0 else st - xf / 2)
    vend = [(vs[i + 1] + xfs[i + 1]) if i + 1 < n_all else total + 0.5 for i in range(n_all)]
    vdur = [vend[i] - vs[i] for i in range(n_all)]
    holds = [vs[i + 1] - vs[i] for i in range(len(units) - 1)] if len(units) > 1 else []
    for i, h in enumerate(holds):
        if h > 8: print(f"  long hold unit {i} (shot {units[i]['si']}): {h:.1f}s :: {units[i]['shot'].get('say', '')[:50]}")
    print(f"visual holds: n={len(units)} avg={sum(holds) / max(1, len(holds)):.1f}s max={max(holds or [0]):.1f}s min={min(holds or [0]):.1f}s over8={sum(h > 8 for h in holds)}")
    asset_for = lambda i: assets[min(i, len(assets) - 1)] if i < len(assets) else assets[-1]
    cache = {}

    def source(i):
        if i not in cache:
            a = asset_for(i)
            if a["kind"] == "diagram":
                import doc_diagram
                cache[i] = doc_diagram.Diagram(a["spec"])
            elif i >= len(units):  # outro background: reuse last asset with different motion
                cache[i] = Still(a["path"], i + 3) if a["kind"] == "still" else Clip(a["path"], i)
            else:
                cache[i] = Still(a["path"], i, (a.get("spec") or {}).get("tone")) if a["kind"] == "still" else Clip(a["path"], i)
            for k in [k for k in cache if k < i - 2]:
                if hasattr(cache[k], "close"): cache[k].close()
                del cache[k]
        return cache[i]

    # shading for caption legibility
    shade = np.ones((H, W, 3), np.float32)
    ramp = np.linspace(0, 1, 420) ** 1.6
    shade[H - 420:] *= (1 - 0.52 * ramp)[:, None, None]
    shade[:260] *= (1 - 0.28 * (1 - np.linspace(0, 1, 260) ** 1.0))[:, None, None]
    shade8 = (shade * 255).astype(np.uint8)

    grade = doc.get("grade", "eq=contrast=1.06:saturation=0.9:gamma=0.97,colorbalance=rs=.03:bs=-.04:rm=.03:bm=-.03:rh=.05:bh=-.05,vignette=PI/4.6,noise=alls=3:allf=t")
    vid = work / "video_raw.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", mixwav, "-vf", grade + ",format=yuv420p", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", str(work / "final.mp4.tmp.mp4")], stdin=subprocess.PIPE)
    nframes = int(total * FPS)
    starts_v = np.array(vs)
    for f in range(nframes):
        tt = f / FPS
        cur = int(np.searchsorted(starts_v, tt, side="right") - 1); cur = max(cur, 0)
        base = source(cur).frame(tt - vs[cur], vdur[cur])
        if cur > 0 and tt < vs[cur] + xfs[cur]:
            a = (tt - vs[cur]) / xfs[cur]; a = a * a * (3 - 2 * a)
            prev = source(cur - 1).frame(tt - vs[cur - 1], vdur[cur - 1])
            base = cv2.addWeighted(prev, 1 - a, base, a, 0)
        base = cv2.multiply(base, shade8, scale=1 / 255.0)
        for o in ovs:
            if o.t0 <= tt < o.t1:
                o.blit(base, tt)
        ff.stdin.write(base.tobytes())
        if f % 600 == 0:
            print(f"frame {f}/{nframes}", flush=True)
    ff.stdin.close(); ff.wait()
    if ff.returncode != 0:
        print("ffmpeg failed"); sys.exit(1)
    shutil.move(str(work / "final.mp4.tmp.mp4"), str(out / f"{did}.mp4"))
    print("wrote", out / f"{did}.mp4")

    # 4. description with chapters + credits, thumbnail
    chap = [(0.0, doc.get("intro_label", "Intro"))] + [(starts[i], s["chapter"]["title"]) for i, s in enumerate(shots) if s.get("chapter")]
    credits = []
    for i, a in enumerate(assets):
        if a.get("src") in ("commons",) and a.get("title"):
            credits.append(f"- {a['title'].replace('File:', '')} — {a.get('artist', '') or 'unknown author'} ({a.get('license', '')}) {a.get('page', '')}")
    seen = set(); credits = [c for c in credits if not (c in seen or seen.add(c))]
    desc = [doc.get("title",""), "", doc.get("description", ""), "", "CHAPTERS"] + [f"{sec(s)} {n}" for s, n in chap] + ["", "SOURCES"] + [f"- {s}" for s in doc.get("sources", [])] + \
           ["", "IMAGE CREDITS (Wikimedia Commons)"] + credits + ["", doc.get("disclosure", "Narration is a synthetic voice. Script written and fact-checked by the channel; every claim is sourced above.")]
    (out / f"{did}.txt").write_text("\n".join(desc))
    th = doc.get("thumb")
    if th:
        make_thumb(assets[th["shot"]], th["text"], out / f"{did}_thumb.png", th.get("col", [255, 214, 64]))


def _asset_img(a):
    if a["kind"] == "video":
        cap = cv2.VideoCapture(a["path"]); cap.set(cv2.CAP_PROP_POS_FRAMES, 30); ok, im = cap.read(); cap.release()
    else:
        im = cv2.imread(a["path"])
    return Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))


def _cover(im, w, h, fx=0.5, fy=0.4):
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * s)), max(h, int(im.height * s))), Image.LANCZOS)
    x = int((im.width - w) * fx); y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def _stroke_text(d, xy, text, fnt, fill, stroke=10):
    d.text(xy, text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def make_thumb2(assets, th, path):
    """Simple, high-contrast 1280x720 thumbnails. layouts: lineup (3 'suspects' under a question) / hero (one face + 2-line text)."""
    Wt, Ht = 1280, 720
    bg = _cover(_asset_img(assets[th["bg"]]), Wt, Ht, 0.5, th.get("bgfy", 0.4)).filter(ImageFilter.GaussianBlur(th.get("blur", 3)))
    bg = Image.fromarray((np.array(bg).astype(np.float32) * th.get("dark", 0.42)).astype(np.uint8))
    if th.get("glow", True):  # warm firelight from below: gives the dark archive picture some heat
        yy = np.linspace(0, 1, Ht)[:, None, None]; xx = np.linspace(-1, 1, Wt)[None, :, None]
        m = np.clip((yy - 0.35) / 0.65, 0, 1) ** 1.6 * np.clip(1.15 - 0.55 * np.abs(xx), 0, 1)
        arr = np.array(bg).astype(np.float32) + m * np.array([255, 105, 25], np.float32) * 0.55
        bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(bg)
    YEL, WHT, RED = (255, 205, 60), (255, 255, 255), (232, 52, 44)
    lay = th.get("layout", "lineup")
    if lay == "lineup":
        fnt = font(F_MONT, th.get("size", 138), "Black")
        txt = th["text"].upper(); bb = d.textbbox((0, 0), txt, font=fnt)
        _stroke_text(d, ((Wt - (bb[2] - bb[0])) // 2 - bb[0], 16 - bb[1]), txt, fnt, YEL, 11)
        pw, ph = 330, 420; gap = 52; n = len(th["faces"]); x0 = (Wt - (n * pw + (n - 1) * gap)) // 2
        for k, u in enumerate(th["faces"]):
            im = _cover(_asset_img(assets[u]), pw, ph, 0.5, th.get("facefy", 0.25)).convert("RGB")
            im = Image.fromarray((np.array(im).astype(np.float32) * np.array([1.08, 1.0, 0.92])).clip(0, 255).astype(np.uint8))
            card = Image.new("RGB", (pw + 24, ph + 24), WHT); card.paste(im, (12, 12))
            sh = Image.new("RGBA", (card.width + 60, card.height + 60), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rectangle([30, 36, 30 + card.width, 36 + card.height], fill=(0, 0, 0, 200)); sh = sh.filter(ImageFilter.GaussianBlur(14))
            ang = (-3, 2, -2, 3)[k % 4]
            c4 = card.convert("RGBA").rotate(ang, expand=True, resample=Image.BICUBIC)
            x = x0 + k * (pw + gap) - 12; y = 215 + (0, 8, 0, 8)[k % 4]
            bg.paste(sh, (x - 30, y - 30), sh); bg.paste(c4, (x, y), c4)
            qf = font(F_MONT, 150, "Black"); ImageDraw.Draw(bg)
            if th.get("marks", True):
                _stroke_text(ImageDraw.Draw(bg), (x + pw // 2 - 40, y + ph - 120), "?", qf, RED, 9)
    else:  # hero
        fx = th.get("face_x", 40); pw, ph = th.get("pw", 520), 640
        im = _cover(_asset_img(assets[th["face"]]), pw, ph, 0.5, th.get("facefy", 0.2))
        card = Image.new("RGB", (pw + 24, ph + 24), WHT); card.paste(im, (12, 12))
        sh = Image.new("RGBA", (card.width + 60, card.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([30, 36, 30 + card.width, 36 + card.height], fill=(0, 0, 0, 200)); sh = sh.filter(ImageFilter.GaussianBlur(14))
        c4 = card.convert("RGBA").rotate(-2, expand=True, resample=Image.BICUBIC)
        bg.paste(sh, (fx - 30, 30 - 30 + 10), sh); bg.paste(c4, (fx, 20), c4)
        d = ImageDraw.Draw(bg)
        tx = fx + pw + 64; room = Wt - tx - 34; lines = th["text"].upper().split("|"); sz = th.get("size", 150)
        while sz > 60 and max(d.textbbox((0, 0), l, font=font(F_MONT, sz, "Black"))[2] for l in lines) + 24 > room:
            sz -= 4
        fnt = font(F_MONT, sz, "Black"); y = th.get("ty", 150)
        for k, l in enumerate(lines):
            _stroke_text(d, (tx, y), l, fnt, WHT if k == 0 else YEL, 10); y += int(sz * 1.1)
    bg.save(path)


def make_thumb(asset, text, path, col):
    if asset["kind"] == "video":
        cap = cv2.VideoCapture(asset["path"]); cap.set(cv2.CAP_PROP_POS_FRAMES, 30); ok, im = cap.read(); cap.release()
    else:
        im = cv2.imread(asset["path"])
    h, w = im.shape[:2]; s = max(1280 / w, 720 / h)
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); h, w = im.shape[:2]
    im = im[(h - 720) // 2:(h - 720) // 2 + 720, (w - 1280) // 2:(w - 1280) // 2 + 1280]
    im = cv2.convertScaleAbs(im, alpha=1.15, beta=-18)
    vg = np.linspace(0, 1, 1280); g = np.clip(1.0 - 0.55 * (np.abs(vg - 0.5) * 2) ** 2, 0.35, 1)[None, :, None]
    im = (im * g).astype(np.uint8)
    pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil)
    f = font(F_MONT, 150, "Black")
    lines = text.upper().split("|")
    y = 30
    for l in lines:
        d.text((50, y), l, font=f, fill=tuple(col), stroke_width=9, stroke_fill=(0, 0, 0)); y += 165
    pil.save(path)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
