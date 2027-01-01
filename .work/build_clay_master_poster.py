#!/usr/bin/env python3
"""
High Agency Quest Map — 4-Seasons Growing-Tree Clay Edition (FINAL MASTER)
Single source of truth generating:
  1. public/clay-edition/high-agency-quest-clay-18x24.pdf        (18×24 in, true embedded Fredoka/Nunito vector text!)
  2. public/clay-edition/high-agency-quest-clay-18x24-bleed.pdf  (18.25×24.25 in, 0.125" bleed + crop marks)
  3. public/clay-edition/high-agency-quest-clay-18x24-300dpi.png (exact 5400×7200 px via Ghostscript @ 300 DPI)
  4. public/clay-edition/high-agency-quest-clay-preview.png      (1500×2000 px fast preview)
  5. public/clay-edition/high-agency-quest-clay-editable.svg     (clean layered SVG source)
  6. public/clay-edition/og-clay.png                             (1200×630 px custom OG card referencing bounty #1650)
"""

import base64
import html
import math
import os
import random
import struct
import subprocess
import sys
import zlib

sys.path.insert(0, ".work")
from build_b1650_poster import TTFont, encode_winansi, hex_rgb

OUT_DIR = "public/clay-edition"
TMP_DIR = ".work/clay_master_tmp"
ASSETS = "public/clay-assets"

TW, TH = 1296.0, 1728.0  # 18 × 24 in @ 72 pt/in


# ---------------------------------------------------------------------------
# Helpers: load PNG RGBA as separate RGB JPEG + Flate alpha SMask for PDF 1.4
# ---------------------------------------------------------------------------

def png_to_pdf_streams(png_path, max_dim=900):
    """Resize PNG cleanly preserving alpha, return (w, h, rgb_flate_bytes, alpha_flate_bytes)."""
    tmp = os.path.join(TMP_DIR, f"sm_{os.path.basename(png_path)}")
    subprocess.run([
        "convert", png_path, "-alpha", "background",
        "-filter", "Lanczos", "-resize", f"{max_dim}x{max_dim}>",
        "-depth", "8", tmp
    ], check=True)
    w, h = map(int, subprocess.check_output(["identify", "-format", "%w %h", tmp]).decode().split())
    raw = subprocess.check_output(["convert", tmp, "-depth", "8", "rgba:-"])
    rgb = bytearray(w * h * 3)
    alp = bytearray(w * h)
    for i in range(w * h):
        rgb[i*3] = raw[i*4]
        rgb[i*3+1] = raw[i*4+1]
        rgb[i*3+2] = raw[i*4+2]
        alp[i] = raw[i*4+3]
    return w, h, zlib.compress(bytes(rgb), 6), zlib.compress(bytes(alp), 6), tmp


# ---------------------------------------------------------------------------
# Extended PDF Canvas with SMask image support & rich vector helpers
# ---------------------------------------------------------------------------

class MasterPDF:
    def __init__(self, W, H, fonts):
        self.W, self.H = W, H
        self.fonts = fonts
        self.cmds = []
        self.extgstates = {}
        self.images = {}   # name -> dict

    def _y(self, yt):
        return self.H - yt

    def set_alpha(self, fa=1.0, sa=None):
        if sa is None:
            sa = fa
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

    def add_rgba_png(self, name, png_path, max_dim=700):
        w, h, rgb_z, alp_z, _ = png_to_pdf_streams(png_path, max_dim=max_dim)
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
        def add(b):
            objs.append(b)
            return len(objs)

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


# ---------------------------------------------------------------------------
# Stage 1: Build High-Res Matte Clay Plate (3600×4800, grounded shadows + glow!)
# ---------------------------------------------------------------------------

