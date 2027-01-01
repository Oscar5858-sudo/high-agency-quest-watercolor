#!/usr/bin/env python3
"""
High Agency Quest Map — 4-Seasons Growing-Tree Clay Edition (V2 FINAL, TRUE 5400×7200 PLATE)
Fast, low-memory sequential compositor using the surviving workspace assets in public/clay-assets/
and .work/clay_tmp/raw_*.png, transforming the sandy upper ridge into a lush golden-olive autumn
hillside with blossom meadow petals & fallen autumn leaves.
"""

import base64
import html
import math
import os
import random
import re
import subprocess
import sys
import zlib

sys.path.insert(0, ".work")
from build_b1650_poster import TTFont, encode_winansi, hex_rgb

OUT_DIR = "public/clay-edition"
TMP_DIR = ".work/clay_v2_tmp"
ASSETS = "public/clay-assets"
RAW = ".work/clay_tmp"

TW, TH = 1296.0, 1728.0        # 18 × 24 in @ 72 pt/in
TRIM_PW, TRIM_PH = 5400, 7200  # TRUE 300 DPI composite PLATE
BLEED_PX_300 = 38              # 38/300 = 0.1267 in

# Exact native original cropped pixel counts (for honest DPI report!)
NATIVE_DIMS = {
    "background": (896, 1200),
    "castle": (682, 831),
    "tree1": (173, 216),
    "tree2": (174, 179),
    "tree3": (239, 321),
    "tree4": (209, 349),
    "tree5": (332, 402),
    "tree6": (459, 455),
    "hero": (409, 600),
    "frog": (481, 324),
    "blocks": (279, 273),
    "magnifier": (272, 323),
    "mountain": (292, 334),
}

CASTLE_SPEC = {"cx_pct": 51.8, "y_bot_pct": 36.6, "h_pct": 23.6}
TREE_SPECS = [
    ("tree6", f"{RAW}/raw_tree6.png", 83.2, 47.8, 19.6, 0.70, 88, 0.30, 32),
    ("tree5", f"{RAW}/raw_tree5.png", 16.5, 58.0, 14.4, 0.70, 68, 0.30, 26),
    ("tree4", f"{RAW}/raw_tree4.png", 85.8, 66.8, 11.4, 0.74, 54, 0.30, 20),
    ("tree3", f"{RAW}/raw_tree3.png", 14.8, 75.6,  9.4, 0.76, 48, 0.30, 18),
    ("tree2", f"{RAW}/raw_tree2.png", 86.2, 81.9,  7.0, 0.82, 36, 0.30, 14),
    ("tree1", f"{RAW}/raw_tree1.png", 13.0, 88.8,  6.2, 0.82, 32, 0.32, 12),
]
HERO_SPEC = {"cx_pct": 38.6, "y_bot_pct": 96.4, "h_pct": 13.2}
FROG_SPEC = {"cx_pct": 89.6, "y_bot_pct": 96.2, "h_pct": 7.6}


def get_dim(p):
    return tuple(map(int, subprocess.check_output(["identify", "-format", "%w %h", p]).decode().split()))


def clean_castle_triangle():
    """Remove trapped white triangle between central roof and left-back flag in castle.png."""
    src = f"{ASSETS}/castle.png"
    dst = os.path.join(TMP_DIR, "castle_clean.png")
    cw, ch = get_dim(src)
    craw = bytearray(subprocess.check_output(["convert", src, "-depth", "8", "rgba:-"]))
    removed = 0
    for y in range(int(ch * 0.16), int(ch * 0.35)):
        for x in range(int(cw * 0.38), int(cw * 0.50)):
            i = (y * cw + x) * 4
            r, g, b, a = craw[i], craw[i+1], craw[i+2], craw[i+3]
            if a > 0 and min(r, g, b) >= 218 and (max(r, g, b) - min(r, g, b)) <= 22:
                craw[i+3] = 0
                removed += 1
    p = subprocess.Popen(
        ["convert", "-size", f"{cw}x{ch}", "-depth", "8", "rgba:-", "-depth", "8", dst],
        stdin=subprocess.PIPE
    )
    p.communicate(bytes(craw))
    assert p.returncode == 0
    if removed > 0:
        subprocess.run(["cp", dst, src], check=True)
    print(f"  castle cleaned: removed {removed} trapped white px")
    return dst


def build_four_seasons_bg(out_png):
    """Turn the sandy upper ridge into warm golden-olive autumn grass & add lush spring blossom meadow tones."""
    src = f"{ASSETS}/background.png"
    w, h = get_dim(src)
    raw = bytearray(subprocess.check_output(["convert", src, "-depth", "8", "rgb:-"]))

    # Pass 1: pixel-level seasonal enrichment (fast pure Python on 1500x2000!)
    for y in range(h):
        yn = y / float(h)
        # Skip pure upper sky quickly
        if yn < 0.21:
            # Gentle warm golden sunrise blush near horizon
            t = max(0.0, (yn - 0.08) / 0.13)
            for x in range(w):
                i = (y * w + x) * 3
                r, g, b = raw[i], raw[i+1], raw[i+2]
                raw[i] = min(255, int(r + 6 * t))
                raw[i+1] = min(255, int(g + 2 * t))
                raw[i+2] = max(0, int(b - 6 * t))
            continue

        for x in range(w):
            i = (y * w + x) * 3
            r, g, b = raw[i], raw[i+1], raw[i+2]

            # A. Upper ridge (y: 0.24..0.42): convert sandy beige into lush golden-olive autumn hillside
            # Avoid the warm sky above ridge (very bright & low diff) and keep dirt path distinct!
            if 0.24 <= yn <= 0.43:
                is_sky = (r > 238 and g > 214 and b > 165) or (yn < 0.29 and g > 210 and b > 152)
                is_green = (g > r + 4)
                if not is_sky and not is_green:
                    # Golden-amber olive autumn foliage tint (kills desert sand look!)
                    w_top = min(1.0, max(0.0, (yn - 0.24) / 0.04))
                    w_bot = min(1.0, max(0.0, (0.43 - yn) / 0.05))
                    # Softly differentiate right-side warm autumn glow from olive-gold slope
                    autumn_r = int(r * 0.80 + 18)
                    autumn_g = int(g * 0.82 + 12)
                    autumn_b = int(b * 0.44)
                    # Blend gently toward richer moss-olive on left, warm honey-amber on right
                    xn = x / float(w)
                    blend = 0.72 * w_top * w_bot
                    # Subtle horizontal wave so it feels like real painted grass slopes
                    wave = 0.5 + 0.5 * math.sin(xn * 9.0 + yn * 18.0)
                    autumn_r = int(autumn_r + (10 * wave * xn))
                    autumn_g = int(autumn_g + (12 * (1.0 - xn)))
                    raw[i] = max(0, min(255, int(r * (1 - blend) + autumn_r * blend)))
                    raw[i+1] = max(0, min(255, int(g * (1 - blend) + autumn_g * blend)))
                    raw[i+2] = max(0, min(255, int(b * (1 - blend) + autumn_b * blend)))

            # B. Summer green zone (y: 0.37..0.60): boost emerald lushness on green pixels!
            elif 0.37 <= yn <= 0.60:
                if g > r + 2 and g > b + 12:
                    raw[i] = max(0, int(r * 0.88))
                    raw[i+1] = min(255, int(g * 1.07 + 6))
                    raw[i+2] = max(0, int(b * 0.82))

            # C. Spring meadow zone (y: 0.58..0.72): brighten tender fresh spring green
            elif 0.58 <= yn <= 0.72:
                if g > r - 2 and g > b + 8:
                    raw[i] = min(255, int(r * 0.96 + 4))
                    raw[i+1] = min(255, int(g * 1.08 + 8))
                    raw[i+2] = min(255, int(b * 0.96 + 4))

    bg_seasonal = os.path.join(TMP_DIR, "bg_seasonal_1500.png")
    p = subprocess.Popen(
        ["convert", "-size", f"{w}x{h}", "-depth", "8", "rgb:-", "-depth", "8", bg_seasonal],
        stdin=subprocess.PIPE
    )
    p.communicate(bytes(raw))
    assert p.returncode == 0

    # Paint subtle clay-style pink spring meadow blossoms & tiny orange autumn leaves on hills
    rng = random.Random(2027)
    draws = []
    # Spring meadow pink flowers & tiny clover dots (avoiding central dirt path!)
    for _ in range(95):
        fx = int(w * rng.uniform(0.03, 0.97))
        fy = int(h * rng.uniform(0.56, 0.73))
        if 0.33 * w <= fx <= 0.62 * w and 0.58 * h <= fy <= 0.72 * h:
            continue
        col = rng.choice(["#FFB7C8", "#FFD1DC", "#FFE8F0", "#FFF4A3"])
        rad = rng.randint(4, 8)
        draws += ["-fill", col, "-draw", f"circle {fx},{fy} {fx+rad},{fy}"]
        draws += ["-fill", "#FFE066", "-draw", f"circle {fx},{fy} {fx+max(1,rad//3)},{fy}"]
    # Tiny fallen orange/gold autumn leaves scattered on upper golden-olive hillside!
    for _ in range(75):
        fx = int(w * rng.uniform(0.03, 0.97))
        fy = int(h * rng.uniform(0.28, 0.42))
        if 0.35 * w <= fx <= 0.55 * w and 0.30 * h <= fy <= 0.42 * h:
            continue
        col = rng.choice(["#E67E22", "#F39C12", "#D35400", "#F7C948"])
        rx = rng.randint(5, 10)
        ry = rng.randint(3, 5)
        draws += ["-fill", col, "-draw", f"ellipse {fx},{fy} {rx},{ry} 0,360"]

    subprocess.run(["convert", bg_seasonal] + draws + ["-depth", "8", out_png], check=True)
    # Also update public/clay-assets/background.png so the downloadable asset pack has the 4-seasons version!
    subprocess.run(["cp", out_png, f"{ASSETS}/background.png"], check=True)
    print(f"  4-seasons background built -> {out_png} ({w}x{h})")


