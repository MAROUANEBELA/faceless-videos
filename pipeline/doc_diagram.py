"""Procedural animated diagrams for the documentary pipeline (original artwork, no external assets).
A Diagram has the same interface as Still/Clip: frame(lt, dur) -> BGR uint8 (1080,1920,3).
spec: {"src":"diagram","kind":"cell|discharge|charge|volts|timeline", "title":..., ...}"""
import math, pathlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
ROOT = pathlib.Path(__file__).resolve().parent.parent
F_MONT = str(ROOT / "assets/fonts/Montserrat.ttf")

BG0, BG1 = (10, 14, 26), (22, 30, 52)
WHITE, GREY, DIM = (240, 243, 250), (150, 160, 182), (96, 106, 130)
AMBER, CYAN, TEAL = (255, 184, 64), (92, 205, 255), (40, 120, 140)
GRAPHITE, OXIDE, COPPER, ALU = (64, 72, 92), (150, 86, 66), (196, 120, 70), (176, 184, 196)

_fcache = {}


def font(size, var="Bold"):
    k = (size, var)
    if k not in _fcache:
        f = ImageFont.truetype(F_MONT, size)
        try:
            f.set_variation_by_name(var)
        except Exception:
            pass
        _fcache[k] = f
    return _fcache[k]


def text_rgba(text, size, color=WHITE, var="Bold", pad=6):
    f = font(size, var)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bb = d0.textbbox((0, 0), text, font=f)
    asc, desc = f.getmetrics()
    w, h = bb[2] - bb[0] + 2 * pad, asc + desc + 2 * pad
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((pad - bb[0], pad), text, font=f, fill=tuple(color) + (255,))
    return np.array(lay)


def wrap(text, size, maxw, var="SemiBold"):
    f = font(size, var); words = text.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