def build_clay_plate(bleed_px=0):
    """Compose background + golden sunset halo + real contact shadows + castle + 6 trees + hero + frog."""
    os.makedirs(TMP_DIR, exist_ok=True)
    # Trim box in plate coords: 3000 × 4000 (2.5 px per pt? Wait: 3000/1296 = 2.315; let's use 3600×4800 = 200 DPI base plate!)
    PW, PH = 3600, 4800
    FW, FH = PW + 2*bleed_px, PH + 2*bleed_px

    bg_plate = os.path.join(TMP_DIR, f"plate_b{bleed_px}.jpg")
    bg_hi = os.path.join(TMP_DIR, "bg_treated.png")
    if not os.path.isfile(bg_hi):
        # Controlled matte fine-art grain + gentle crispness so softness feels intentional & storybook-tactile!
        subprocess.run([
            "convert", f"{ASSETS}/background.png",
            "-filter", "Lanczos", "-resize", f"{PW}x{PH}!",
            "-unsharp", "0x1.2+0.55+0.02",
            "-attenuate", "0.09", "+noise", "Gaussian",
            "-modulate", "102,106,100",
            "-depth", "8", bg_hi
        ], check=True)

    # Golden sunrise/sunset halo centered behind the castle!
    halo = os.path.join(TMP_DIR, "castle_halo.png")
    if not os.path.isfile(halo):
        subprocess.run([
            "convert", "-size", "2200x2200", "radial-gradient:#FFF1B5-#FFE08A00",
            "-evaluate", "multiply", "0.52",
            halo
        ], check=True)

    # Helper to place transparent sprite with soft warm elliptical contact shadow underneath!
    def sprite_layer(cmd, name, cx_pct, y_bot_pct, h_pct, shadow_w_ratio=0.72, shadow_h=48, shadow_op=0.34, shadow_dy=12):
        p = f"{ASSETS}/{name}"
        iw, ih = map(int, subprocess.check_output(["identify", "-format", "%w %h", p]).decode().split())
        th = int(round(PH * h_pct / 100.0))
        tw = int(round(th * iw / ih))
        x = bleed_px + int(round(PW * cx_pct / 100.0 - tw / 2.0))
        y = bleed_px + int(round(PH * y_bot_pct / 100.0 - th))
        # Contact shadow ellipse centered at sprite base!
        scx = x + tw // 2
        scy = y + th - shadow_dy
        srx = int(round(tw * shadow_w_ratio / 2.0))
        sry = max(12, shadow_h // 2)
        sh_png = os.path.join(TMP_DIR, f"sh_{name}_{tw}x{th}.png")
        subprocess.run([
            "convert", "-size", f"{srx*2+120}x{sry*2+120}", "xc:none",
            "-fill", f"rgba(42,29,16,{shadow_op:.2f})",
            "-draw", f"ellipse {srx+60},{sry+60} {srx},{sry} 0,360",
            "-blur", "0x24",
            sh_png
        ], check=True)
        sx = scx - (srx + 60)
        sy = scy - (sry + 60)
        cmd += [sh_png, "-geometry", f"+{sx}+{sy}", "-composite"]
        cmd += ["(", p, "-alpha", "background", "-filter", "Lanczos", "-resize", f"{tw}x{th}!", ")",
                "-geometry", f"+{x}+{y}", "-composite"]

    # Base edge-extended canvas (supports bleed seamlessly!)
    cmd = [
        "convert", bg_hi,
        "-virtual-pixel", "Edge", "-gravity", "center", "-extent", f"{FW}x{FH}",
        "-gravity", "NorthWest",
        # Golden glow behind castle
        halo, "-geometry", f"+{bleed_px + PW//2 - 1100}+{bleed_px + int(PH*0.02)}","-compose", "Screen", "-composite",
        "-compose", "Over",
    ]

    # 1. Hero Castle — BIG & commanding at the summit!
    sprite_layer(cmd, "castle.png", cx_pct=50.0, y_bot_pct=34.2, h_pct=20.2,
                 shadow_w_ratio=0.80, shadow_h=88, shadow_op=0.32, shadow_dy=22)

    # 2. The 6-Stage Signature Growing Tree — strictly ascending size, ZERO buried trees!
    # Row 6 (Autumn) — MAJESTIC golden tree framing the castle on the right!
    sprite_layer(cmd, "tree6.png", cx_pct=81.5, y_bot_pct=46.6, h_pct=15.6,
                 shadow_w_ratio=0.68, shadow_h=64, shadow_op=0.30, shadow_dy=24)
    # Row 5 (High Summer) — Lush red-apple tree on left!
    sprite_layer(cmd, "tree5.png", cx_pct=17.5, y_bot_pct=56.6, h_pct=11.6,
                 shadow_w_ratio=0.68, shadow_h=50, shadow_op=0.30, shadow_dy=18)
    # Row 4 (Summer) — Young leafy green tree on right!
    sprite_layer(cmd, "tree4.png", cx_pct=83.5, y_bot_pct=65.4, h_pct=9.4,
                 shadow_w_ratio=0.72, shadow_h=42, shadow_op=0.30, shadow_dy=14)
    # Row 3 (Spring) — Pink blossom tree on left!
    sprite_layer(cmd, "tree3.png", cx_pct=15.8, y_bot_pct=73.0, h_pct=8.0,
                 shadow_w_ratio=0.74, shadow_h=36, shadow_op=0.30, shadow_dy=12)
    # Row 2 (Early Spring) — Tiny green sprout on mud mound on right!
    sprite_layer(cmd, "tree2.png", cx_pct=84.8, y_bot_pct=79.9, h_pct=6.5,
                 shadow_w_ratio=0.80, shadow_h=30, shadow_op=0.30, shadow_dy=10)
    # Row 1 (Winter) — Bare dry branch in mud on left (100% clear of hero!)
    sprite_layer(cmd, "tree1.png", cx_pct=12.0, y_bot_pct=86.6, h_pct=6.0,
                 shadow_w_ratio=0.80, shadow_h=28, shadow_op=0.32, shadow_dy=8)

    # 3. Hero superhero standing cleanly on the swamp path ABOVE the footer!
    sprite_layer(cmd, "hero.png", cx_pct=38.2, y_bot_pct=95.5, h_pct=12.4,
                 shadow_w_ratio=0.78, shadow_h=36, shadow_op=0.36, shadow_dy=8)

    # 4. Cute frog sitting happily bottom-right on the lily pad ABOVE the footer!
    sprite_layer(cmd, "frog.png", cx_pct=89.0, y_bot_pct=95.4, h_pct=7.4,
                 shadow_w_ratio=0.88, shadow_h=34, shadow_op=0.32, shadow_dy=8)

    cmd += ["-quality", "93", "-depth", "8", "-strip", bg_plate]
    subprocess.run(cmd, check=True)
    return bg_plate, FW, FH


# ---------------------------------------------------------------------------
# Stage 2: Pure-Vector Signboards, Ribbons, Seasonal Accents & Typography
# ---------------------------------------------------------------------------

def draw_season_badge(pdf, kind, cx, cy, r):
    """Draw a tiny, charming vector seasonal emblem inside each wooden signboard."""
    if kind == "winter":
        # Snowflake
        for a in range(0, 180, 60):
            rad = math.radians(a)
            dx, dy = math.cos(rad)*r*0.78, math.sin(rad)*r*0.78
            pdf.line(cx-dx, cy-dy, cx+dx, cy+dy, stroke="#DCEFF7", lw=1.7)
        pdf.circle(cx, cy, r*0.24, fill="#FFFFFF")
    elif kind == "sprout":
        # Two tiny green sprout leaves
        pdf.line(cx, cy+r*0.65, cx, cy-r*0.10, stroke="#4A8A45", lw=2.0)
        pdf.ellipse(cx-r*0.42, cy-r*0.22, r*0.40, r*0.24, fill="#7DD15E", stroke="#2D5E29", lw=1.0)
        pdf.ellipse(cx+r*0.42, cy-r*0.22, r*0.40, r*0.24, fill="#96DF70", stroke="#2D5E29", lw=1.0)
    elif kind == "blossom":
        # 5-petal pink spring flower
        for i in range(5):
            a = math.radians(-90 + i*72)
            pdf.circle(cx + math.cos(a)*r*0.42, cy + math.sin(a)*r*0.42, r*0.30, fill="#F9B4C6")
        pdf.circle(cx, cy, r*0.24, fill="#FFE169")
    elif kind == "sun":
        # Warm summer sun
        for i in range(8):
            a = math.radians(i*45)
            pdf.line(cx+math.cos(a)*r*0.58, cy+math.sin(a)*r*0.58,
                     cx+math.cos(a)*r*0.86, cy+math.sin(a)*r*0.86, stroke="#FFE066", lw=1.6)
        pdf.circle(cx, cy, r*0.46, fill="#FFD147")
    elif kind == "apple":
        # Tiny red apple + green leaf
        pdf.circle(cx, cy+r*0.10, r*0.54, fill="#DF4234", stroke="#7F1D17", lw=1.0)
        pdf.line(cx, cy-r*0.40, cx+r*0.10, cy-r*0.78, stroke="#4B2E18", lw=1.6)
        pdf.ellipse(cx+r*0.32, cy-r*0.62, r*0.28, r*0.16, fill="#7ED35F")
    elif kind == "autumn":
        # Golden autumn leaf diamond
        pdf.poly([(cx, cy-r*0.82), (cx+r*0.58, cy-r*0.10), (cx, cy+r*0.78), (cx-r*0.58, cy-r*0.10)],
                 fill="#F5A623", stroke="#7C4408", lw=1.0)
        pdf.line(cx, cy-r*0.48, cx, cy+r*0.66, stroke="#FFF0BE", lw=1.1)


def draw_carved_wood_sign(pdf, x, y, w, h, accent, season, num, title_lines, highlight, body_lines,
                          prop_name=None, prop_aspect=1.0):
    """Hand-crafted layered carved-wood signboard (zero flat-rectangle look!)."""
    # Grounded soft drop shadow
    pdf.rr(x+4.0, y+6.0, w, h, 14.0, fill="#1E130A", alpha=0.26)
    pdf.rr(x+1.5, y+3.0, w, h, 14.0, fill="#1E130A", alpha=0.18)

    # Outer dark carved walnut frame bevel
    pdf.rr(x, y, w, h, 14.0, fill="#58371E", stroke="#352010", lw=2.2)
    # Warm cedar wood inner plank (shifted slightly up so deep bottom bevel shows!)
    pdf.rr(x+4.0, y+3.5, w-8.0, h-10.0, 11.0, fill="#8D5A31")
    # Top sunlit lip highlight
    pdf.rr(x+6.0, y+5.0, w-12.0, (h-12.0)*0.40, 8.0, fill="#A87042", alpha=0.55)

    # Subtle carved horizontal woodgrain lines (clipped feel inside plank)
    pdf.line(x+18, y+h*0.30, x+w-22, y+h*0.30, stroke="#6C4323", lw=1.0, alpha=0.35)
    pdf.line(x+24, y+h*0.58, x+w-18, y+h*0.58, stroke="#B98050", lw=0.9, alpha=0.30)
    pdf.line(x+16, y+h*0.79, x+w-28, y+h*0.79, stroke="#5D391D", lw=1.0, alpha=0.38)

    # Four tiny warm brass corner rivets
    for rx, ry in [(x+12, y+11), (x+w-12, y+11), (x+12, y+h-13), (x+w-12, y+h-13)]:
        pdf.circle(rx+0.6, ry+0.8, 3.0, fill="#352010", alpha=0.5)
        pdf.circle(rx, ry, 2.9, fill="#E2B95F", stroke="#4C2E14", lw=0.8)

    # Numbered enamel medallion (left inside board, bold & unmistakable!)
    med_cx = x + 44.0
    med_cy = y + (h - 3.0) / 2.0
    pdf.circle(med_cx+1.5, med_cy+2.2, 26.5, fill="#24160A", alpha=0.35)
    pdf.circle(med_cx, med_cy, 26.5, fill=accent, stroke="#FFF6E2", lw=2.6)
    pdf.text(str(num), med_cx, med_cy+10.5, "FredokaB", 31.0, color="#FFFDF7", align="center")

    # Small seasonal emblem right above right corner of board (zero collision with text!)
    draw_season_badge(pdf, season, x + w - 28.0, y + 20.0, 9.5)

    # Optional dedicated prop slot on right side (zero overlap with text!)
    text_x = x + 84.0
    right_pad = 28.0
    if prop_name:
        prop_h = h - 30.0
        prop_w = prop_h * prop_aspect
        if prop_w > 112.0:
            prop_w = 112.0
            prop_h = prop_w / prop_aspect
        px_i = x + w - prop_w - 22.0
        py_i = y + (h - 4.0 - prop_h) / 2.0 + 3.0
        # Soft recess glow disk behind prop
        pdf.ellipse(px_i + prop_w/2, py_i + prop_h/2, prop_w*0.56, prop_h*0.54, fill="#58371E", alpha=0.28)
        pdf.draw_img(prop_name, px_i, py_i, prop_w, prop_h)
        right_pad = prop_w + 38.0

    # Measure & vertically center verbatim title + body
    avail_w = w - 84.0 - right_pad
    t_sz = 23.0 if avail_w >= 330 else 20.6
    # Shrink slightly if any title line exceeds available width!
    for lt in title_lines:
        tw_l = pdf.fonts["FredokaB"].measure_pt(lt, t_sz)
        if tw_l > avail_w:
            t_sz = min(t_sz, t_sz * (avail_w / tw_l) * 0.98)
    b_sz = 15.2 if avail_w >= 310 else 13.8
    for lb in body_lines:
        bw_l = pdf.fonts["NunitoB"].measure_pt(lb, b_sz)
        if bw_l > avail_w:
            b_sz = min(b_sz, b_sz * (avail_w / bw_l) * 0.98)

    t_lh = t_sz * 1.18
    b_lh = b_sz * 1.28
    block_h = len(title_lines)*t_lh + 6.0 + len(body_lines)*b_lh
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
    cy_t += 3.0
    for lb in body_lines:
        pdf.text(lb, text_x, cy_t, "NunitoB", b_sz, color="#F7E8CF")
        cy_t += b_lh


def draw_seasonal_drift(pdf, W, H):
    """Creative subtle seasonal drift along the dirt path (snow -> buds -> petals -> sun motes -> golden leaves)."""
    rng = random.Random(1650)
    # Winter snowflakes near bottom (strictly outside hero figure box x: 31..46%!)
    for _ in range(16):
        fx = W * rng.uniform(0.05, 0.95)
        fy = H * rng.uniform(0.82, 0.935)
        if 0.31 * W <= fx <= 0.46 * W:
            fx = W * rng.uniform(0.05, 0.28)
        r = rng.uniform(2.0, 4.2)
        pdf.circle(fx, fy, r, fill="#F1FAFF", alpha=rng.uniform(0.45, 0.78))
    # Spring drifting pink petals near middle-left/center (y: 62..74%)
    for _ in range(14):
        fx = W * rng.uniform(0.18, 0.62)
        fy = H * rng.uniform(0.62, 0.74)
        pdf.save()
        pdf.rotate_ctx(rng.uniform(-45, 45), fx, fy)
        pdf.ellipse(fx, fy, rng.uniform(4.2, 6.8), rng.uniform(2.2, 3.6), fill="#FFC2D1", alpha=0.82)
        pdf.restore()
    # Warm golden autumn leaves rising from tree6 toward castle (y: 30..48%)
    cols = ["#F5A623", "#F8C94E", "#E67E22", "#FFD166"]
    for _ in range(18):
        fx = W * rng.uniform(0.32, 0.90)
        fy = H * rng.uniform(0.30, 0.48)
        pdf.save()
        pdf.rotate_ctx(rng.uniform(-60, 60), fx, fy)
        sz = rng.uniform(5.0, 8.2)
        pdf.poly([(fx, fy-sz), (fx+sz*0.62, fy), (fx, fy+sz), (fx-sz*0.62, fy)],
                 fill=rng.choice(cols), alpha=0.85)
        pdf.restore()


# Exact verbatim station spec (Section 4 of brief — zero spelling changes!)
STATIONS = [
    {
        "num": 6, "season": "autumn", "accent": "#76569C",
        "x": 2.8, "y": 36.8, "w": 38.6, "h": 8.0,
        "title": ["Ask for help, then", "keep going"], "hl": None,
        "body": ["Asking is a power move."],
        "prop": None,
    },
    {
        "num": 5, "season": "apple", "accent": "#2E7BA6",
        "x": 49.4, "y": 47.4, "w": 47.8, "h": 8.6,
        "title": ["Grown-ups are", "figuring it out too"], "hl": None,
        "body": ["Nobody has it all solved.", "You can build things too!"],
        "prop": "PROP_BLOCKS",
    },
    {
        "num": 4, "season": "sun", "accent": "#4D9448",
        "x": 2.8, "y": 57.6, "w": 46.2, "h": 7.6,
        "title": ["Oops = clues"], "hl": None,
        "body": ["Every mistake teaches", "you something."],
        "prop": "PROP_MAG",
    },
    {
        "num": 3, "season": "blossom", "accent": "#D49B24",
        "x": 50.0, "y": 65.8, "w": 47.2, "h": 7.6,
        "title": ["Hard isn't", "impossible"], "hl": None,
        "body": ["Ask: what would", "need to change?"],
        "prop": "PROP_MTN",
    },
    {
        "num": 2, "season": "sprout", "accent": "#DC762A",
        "x": 2.8, "y": 73.2, "w": 39.2, "h": 6.6,
        "title": ["Try one tiny step", "NOW!"], "hl": "NOW!",
        "body": ["Small moves beat big waiting."],
        "prop": None,
    },
    {
        "num": 1, "season": "winter", "accent": "#CF4638",
        "x": 51.0, "y": 79.8, "w": 46.2, "h": 6.4,
        "title": ["What's REALLY", "stopping me?"], "hl": "REALLY",
        "body": ["Some walls are just paper. Poke them."],
        "prop": None,
    },
]

SWAMP_SIGNS = [
    {"lines": ["Someone else", "will fix it"], "cx": 11.4, "cy": 89.8, "w": 14.6, "h": 3.4, "rot": -3.2},
    {"lines": ["I can't"], "cx": 25.0, "cy": 91.2, "w": 10.6, "h": 2.9, "rot": 2.4},
    {"lines": ["I'll wait until", "someone says yes"], "cx": 60.4, "cy": 92.8, "w": 16.0, "h": 3.4, "rot": -2.0},
    {"lines": ["That's just", "how it is"], "cx": 74.6, "cy": 90.0, "w": 11.4, "h": 3.4, "rot": 2.8},
]


def render_master_pdf(out_path, plate_jpg, plate_w, plate_h, fonts, bleed_pt=0.0):
    W, H = TW + 2*bleed_pt, TH + 2*bleed_pt
    ox, oy = bleed_pt, bleed_pt
    def px(xp): return ox + TW * xp / 100.0
    def py(yp): return oy + TH * yp / 100.0
    def pw(wp): return TW * wp / 100.0
    def ph(hp): return TH * hp / 100.0

    pdf = MasterPDF(W, H, fonts)
    pdf.add_jpeg("PLATE", plate_jpg, plate_w, plate_h)
    pdf.add_rgba_png("PROP_BLOCKS", f"{ASSETS}/blocks.png", max_dim=500)
    pdf.add_rgba_png("PROP_MAG", f"{ASSETS}/magnifier.png", max_dim=500)
    pdf.add_rgba_png("PROP_MTN", f"{ASSETS}/mountain.png", max_dim=500)

    # Full-bleed Stage 1 plate (fills bleed margin cleanly too!)
    pdf.draw_img("PLATE", 0, 0, W, H)

    # Subtle drifting seasonal atmosphere
    draw_seasonal_drift(pdf, W, H)

    # --- A. TITLE & SUBTITLE (commanding hierarchy in clean warm sky!) ---
    cx = px(50.0)
    pdf.text("THE HIGH AGENCY QUEST", cx + 2.5, py(6.1) + 4.0, "FredokaB", 73.0,
             color="#6C3B14", align="center", trk=0.8, alpha=0.25)
    pdf.text_outline("THE HIGH AGENCY QUEST", cx, py(6.1), "FredokaB", 73.0,
                     fill_c="#FFFDF7", stroke_c="#4A2711", stroke_lw=9.5, align="center", trk=0.8)

    # Subtitle with multi-color STUCK (cool winter teal) & DOING (warm red-orange)
    sub_sz = 25.5
    sub_y = py(9.2)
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

    # --- B. PROUD CRIMSON SWALLOWTAIL RIBBON ("I can make things happen.") ---
    rw, rh, rt = 468.0, 44.0, py(10.85)
    def ribbon(dx, dy, fc, tc, sc=None, al=1.0):
        x0, x1 = cx - rw/2 + dx, cx + rw/2 + dx
        y0, y1 = rt + dy, rt + rh + dy
        pdf.poly([(x0+18,y0+6),(x0-40,y0+6),(x0-20,y0+rh/2+4),(x0-40,y1+6),(x0+18,y1+6)], fill=tc, stroke=sc, lw=1.8 if sc else 0, alpha=al)
        pdf.poly([(x1-18,y0+6),(x1+40,y0+6),(x1+20,y0+rh/2+4),(x1+40,y1+6),(x1-18,y1+6)], fill=tc, stroke=sc, lw=1.8 if sc else 0, alpha=al)
        pdf.rr(x0, y0, rw, rh, 8.0, fill=fc, stroke=sc, lw=2.0 if sc else 0, alpha=al)
    ribbon(2.0, 4.0, "#381B0C", "#381B0C", al=0.24)
    ribbon(0, 0, "#CC402E", "#96281B", sc="#4A1A10")
    pdf.rr(cx - rw/2 + 5.0, rt + 5.0, rw - 10.0, rh - 10.0, 5.0, stroke="#FFD87D", lw=1.0, alpha=0.8)
    pdf.text("I can make things happen.", cx, rt + 30.5, "FredokaSB", 27.0, color="#FFFDF7", align="center", trk=0.3)

    # --- C. BRASS "DO-IT CASTLE" PLAQUE (resting cleanly BELOW castle hill — door untouched!) ---
    pl_w, pl_h, pl_cy = 178.0, 30.0, py(34.3)
    pdf.rr(cx-pl_w/2+1.8, pl_cy-pl_h/2+2.6, pl_w, pl_h, 7.0, fill="#2A1A0D", alpha=0.30)
    pdf.rr(cx-pl_w/2, pl_cy-pl_h/2, pl_w, pl_h, 7.0, fill="#F5CA53", stroke="#4C2E11", lw=2.0)
    pdf.rr(cx-pl_w/2+3.5, pl_cy-pl_h/2+3.5, pl_w-7.0, pl_h-7.0, 4.5, stroke="#FFF5CB", lw=0.9, alpha=0.85)
    pdf.text("DO-IT CASTLE", cx, pl_cy+6.2, "FredokaB", 17.5, color="#3A210D", align="center", trk=1.0)

    # --- D. SIX CARVED-WOOD SIGNBOARDS (zero overlap, clean dedicated prop slots!) ---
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
            prop_name=pn, prop_aspect=prop_aspects.get(pn, 1.0)
        )

    # --- E. "Let's GO!" SPEECH BUBBLE WITH SEAMLESS POINTED TAIL TO HERO ---
    bx, by, bw, bh = px(43.6), py(87.1), pw(11.8), ph(3.1)
    tail_pts = [(bx+14, by+bh*0.56), (bx-20, by+bh*0.84), (bx+22, by+bh*0.84)]
    pdf.rr(bx+2.0, by+3.0, bw, bh, 18.0, fill="#1E140B", alpha=0.25)
    pdf.poly([(p[0]+2, p[1]+3) for p in tail_pts], fill="#1E140B", alpha=0.20)
    # Draw stroked tail first, then stroked bubble, then clean white seam patch!
    pdf.poly(tail_pts, fill="#FFFDF8", stroke="#382315", lw=2.4)
    pdf.rr(bx, by, bw, bh, 18.0, fill="#FFFDF8", stroke="#382315", lw=2.4)
    # Paint clean inner white fill covering left rounded border only where tail exits!
    pdf.poly([(bx+10, by+bh*0.53), (bx-14, by+bh*0.82), (bx+22, by+bh*0.82)], fill="#FFFDF8")
    pdf.text("Let's GO!", bx + bw/2.0, by + bh/2.0 + 8.5, "FredokaB", 23.5, color="#2D1B10", align="center")

    # --- F. FOUR TILTED STUCK-THOUGHT WOODEN SIGNS (ALL 100% VISIBLE!) ---
    for sg in SWAMP_SIGNS:
        scx, scy = px(sg["cx"]), py(sg["cy"])
        sw, sh = pw(sg["w"]), ph(sg["h"])
        pdf.save()
        pdf.rotate_ctx(sg["rot"], scx, scy)
        # Wooden post into the swamp
        pdf.rr(scx-5.0, scy+sh/2-3.0, 10.0, 32.0, 2.0, fill="#634227", stroke="#2F1C0E", lw=1.4)
        # Drop shadow + board bevel
        pdf.rr(scx-sw/2+2.0, scy-sh/2+3.0, sw, sh, 6.0, fill="#1B2126", alpha=0.32)
        pdf.rr(scx-sw/2, scy-sh/2, sw, sh, 6.0, fill="#8D6A49", stroke="#342010", lw=1.8)
        pdf.rr(scx-sw/2+2.5, scy-sh/2+2.5, sw-5.0, sh-6.5, 4.0, fill="#C5A073")
        # Tiny nails
        pdf.circle(scx-sw/2+7.5, scy-sh/2+7.5, 1.8, fill="#49311A")
        pdf.circle(scx+sw/2-7.5, scy-sh/2+7.5, 1.8, fill="#49311A")
        sl = sg["lines"]
        sz = 14.2 if len(sl) == 2 else 17.5
        lh = 16.5
        sy_t = scy - ((len(sl)-1)*lh)/2.0 + sz*0.32
        for i_l, lt in enumerate(sl):
            pdf.text(lt, scx, sy_t + i_l*lh, "NunitoXB", sz, color="#2D1B0F", align="center")
        pdf.restore()

    # Crisp STUCK SWAMP emblem bottom-left (far from hero's hand!)
    pdf.text_outline("STUCK SWAMP", px(13.8), py(94.9), "FredokaB", 29.0,
                     fill_c="#E6F4F6", stroke_c="#23343D", stroke_lw=7.0, align="center", trk=0.7)

    # --- G. CLEAN ARCHIVAL FOOTER STRIP (hero feet & frog sit safely above!) ---
    fy = oy + TH - 52.0
    pdf.rect(0, fy, W, 52.0 + bleed_pt, fill="#221912")
    pdf.line(0, fy, W, fy, stroke="#C79E54", lw=1.2, alpha=0.65)
    pdf.text(
        'Inspired by "High Agency" by George Mack  ·  highagency.com',
        cx, oy + TH - 30.0, "NunitoXB", 13.0, color="#FFF3DE", align="center", trk=0.25
    )
    pdf.text(
        "Adapted from the original High Agency Quest Map (CC BY 4.0): https://high-agency-quest.vercel.app/",
        cx, oy + TH - 12.5, "NunitoSB", 11.4, color="#D8C3A4", align="center", trk=0.15
    )

    # Optional crop marks outside trim line
    if bleed_pt > 0:
        ml, gp = 7.0, 1.5
        for cx0, sx in [(ox, -1), (ox+TW, 1)]:
            for cy0, sy in [(oy, -1), (oy+TH, 1)]:
                pdf.line(cx0+sx*gp, cy0, cx0+sx*(gp+ml), cy0, stroke="#FFFFFF", lw=0.6)
                pdf.line(cx0, cy0+sy*gp, cx0, cy0+sy*(gp+ml), stroke="#FFFFFF", lw=0.6)

    pdf.build_pdf(out_path)


