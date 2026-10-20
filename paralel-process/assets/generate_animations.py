"""
Generator animasi GIF untuk artikel "Paralel Proses".

    python3 -m venv .venv && .venv/bin/pip install pillow
    .venv/bin/python generate_animations.py

Semua GIF ditulis ke folder yang sama dengan script ini. Gambar digambar
pada resolusi 2x lalu diperkecil (supersampling) agar garis dan teks halus.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SS = 2  # faktor supersampling

# ---------------------------------------------------------------- palet ----
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT2 = "#52514e"
MUTED = "#8a8984"
GRID = "#e6e5e1"
TRACK = "#f0efec"
WAIT = "#dcdbd6"
WAIT_LINE = "#b9b8b2"
GOOD = "#0ca30c"
WHITE = "#ffffff"

BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"
YELLOW = "#eda100"
MAGENTA = "#e87ba4"
VIOLET = "#6250d6"

BLUE_TINT = "#e3edfa"

# ---------------------------------------------------------------- font -----
_FONT_CANDIDATES = {
    "regular": [
        ("/System/Library/Fonts/Supplemental/Arial.ttf", 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
        ("C:/Windows/Fonts/arial.ttf", 0),
    ],
    "bold": [
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
        ("C:/Windows/Fonts/arialbd.ttf", 0),
    ],
    "mono": [
        ("/System/Library/Fonts/Menlo.ttc", 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 0),
        ("C:/Windows/Fonts/consola.ttf", 0),
    ],
}
_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(size: float, kind: str = "regular") -> ImageFont.FreeTypeFont:
    px = int(round(size * SS))
    key = (kind, px)
    if key not in _font_cache:
        for path, index in _FONT_CANDIDATES[kind]:
            if os.path.exists(path):
                _font_cache[key] = ImageFont.truetype(path, px, index=index)
                break
        else:
            _font_cache[key] = ImageFont.load_default(px)
    return _font_cache[key]


# ---------------------------------------------------------------- kanvas ---
class Canvas:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (w * SS, h * SS), SURFACE)
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def _s(*v: float) -> list[float]:
        return [x * SS for x in v]

    def rect(self, x0, y0, x1, y1, fill=None, r=4, outline=None, width=1.0):
        if x1 - x0 < 0.5:
            return
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        self.d.rounded_rectangle(self._s(x0, y0, x1, y1), radius=r * SS, fill=fill,
                                 outline=outline, width=max(1, int(width * SS)))

    def hatch(self, x0, y0, x1, y1, base=WAIT, line=WAIT_LINE, r=4, step=7):
        """Kotak bertekstur garis miring 45° (dipakai untuk 'menunggu I/O')."""
        if x1 - x0 < 1:
            return
        w, h = int((x1 - x0) * SS), int((y1 - y0) * SS)
        tile = Image.new("RGB", (w, h), base)
        td = ImageDraw.Draw(tile)
        for k in range(-h, w + h, int(step * SS)):
            td.line([(k, h), (k + h, 0)], fill=line, width=max(1, int(1.2 * SS)))
        mask = Image.new("L", (w, h), 0)
        rr = min(r * SS, w / 2, h / 2)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=rr, fill=255)
        self.img.paste(tile, (int(x0 * SS), int(y0 * SS)), mask)

    def line(self, pts, fill=GRID, width=1.0):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=max(1, int(width * SS)))

    def dashed_vline(self, x, y0, y1, fill=TEXT2, width=1.0, dash=5, gap=4):
        y = y0
        while y < y1:
            self.line([(x, y), (x, min(y + dash, y1))], fill=fill, width=width)
            y += dash + gap

    def circle(self, cx, cy, r, fill=None, outline=None, width=1.0):
        self.d.ellipse(self._s(cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline,
                       width=max(1, int(width * SS)))

    def text(self, x, y, s, size=13, fill=TEXT, kind="regular", anchor="la"):
        self.d.text((x * SS, y * SS), s, fill=fill, font=font(size, kind), anchor=anchor)

    def text_width(self, s, size=13, kind="regular") -> float:
        return self.d.textlength(s, font=font(size, kind)) / SS

    def check(self, cx, cy, r=7, color=GOOD):
        """Ikon centang dalam lingkaran (tidak bergantung pada glyph font)."""
        self.circle(cx, cy, r, fill=color)
        self.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38),
                   (cx + r * 0.5, cy - r * 0.35)], fill=WHITE, width=1.8)

    def frame(self) -> Image.Image:
        return self.img.resize((self.w, self.h), Image.Resampling.LANCZOS)


@dataclass
class Scale:
    x0: float
    x1: float
    tmax: float

    def x(self, t: float) -> float:
        return self.x0 + (self.x1 - self.x0) * max(0.0, min(t, self.tmax)) / self.tmax


def header(c: Canvas, title: str, subtitle: str, t: float | None = None, unit="ms"):
    c.text(40, 26, title, 22, TEXT, "bold")
    c.text(40, 56, subtitle, 13.5, TEXT2)
    if t is not None:
        c.text(c.w - 40, 30, f"t = {int(round(t)):>4} {unit}", 17, TEXT2, "mono", anchor="ra")


def footer(c: Canvas, s: str, y: float):
    c.text(40, y, s, 12.5, TEXT2)


def grid(c: Canvas, sc: Scale, top: float, bottom: float, step: int):
    """Garis bantu vertikal — selalu digambar SEBELUM bar agar tidak menimpa data."""
    t = 0
    while t <= sc.tmax + 0.1:
        x = sc.x(t)
        c.line([(x, top), (x, bottom)], fill=GRID, width=1)
        t += step


def axis_labels(c: Canvas, sc: Scale, y: float, step: int):
    t = 0
    while t <= sc.tmax + 0.1:
        c.text(sc.x(t), y, f"{t}", 11, MUTED, "mono", anchor="ma")
        t += step
    c.text(40, y, "waktu (ms)", 11, MUTED, "mono")


def cursor(c: Canvas, sc: Scale, t: float, spans: list[tuple[float, float]]):
    """Garis waktu saat ini, hanya di area baris (tidak menimpa judul panel)."""
    x = sc.x(t)
    for y0, y1 in spans:
        c.line([(x, y0), (x, y1)], fill=TEXT2, width=1.5)


def segment(c: Canvas, sc: Scale, y: float, h: float, t0: float, t1: float, now: float,
            color: str, track=True, hatched=False, label: str | None = None, label_fill=TEXT):
    """Bar dari t0..t1 yang terisi sampai `now`."""
    if track:
        c.rect(sc.x(t0), y, sc.x(t1), y + h, fill=TRACK, r=4)
    if now > t0:
        end = min(now, t1)
        if hatched:
            c.hatch(sc.x(t0), y, sc.x(end), y + h, r=4)
        else:
            c.rect(sc.x(t0), y, sc.x(end), y + h, fill=color, r=4)
        if label and now >= t1:
            mid = (sc.x(t0) + sc.x(t1)) / 2
            if c.text_width(label, 11) < sc.x(t1) - sc.x(t0) - 6:
                c.text(mid, y + h / 2, label, 11, label_fill, anchor="mm")


def row_label(c: Canvas, y_mid: float, name: str, detail: str | None = None, x=40, right=200,
              color: str | None = None):
    if color:
        c.rect(x, y_mid - 5, x + 10, y_mid + 5, fill=color, r=2)
        x += 16
    c.text(x, y_mid, name, 13, TEXT, anchor="lm")
    if detail:
        c.text(right, y_mid, detail, 11.5, TEXT2, "mono", anchor="rm")


def status_right(c: Canvas, y: float, s: str, done: bool):
    if done:
        w = c.text_width(s, 13, "bold")
        c.text(c.w - 40, y, s, 13, TEXT, "bold", anchor="ra")
        c.check(c.w - 40 - w - 12, y + 7.5, 7)
    else:
        c.text(c.w - 40, y, s, 13, MUTED, anchor="ra")


def panel_title(c: Canvas, y: float, title: str, note: str = ""):
    c.text(40, y, title, 13, TEXT2, "bold")
    if note:
        c.text(40 + c.text_width(title, 13, "bold") + 8, y, note, 13, MUTED)


KEY_COLORS = [SURFACE, TEXT, TEXT2, MUTED, GRID, TRACK, WAIT, WAIT_LINE, GOOD, WHITE,
              BLUE, ORANGE, AQUA, YELLOW, MAGENTA, VIOLET, BLUE_TINT]


def _rgb(h: str) -> list[int]:
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def save_gif(frames: list[Image.Image], durations: list[int], name: str):
    # Satu palet global untuk semua frame agar warna tidak berkedip.
    # Warna kunci dipasang lebih dulu supaya tidak "digeser" oleh median-cut.
    n = len(frames)
    picks = [frames[i] for i in sorted({0, n // 4, n // 2, 3 * n // 4, n - 1})]
    w, h = frames[0].size
    sample = Image.new("RGB", (w, h * len(picks)))
    for i, f in enumerate(picks):
        sample.paste(f, (0, h * i))
    free = 256 - len(KEY_COLORS)
    rest = sample.quantize(colors=free, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = [v for k in KEY_COLORS for v in _rgb(k)] + rest.getpalette()[: 3 * free]
    palette += [0] * (768 - len(palette))
    pal = Image.new("P", (1, 1))
    pal.putpalette(palette)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    path = os.path.join(OUT_DIR, name)
    q[0].save(path, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=True)
    print(f"{name:40s} {len(frames):3d} frame  {os.path.getsize(path) / 1024:6.0f} KB")


def timeline_frames(tmax: float, step: float, frame_ms=60, hold_start=700, hold_end=2600):
    ts = [i * step for i in range(int(math.ceil(tmax / step)) + 1)]
    ts[-1] = tmax
    durs = [frame_ms] * len(ts)
    durs[0] = hold_start
    durs[-1] = hold_end
    return ts, durs


# ===================================================== 1. sequential vs paralel
SERVICES = [
    ("book-service", 300, BLUE),
    ("stock-service", 200, ORANGE),
    ("review-service", 400, AQUA),
    ("promo-service", 250, YELLOW),
]


def anim_sequential_vs_parallel():
    W, H = 960, 520
    sc = Scale(220, 900, 1200)
    row_h = 34
    top_a = 92
    rows_a = top_a + 28
    bottom_a = rows_a + row_h * 4 - 12
    top_b = bottom_a + 34
    rows_b = top_b + 28
    bottom_b = rows_b + row_h * 4 - 12

    ts, durs = timeline_frames(1200, 20)
    frames = []
    for t in ts:
        c = Canvas(W, H)
        header(c, "Sequential vs Paralel", "Satu halaman detail buku memanggil 4 service (I/O-bound)", t)
        grid(c, sc, rows_a - 6, bottom_b + 6, 200)

        panel_title(c, top_a, "SEQUENTIAL", "— await satu per satu")
        status_right(c, top_a, "Total ≈ 1150 ms" if t >= 1150 else "berjalan…", t >= 1150)
        y, start = rows_a, 0
        for name, ms, col in SERVICES:
            row_label(c, y + 11, name, f"{ms} ms", color=col)
            segment(c, sc, y, 22, start, start + ms, t, col)
            start += ms
            y += row_h

        panel_title(c, top_b, "PARALEL", "— semua dimulai bersamaan")
        status_right(c, top_b, "Total ≈ 400 ms" if t >= 400 else "berjalan…", t >= 400)
        y = rows_b
        for name, ms, col in SERVICES:
            row_label(c, y + 11, name, f"{ms} ms", color=col)
            segment(c, sc, y, 22, 0, ms, t, col)
            y += row_h

        if t >= 1150:
            c.dashed_vline(sc.x(1150), rows_a - 6, bottom_a + 6, fill=TEXT)
        if t >= 400:
            c.dashed_vline(sc.x(400), rows_b - 6, bottom_b + 6, fill=TEXT)

        axis_labels(c, sc, bottom_b + 14, 200)
        cursor(c, sc, t, [(rows_a - 6, bottom_a + 6), (rows_b - 6, bottom_b + 6)])
        footer(c, "Sequential: latency = Σ semua call   •   Paralel: latency ≈ max(call terlama)", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "01-sequential-vs-parallel.gif")


# ================================================ 2. concurrency vs parallelism
def anim_concurrency_vs_parallelism():
    W, H = 960, 470
    sc = Scale(220, 900, 520)
    tasks = [("Task A", BLUE, "A"), ("Task B", ORANGE, "B"), ("Task C", AQUA, "C")]
    slice_ms, rounds = 40, 4
    slices = []  # (task_index, t0, t1)
    t = 0
    for _ in range(rounds):
        for i in range(3):
            slices.append((i, t, t + slice_ms))
            t += slice_ms
    conc_total = t  # 480
    par_total = slice_ms * rounds  # 160

    top_a = 92
    rows_a = top_a + 28
    core_y = rows_a + 30 * 3
    bottom_a = core_y + 26
    top_b = bottom_a + 30
    rows_b = top_b + 28
    bottom_b = rows_b + 34 * 3 - 8

    ts, durs = timeline_frames(520, 10)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "Concurrency vs Parallelism", "Tiga tugas CPU, masing-masing butuh 160 ms waktu CPU", now)
        grid(c, sc, rows_a - 6, bottom_b + 6, 80)

        panel_title(c, top_a, "CONCURRENCY", "— 1 core, tugas bergantian (time-slicing)")
        status_right(c, top_a, f"Total ≈ {conc_total} ms" if now >= conc_total else "berjalan…",
                     now >= conc_total)
        y = rows_a
        for i, (name, col, letter) in enumerate(tasks):
            row_label(c, y + 10, name, color=col)
            mine = [sl for sl in slices if sl[0] == i]
            first, last = mine[0][1], mine[-1][2]
            # garis tipis = tugas "hidup" tapi sedang menunggu giliran
            if now > first:
                c.line([(sc.x(first), y + 10), (sc.x(min(now, last)), y + 10)], fill=WAIT_LINE, width=1.5)
            for _, s0, s1 in mine:
                if now > s0:
                    c.rect(sc.x(s0), y + 2, sc.x(min(now, s1)), y + 18, fill=col, r=3)
            y += 30
        row_label(c, core_y + 13, "Core 1", "1 core")
        c.rect(sc.x(0), core_y, sc.x(conc_total), core_y + 26, fill=TRACK, r=4)
        for i, s0, s1 in slices:
            if now > s0:
                c.rect(sc.x(s0) + 1, core_y, sc.x(min(now, s1)) - 1, core_y + 26, fill=tasks[i][1], r=4)
                if now >= s1:
                    c.text((sc.x(s0) + sc.x(s1)) / 2, core_y + 13, tasks[i][2], 12, WHITE, "bold", anchor="mm")

        panel_title(c, top_b, "PARALLELISM", "— 3 core, tugas benar-benar berjalan bersamaan")
        status_right(c, top_b, f"Total ≈ {par_total} ms" if now >= par_total else "berjalan…",
                     now >= par_total)
        y = rows_b
        for i, (name, col, letter) in enumerate(tasks):
            row_label(c, y + 13, f"Core {i + 1}", name, color=col)
            c.rect(sc.x(0), y, sc.x(par_total), y + 26, fill=TRACK, r=4)
            if now > 0:
                c.rect(sc.x(0), y, sc.x(min(now, par_total)), y + 26, fill=col, r=4)
                if now >= par_total:
                    c.text((sc.x(0) + sc.x(par_total)) / 2, y + 13, letter, 12, WHITE, "bold", anchor="mm")
            y += 34

        axis_labels(c, sc, bottom_b + 14, 80)
        cursor(c, sc, now, [(rows_a - 6, bottom_a + 6), (rows_b - 6, bottom_b + 6)])
        footer(c, "Concurrency = soal STRUKTUR (menangani banyak hal sekaligus)   •   "
                  "Parallelism = soal EKSEKUSI (mengerjakan banyak hal sekaligus)", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "02-concurrency-vs-parallelism.gif")


# ============================================================= 3. I/O bound
def anim_io_bound():
    W, H = 960, 470
    sc = Scale(220, 900, 460)
    pattern = [("cpu", 0, 20, ""), ("wait", 20, 200, "menunggu DB"), ("cpu", 200, 220, ""),
               ("wait", 220, 380, "menunggu HTTP API"), ("cpu", 380, 400, "")]
    reqs = [("Request A", BLUE, 0), ("Request B", ORANGE, 20), ("Request C", AQUA, 40)]

    top_a = 92
    req_a = top_a + 28
    cpu_a = req_a + 32
    bottom_a = cpu_a + 22
    top_b = bottom_a + 32
    req_b = top_b + 28
    cpu_b = req_b + 30 * 3
    bottom_b = cpu_b + 22

    def cpu_busy(offsets, now):
        busy = 0
        for off in offsets:
            for kind, a, b, _ in pattern:
                if kind == "cpu":
                    busy += max(0, min(now, b + off) - (a + off))
        return busy

    def draw_request(c, y, off, col, now):
        for kind, a, b, lbl in pattern:
            a, b = a + off, b + off
            segment(c, sc, y, 20, a, b, now, col, hatched=(kind == "wait"), label=lbl or None,
                    label_fill=TEXT2)

    def busy_label(c, y, offsets, end, now):
        busy = cpu_busy(offsets, now)
        span = min(now, end)
        pct = 0 if span == 0 else round(100 * busy / span)
        c.text(c.w - 40, y, f"CPU sibuk {busy:>3.0f} / {span:>3.0f} ms ({pct}%)", 13, TEXT2, "mono",
               anchor="ra")

    ts, durs = timeline_frames(460, 8)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "I/O-bound: Lebih Banyak Menunggu daripada Menghitung",
               "Blok warna = CPU bekerja  •  Blok bergaris = thread menunggu I/O (CPU menganggur)", now)
        grid(c, sc, req_a - 6, bottom_b + 6, 40)

        panel_title(c, top_a, "1 REQUEST", "— CPU lebih banyak menganggur")
        busy_label(c, top_a, [0], 400, now)
        row_label(c, req_a + 10, "Request A", color=BLUE)
        draw_request(c, req_a, 0, BLUE, now)
        row_label(c, cpu_a + 11, "CPU (1 core)")
        c.rect(sc.x(0), cpu_a, sc.x(400), cpu_a + 22, fill=TRACK, r=4)
        for kind, a, b, _ in pattern:
            if kind == "cpu" and now > a:
                c.rect(sc.x(a), cpu_a, sc.x(min(now, b)), cpu_a + 22, fill=BLUE, r=3)

        panel_title(c, top_b, "3 REQUEST BERSAMAAN", "— waktu tunggu diisi request lain")
        busy_label(c, top_b, [0, 20, 40], 440, now)
        y = req_b
        for name, col, off in reqs:
            row_label(c, y + 10, name, color=col)
            draw_request(c, y, off, col, now)
            y += 30
        row_label(c, cpu_b + 11, "CPU (1 core)")
        c.rect(sc.x(0), cpu_b, sc.x(440), cpu_b + 22, fill=TRACK, r=4)
        for name, col, off in reqs:
            for kind, a, b, _ in pattern:
                if kind == "cpu" and now > a + off:
                    c.rect(sc.x(a + off), cpu_b, sc.x(min(now, b + off)), cpu_b + 22, fill=col, r=3)

        axis_labels(c, sc, bottom_b + 14, 40)
        cursor(c, sc, now, [(req_a - 6, bottom_a + 6), (req_b - 6, bottom_b + 6)])
        if now >= 440:
            msg = "3 request selesai ≈ 440 ms (bukan 3 × 400 = 1200 ms)"
            c.text(c.w - 40, bottom_b + 36, msg, 13, TEXT, "bold", anchor="ra")
            c.check(c.w - 40 - c.text_width(msg, 13, "bold") - 12, bottom_b + 43.5)
        footer(c, "Pada pekerjaan I/O-bound, bottleneck-nya adalah waktu tunggu — concurrency "
                  "memanfaatkan waktu tunggu itu.", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "03-io-bound.gif")


# ======================================================= 4. fan-out / fan-in
def anim_fan_out_fan_in():
    W, H = 960, 520
    travel = 30
    centers = [154, 244, 334, 424]
    mid = (centers[0] + centers[-1]) / 2
    handler = (40, mid - 40, 210, mid + 40)
    agg = (750, mid - 90, 920, mid + 90)
    svc_x0, svc_x1, svc_h = 390, 590, 70
    total = travel + max(ms for _, ms, _ in SERVICES) + travel  # 460
    tmax = total + 60

    def lerp(p, q, k):
        return p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k

    ts, durs = timeline_frames(tmax, 8)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "Fan-out / Fan-in", "Satu request dipecah ke 4 service, hasilnya digabung kembali", now)

        if now < travel:
            phase = "FAN-OUT  — kirim 4 request sekaligus"
        elif now < travel + 200:
            phase = "PARALEL  — semua service bekerja bersamaan"
        elif now < total:
            phase = "FAN-IN  — hasil datang satu per satu, tunggu yang terakhir"
        else:
            phase = f"SELESAI  — total ≈ {total} ms ≈ service terlama + jaringan"
        c.text(40, 88, phase, 13.5, TEXT, "bold")

        h_out = (handler[2], mid)
        a_in = (agg[0], mid)
        for cy in centers:
            c.line([h_out, (svc_x0, cy)], fill=GRID, width=1.5)
            c.line([(svc_x1, cy), a_in], fill=GRID, width=1.5)

        c.rect(*handler, fill=WHITE, outline=TEXT2, r=8, width=1.2)
        c.text((handler[0] + handler[2]) / 2, handler[1] + 26, "Handler", 15, TEXT, "bold", anchor="mm")
        c.text((handler[0] + handler[2]) / 2, handler[1] + 52, "GET /books/B-001", 11.5, TEXT2, "mono",
               anchor="mm")

        arrived = []
        for (name, ms, col), cy in zip(SERVICES, centers):
            y0, y1 = cy - svc_h / 2, cy + svc_h / 2
            started = now >= travel
            done_at = travel + ms
            c.rect(svc_x0, y0, svc_x1, y1, fill=WHITE, outline=col if started else GRID, r=8, width=1.6)
            c.rect(svc_x0 + 12, y0 + 14, svc_x0 + 22, y0 + 24, fill=col, r=2)
            c.text(svc_x0 + 28, y0 + 19, name, 13, TEXT, "bold", anchor="lm")
            c.text(svc_x1 - 12, y0 + 19, f"{ms} ms", 11.5, TEXT2, "mono", anchor="rm")
            bx0, bx1, by = svc_x0 + 12, svc_x1 - 12, y1 - 24
            c.rect(bx0, by, bx1, by + 10, fill=TRACK, r=5)
            if started:
                k = min(1.0, (now - travel) / ms)
                c.rect(bx0, by, bx0 + (bx1 - bx0) * k, by + 10, fill=col, r=5)
            if now >= done_at:
                c.check(svc_x1 + 16, cy, 7)
            if now < travel:
                px, py = lerp(h_out, (svc_x0, cy), now / travel)
                c.circle(px, py, 6, fill=col, outline=WHITE, width=1.5)
            if done_at <= now < done_at + travel:
                px, py = lerp((svc_x1, cy), a_in, (now - done_at) / travel)
                c.circle(px, py, 6, fill=col, outline=WHITE, width=1.5)
            arrived.append((name, col, now >= done_at + travel))

        all_done = now >= total
        c.rect(*agg, fill=WHITE, outline=GOOD if all_done else TEXT2, r=8, width=1.6 if all_done else 1.2)
        c.text((agg[0] + agg[2]) / 2, agg[1] + 24, "Agregasi", 15, TEXT, "bold", anchor="mm")
        yy = agg[1] + 58
        for name, col, ok in arrived:
            c.rect(agg[0] + 16, yy - 5, agg[0] + 26, yy + 5, fill=col, r=2)
            c.text(agg[0] + 32, yy, name.replace("-service", ""), 12.5, TEXT, anchor="lm")
            if ok:
                c.check(agg[2] - 22, yy, 6)
            else:
                c.text(agg[2] - 14, yy, "…", 13, MUTED, anchor="rm")
            yy += 28
        if all_done:
            c.text((agg[0] + agg[2]) / 2, agg[3] + 22, f"200 OK  •  {total} ms", 13, TEXT, "bold", anchor="mm")

        footer(c, "Titik bergerak = perjalanan jaringan (30 ms)  •  Bar = waktu proses di service  •  "
                  "Agregasi menunggu hasil TERAKHIR", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "04-fan-out-fan-in.gif")


# ============================================================ 5. worker pool
def anim_worker_pool():
    W, H = 960, 490
    durations = [100, 140, 80, 120, 100, 160, 90, 110, 130, 70, 100, 120]
    n_workers = 4
    # jadwal greedy: worker yang kosong lebih dulu mengambil job berikutnya
    free_at = [0] * n_workers
    sched = []  # (job, worker, start, end)
    for j, d in enumerate(durations):
        w = min(range(n_workers), key=lambda i: (free_at[i], i))
        s = free_at[w]
        sched.append((j, w, s, s + d))
        free_at[w] = s + d
    total = max(e for *_, e in sched)
    tmax = total + 40
    fly = 22

    chip_w, chip_h = 84, 30
    q_x, q_y = 40, 136
    d_x, d_y = 744, 136
    w_x0, w_x1 = 300, 680
    w_top, w_h, w_gap = 136, 58, 14

    def slot(base_x, base_y, j):
        col, rowi = j % 2, j // 2
        return base_x + col * (chip_w + 8), base_y + rowi * (chip_h + 10)

    def worker_slot(w):
        return w_x0 + 92, w_top + w * (w_h + w_gap) + (w_h - chip_h) / 2

    def chip(c, x, y, j, style):
        label = f"J{j + 1}"
        if style == "queued":
            c.rect(x, y, x + chip_w, y + chip_h, fill=BLUE_TINT, outline=BLUE, r=6, width=1.2)
            c.text(x + chip_w / 2, y + chip_h / 2, label, 12.5, TEXT, "bold", anchor="mm")
        elif style == "running":
            c.rect(x, y, x + chip_w, y + chip_h, fill=BLUE, r=6)
            c.text(x + chip_w / 2, y + chip_h / 2, label, 12.5, WHITE, "bold", anchor="mm")
        else:  # done
            c.rect(x, y, x + chip_w, y + chip_h, fill=TRACK, r=6)
            c.text(x + 30, y + chip_h / 2, label, 12.5, TEXT2, "bold", anchor="mm")
            c.check(x + chip_w - 18, y + chip_h / 2, 6)

    ts, durs = timeline_frames(tmax, 6)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "Worker Pool (Bounded Concurrency)",
               f"{len(durations)} job dengan durasi berbeda, dikerjakan oleh {n_workers} worker", now)

        queued = [j for j, w, s, e in sched if now < s]
        running = [x for x in sched if x[2] <= now < x[3]]
        done = [x for x in sched if now >= x[3]]
        c.text(40, 86, f"aktif {len(running)}/{n_workers}   •   antrian {len(queued)}   •   selesai {len(done)}",
               13.5, TEXT, "bold")

        c.text(q_x, q_y - 22, "ANTRIAN (channel / queue)", 12, TEXT2, "bold")
        c.text(d_x, d_y - 22, "SELESAI", 12, TEXT2, "bold")
        c.text(w_x0, w_top - 22, "WORKER", 12, TEXT2, "bold")

        for j in range(len(durations)):
            c.rect(*slot(q_x, q_y, j), *[v + d for v, d in zip(slot(q_x, q_y, j), (chip_w, chip_h))],
                   outline=GRID, r=6, width=1)
            c.rect(*slot(d_x, d_y, j), *[v + d for v, d in zip(slot(d_x, d_y, j), (chip_w, chip_h))],
                   outline=GRID, r=6, width=1)

        for w in range(n_workers):
            y0 = w_top + w * (w_h + w_gap)
            c.rect(w_x0, y0, w_x1, y0 + w_h, fill=WHITE, outline=GRID, r=8, width=1.2)
            c.text(w_x0 + 14, y0 + w_h / 2, f"worker-{w + 1}", 13, TEXT, "bold", anchor="lm")
            c.rect(w_x0 + 190, y0 + w_h / 2 - 5, w_x1 - 16, y0 + w_h / 2 + 5, fill=TRACK, r=5)

        for j in queued:
            chip(c, *slot(q_x, q_y, j), j, "queued")

        for idx, (j, w, s, e) in enumerate(sorted(done, key=lambda x: (x[3], x[1]))):
            target = slot(d_x, d_y, idx)
            if now < e + fly:
                k = (now - e) / fly
                src = worker_slot(w)
                chip(c, src[0] + (target[0] - src[0]) * k, src[1] + (target[1] - src[1]) * k, j, "done")
            else:
                chip(c, *target, j, "done")

        for j, w, s, e in running:
            y0 = w_top + w * (w_h + w_gap)
            k = (now - s) / (e - s)
            c.rect(w_x0 + 190, y0 + w_h / 2 - 5, w_x0 + 190 + (w_x1 - 16 - w_x0 - 190) * k,
                   y0 + w_h / 2 + 5, fill=BLUE, r=5)
            c.text(w_x1 - 16, y0 + 10, f"{e - s} ms", 11, TEXT2, "mono", anchor="ra")
            target = worker_slot(w)
            if now < s + fly:
                src = slot(q_x, q_y, j)
                kk = (now - s) / fly
                chip(c, src[0] + (target[0] - src[0]) * kk, src[1] + (target[1] - src[1]) * kk, j, "running")
            else:
                chip(c, *target, j, "running")

        if now >= total:
            msg = f"Selesai ≈ {total} ms   (sequential: {sum(durations)} ms)"
            c.check(w_x0 + 7, w_top + n_workers * (w_h + w_gap) + 9)
            c.text(w_x0 + 20, w_top + n_workers * (w_h + w_gap) + 2, msg, 13, TEXT, "bold")
        footer(c, "Worker yang kosong langsung mengambil job berikutnya — maksimal 4 job berjalan "
                  "bersamaan, sisanya menunggu.", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "05-worker-pool.gif")


# ===================================================== 6. NodeJS event loop
def anim_node_event_loop():
    W, H = 960, 440
    sc = Scale(250, 900, 440)
    reqs = [("A", 200, BLUE), ("B", 300, ORANGE), ("C", 400, AQUA)]
    color_of = {k: col for k, _, col in reqs}
    starts = {"A": (0, 8), "B": (8, 16), "C": (16, 24)}
    callbacks = {"A": (200, 212), "B": (300, 312), "C": (400, 412)}

    top = 128
    main_y = top + 30
    bottom_js = main_y + 26
    top_os = bottom_js + 30
    io_y = top_os + 28
    bottom = io_y + 32 * 3 - 10

    ts, durs = timeline_frames(440, 6)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "NodeJS: Satu Thread JavaScript, Banyak I/O",
               "await Promise.all([getA(), getB(), getC()])", now)
        grid(c, sc, main_y - 6, bottom + 6, 40)

        state = "idle — event loop menunggu event dari OS"
        for k, (a, b) in starts.items():
            if a <= now < b:
                state = f"memanggil get{k}() → I/O diserahkan ke OS"
        for k, (a, b) in callbacks.items():
            if a <= now < b:
                state = f"menjalankan callback {k} (resolve promise)"
        if now >= 412:
            state = "selesai — semua promise resolved"
        c.text(40, 90, "Main thread: ", 13.5, TEXT2, "bold")
        c.text(40 + c.text_width("Main thread: ", 13.5, "bold"), 90, state, 13.5, TEXT)

        panel_title(c, top, "JAVASCRIPT (1 thread)")
        if now >= 412:
            status_right(c, top, "Total ≈ 412 ms (bukan 900 ms)", True)
        row_label(c, main_y + 13, "Main thread", right=230)
        c.rect(sc.x(0), main_y, sc.x(440), main_y + 26, fill=TRACK, r=4)
        for k, (a, b) in list(starts.items()) + list(callbacks.items()):
            if now > a:
                c.rect(sc.x(a), main_y, max(sc.x(min(now, b)), sc.x(a) + 3), main_y + 26, fill=color_of[k], r=3)
                if now >= b and a >= 200:
                    c.text(sc.x(a) + 14, main_y - 9, f"cb {k}", 11, TEXT2, anchor="lm")

        panel_title(c, top_os, "OS KERNEL / LIBUV", "— menunggu I/O tanpa memakai thread JavaScript")
        y = io_y
        for k, ms, col in reqs:
            a = starts[k][1]
            row_label(c, y + 11, f"I/O {k}", f"{ms} ms", color=col, right=230)
            c.rect(sc.x(a), y, sc.x(ms), y + 22, fill=TRACK, r=4)
            if now > a:
                c.rect(sc.x(a), y, sc.x(min(now, ms)), y + 22, fill=col, r=4)
            if now >= ms:  # garis tipis: I/O selesai → callback dijadwalkan di main thread
                c.line([(sc.x(ms), y), (sc.x(ms), bottom_js)], fill=col, width=1.2)
            y += 32

        axis_labels(c, sc, bottom + 14, 40)
        cursor(c, sc, now, [(main_y - 6, bottom_js + 6), (io_y - 6, bottom + 6)])
        footer(c, "Kode JS hanya memulai I/O dan menjalankan callback; menunggunya dikerjakan OS secara "
                  "paralel.", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "06-nodejs-event-loop.gif")


# ============================================ 7. NodeJS CPU-bound vs worker
def anim_node_cpu_blocking():
    W, H = 960, 490
    sc = Scale(250, 900, 800)
    block_end = 750
    workers = [(10, 205), (10, 222), (10, 236), (10, 240)]
    gather = (240, 252)

    top_a = 92
    main_a = top_a + 28
    beat_a = main_a + 44
    bottom_a = beat_a + 10
    top_b = bottom_a + 30
    main_b = top_b + 28
    beat_b = main_b + 44
    work_y = beat_b + 22
    bottom_b = work_y + 28 * 4 - 8

    def heartbeat(c, y, now, blocked_until):
        missed = 0
        for k in range(1, 17):
            tt = k * 50
            x = sc.x(tt)
            if tt > now:
                c.circle(x, y, 5, fill=SURFACE, outline=GRID, width=1.2)
            elif tt < blocked_until:
                c.circle(x, y, 5, fill=SURFACE, outline=MAGENTA, width=1.6)  # tick terlewat
                missed += 1
            else:
                c.circle(x, y, 5, fill=TEXT2)
        return missed

    ts, durs = timeline_frames(800, 12)
    frames = []
    for now in ts:
        c = Canvas(W, H)
        header(c, "NodeJS: CPU-bound Membekukan Event Loop",
               "countPrimes(0, 8.000.000) di main thread vs dibagi ke worker_threads", now)
        grid(c, sc, main_a - 6, bottom_b + 6, 100)

        panel_title(c, top_a, "DI MAIN THREAD", "— Promise tidak membantu, JS tetap 1 thread")
        row_label(c, main_a + 13, "Main thread", right=230)
        segment(c, sc, main_a, 26, 0, block_end, now, MAGENTA, label="countPrimes() — blocking", label_fill=TEXT)
        row_label(c, beat_a, "setInterval 50ms", right=230)
        missed = heartbeat(c, beat_a, now, block_end)
        status = f"≈ {block_end} ms  •  tick terlewat: {missed}" if now >= block_end else f"tick terlewat: {missed}"
        c.text(c.w - 40, top_a, status, 13, TEXT if now >= block_end else TEXT2, "bold", anchor="ra")

        panel_title(c, top_b, "DENGAN worker_threads", "— komputasi di thread lain, event loop tetap responsif")
        status_right(c, top_b, f"≈ {gather[1]} ms  •  tick terlewat: 0" if now >= gather[1] else "berjalan…",
                     now >= gather[1])
        row_label(c, main_b + 13, "Main thread", right=230)
        c.rect(sc.x(0), main_b, sc.x(800), main_b + 26, fill=TRACK, r=4)
        for a, b in [(0, 10), gather]:
            if now > a:
                c.rect(sc.x(a), main_b, max(sc.x(min(now, b)), sc.x(a) + 3), main_b + 26, fill=BLUE, r=3)
        row_label(c, beat_b, "setInterval 50ms", right=230)
        heartbeat(c, beat_b, now, 0)
        y = work_y
        for i, (a, b) in enumerate(workers):
            row_label(c, y + 10, f"worker {i + 1}", "1 core", color=MAGENTA, right=230)
            segment(c, sc, y, 20, a, b, now, MAGENTA)
            y += 28

        axis_labels(c, sc, bottom_b + 14, 100)
        cursor(c, sc, now, [(main_a - 6, bottom_a + 6), (main_b - 6, bottom_b + 6)])
        footer(c, "Lingkaran bergaris merah muda = tick yang terlambat karena event loop terblokir  •  "
                  "durasi = ilustrasi dari benchmark", H - 34)
        frames.append(c.frame())
    save_gif(frames, durs, "07-nodejs-cpu-blocking.gif")


if __name__ == "__main__":
    anim_sequential_vs_parallel()
    anim_concurrency_vs_parallelism()
    anim_io_bound()
    anim_fan_out_fan_in()
    anim_worker_pool()
    anim_node_event_loop()
    anim_node_cpu_blocking()