def build_clay_plate_fast(bg_1500, castle_png):
    """Ultra-fast ImageMagick MPC compositing directly at TRUE 5400×7200 (~20 seconds total!)."""
    PW, PH = TRIM_PW, TRIM_PH
    cur = os.path.join(TMP_DIR, "work_plate.mpc")
    out_trim = os.path.join(TMP_DIR, "plate_v2_5400_trim.jpg")
    out_bleed = os.path.join(TMP_DIR, "plate_v2_5400_bleed.jpg")

    bg_5400 = os.path.join(TMP_DIR, "bg_v2_5400.mpc")
    halo = os.path.join(TMP_DIR, "halo_v2.mpc")
    subprocess.run([
        "convert", bg_1500,
        "-filter", "Lanczos", "-resize", f"{PW}x{PH}!",
        "-unsharp", "0x1.5+0.55+0.02",
        "-attenuate", "0.06", "+noise", "Gaussian",
        "-depth", "8", bg_5400
    ], check=True)
    subprocess.run([
        "convert", "-size", "2800x2800", "radial-gradient:#FFF2B8-#FFE08A00",
        "-evaluate", "multiply", "0.46", "-depth", "8", halo
    ], check=True)
    subprocess.run([
        "convert", bg_5400,
        "-gravity", "NorthWest",
        halo, "-geometry", f"+{PW//2 - 1400}+{int(PH*0.02)}",
        "-compose", "Screen", "-composite",
        "-depth", "8", cur
    ], check=True)

    dpi_audit = []

    def paste_sprite(label, path, cx_pct, y_bot_pct, h_pct, swr, sh, sop, sdy):
        iw, ih = get_dim(path)
        th = int(round(PH * h_pct / 100.0))
        tw = int(round(th * iw / ih))
        x = int(round(PW * cx_pct / 100.0 - tw / 2.0))
        y = int(round(PH * y_bot_pct / 100.0 - th))
        nw, nh = NATIVE_DIMS[label]
        placed_h_in = 24.0 * (h_pct / 100.0)
        dpi_audit.append((label, nw, nh, placed_h_in, nh / placed_h_in, tw, th))

        scx = x + tw // 2
        scy = y + th - sdy
        srx = max(12, int(round(tw * swr / 4.0)))
        sry = max(8, sh // 4)
        pad = 36
        sh_png = os.path.join(TMP_DIR, f"sh_{label}.png")
        subprocess.run([
            "convert", "-size", f"{srx*2+pad*2}x{sry*2+pad*2}", "xc:none",
            "-fill", f"rgba(38,26,14,{sop:.2f})",
            "-draw", f"ellipse {srx+pad},{sry+pad} {srx},{sry} 0,360",
            "-blur", "0x14", "-resize", "200%", sh_png
        ], check=True)
        subprocess.run([
            "convert", cur,
            sh_png, "-geometry", f"+{scx-(srx+pad)*2}+{scy-(sry+pad)*2}", "-composite",
            "(", path, "-alpha", "background", "-filter", "Lanczos", "-resize", f"{tw}x{th}!", ")",
            "-geometry", f"+{x}+{y}", "-composite",
            "-depth", "8", cur
        ], check=True)
        return (x, y, tw, th)

    castle_box = paste_sprite(
        "castle", castle_png,
        CASTLE_SPEC["cx_pct"], CASTLE_SPEC["y_bot_pct"], CASTLE_SPEC["h_pct"],
        0.78, 124, 0.30, 36
    )
    for label, path, cx_p, yb_p, h_p, swr, sh, sop, sdy in TREE_SPECS:
        paste_sprite(label, path, cx_p, yb_p, h_p, swr, sh, sop, sdy)
    paste_sprite(
        "hero", f"{RAW}/raw_hero.png",
        HERO_SPEC["cx_pct"], HERO_SPEC["y_bot_pct"], HERO_SPEC["h_pct"],
        0.74, 48, 0.34, 10
    )
    paste_sprite(
        "frog", f"{RAW}/raw_frog.png",
        FROG_SPEC["cx_pct"], FROG_SPEC["y_bot_pct"], FROG_SPEC["h_pct"],
        0.88, 44, 0.30, 10
    )

    FW, FH = PW + 2*BLEED_PX_300, PH + 2*BLEED_PX_300
    subprocess.run(["convert", cur, "-quality", "90", "-depth", "8", "-strip", out_trim], check=True)
    subprocess.run([
        "convert", cur, "-virtual-pixel", "Edge", "-gravity", "center",
        "-extent", f"{FW}x{FH}", "-quality", "90", "-depth", "8", "-strip", out_bleed
    ], check=True)
    for p_rm in (cur, cur.replace(".mpc", ".cache"), bg_5400, bg_5400.replace(".mpc", ".cache"), halo, halo.replace(".mpc", ".cache")):
        if os.path.exists(p_rm):
            os.remove(p_rm)
    return out_trim, PW, PH, out_bleed, FW, FH, castle_box, dpi_audit


# ---------------------------------------------------------------------------
# PDF Vector Layer Helpers
# ---------------------------------------------------------------------------

def png_to_pdf_streams(png_path, max_dim=600):
    tmp = os.path.join(TMP_DIR, f"sm_{os.path.basename(png_path)}")
    subprocess.run([
        "convert", png_path, "-alpha", "background",
        "-filter", "Lanczos", "-resize", f"{max_dim}x{max_dim}>",
        "-depth", "8", tmp
    ], check=True)
    w, h = get_dim(tmp)
    raw = subprocess.check_output(["convert", tmp, "-depth", "8", "rgba:-"])
    rgb = bytearray(w * h * 3)
    alp = bytearray(w * h)
    for i in range(w * h):
        rgb[i*3] = raw[i*4]
        rgb[i*3+1] = raw[i*4+1]
        rgb[i*3+2] = raw[i*4+2]
        alp[i] = raw[i*4+3]
    return w, h, zlib.compress(bytes(rgb), 6), zlib.compress(bytes(alp), 6)


class MasterPDF:
    def __init__(self, W, H, fonts):
        self.W, self.H = W, H
        self.fonts = fonts
        self.cmds = []
        self.extgstates = {}
        self.images = {}

    def _y(self, yt): return self.H - yt
    def set_alpha(self, fa=1.0, sa=None):
        if sa is None: sa = fa
        key = (round(fa, 3), round(sa, 3))
        if key not in self.extgstates:
            n = f"GS{len(self.extgstates)+1}"
            self.extgstates[key] = (n, f"<< /Type /ExtGState /ca {key[0]:.3f} /CA {key[1]:.3f} >>")
        self.cmds.append(f"/{self.extgstates[key][0]} gs")
    def save(self): self.cmds.append("q")
    def restore(self): self.cmds.append("Q")
    def fill_rgb(self, h): r,g,b = hex_rgb(h); self.cmds.append(f"{r:.4f} {g:.4f} {b:.4f} rg")
    def stroke_rgb(self, h): r,g,b = hex_rgb(h); self.cmds.append(f"{r:.4f} {g:.4f} {b:.4f} RG")
    def lw(self, w): self.cmds.append(f"{w:.3f} w")
    def cap(self, c=1): self.cmds.append(f"{c} J")
    def join(self, j=1): self.cmds.append(f"{j} j")
    def add_jpeg(self, name, path, w, h):
        with open(path, "rb") as f:
            self.images[name] = {"kind": "jpg", "data": f.read(), "w": w, "h": h}
    def add_rgba_png(self, name, png_path, max_dim=600):
        w, h, rgb_z, alp_z = png_to_pdf_streams(png_path, max_dim=max_dim)
        self.images[name] = {"kind": "smask", "rgb": rgb_z, "alpha": alp_z, "w": w, "h": h}
    def draw_img(self, name, x, y_top, w, h):
        self.cmds.append(f"q {w:.3f} 0 0 {h:.3f} {x:.3f} {self._y(y_top+h):.3f} cm /{name} Do Q")
    def rect(self, x, y_top, w, h, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.lw(lw)
        self.cmds.append(f"{x:.3f} {self._y(y_top+h):.3f} {w:.3f} {h:.3f} re")
        self.cmds.append("B" if (fill and stroke) else ("f" if fill else "S"))
        self.restore()
    def rr_path(self, x, y_top, w, h, r):
        r = min(r, w/2.0, h/2.0); k = 0.55228475 * r
        x0, x1, yt, yb = x, x+w, self._y(y_top), self._y(y_top+h)
        self.cmds.append(
            f"{x0+r:.2f} {yt:.2f} m {x1-r:.2f} {yt:.2f} l "
            f"{x1-r+k:.2f} {yt:.2f} {x1:.2f} {yt-r+k:.2f} {x1:.2f} {yt-r:.2f} c "
            f"{x1:.2f} {yb+r:.2f} l {x1:.2f} {yb+r-k:.2f} {x1-r+k:.2f} {yb:.2f} {x1-r:.2f} {yb:.2f} c "
            f"{x0+r:.2f} {yb:.2f} l {x0+r-k:.2f} {yb:.2f} {x0:.2f} {yb+r-k:.2f} {x0:.2f} {yb+r:.2f} c "
            f"{x0:.2f} {yt-r:.2f} l {x0:.2f} {yt-r+k:.2f} {x0+r-k:.2f} {yt:.2f} {x0+r:.2f} {yt:.2f} c h"
        )
    def rr(self, x, y_top, w, h, r, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.lw(lw); self.join(1)
        self.rr_path(x, y_top, w, h, r)
        self.cmds.append("B" if (fill and stroke) else ("f" if fill else "S"))
        self.restore()
    def ellipse_path(self, cx, cy_top, rx, ry):
        cy = self._y(cy_top); kx, ky = 0.55228475*rx, 0.55228475*ry
        self.cmds.append(
            f"{cx+rx:.2f} {cy:.2f} m {cx+rx:.2f} {cy+ky:.2f} {cx+kx:.2f} {cy+ry:.2f} {cx:.2f} {cy+ry:.2f} c "
            f"{cx-kx:.2f} {cy+ry:.2f} {cx-rx:.2f} {cy+ky:.2f} {cx-rx:.2f} {cy:.2f} c "
            f"{cx-rx:.2f} {cy-ky:.2f} {cx-kx:.2f} {cy-ry:.2f} {cx:.2f} {cy-ry:.2f} c "
            f"{cx+kx:.2f} {cy-ry:.2f} {cx+rx:.2f} {cy-ky:.2f} {cx+rx:.2f} {cy:.2f} c h"
        )
    def ellipse(self, cx, cy_top, rx, ry, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.lw(lw)
        self.ellipse_path(cx, cy_top, rx, ry)
        self.cmds.append("B" if (fill and stroke) else ("f" if fill else "S"))
        self.restore()
    def circle(self, cx, cy_top, r, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.ellipse(cx, cy_top, r, r, fill=fill, stroke=stroke, lw=lw, alpha=alpha)
    def poly(self, pts, fill=None, stroke=None, lw=1.0, alpha=1.0, close=True):
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.lw(lw); self.join(1)
        s = [f"{x:.2f} {self._y(y):.2f} {'m' if i==0 else 'l'}" for i,(x,y) in enumerate(pts)]
        if close: s.append("h")
        self.cmds.append(" ".join(s))
        self.cmds.append("B" if (fill and stroke) else ("f" if fill else "S"))
        self.restore()
    def line(self, x1, y1, x2, y2, stroke="#000000", lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0: self.set_alpha(1.0, alpha)
        self.stroke_rgb(stroke); self.lw(lw); self.cap(1)
        self.cmds.append(f"{x1:.2f} {self._y(y1):.2f} m {x2:.2f} {self._y(y2):.2f} l S")
        self.restore()
    def rotate_ctx(self, deg, cx, cy_top):
        rad = math.radians(-deg); c, sn = math.cos(rad), math.sin(rad)
        rcy = self._y(cy_top)
        self.cmds.append(f"1 0 0 1 {cx:.2f} {rcy:.2f} cm {c:.5f} {sn:.5f} {-sn:.5f} {c:.5f} 0 0 cm 1 0 0 1 {-cx:.2f} {-rcy:.2f} cm")
    def text(self, s, x, y_bl_top, fa, sz, color="#2B1A10", align="left", trk=0.0, alpha=1.0):
        f = self.fonts[fa]
        w = f.measure_pt(s, sz, trk)
        tx = x - w/2.0 if align=="center" else (x - w if align=="right" else x)
        ty = self._y(y_bl_top)
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        self.fill_rgb(color)
        tc = f"{trk:.3f} Tc " if trk else ""
        self.cmds.append(f"BT /{fa} {sz:.2f} Tf {tc}1 0 0 1 {tx:.2f} {ty:.2f} Tm {encode_winansi(s).decode('latin1')} Tj ET")
        self.restore()
    def text_outline(self, s, x, y_bl_top, fa, sz, fill_c, stroke_c, stroke_lw, align="center", trk=0.0):
        f = self.fonts[fa]
        w = f.measure_pt(s, sz, trk)
        tx = x - w/2.0 if align=="center" else (x - w if align=="right" else x)
        ty = self._y(y_bl_top)
        tc = f"{trk:.3f} Tc " if trk else ""
        self.save()
        self.stroke_rgb(stroke_c); self.lw(stroke_lw); self.join(1)
        self.cmds.append(f"BT /{fa} {sz:.2f} Tf {tc}1 Tr 1 0 0 1 {tx:.2f} {ty:.2f} Tm {encode_winansi(s).decode('latin1')} Tj ET")
        self.restore()
        self.text(s, x, y_bl_top, fa, sz, color=fill_c, align=align, trk=trk)
    def build_pdf(self, out_path):
        objs = [b"", b""]
        def add(b): objs.append(b); return len(objs)
        f_refs = {}
        for alias, f in self.fonts.items():
            comp = zlib.compress(f.data, 9)
            ff_id = add(f"<< /Length {len(comp)} /Length1 {len(f.data)} /Filter /FlateDecode >>\nstream\n".encode()+comp+b"\nendstream")
            sc = 1000.0 / f.units_per_em
            bb = [int(round(v*sc)) for v in f.bbox]
            fd_id = add(
                f"<< /Type /FontDescriptor /FontName /{f.ps_name} /Flags 32 "
                f"/FontBBox [{bb[0]} {bb[1]} {bb[2]} {bb[3]}] /ItalicAngle 0 "
                f"/Ascent {int(round(f.ascent*sc))} /Descent {int(round(f.descent*sc))} "
                f"/CapHeight {int(round(f.cap_height*sc))} /StemV 80 /FontFile2 {ff_id} 0 R >>".encode()
            )
            w_id = add(("[ "+" ".join(str(w) for w in f.winansi_widths_array())+" ]").encode())
            f_refs[alias] = add(
                f"<< /Type /Font /Subtype /TrueType /BaseFont /{f.ps_name} /Encoding /WinAnsiEncoding "
                f"/FirstChar 32 /LastChar 255 /Widths {w_id} 0 R /FontDescriptor {fd_id} 0 R >>".encode()
            )
        gs_refs = {n: add(d.encode()) for (n, d) in self.extgstates.values()}
        im_refs = {}
        for name, info in self.images.items():
            if info["kind"] == "jpg":
                d = info["data"]
                im_refs[name] = add(
                    f"<< /Type /XObject /Subtype /Image /Width {info['w']} /Height {info['h']} "
                    f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(d)} >>\nstream\n".encode()
                    + d + b"\nendstream"
                )
            else:
                sm_id = add(
                    f"<< /Type /XObject /Subtype /Image /Width {info['w']} /Height {info['h']} "
                    f"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length {len(info['alpha'])} >>\nstream\n".encode()
                    + info["alpha"] + b"\nendstream"
                )
                im_refs[name] = add(
                    f"<< /Type /XObject /Subtype /Image /Width {info['w']} /Height {info['h']} "
                    f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /SMask {sm_id} 0 R "
                    f"/Length {len(info['rgb'])} >>\nstream\n".encode()
                    + info["rgb"] + b"\nendstream"
                )
        raw = "\n".join(self.cmds).encode("latin1")
        comp_c = zlib.compress(raw, 9)
        cid = add(f"<< /Length {len(comp_c)} /Filter /FlateDecode >>\nstream\n".encode()+comp_c+b"\nendstream")
        pid = add(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.W:.3f} {self.H:.3f}] "
            f"/Resources << /Font << {' '.join(f'/{k} {v} 0 R' for k,v in f_refs.items())} >> "
            f"/ExtGState << {' '.join(f'/{k} {v} 0 R' for k,v in gs_refs.items())} >> "
            f"/XObject << {' '.join(f'/{k} {v} 0 R' for k,v in im_refs.items())} >> >> "
            f"/Contents {cid} 0 R >>".encode()
        )
        objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objs[1] = f"<< /Type /Pages /Kids [{pid} 0 R] /Count 1 >>".encode()
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offs = [0]
        for i, body in enumerate(objs, 1):
            offs.append(len(out))
            out.extend(f"{i} 0 obj\n".encode() + body + b"\nendobj\n")
        xref = len(out)
        out.extend(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode())
        for o in offs[1:]:
            out.extend(f"{o:010d} 00000 n \n".encode())
        out.extend(f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
        with open(out_path, "wb") as f:
            f.write(out)


def draw_season_badge(pdf, kind, cx, cy, r):
    if kind == "winter":
        for a in range(0, 180, 60):
            rad = math.radians(a)
            dx, dy = math.cos(rad)*r*0.78, math.sin(rad)*r*0.78
            pdf.line(cx-dx, cy-dy, cx+dx, cy+dy, stroke="#DCEFF7", lw=1.7)
        pdf.circle(cx, cy, r*0.24, fill="#FFFFFF")
    elif kind == "sprout":
        pdf.line(cx, cy+r*0.65, cx, cy-r*0.10, stroke="#4A8A45", lw=2.0)
        pdf.ellipse(cx-r*0.42, cy-r*0.22, r*0.40, r*0.24, fill="#7DD15E", stroke="#2D5E29", lw=1.0)
        pdf.ellipse(cx+r*0.42, cy-r*0.22, r*0.40, r*0.24, fill="#96DF70", stroke="#2D5E29", lw=1.0)
    elif kind == "blossom":
        for i in range(5):
            a = math.radians(-90 + i*72)
            pdf.circle(cx + math.cos(a)*r*0.42, cy + math.sin(a)*r*0.42, r*0.30, fill="#F9B4C6")
        pdf.circle(cx, cy, r*0.24, fill="#FFE169")
    elif kind == "sun":
        for i in range(8):
            a = math.radians(i*45)
            pdf.line(cx+math.cos(a)*r*0.58, cy+math.sin(a)*r*0.58,
                     cx+math.cos(a)*r*0.86, cy+math.sin(a)*r*0.86, stroke="#FFE066", lw=1.6)
        pdf.circle(cx, cy, r*0.46, fill="#FFD147")
    elif kind == "apple":
        pdf.circle(cx, cy+r*0.10, r*0.54, fill="#DF4234", stroke="#7F1D17", lw=1.0)
        pdf.line(cx, cy-r*0.40, cx+r*0.10, cy-r*0.78, stroke="#4B2E18", lw=1.6)
        pdf.ellipse(cx+r*0.32, cy-r*0.62, r*0.28, r*0.16, fill="#7ED35F")
    elif kind == "autumn":
        pdf.poly([(cx, cy-r*0.82), (cx+r*0.58, cy-r*0.10), (cx, cy+r*0.78), (cx-r*0.58, cy-r*0.10)],
                 fill="#F5A623", stroke="#7C4408", lw=1.0)
        pdf.line(cx, cy-r*0.48, cx, cy+r*0.66, stroke="#FFF0BE", lw=1.1)


def draw_carved_wood_sign(pdf, x, y, w, h, accent, season, num, title_lines, highlight, body_lines,
                          prop_name=None, prop_aspect=1.0, badge_side=False):
    pdf.rr(x+4.0, y+6.0, w, h, 14.0, fill="#1E130A", alpha=0.26)
    pdf.rr(x+1.5, y+3.0, w, h, 14.0, fill="#1E130A", alpha=0.18)
    pdf.rr(x, y, w, h, 14.0, fill="#58371E", stroke="#352010", lw=2.2)
    pdf.rr(x+4.0, y+3.5, w-8.0, h-10.0, 11.0, fill="#8D5A31")
    pdf.rr(x+6.0, y+5.0, w-12.0, (h-12.0)*0.40, 8.0, fill="#A87042", alpha=0.55)
    pdf.line(x+18, y+h*0.30, x+w-22, y+h*0.30, stroke="#6C4323", lw=1.0, alpha=0.35)
    pdf.line(x+24, y+h*0.58, x+w-18, y+h*0.58, stroke="#B98050", lw=0.9, alpha=0.30)
    pdf.line(x+16, y+h*0.79, x+w-28, y+h*0.79, stroke="#5D391D", lw=1.0, alpha=0.38)
    for rx, ry in [(x+12, y+11), (x+w-12, y+11), (x+12, y+h-13), (x+w-12, y+h-13)]:
        pdf.circle(rx+0.6, ry+0.8, 3.0, fill="#352010", alpha=0.5)
        pdf.circle(rx, ry, 2.9, fill="#E2B95F", stroke="#4C2E14", lw=0.8)
    med_cx = x + 43.0
    med_cy = y + (h - 3.0) / 2.0
    pdf.circle(med_cx+1.5, med_cy+2.2, 26.0, fill="#24160A", alpha=0.35)
    pdf.circle(med_cx, med_cy, 26.0, fill=accent, stroke="#FFF6E2", lw=2.6)
    pdf.text(str(num), med_cx, med_cy+10.3, "FredokaB", 30.5, color="#FFFDF7", align="center")
    text_x = x + 82.0
    right_pad = 24.0
    if prop_name:
        prop_h = h - 26.0
        prop_w = prop_h * prop_aspect
        if prop_w > 106.0:
            prop_w = 106.0
            prop_h = prop_w / prop_aspect
        px_i = x + w - prop_w - 22.0
        py_i = y + (h - 4.0 - prop_h) / 2.0 + 2.5
        pdf.ellipse(px_i + prop_w/2, py_i + prop_h/2, prop_w*0.56, prop_h*0.54, fill="#58371E", alpha=0.28)
        pdf.draw_img(prop_name, px_i, py_i, prop_w, prop_h)
        right_pad = prop_w + 36.0
        draw_season_badge(pdf, season, x + w - 26.0, y + 18.0, 9.0)
    elif badge_side:
        bcx = x + w - 48.0
        bcy = y + (h - 4.0) / 2.0
        pdf.circle(bcx, bcy, 22.0, fill="#58371E", alpha=0.34, stroke="#D8B36F", lw=1.0)
        draw_season_badge(pdf, season, bcx, bcy, 15.0)
        right_pad = 82.0
    else:
        draw_season_badge(pdf, season, x + w - 26.0, y + 18.0, 9.5)
    avail_w = w - 82.0 - right_pad
    t_sz = 22.5 if avail_w >= 310 else 20.5
    for lt in title_lines:
        tw_l = pdf.fonts["FredokaB"].measure_pt(lt, t_sz)
        if tw_l > avail_w:
            t_sz = min(t_sz, t_sz * (avail_w / tw_l) * 0.97)
    b_sz = 14.8 if avail_w >= 290 else 13.6
    for lb in body_lines:
        bw_l = pdf.fonts["NunitoB"].measure_pt(lb, b_sz)
        if bw_l > avail_w:
            b_sz = min(b_sz, b_sz * (avail_w / bw_l) * 0.97)
    t_lh = t_sz * 1.18
    b_lh = b_sz * 1.28
    block_h = len(title_lines)*t_lh + 5.0 + len(body_lines)*b_lh
    cy_t = y + (h - 4.0 - block_h) / 2.0 + t_sz * 0.84
    for lt in title_lines:
        if highlight and highlight in lt:
            idx = lt.index(highlight)
            pre, post = lt[:idx], lt[idx+len(highlight):]
            tx = text_x
            if pre:
                pdf.text(pre, tx, cy_t, "FredokaB", t_sz, color="#FFFDF7")
                tx += pdf.fonts["FredokaB"].measure_pt(pre, t_sz)
            pdf.text(highlight, tx, cy_t, "FredokaB", t_sz, color="#FFD75E")
            tx += pdf.fonts["FredokaB"].measure_pt(highlight, t_sz)
            if post:
                pdf.text(post, tx, cy_t, "FredokaB", t_sz, color="#FFFDF7")
        else:
            pdf.text(lt, text_x, cy_t, "FredokaB", t_sz, color="#FFFDF7")
        cy_t += t_lh
    cy_t += 2.5
    for lb in body_lines:
        pdf.text(lb, text_x, cy_t, "NunitoB", b_sz, color="#F7E8CF")
        cy_t += b_lh


def draw_seasonal_drift(pdf, W, H):
    rng = random.Random(1650)
    for _ in range(18):
        fx = W * rng.uniform(0.04, 0.96)
        fy = H * rng.uniform(0.83, 0.94)
        if 0.30 * W <= fx <= 0.47 * W:
            fx = W * rng.uniform(0.04, 0.27)
        pdf.circle(fx, fy, rng.uniform(2.0, 4.0), fill="#F1FAFF", alpha=rng.uniform(0.45, 0.80))
    for _ in range(16):
        fx = W * rng.uniform(0.20, 0.65)
        fy = H * rng.uniform(0.62, 0.76)
        pdf.save()
        pdf.rotate_ctx(rng.uniform(-45, 45), fx, fy)
        pdf.ellipse(fx, fy, rng.uniform(4.2, 6.8), rng.uniform(2.2, 3.6), fill="#FFC2D1", alpha=0.84)
        pdf.restore()
    cols = ["#F5A623", "#F8C94E", "#E67E22", "#FFD166"]
    for _ in range(20):
        fx = W * rng.uniform(0.32, 0.92)
        fy = H * rng.uniform(0.26, 0.48)
        if 0.40 * W <= fx <= 0.63 * W and fy <= 0.36 * H:
            continue
        pdf.save()
        pdf.rotate_ctx(rng.uniform(-60, 60), fx, fy)
        sz = rng.uniform(4.8, 8.0)
        pdf.poly([(fx, fy-sz), (fx+sz*0.62, fy), (fx, fy+sz), (fx-sz*0.62, fy)],
                 fill=rng.choice(cols), alpha=0.85)
        pdf.restore()


STATIONS = [
    {"num": 6, "season": "autumn", "accent": "#76569C", "x": 2.6, "y": 36.8, "w": 39.2, "h": 6.4,
     "title": ["Ask for help, then", "keep going"], "hl": None,
     "body": ["Asking is a power move."], "prop": None, "badge_side": True},
    {"num": 5, "season": "apple", "accent": "#2E7BA6", "x": 49.0, "y": 48.6, "w": 48.4, "h": 7.6,
     "title": ["Grown-ups are", "figuring it out too"], "hl": None,
     "body": ["Nobody has it all solved.", "You can build things too!"], "prop": "PROP_BLOCKS", "badge_side": False},
    {"num": 4, "season": "sun", "accent": "#4D9448", "x": 2.6, "y": 58.8, "w": 46.6, "h": 6.8,
     "title": ["Oops = clues"], "hl": None,
     "body": ["Every mistake teaches", "you something."], "prop": "PROP_MAG", "badge_side": False},
    {"num": 3, "season": "blossom", "accent": "#D49B24", "x": 49.8, "y": 67.2, "w": 47.6, "h": 6.8,
     "title": ["Hard isn't", "impossible"], "hl": None,
     "body": ["Ask: what would", "need to change?"], "prop": "PROP_MTN", "badge_side": False},
    {"num": 2, "season": "sprout", "accent": "#DC762A", "x": 2.6, "y": 76.2, "w": 39.0, "h": 5.9,
     "title": ["Try one tiny step", "NOW!"], "hl": "NOW!",
     "body": ["Small moves beat big waiting."], "prop": None, "badge_side": True},
    {"num": 1, "season": "winter", "accent": "#CF4638", "x": 50.8, "y": 82.6, "w": 46.6, "h": 5.8,
     "title": ["What's REALLY", "stopping me?"], "hl": "REALLY",
     "body": ["Some walls are just paper. Poke them."], "prop": None, "badge_side": False},
]

SWAMP_SIGNS = [
    {"lines": ["Someone else", "will fix it"], "cx": 11.2, "cy": 91.2, "w": 14.4, "h": 3.2, "rot": -3.2},
    {"lines": ["I can't"], "cx": 24.8, "cy": 92.6, "w": 10.4, "h": 2.8, "rot": 2.2},
    {"lines": ["I'll wait until", "someone says yes"], "cx": 61.6, "cy": 94.0, "w": 15.6, "h": 3.1, "rot": -2.0},
    {"lines": ["That's just", "how it is"], "cx": 75.4, "cy": 91.4, "w": 11.2, "h": 3.1, "rot": 2.8},
]


def render_master_pdf(out_path, plate_jpg, plate_w, plate_h, castle_box, fonts, bleed_pt=0.0):
    W, H = TW + 2*bleed_pt, TH + 2*bleed_pt
    ox, oy = bleed_pt, bleed_pt
    def px(xp): return ox + TW * xp / 100.0
    def py(yp): return oy + TH * yp / 100.0
    def pw(wp): return TW * wp / 100.0
    def ph(hp): return TH * hp / 100.0

    pdf = MasterPDF(W, H, fonts)
    pdf.add_jpeg("PLATE", plate_jpg, plate_w, plate_h)
    pdf.add_rgba_png("PROP_BLOCKS", f"{RAW}/raw_blocks.png", max_dim=600)
    pdf.add_rgba_png("PROP_MAG", f"{RAW}/raw_magnifier.png", max_dim=600)
    pdf.add_rgba_png("PROP_MTN", f"{RAW}/raw_mountain.png", max_dim=600)

    pdf.draw_img("PLATE", 0, 0, W, H)
    draw_seasonal_drift(pdf, W, H)

    cx = px(50.0)
    pdf.text("THE HIGH AGENCY QUEST", cx + 2.5, py(5.5) + 4.0, "FredokaB", 74.0,
             color="#6C3B14", align="center", trk=0.8, alpha=0.25)
    pdf.text_outline("THE HIGH AGENCY QUEST", cx, py(5.5), "FredokaB", 74.0,
                     fill_c="#FFFDF7", stroke_c="#4A2711", stroke_lw=9.5, align="center", trk=0.8)

    sub_sz = 25.5
    sub_y = py(8.5)
    parts = [
        ("Find your way from ", "NunitoXB", "#3E2312"),
        ("STUCK", "NunitoXB", "#2B6A62"),
        (" to ", "NunitoXB", "#3E2312"),
        ("DOING", "NunitoXB", "#C93F28"),
        (", one brave step at a time!", "NunitoXB", "#3E2312"),
    ]
    sw_tot = sum(fonts[fa].measure_pt(t, sub_sz, 0.2) for t,fa,_ in parts)
    sx = cx - sw_tot / 2.0
    for txt, fa, col in parts:
        pdf.text_outline(txt, sx, sub_y, fa, sub_sz, fill_c=col, stroke_c="#FFF9EB", stroke_lw=5.0, align="left", trk=0.2)
        sx += fonts[fa].measure_pt(txt, sub_sz, 0.2)

    rw, rh, rt = 478.0, 44.0, py(10.05)
    def ribbon(dx, dy, fc, tc, sc=None, al=1.0):
        x0, x1 = cx - rw/2 + dx, cx + rw/2 + dx
        y0, y1 = rt + dy, rt + rh + dy
        pdf.poly([(x0+18,y0+6),(x0-40,y0+6),(x0-20,y0+rh/2+4),(x0-40,y1+6),(x0+18,y1+6)], fill=tc, stroke=sc, lw=1.8 if sc else 0, alpha=al)
        pdf.poly([(x1-18,y0+6),(x1+40,y0+6),(x1+20,y0+rh/2+4),(x1+40,y1+6),(x1-18,y1+6)], fill=tc, stroke=sc, lw=1.8 if sc else 0, alpha=al)
        pdf.rr(x0, y0, rw, rh, 8.0, fill=fc, stroke=sc, lw=2.0 if sc else 0, alpha=al)
    ribbon(2.0, 4.0, "#381B0C", "#381B0C", al=0.24)
    ribbon(0, 0, "#CC402E", "#96281B", sc="#4A1A10")
    pdf.rr(cx - rw/2 + 5.0, rt + 5.0, rw - 10.0, rh - 10.0, 5.0, stroke="#FFD87D", lw=1.0, alpha=0.8)
    pdf.text("I can make things happen.", cx, rt + 30.8, "FredokaSB", 27.5, color="#FFFDF7", align="center", trk=0.3)

    # Brass DO-IT CASTLE plaque MOUNTED DIRECTLY ON the castle facade above the arched brown door!
    cbx, cby, cbw, cbh = castle_box
    pl_cx = ox + (cbx + cbw * 0.435) * (TW / TRIM_PW)
    pl_cy = oy + (cby + cbh * 0.535) * (TH / TRIM_PH)
    pl_w, pl_h = 114.0, 22.0
    pdf.rr(pl_cx - pl_w/2 + 1.2, pl_cy - pl_h/2 + 1.8, pl_w, pl_h, 5.5, fill="#2A160B", alpha=0.36)
    pdf.rr(pl_cx - pl_w/2, pl_cy - pl_h/2, pl_w, pl_h, 5.5, fill="#F5CA53", stroke="#4A2B0E", lw=1.7)
    pdf.rr(pl_cx - pl_w/2 + 2.5, pl_cy - pl_h/2 + 2.5, pl_w - 5.0, pl_h - 5.0, 3.8, stroke="#FFF5CB", lw=0.8, alpha=0.85)
    pdf.circle(pl_cx - pl_w/2 + 5.5, pl_cy, 1.3, fill="#6A4018")
    pdf.circle(pl_cx + pl_w/2 - 5.5, pl_cy, 1.3, fill="#6A4018")
    pdf.text("DO-IT CASTLE", pl_cx, pl_cy + 4.5, "FredokaB", 12.6, color="#3A210D", align="center", trk=0.55)

    prop_aspects = {
        "PROP_BLOCKS": pdf.images["PROP_BLOCKS"]["w"] / pdf.images["PROP_BLOCKS"]["h"],
        "PROP_MAG":    pdf.images["PROP_MAG"]["w"] / pdf.images["PROP_MAG"]["h"],
        "PROP_MTN":    pdf.images["PROP_MTN"]["w"] / pdf.images["PROP_MTN"]["h"],
    }
    for st in STATIONS:
        pn = st["prop"]
        draw_carved_wood_sign(
            pdf, px(st["x"]), py(st["y"]), pw(st["w"]), ph(st["h"]),
            accent=st["accent"], season=st["season"], num=st["num"],
            title_lines=st["title"], highlight=st["hl"], body_lines=st["body"],
            prop_name=pn, prop_aspect=prop_aspects.get(pn, 1.0),
            badge_side=st.get("badge_side", False)
        )

    bx, by, bw, bh = px(44.6), py(89.0), pw(11.4), ph(2.85)
    tail_pts = [(bx+14, by+bh*0.52), (bx-22, by+bh*0.80), (bx+24, by+bh*0.82)]
    pdf.rr(bx+2.0, by+3.0, bw, bh, 17.0, fill="#1E140B", alpha=0.25)
    pdf.poly([(p[0]+2, p[1]+3) for p in tail_pts], fill="#1E140B", alpha=0.20)
    pdf.poly(tail_pts, fill="#FFFDF8", stroke="#382315", lw=2.3)
    pdf.rr(bx, by, bw, bh, 17.0, fill="#FFFDF8", stroke="#382315", lw=2.3)
    pdf.poly([(bx+10, by+bh*0.49), (bx-16, by+bh*0.79), (bx+24, by+bh*0.80)], fill="#FFFDF8")
    pdf.text("Let's GO!", bx + bw/2.0, by + bh/2.0 + 8.0, "FredokaB", 22.8, color="#2D1B10", align="center")

    for sg in SWAMP_SIGNS:
        scx, scy = px(sg["cx"]), py(sg["cy"])
        sw, sh = pw(sg["w"]), ph(sg["h"])
        pdf.save()
        pdf.rotate_ctx(sg["rot"], scx, scy)
        pdf.rr(scx-5.0, scy+sh/2-3.0, 10.0, 32.0, 2.0, fill="#634227", stroke="#2F1C0E", lw=1.4)
        pdf.rr(scx-sw/2+2.0, scy-sh/2+3.0, sw, sh, 6.0, fill="#1B2126", alpha=0.32)
        pdf.rr(scx-sw/2, scy-sh/2, sw, sh, 6.0, fill="#8D6A49", stroke="#342010", lw=1.8)
        pdf.rr(scx-sw/2+2.5, scy-sh/2+2.5, sw-5.0, sh-6.5, 4.0, fill="#C5A073")
        pdf.circle(scx-sw/2+7.5, scy-sh/2+7.5, 1.8, fill="#49311A")
        pdf.circle(scx+sw/2-7.5, scy-sh/2+7.5, 1.8, fill="#49311A")
        sl = sg["lines"]
        sz = 14.0 if len(sl) == 2 else 17.5
        lh = 16.0
        sy_t = scy - ((len(sl)-1)*lh)/2.0 + sz*0.32
        for i_l, lt in enumerate(sl):
            pdf.text(lt, scx, sy_t + i_l*lh, "NunitoXB", sz, color="#2D1B0F", align="center")
        pdf.restore()

    pdf.text_outline("STUCK SWAMP", px(13.8), py(95.5), "FredokaB", 27.5,
                     fill_c="#E6F4F6", stroke_c="#23343D", stroke_lw=6.8, align="center", trk=0.7)

    fy = oy + TH - 52.0
    pdf.rect(0, fy, W, 52.0 + bleed_pt, fill="#221912")
    pdf.line(0, fy, W, fy, stroke="#C79E54", lw=1.2, alpha=0.65)
    pdf.text('Inspired by "High Agency" by George Mack  ·  highagency.com',
             cx, oy + TH - 30.0, "NunitoXB", 13.0, color="#FFF3DE", align="center", trk=0.25)
    pdf.text("Adapted from the original High Agency Quest Map (CC BY 4.0): https://high-agency-quest.vercel.app/",
             cx, oy + TH - 12.5, "NunitoSB", 11.4, color="#D8C3A4", align="center", trk=0.15)

    if bleed_pt > 0:
        ml, gp = 7.0, 1.5
        for cx0, sx in [(ox, -1), (ox+TW, 1)]:
            for cy0, sy in [(oy, -1), (oy+TH, 1)]:
                pdf.line(cx0+sx*gp, cy0, cx0+sx*(gp+ml), cy0, stroke="#FFFFFF", lw=0.6)
                pdf.line(cx0, cy0+sy*gp, cx0, cy0+sy*(gp+ml), stroke="#FFFFFF", lw=0.6)

    pdf.build_pdf(out_path)


def build_layered_svg(out_svg, plate_jpg, castle_box):
    sm_plate = os.path.join(TMP_DIR, "svg_plate.jpg")
    subprocess.run(["convert", plate_jpg, "-resize", "1500x2000!", "-quality", "86", sm_plate], check=True)
    b64_plate = base64.b64encode(open(sm_plate, "rb").read()).decode("ascii")
    def px(xp): return TW * xp / 100.0
    def py(yp): return TH * yp / 100.0
    def pw(wp): return TW * wp / 100.0
    def ph(hp): return TH * hp / 100.0
    cbx, cby, cbw, cbh = castle_box
    pl_cx = (cbx + cbw * 0.435) * (TW / TRIM_PW)
    pl_cy = (cby + cbh * 0.535) * (TH / TRIM_PH)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW:.0f} {TH:.0f}" width="18in" height="24in">',
        '  <defs><style>',
        '    @import url("https://fonts.googleapis.com/css2?family=Fredoka:wght@600;700&amp;family=Nunito:wght@600;800&amp;display=swap");',
        '    .hd { font-family: "Fredoka", sans-serif; font-weight: 700; }',
        '    .bd { font-family: "Nunito", sans-serif; font-weight: 700; }',
        '  </style></defs>',
        f'  <g id="layer-clay-scene"><image href="data:image/jpeg;base64,{b64_plate}" x="0" y="0" width="{TW:.0f}" height="{TH:.0f}"/></g>',
        '  <g id="layer-title">',
        f'    <text x="{TW/2:.1f}" y="{py(5.5):.1f}" text-anchor="middle" class="hd" font-size="74" fill="#FFFDF7" stroke="#4A2711" stroke-width="9.5" paint-order="stroke fill">THE HIGH AGENCY QUEST</text>',
        f'    <text x="{TW/2:.1f}" y="{py(8.5):.1f}" text-anchor="middle" class="bd" font-size="25.5" fill="#3E2312" stroke="#FFF9EB" stroke-width="5" paint-order="stroke fill">Find your way from <tspan fill="#2B6A62">STUCK</tspan> to <tspan fill="#C93F28">DOING</tspan>, one brave step at a time!</text>',
        '  </g>',
        '  <g id="layer-castle-banners">',
        f'    <rect x="{TW/2-239:.1f}" y="{py(10.05):.1f}" width="478" height="44" rx="8" fill="#CC402E" stroke="#4A1A10" stroke-width="2"/>',
        f'    <text x="{TW/2:.1f}" y="{py(10.05)+30.8:.1f}" text-anchor="middle" class="hd" font-size="27.5" fill="#FFFDF7">I can make things happen.</text>',
        f'    <rect x="{pl_cx-57:.1f}" y="{pl_cy-11:.1f}" width="114" height="22" rx="5.5" fill="#F5CA53" stroke="#4A2B0E" stroke-width="1.7"/>',
        f'    <text x="{pl_cx:.1f}" y="{pl_cy+4.5:.1f}" text-anchor="middle" class="hd" font-size="12.6" fill="#3A210D">DO-IT CASTLE</text>',
        '  </g>',
        '  <g id="layer-signboards">',
    ]
    for st in STATIONS:
        x, y, w, h = px(st["x"]), py(st["y"]), pw(st["w"]), ph(st["h"])
        lines.append(f'    <g id="sign-{st["num"]}">')
        lines.append(f'      <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14" fill="#8D5A31" stroke="#352010" stroke-width="2.2"/>')
        lines.append(f'      <circle cx="{x+43:.1f}" cy="{y+(h-3)/2:.1f}" r="26" fill="{st["accent"]}" stroke="#FFF6E2" stroke-width="2.6"/>')
        lines.append(f'      <text x="{x+43:.1f}" y="{y+(h-3)/2+10.3:.1f}" text-anchor="middle" class="hd" font-size="30.5" fill="#FFFDF7">{st["num"]}</text>')
        ty = y + 36.0
        for lt in st["title"]:
            lines.append(f'      <text x="{x+82:.1f}" y="{ty:.1f}" class="hd" font-size="22" fill="#FFFDF7">{html.escape(lt)}</text>')
            ty += 25.0
        for lb in st["body"]:
            lines.append(f'      <text x="{x+82:.1f}" y="{ty+3:.1f}" class="bd" font-size="14.5" fill="#F7E8CF">{html.escape(lb)}</text>')
            ty += 18.5
        lines.append('    </g>')
    lines.append('  </g>')
    lines.append('  <g id="layer-swamp-and-credits">')
    lines.append(f'    <text x="{px(13.8):.1f}" y="{py(95.5):.1f}" text-anchor="middle" class="hd" font-size="27.5" fill="#E6F4F6" stroke="#23343D" stroke-width="6.8" paint-order="stroke fill">STUCK SWAMP</text>')
    lines.append(f'    <rect x="0" y="{TH-52:.1f}" width="{TW:.0f}" height="52" fill="#221912"/>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-30:.1f}" text-anchor="middle" class="bd" font-size="13" fill="#FFF3DE">Inspired by "High Agency" by George Mack  ·  highagency.com</text>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-12.5:.1f}" text-anchor="middle" class="bd" font-size="11.4" fill="#D8C3A4">Adapted from the original High Agency Quest Map (CC BY 4.0): https://high-agency-quest.vercel.app/</text>')
    lines.append('  </g></svg>')
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def build_og_card(prev_png, out_og):
    tmp_p = os.path.join(TMP_DIR, "og_clay_framed.png")
    subprocess.run([
        "convert", prev_png, "-resize", "x554",
        "(", "+clone", "-background", "#22160D", "-shadow", "40x14+0+10", ")",
        "+swap", "-background", "none", "-layers", "merge", "+repage", tmp_p
    ], check=True)
    subprocess.run([
        "convert", "-size", "1200x630", "xc:#FAF2E3",
        "-fill", "none", "-stroke", "#D9C5A3", "-strokewidth", "2",
        "-draw", "rectangle 24,24 1176,606",
        tmp_p, "-gravity", "East", "-geometry", "+58+6", "-composite",
        "-fill", "#CC402E", "-stroke", "none",
        "-draw", "rectangle 76,120 144,125",
        "-gravity", "NorthWest",
        "-font", ".work/fonts/Nunito-ExtraBold.ttf", "-pointsize", "18",
        "-fill", "#9D2E1E", "-kerning", "2.0",
        "-annotate", "+76+82", "POIDH BOUNTY #1650  ·  FOUR SEASONS EDITION",
        "-kerning", "0",
        "-font", ".work/fonts/Fredoka-Bold.ttf", "-pointsize", "58",
        "-fill", "#2C1A0E",
        "-annotate", "+76+156", "The High Agency\nQuest Map",
        "-font", ".work/fonts/Lora-Italic.ttf", "-pointsize", "24",
        "-fill", "#715235",
        "-annotate", "+76+312", "4-Seasons Growing Tree · Clay Storybook Edition",
        "-font", ".work/fonts/Nunito-SemiBold.ttf", "-pointsize", "20",
        "-fill", "#4A3420",
        "-annotate", "+76+386", "18 × 24 in  ·  5400 × 7200 px (300 DPI Plate)\nPrint PDF, Bleed PDF, PNG, SVG & 13 Clay Assets",
        "-stroke", "#D9C5A3", "-strokewidth", "1.5",
        "-draw", "line 76,478 625,478",
        "-stroke", "none",
        "-font", ".work/fonts/Nunito-Bold.ttf", "-pointsize", "15",
        "-fill", "#6B523B",
        "-annotate", "+76+502", "Adapted from webski101 (CC BY 4.0)  ·  highagency.com",
        "-font", ".work/fonts/Nunito-SemiBold.ttf", "-pointsize", "14",
        "-fill", "#8A715A",
        "-annotate", "+76+530", "Winter Swamp -> Spring Blossom -> Summer -> Golden Autumn",
        "-depth", "8", "-strip", out_og
    ], check=True)


def inspect_pdf_images(pdf_path):
    data = open(pdf_path, "rb").read()
    found = []
    for m in re.finditer(rb"<<\s*/Type\s*/XObject\s*/Subtype\s*/Image[^>]+>>", data):
        d = m.group(0).decode("latin1", "ignore")
        wm = re.search(r"/Width\s+(\d+)", d)
        hm = re.search(r"/Height\s+(\d+)", d)
        csm = re.search(r"/ColorSpace\s*/(\w+)", d)
        fm = re.search(r"/Filter\s*/(\w+)", d)
        if wm and hm:
            found.append((int(wm.group(1)), int(hm.group(1)), csm.group(1) if csm else "?", fm.group(1) if fm else "?"))
    return found


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)
    fonts = {
        "FredokaB":  TTFont(".work/fonts/Fredoka-Bold.ttf", "Fredoka-Bold"),
        "FredokaSB": TTFont(".work/fonts/Fredoka-SemiBold.ttf", "Fredoka-SemiBold"),
        "NunitoXB":  TTFont(".work/fonts/Nunito-ExtraBold.ttf", "Nunito-ExtraBold"),
        "NunitoB":   TTFont(".work/fonts/Nunito-Bold.ttf", "Nunito-Bold"),
        "NunitoSB":  TTFont(".work/fonts/Nunito-SemiBold.ttf", "Nunito-SemiBold"),
    }

    print("1. Cleaning castle & enriching 4-seasons background...")
    castle_png = clean_castle_triangle()
    bg_1500 = os.path.join(TMP_DIR, "bg_4seasons_1500.png")
    build_four_seasons_bg(bg_1500)

    print("2. Building TRUE 5400×7200 px (300 DPI) plate (fast MPC)...")
    plate_trim, pw_t, ph_t, plate_bleed, pw_b, ph_b, castle_box, dpi_audit = build_clay_plate_fast(bg_1500, castle_png)

    print("\n=== HONEST NATIVE SOURCE EFFECTIVE DPI AUDIT ===")
    print(f"  background: native 896×1200 stretched to 18.00×24.00 in => {896/18.0:.1f} DPI native (plate = 5400×7200)")
    for label, nw, nh, placed_h_in, eff_dpi, tw, th in dpi_audit:
        print(f"  {label:10s}: native {nw:4d}×{nh:<4d} placed @ {placed_h_in:5.2f} in tall => {eff_dpi:5.1f} DPI native (drawn {tw}×{th} px)")

    pdf_trim = f"{OUT_DIR}/high-agency-quest-clay-18x24.pdf"
    pdf_bleed = f"{OUT_DIR}/high-agency-quest-clay-18x24-bleed.pdf"
    png_300 = f"{OUT_DIR}/high-agency-quest-clay-18x24-300dpi.png"
    png_prev = f"{OUT_DIR}/high-agency-quest-clay-preview.png"
    svg_path = f"{OUT_DIR}/high-agency-quest-clay-editable.svg"
    og_path = f"{OUT_DIR}/og-clay.png"

    print("\n3. Building vector-text PDFs (trim + 0.125\" bleed)...")
    bleed_pt = BLEED_PX_300 * 72.0 / 300.0
    render_master_pdf(pdf_trim, plate_trim, pw_t, ph_t, castle_box, fonts, bleed_pt=0.0)
    render_master_pdf(pdf_bleed, plate_bleed, pw_b, ph_b, castle_box, fonts, bleed_pt=bleed_pt)

    print("  TRIM PDF images:", inspect_pdf_images(pdf_trim))
    print("  BLEED PDF images:", inspect_pdf_images(pdf_bleed))

    print("4. Building editable SVG...")
    build_layered_svg(svg_path, plate_trim, castle_box)

    print("5. Rendering 5400×7200 PNG via Ghostscript...")
    subprocess.run([
        "gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER",
        "-sDEVICE=png16m", "-r300",
        "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-sOutputFile={png_300}", pdf_trim
    ], check=True)

    print("6. Building 1500×2000 preview, 400px thumb & OG card...")
    subprocess.run(["convert", png_300, "-filter", "Lanczos", "-resize", "1500x2000!", "-depth", "8", "-strip", png_prev], check=True)
    subprocess.run(["convert", png_300, "-filter", "Lanczos", "-resize", "400x", "-depth", "8", f"{TMP_DIR}/qa_thumb_400px.png"], check=True)
    build_og_card(png_prev, og_path)
    subprocess.run(["convert", png_300, "-crop", "2200x1900+1600+700", "-resize", "1100x", f"{TMP_DIR}/qa_castle.jpg"], check=True)

    print("DONE!")
    for p in [pdf_trim, pdf_bleed, svg_path, png_300, png_prev, og_path]:
        print(f"  {p}: {os.path.getsize(p)/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