def build_og_card(prev_png, out_og):
    tmp_p = os.path.join(TMP_DIR, "og_clay_framed.png")
    subprocess.run([
        "convert", prev_png, "-resize", "x554",
        "(", "+clone", "-background", "#22160D", "-shadow", "40x14+0+10", ")",
        "+swap", "-background", "none", "-layers", "merge", "+repage",
        tmp_p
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
        "-annotate", "+76+386", "18 × 24 in  ·  5400 × 7200 px (300 DPI)\nPrint PDF, Bleed PDF, PNG, SVG & 13 Clay Assets",
        "-stroke", "#D9C5A3", "-strokewidth", "1.5",
        "-draw", "line 76,478 625,478",
        "-stroke", "none",
        "-font", ".work/fonts/Nunito-Bold.ttf", "-pointsize", "15",
        "-fill", "#6B523B",
        "-annotate", "+76+502", "Adapted from webski101 (CC BY 4.0)  ·  highagency.com",
        "-font", ".work/fonts/Nunito-SemiBold.ttf", "-pointsize", "14",
        "-fill", "#8A715A",
        "-annotate", "+76+530", "Winter Swamp -> Spring Blossom -> Summer -> Golden Autumn",
        "-depth", "8", "-strip",
        out_og
    ], check=True)