class Diagram:
    def __init__(self, spec):
        self.spec = spec; self.kind = spec["kind"]
        self.labels = []  # (rgba, x, y, t_reveal)
        self.bg = self._background()
        getattr(self, "_build_" + self.kind)()
        self.glow_buf = None

    # ------------------------------------------------------------------ drawing helpers
    def _background(self):
        yy = np.linspace(0, 1, H)[:, None, None]
        base = (np.array(BG0, np.float32) * (1 - yy) + np.array(BG1, np.float32) * yy) * np.ones((1, W, 1), np.float32)
        xx = np.linspace(-1, 1, W)[None, :, None]
        base *= (1.0 - 0.28 * xx ** 2)
        im = np.clip(base, 0, 255).astype(np.uint8)
        for x in range(0, W, 80):
            cv2.line(im, (x, 0), (x, H), (255, 255, 255), 1)
        for y in range(0, H, 80):
            cv2.line(im, (0, y), (W, y), (255, 255, 255), 1)
        grid = np.clip(base, 0, 255).astype(np.uint8)
        return cv2.addWeighted(grid, 0.965, im, 0.035, 0)

    def label(self, text, cx, y, size=34, color=WHITE, var="Bold", t=0.0, align="c"):
        a = text_rgba(text, size, color, var)
        h, w = a.shape[:2]
        x = int(cx - w / 2) if align == "c" else (int(cx) if align == "l" else int(cx - w))
        self.labels.append((a, x, int(y), t))

    def _canvas(self):
        """2x supersampled PIL canvas for static shapes, finished with finish()."""
        im = Image.fromarray(self.bg).resize((W * 2, H * 2), Image.BILINEAR)
        return im, ImageDraw.Draw(im, "RGBA")

    def _finish(self, im):
        self.bg = np.array(im.resize((W, H), Image.LANCZOS))

    def _title(self):
        t = self.spec.get("title")
        if t:
            self.label(t, 96, 52, 46, WHITE, "ExtraBold", 0.0, "l")
        s = self.spec.get("sub")
        if s:
            self.label(s, 96, 112, 28, GREY, "SemiBold", 0.0, "l")

    # ------------------------------------------------------------------ battery cell geometry
    XA0, XA1 = 330, 700      # anode block
    XC0, XC1 = 1220, 1590    # cathode block
    XS = 960                 # separator
    YT, YB = 290, 660        # electrode top/bottom
    YW = 180                 # wire height
    XL, XR = 300, 1620       # collector wire x
    LEG_Y = 800

    def _cell_static(self, dim_labels=False):
        im, d = self._canvas(); S = 2
        R = lambda x0, y0, x1, y1, **k: d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], **k)
        # electrolyte
        R(self.XA1, self.YT, self.XC0, self.YB, radius=0, fill=TEAL + (70,))
        # electrodes
        R(self.XA0, self.YT, self.XA1, self.YB, radius=14, fill=GRAPHITE + (255,), outline=(120, 132, 160, 255), width=3)
        R(self.XC0, self.YT, self.XC1, self.YB, radius=14, fill=OXIDE + (255,), outline=(220, 150, 120, 255), width=3)
        # graphite layers (horizontal sheets) and oxide lattice (grid of nodes)
        for y in range(self.YT + 30, self.YB - 10, 34):
            d.line([(self.XA0 + 22) * S, y * S, (self.XA1 - 22) * S, y * S], fill=(150, 162, 190, 150), width=4)
        for y in range(self.YT + 32, self.YB - 10, 52):
            for x in range(self.XC0 + 40, self.XC1 - 20, 60):
                d.ellipse([(x - 6) * S, (y - 6) * S, (x + 6) * S, (y + 6) * S], fill=(236, 170, 140, 190))
                d.line([x * S, y * S, (x + 60) * S, y * S], fill=(236, 170, 140, 70), width=3) if x + 60 < self.XC1 - 20 else None
                d.line([x * S, y * S, x * S, (y + 52) * S], fill=(236, 170, 140, 70), width=3) if y + 52 < self.YB - 10 else None
        # separator (dashed, pale)
        y = self.YT - 10
        while y < self.YB + 10:
            d.rounded_rectangle([(self.XS - 5) * S, y * S, (self.XS + 5) * S, (y + 26) * S], radius=4 * S // 2, fill=(236, 240, 250, 235))
            y += 40
        # current collectors
        R(self.XL - 22, self.YT - 10, self.XL + 22, self.YB + 10, radius=6, fill=COPPER + (255,))
        R(self.XR - 22, self.YT - 10, self.XR + 22, self.YB + 10, radius=6, fill=ALU + (255,))
        # wires
        wc = (200, 208, 224, 255)
        d.line([self.XL * S, (self.YT - 10) * S, self.XL * S, self.YW * S, 790 * S, self.YW * S], fill=wc, width=8, joint="curve")
        d.line([1130 * S, self.YW * S, self.XR * S, self.YW * S, self.XR * S, (self.YT - 10) * S], fill=wc, width=8, joint="curve")
        # device / charger box
        R(790, self.YW - 50, 1130, self.YW + 50, radius=22, fill=(30, 40, 66, 255), outline=(120, 140, 190, 255), width=4)
        self._finish(im)

    def _stored_positions(self, n, x0, x1, seed):
        rng = np.random.default_rng(seed)
        pts = []
        rows = list(range(self.YT + 47, self.YB - 20, 34))
        for k in range(n):
            r = rows[k % len(rows)]; xs = np.linspace(x0 + 40, x1 - 40, max(2, n // len(rows) + 1))
            pts.append((float(rng.uniform(x0 + 40, x1 - 40)), r - 17 + 17 * 0))
        return pts

    def _common_labels(self, t0=0.0, dt=0.0):
        self.label("ANODE", (self.XA0 + self.XA1) / 2, self.YB + 30, 36, WHITE, "ExtraBold", t0)
        self.label("graphite", (self.XA0 + self.XA1) / 2, self.YB + 76, 28, GREY, "SemiBold", t0)
        self.label("CATHODE", (self.XC0 + self.XC1) / 2, self.YB + 30, 36, WHITE, "ExtraBold", t0 + dt)
        self.label("metal oxide", (self.XC0 + self.XC1) / 2, self.YB + 76, 28, GREY, "SemiBold", t0 + dt)

    def _extra_labels(self, t_el, t_sep, t_col):
        self.label("ELECTROLYTE", 830, self.YT - 44, 28, CYAN, "ExtraBold", t_el)
        self.label("SEPARATOR", self.XS, self.YB + 30, 28, WHITE, "ExtraBold", t_sep)
        self.label("current collector", self.XL - 36, self.YT - 40, 24, GREY, "SemiBold", t_col, "r")
        self.label("current collector", self.XR + 36, self.YT - 40, 24, GREY, "SemiBold", t_col, "l")

    # ------------------------------------------------------------------ kinds
    def _build_cell(self):
        self._cell_static(); self._title()
        self.n_a, self.n_c = 26, 0
        self.stored_a = self._stored_positions(26, self.XA0, self.XA1, 5)
        self.stored_c = []
        r = self.spec.get("reveal", [0.8, 2.6, 4.4, 6.2, 8.0])
        self._common_labels(r[0], r[1] - r[0])
        self._extra_labels(r[2], r[3], r[4])
        self.label("DEVICE", 960, self.YW - 40, 34, WHITE, "ExtraBold", r[4])
        self.label("circuit", 960, self.YW + 4, 24, GREY, "SemiBold", r[4])

    def _build_flow(self, charging):
        self._cell_static(); self._title()
        self.charging = charging
        self.n_a = self.n_c = 26
        self.stored_a = self._stored_positions(26, self.XA0, self.XA1, 5)
        self.stored_c = self._stored_positions(26, self.XC0, self.XC1, 9)
        self._common_labels()
        self.label("CHARGER" if charging else "DEVICE", 960, self.YW - 40, 34, WHITE, "ExtraBold")
        self.label("plugged in" if charging else "using power", 960, self.YW + 4, 24, GREY, "SemiBold")
        self._extra_labels(0.0, 0.0, 0.0)
        # legend
        self.label("lithium ions (Li+)", 340 + 40, self.LEG_Y, 28, WHITE, "SemiBold", 0.0, "l")
        self.label("electrons", 940 + 40, self.LEG_Y, 28, WHITE, "SemiBold", 0.0, "l")
        self.label("CHARGING" if charging else "DISCHARGING", 1824, 62, 38, AMBER if not charging else CYAN, "ExtraBold", 0.0, "r")

    def _build_discharge(self):
        self._build_flow(False)

    def _build_charge(self):
        self._build_flow(True)

    def _build_volts(self):
        self._title()
        bars = self.spec["bars"]; self.bars = bars
        self.vmax = self.spec.get("vmax", 4.4)
        n = len(bars); x0 = 960 - (n - 1) * 260
        self.bar_x = [x0 + 520 * i for i in range(n)]
        im, d = self._canvas(); S = 2
        d.line([300 * S, 760 * S, 1620 * S, 760 * S], fill=(150, 160, 182, 255), width=5)
        self._finish(im)
        for i, b in enumerate(bars):
            self.label(b["label"], self.bar_x[i], 786, 32, WHITE, "ExtraBold", 0.0)
            if b.get("sub"):
                self.label(b["sub"], self.bar_x[i], 834, 26, GREY, "SemiBold", 0.0)
        if self.spec.get("note"):
            self.label(self.spec["note"], 960, 884, 30, AMBER, "ExtraBold", self.spec.get("note_at", 5.0))
        self.vol_lab = {}

    def _build_timeline(self):
        self._title()
        nodes = self.spec["nodes"]; n = len(nodes)
        ats = self.spec.get("at", [0.6 + 2.0 * i for i in range(n)])
        self.tl_x = [int(250 + (1420 - 0) * i / (n - 1)) for i in range(n)] if n > 1 else [960]
        self.tl_at = ats; self.tl_y = 500
        im, d = self._canvas(); S = 2
        d.line([(self.tl_x[0] - 90) * S, self.tl_y * S, (self.tl_x[-1] + 90) * S, self.tl_y * S], fill=(110, 122, 150, 255), width=6)
        for x in self.tl_x:
            d.ellipse([(x - 16) * S, (self.tl_y - 16) * S, (x + 16) * S, (self.tl_y + 16) * S], fill=BG0 + (255,), outline=AMBER + (255,), width=7)
        self._finish(im)
        colw = int(1420 / max(1, n - 1) - 36) if n > 1 else 700
        colw = min(colw, 330)
        for i, (yr, name, desc) in enumerate(nodes):
            x = self.tl_x[i]
            hl = (i == n - 1) and self.spec.get("last_gold", True)
            self.label(yr, x, self.tl_y - 150, 64, AMBER, "ExtraBold", ats[i])
            self.label(name, x, self.tl_y - 70, 32, WHITE, "ExtraBold", ats[i])
            for j, ln in enumerate(wrap(desc, 27, colw)):
                self.label(ln, x, self.tl_y + 60 + j * 38, 27, GREY if not hl else WHITE, "SemiBold", ats[i] + 0.25)

    # ------------------------------------------------------------------ frame
    def _blit(self, img, rgba, x, y, alpha=1.0, dy=0):
        h, w = rgba.shape[:2]
        y += dy
        x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0 or alpha <= 0:
            return
        sub = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
        a = (sub[:, :, 3:4].astype(np.float32) / 255.0) * alpha
        reg = img[y0:y1, x0:x1].astype(np.float32)
        img[y0:y1, x0:x1] = (reg * (1 - a) + sub[:, :, :3].astype(np.float32) * a).astype(np.uint8)

    @staticmethod
    def _dot(layer, x, y, r, col, a=1.0):
        """layer = (color HxWx3, alpha HxW). Glow layers are plain additive images (alpha is None)."""
        if isinstance(layer, tuple):
            cl, al = layer
            cv2.circle(cl, (int(x * 16), int(y * 16)), int((r + 1) * 16), col, -1, cv2.LINE_8, 4)
            cv2.circle(al, (int(x * 16), int(y * 16)), int(r * 16), int(255 * a), -1, cv2.LINE_AA, 4)
        else:
            cv2.circle(layer, (int(x * 16), int(y * 16)), int(r * 16), tuple(int(v * a) for v in col), -1, cv2.LINE_AA, 4)

    def _path_pt(self, pts, s):
        seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        L = sum(seg); d = (s % 1.0) * L
        for i, sl in enumerate(seg):
            if d <= sl:
                f = d / sl if sl else 0
                return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
            d -= sl
        return pts[-1]

    def frame(self, lt, dur):
        img = self.bg.copy()
        for a, x, y, tr in self.labels:
            f = ease((lt - tr) / 0.45)
            if f > 0:
                self._blit(img, a, x, y, f, int((1 - f) * 10))
        getattr(self, "_draw_" + self.kind, lambda *a: None)(img, lt)
        return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    def _draw_cell(self, img, lt):
        dots, glow = self._layers()
        for j, (x, y) in enumerate(self.stored_a):
            x += 3.0 * math.sin(lt * 1.6 + j * 1.3); y += 2.0 * math.cos(lt * 1.3 + j)
            pulse = 0.75 + 0.25 * math.sin(lt * 2.2 + j)
            self._dot(dots, x, y, 9, AMBER)
            self._dot(glow, x, y, 15, AMBER, 0.8 * pulse)
        self._composite(img, dots, glow)

    def _layers(self):
        return (np.zeros((H, W, 3), np.uint8), np.zeros((H, W), np.uint8)), np.zeros((H, W, 3), np.uint8)

    def _composite(self, img, dots, glow):
        g = cv2.GaussianBlur(glow, (0, 0), 10)
        img[:] = cv2.add(img, (g * 0.32).astype(np.uint8))
        cl, al = dots
        a = (al.astype(np.float32) / 255.0)[:, :, None]
        img[:] = (img.astype(np.float32) * (1 - a) + cl.astype(np.float32) * a).astype(np.uint8)
        return img

    def _draw_flow(self, img, lt):
        charging = self.charging
        level = 0.1 + 0.8 * min(1.0, lt / 12.0)       # share of lithium already moved
        k = level if not charging else 1 - level      # discharging moves ions anode -> cathode
        dots, glow = self._layers()
        # lithium resting inside the electrodes
        for j, (x, y) in enumerate(self.stored_a):
            f = 1.0 if j >= self.n_a * k else 0.0
            if j >= self.n_a * (k - 0.06) and j < self.n_a * k + 1:
                f = 1 - ease((k * self.n_a - j) / 1.0)
            if charging: f = 1.0 if j < self.n_a * (1 - k) else 0.0
            if f > 0:
                self._dot(dots, x, y, 9, AMBER, f); self._dot(glow, x, y, 15, AMBER, 0.7 * f)
        for j, (x, y) in enumerate(self.stored_c):
            f = 1.0 if j < self.n_c * k else 0.0
            if charging: f = 1.0 if j >= self.n_c * (1 - k) else 0.0
            if f > 0:
                self._dot(dots, x, y, 9, AMBER, f); self._dot(glow, x, y, 15, AMBER, 0.7 * f)
        # lithium ions travelling through the electrolyte (and across the separator)
        N = 12; sp = 0.11
        rng = np.random.default_rng(3)
        ys = np.linspace(self.YT + 40, self.YB - 40, N); rng.shuffle(ys)
        x_start, x_end = self.XA1 - 90, self.XC0 + 90
        for i in range(N):
            s = (i / N + sp * lt) % 1.0
            if charging: s = 1 - s
            x = x_start + (x_end - x_start) * s
            y = ys[i] + 12 * math.sin(lt * 2.3 + i * 1.7)
            fade = min(1.0, min(s, 1 - s) / 0.12)
            self._dot(dots, x, y, 11, AMBER, fade); self._dot(glow, x, y, 18, AMBER, 0.8 * fade)
        # electrons around the outside circuit
        path = [(self.XL, self.YT - 10), (self.XL, self.YW), (self.XR, self.YW), (self.XR, self.YT - 10)]
        M = 14; se = 0.09
        for i in range(M):
            s = (i / M + se * lt) % 1.0
            if charging: s = 1 - s
            x, y = self._path_pt(path, s)
            if 790 < x < 1130 and abs(y - self.YW) < 3:
                continue  # hidden behind the device box
            self._dot(dots, x, y, 7, CYAN); self._dot(glow, x, y, 12, CYAN, 0.7)
        self._composite(img, dots, glow)
        # legend dots
        for (x, col) in ((340, AMBER), (940, CYAN)):
            ld, lg = self._layers(); self._dot(ld, x, self.LEG_Y + 14, 11, col); self._composite(img, ld, lg)
        # level gauge
        gx, gy, gw, gh = 1330, self.LEG_Y - 4, 300, 34
        cv2.rectangle(img, (gx, gy), (gx + gw, gy + gh), (140, 150, 175), 3, cv2.LINE_AA)
        fill = (1 - k) if not charging else (1 - k)
        fill = (1 - level) if not charging else level
        col = (255, 184, 64) if not charging else (92, 205, 255)
        cv2.rectangle(img, (gx + 5, gy + 5), (gx + 5 + int((gw - 10) * fill), gy + gh - 5), col, -1)
        cv2.rectangle(img, (gx + gw + 3, gy + 10), (gx + gw + 14, gy + gh - 10), (140, 150, 175), -1)

    _draw_discharge = _draw_flow
    _draw_charge = _draw_flow

    def _draw_volts(self, img, lt):
        base_y = 760; hmax = 470
        t0 = self.spec.get("grow_at", 0.8)
        for i, b in enumerate(self.bars):
            g = ease((lt - t0 - i * float(self.spec.get("stagger", 1.6))) / 1.4)
            if g <= 0:
                continue
            h = int(hmax * (b["v"] / self.vmax) * g)
            x = self.bar_x[i]
            col = tuple(b.get("col", AMBER))
            cv2.rectangle(img, (x - 110, base_y - h), (x + 110, base_y), col, -1)
            cv2.rectangle(img, (x - 110, base_y - h), (x + 110, base_y), (255, 255, 255), 2, cv2.LINE_AA)
            sx = int(((lt * 160) % 520) - 200)  # slow light sweep across the bar
            sh = img[base_y - h:base_y, x - 110:x + 110].astype(np.int16)
            if sh.size:
                cols = np.arange(x - 110, x + 110)
                band = np.clip(1 - np.abs(cols - (x - 110 + sx)) / 60.0, 0, 1)[None, :, None] * 45
                img[base_y - h:base_y, x - 110:x + 110] = np.clip(sh + band, 0, 255).astype(np.uint8)
            val = f"{b['v'] * g:.1f} V" if g < 0.999 else f"{b['v']:g} V"
            key = (i, val)
            if key not in self.vol_lab:
                self.vol_lab[key] = text_rgba(val, 60, WHITE, "ExtraBold")
            a = self.vol_lab[key]
            self._blit(img, a, x - a.shape[1] // 2, base_y - h - a.shape[0] - 10)

    def _draw_timeline(self, img, lt):
        for i, x in enumerate(self.tl_x):
            f = ease((lt - self.tl_at[i]) / 0.5)
            if f > 0:
                cv2.circle(img, (x, self.tl_y), int(11 * f), AMBER, -1, cv2.LINE_AA)
                r = 22 + 5 * math.sin(lt * 2.6 + i)
                cv2.circle(img, (x, self.tl_y), int(r), AMBER, 2, cv2.LINE_AA)

    # ------------------------------------------------------------------ preview
    def preview(self, path):
        t = self.spec.get("preview", 9.0)
        im = self.frame(t, 12.0)
        cv2.imwrite(str(path), im)
        return str(path)