def build_layered_svg(out_svg, plate_jpg):
    """Build clean layered SVG referencing embedded base plate + editable vector text/signs."""
    sm_plate = os.path.join(TMP_DIR, "svg_plate.jpg")
    subprocess.run(["convert", plate_jpg, "-resize", "1500x2000!", "-quality", "86", sm_plate], check=True)
    b64_plate = base64.b64encode(open(sm_plate, "rb").read()).decode("ascii")
    def px(xp): return TW * xp / 100.0
    def py(yp): return TH * yp / 100.0
    def pw(wp): return TW * wp / 100.0
    def ph(hp): return TH * hp / 100.0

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
        f'    <text x="{TW/2:.1f}" y="{py(6.1):.1f}" text-anchor="middle" class="hd" font-size="73" fill="#FFFDF7" stroke="#4A2711" stroke-width="9.5" paint-order="stroke fill">THE HIGH AGENCY QUEST</text>',
        f'    <text x="{TW/2:.1f}" y="{py(9.2):.1f}" text-anchor="middle" class="bd" font-size="25.5" fill="#3E2312" stroke="#FFF9EB" stroke-width="5" paint-order="stroke fill">Find your way from <tspan fill="#2B6A62">STUCK</tspan> to <tspan fill="#C93F28">DOING</tspan>, one brave step at a time!</text>',
        '  </g>',
        '  <g id="layer-castle-banners">',
        f'    <rect x="{TW/2-234:.1f}" y="{py(10.85):.1f}" width="468" height="44" rx="8" fill="#CC402E" stroke="#4A1A10" stroke-width="2"/>',
        f'    <text x="{TW/2:.1f}" y="{py(10.85)+30.5:.1f}" text-anchor="middle" class="hd" font-size="27" fill="#FFFDF7">I can make things happen.</text>',
        f'    <rect x="{TW/2-89:.1f}" y="{py(34.3)-15:.1f}" width="178" height="30" rx="7" fill="#F5CA53" stroke="#4C2E11" stroke-width="2"/>',
        f'    <text x="{TW/2:.1f}" y="{py(34.3)+6.2:.1f}" text-anchor="middle" class="hd" font-size="17.5" fill="#3A210D">DO-IT CASTLE</text>',
        '  </g>',
        '  <g id="layer-signboards">',
    ]
    for st in STATIONS:
        x, y, w, h = px(st["x"]), py(st["y"]), pw(st["w"]), ph(st["h"])
        lines.append(f'    <g id="sign-{st["num"]}">')
        lines.append(f'      <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14" fill="#8D5A31" stroke="#352010" stroke-width="2.2"/>')
        lines.append(f'      <circle cx="{x+44:.1f}" cy="{y+(h-3)/2:.1f}" r="26.5" fill="{st["accent"]}" stroke="#FFF6E2" stroke-width="2.6"/>')
        lines.append(f'      <text x="{x+44:.1f}" y="{y+(h-3)/2+10.5:.1f}" text-anchor="middle" class="hd" font-size="31" fill="#FFFDF7">{st["num"]}</text>')
        ty = y + 38.0
        for lt in st["title"]:
            lines.append(f'      <text x="{x+84:.1f}" y="{ty:.1f}" class="hd" font-size="22" fill="#FFFDF7">{html.escape(lt)}</text>')
            ty += 25.0
        for lb in st["body"]:
            lines.append(f'      <text x="{x+84:.1f}" y="{ty+4:.1f}" class="bd" font-size="14.5" fill="#F7E8CF">{html.escape(lb)}</text>')
            ty += 19.0
        lines.append('    </g>')
    lines.append('  </g>')
    lines.append('  <g id="layer-swamp-and-credits">')
    lines.append(f'    <text x="{px(13.8):.1f}" y="{py(94.9):.1f}" text-anchor="middle" class="hd" font-size="29" fill="#E6F4F6" stroke="#23343D" stroke-width="7" paint-order="stroke fill">STUCK SWAMP</text>')
    lines.append(f'    <rect x="0" y="{TH-52:.1f}" width="{TW:.0f}" height="52" fill="#221912"/>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-30:.1f}" text-anchor="middle" class="bd" font-size="13" fill="#FFF3DE">Inspired by "High Agency" by George Mack  ·  highagency.com</text>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-12.5:.1f}" text-anchor="middle" class="bd" font-size="11.4" fill="#D8C3A4">Adapted from the original High Agency Quest Map (CC BY 4.0): https://high-agency-quest.vercel.app/</text>')
    lines.append('  </g></svg>')
    with open(out_svg, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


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

    print("1. Compositing 4-seasons clay plate (grounded shadows + golden halo + matte texture)...")
    plate_trim, pw_t, ph_t = build_clay_plate(bleed_px=0)
    plate_bleed, pw_b, ph_b = build_clay_plate(bleed_px=25)  # 25 px at 200 DPI = 0.125" = 9 pt!

    pdf_trim = f"{OUT_DIR}/high-agency-quest-clay-18x24.pdf"
    pdf_bleed = f"{OUT_DIR}/high-agency-quest-clay-18x24-bleed.pdf"
    png_300 = f"{OUT_DIR}/high-agency-quest-clay-18x24-300dpi.png"
    png_prev = f"{OUT_DIR}/high-agency-quest-clay-preview.png"
    svg_path = f"{OUT_DIR}/high-agency-quest-clay-editable.svg"
    og_path = f"{OUT_DIR}/og-clay.png"

    print("2. Building vector-text PDFs (trim + 0.125\" bleed)...")
    render_master_pdf(pdf_trim, plate_trim, pw_t, ph_t, fonts, bleed_pt=0.0)
    render_master_pdf(pdf_bleed, plate_bleed, pw_b, ph_b, fonts, bleed_pt=9.0)

    print("3. Building editable layered SVG...")
    build_layered_svg(svg_path, plate_trim)

    print("4. Rendering exact 5400×7200 px (300 DPI) PNG via Ghostscript...")
    subprocess.run([
        "gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER",
        "-sDEVICE=png16m", "-r300",
        "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-sOutputFile={png_300}", pdf_trim
    ], check=True)

    print("5. Building 1500×2000 preview PNG & 1200×630 OG card...")
    subprocess.run(["convert", png_300, "-filter", "Lanczos", "-resize", "1500x2000!", "-depth", "8", "-strip", png_prev], check=True)
    build_og_card(png_prev, og_path)

    # Generate high-res inspection crops
    subprocess.run(["convert", png_300, "-crop", "5400x2500+0+0", "-resize", "1350x", f"{TMP_DIR}/qa_top.jpg"], check=True)
    subprocess.run(["convert", png_300, "-crop", "5400x2500+0+2500", "-resize", "1350x", f"{TMP_DIR}/qa_mid.jpg"], check=True)
    subprocess.run(["convert", png_300, "-crop", "5400x2200+0+5000", "-resize", "1350x", f"{TMP_DIR}/qa_bot.jpg"], check=True)
    # 100% real 300-DPI pixel crop of Sign 5 + ABC blocks + text sharpness!
    subprocess.run(["convert", png_300, "-crop", "1800x900+2700+3250", f"{TMP_DIR}/qa_100pct_s5.jpg"], check=True)
    subprocess.run(["convert", png_300, "-crop", "2200x1000+300+6200", f"{TMP_DIR}/qa_100pct_hero.jpg"], check=True)

    print("DONE!")
    for p in [pdf_trim, pdf_bleed, svg_path, png_300, png_prev, og_path]:
        print(f"  {p}: {os.path.getsize(p)/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
