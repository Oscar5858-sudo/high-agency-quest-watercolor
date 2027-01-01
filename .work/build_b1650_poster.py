#!/usr/bin/env python3
"""
Unified High-Agency Quest Map — Watercolor Atlas Edition Generator
Produces from ONE single layout specification:
  1. public/downloads/high-agency-quest-18x24.pdf        (18×24 in, true vector text + embedded TTF fonts)
  2. public/downloads/high-agency-quest-18x24-bleed.pdf  (18.25×24.25 in, 0.125" bleed + crop marks)
  3. public/downloads/high-agency-quest-watercolor.svg   (clean layered editable SVG source)
  4. public/downloads/high-agency-quest-18x24-300dpi.png (exact 5400×7200 px via Ghostscript @ 300 DPI)
  5. public/downloads/high-agency-quest-preview.png      (1500×2000 px fast preview for poidh claim upload)
  6. public/og.png                                       (1200×630 px custom Open Graph share card)
"""

import base64
import html
import math
import os
import struct
import subprocess
import zlib

# ---------------------------------------------------------------------------
# 1. Minimal TrueType Parser & PDF 1.4 Embedded Font Builder (no deps!)
# ---------------------------------------------------------------------------

class TTFont:
    def __init__(self, path, ps_name):
        self.path = path
        self.ps_name = ps_name
        with open(path, "rb") as f:
            self.data = f.read()
        self.tables = {}
        num_tables = struct.unpack(">H", self.data[4:6])[0]
        for i in range(num_tables):
            off = 12 + i * 16
            tag = self.data[off:off+4].decode("ascii", errors="ignore")
            _, t_off, t_len = struct.unpack(">III", self.data[off+4:off+16])
            self.tables[tag] = (t_off, t_len)

        # head
        ho, _ = self.tables["head"]
        self.units_per_em = struct.unpack(">H", self.data[ho+18:ho+20])[0]
        self.bbox = struct.unpack(">hhhh", self.data[ho+36:ho+44])

        # hhea
        ao, _ = self.tables["hhea"]
        self.ascent = struct.unpack(">h", self.data[ao+4:ao+6])[0]
        self.descent = struct.unpack(">h", self.data[ao+6:ao+8])[0]
        self.num_hmetrics = struct.unpack(">H", self.data[ao+34:ao+36])[0]

        # hmtx
        mo, _ = self.tables["hmtx"]
        self.adv_widths = []
        for i in range(self.num_hmetrics):
            aw = struct.unpack(">H", self.data[mo+i*4:mo+i*4+2])[0]
            self.adv_widths.append(aw)

        # maxp
        xo, _ = self.tables["maxp"]
        self.num_glyphs = struct.unpack(">H", self.data[xo+4:xo+6])[0]

        # cmap (prefer platform 3 encoding 1 or platform 0 format 4)
        self.cmap = {}
        co, _ = self.tables["cmap"]
        num_sub = struct.unpack(">H", self.data[co+2:co+4])[0]
        chosen = None
        for i in range(num_sub):
            so = co + 4 + i * 8
            pid, eid, rel = struct.unpack(">HHI", self.data[so:so+8])
            if (pid == 3 and eid == 1) or pid == 0:
                sub_off = co + rel
                fmt = struct.unpack(">H", self.data[sub_off:sub_off+2])[0]
                if fmt == 4:
                    chosen = sub_off
                    if pid == 3 and eid == 1:
                        break
        if chosen is not None:
            seg_count_x2 = struct.unpack(">H", self.data[chosen+6:chosen+8])[0]
            seg_count = seg_count_x2 // 2
            end_codes_off = chosen + 14
            start_codes_off = end_codes_off + seg_count_x2 + 2
            id_delta_off = start_codes_off + seg_count_x2
            id_range_off = id_delta_off + seg_count_x2
            for i in range(seg_count):
                ec = struct.unpack(">H", self.data[end_codes_off+i*2:end_codes_off+i*2+2])[0]
                sc = struct.unpack(">H", self.data[start_codes_off+i*2:start_codes_off+i*2+2])[0]
                delta = struct.unpack(">h", self.data[id_delta_off+i*2:id_delta_off+i*2+2])[0]
                roff = struct.unpack(">H", self.data[id_range_off+i*2:id_range_off+i*2+2])[0]
                if sc == 0xFFFF:
                    break
                for cp in range(sc, ec + 1):
                    if roff == 0:
                        gid = (cp + delta) & 0xFFFF
                    else:
                        addr = id_range_off + i * 2 + roff + (cp - sc) * 2
                        if addr + 2 <= len(self.data):
                            gid = struct.unpack(">H", self.data[addr:addr+2])[0]
                            if gid != 0:
                                gid = (gid + delta) & 0xFFFF
                        else:
                            gid = 0
                    if gid != 0:
                        self.cmap[cp] = gid

        # OS/2 cap height fallback
        self.cap_height = int(self.ascent * 0.72)
        if "OS/2" in self.tables:
            oo, olen = self.tables["OS/2"]
            ver = struct.unpack(">H", self.data[oo:oo+2])[0]
            if ver >= 2 and olen >= 90:
                ch = struct.unpack(">h", self.data[oo+88:oo+90])[0]
                if ch > 0:
                    self.cap_height = ch

    def glyph_width_1000(self, cp):
        gid = self.cmap.get(cp, 0)
        if gid >= self.num_hmetrics:
            gid = self.num_hmetrics - 1
        return self.adv_widths[gid] * 1000.0 / self.units_per_em

    def measure_pt(self, text, size_pt, tracking_pt=0.0):
        # Convert unicode smart punctuation properly if present
        w = 0.0
        for i, ch in enumerate(text):
            w += self.glyph_width_1000(ord(ch)) * size_pt / 1000.0
            if tracking_pt and i < len(text) - 1:
                w += tracking_pt
        return w

    def winansi_widths_array(self):
        # Map WinAnsi codes 32..255 (with special Windows-1252 slots 128..159)
        cp1252 = {
            0x80: 0x20AC, 0x82: 0x201A, 0x83: 0x0192, 0x84: 0x201E, 0x85: 0x2026,
            0x86: 0x2020, 0x87: 0x2021, 0x88: 0x02C6, 0x89: 0x2030, 0x8A: 0x0160,
            0x8B: 0x2039, 0x8C: 0x0152, 0x8E: 0x017D, 0x91: 0x2018, 0x92: 0x2019,
            0x93: 0x201C, 0x94: 0x201D, 0x95: 0x2022, 0x96: 0x2013, 0x97: 0x2014,
            0x98: 0x02DC, 0x99: 0x2122, 0x9A: 0x0161, 0x9B: 0x203A, 0x9C: 0x0153,
            0x9E: 0x017E, 0x9F: 0x0178,
        }
        arr = []
        for code in range(32, 256):
            cp = cp1252.get(code, code)
            arr.append(round(self.glyph_width_1000(cp), 1))
        return arr


def encode_winansi(text):
    """Encode Python str to PDF literal string bytes in Windows-1252 (WinAnsiEncoding)."""
    raw = text.encode("cp1252", errors="replace")
    out = bytearray()
    for b in raw:
        if b in (0x28, 0x29, 0x5C):  # ( ) \
            out.append(0x5C)
        out.append(b)
    return b"(" + bytes(out) + b")"


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


# ---------------------------------------------------------------------------
# 2. Dual Output Canvas (writes PDF 1.4 vector commands + clean SVG XML!)
# ---------------------------------------------------------------------------

class PosterPDF:
    def __init__(self, width_pt, height_pt, fonts_dict):
        self.W = width_pt
        self.H = height_pt
        self.fonts = fonts_dict  # alias -> TTFont
        self.cmds = []
        self.extgstates = {}  # key -> (name, dict_str)
        self.images = {}      # name -> (bytes, w, h, filter)

    def _y(self, y_top):
        return self.H - y_top

    def gs_alpha(self, fill_a=1.0, stroke_a=1.0):
        key = (round(fill_a, 3), round(stroke_a, 3))
        if key not in self.extgstates:
            idx = len(self.extgstates) + 1
            name = f"GS{idx}"
            self.extgstates[key] = (name, f"<< /Type /ExtGState /ca {key[0]:.3f} /CA {key[1]:.3f} >>")
        return self.extgstates[key][0]

    def set_alpha(self, fill_a=1.0, stroke_a=None):
        if stroke_a is None:
            stroke_a = fill_a
        name = self.gs_alpha(fill_a, stroke_a)
        self.cmds.append(f"/{name} gs")

    def save(self):
        self.cmds.append("q")

    def restore(self):
        self.cmds.append("Q")

    def fill_rgb(self, h):
        r, g, b = hex_rgb(h)
        self.cmds.append(f"{r:.4f} {g:.4f} {b:.4f} rg")

    def stroke_rgb(self, h):
        r, g, b = hex_rgb(h)
        self.cmds.append(f"{r:.4f} {g:.4f} {b:.4f} RG")

    def line_width(self, lw):
        self.cmds.append(f"{lw:.3f} w")

    def line_cap(self, cap=1):
        self.cmds.append(f"{cap} J")

    def line_join(self, join=1):
        self.cmds.append(f"{join} j")

    def dash(self, arr=None, phase=0):
        if not arr:
            self.cmds.append("[] 0 d")
        else:
            s = " ".join(f"{v:.2f}" for v in arr)
            self.cmds.append(f"[{s}] {phase:.2f} d")

    def add_jpeg(self, name, jpeg_path, px_w, px_h):
        with open(jpeg_path, "rb") as f:
            self.images[name] = (f.read(), px_w, px_h, "/DCTDecode")

    def draw_image(self, name, x, y_top, w, h):
        y_bot = self._y(y_top + h)
        self.cmds.append(f"q {w:.3f} 0 0 {h:.3f} {x:.3f} {y_bot:.3f} cm /{name} Do Q")

    def rounded_rect_path(self, x, y_top, w, h, r):
        r = min(r, w / 2.0, h / 2.0)
        k = 0.5522847498 * r
        x0, x1 = x, x + w
        y_t = self._y(y_top)
        y_b = self._y(y_top + h)
        # Start top-left + r, clockwise in PDF coords
        self.cmds.append(
            f"{x0+r:.3f} {y_t:.3f} m "
            f"{x1-r:.3f} {y_t:.3f} l "
            f"{x1-r+k:.3f} {y_t:.3f} {x1:.3f} {y_t-r+k:.3f} {x1:.3f} {y_t-r:.3f} c "
            f"{x1:.3f} {y_b+r:.3f} l "
            f"{x1:.3f} {y_b+r-k:.3f} {x1-r+k:.3f} {y_b:.3f} {x1-r:.3f} {y_b:.3f} c "
            f"{x0+r:.3f} {y_b:.3f} l "
            f"{x0+r-k:.3f} {y_b:.3f} {x0:.3f} {y_b+r-k:.3f} {x0:.3f} {y_b+r:.3f} c "
            f"{x0:.3f} {y_t-r:.3f} l "
            f"{x0:.3f} {y_t-r+k:.3f} {x0+r-k:.3f} {y_t:.3f} {x0+r:.3f} {y_t:.3f} c h"
        )

    def circle_path(self, cx, cy_top, r):
        cy = self._y(cy_top)
        k = 0.5522847498 * r
        self.cmds.append(
            f"{cx+r:.3f} {cy:.3f} m "
            f"{cx+r:.3f} {cy+k:.3f} {cx+k:.3f} {cy+r:.3f} {cx:.3f} {cy+r:.3f} c "
            f"{cx-k:.3f} {cy+r:.3f} {cx-r:.3f} {cy+k:.3f} {cx-r:.3f} {cy:.3f} c "
            f"{cx-r:.3f} {cy-k:.3f} {cx-k:.3f} {cy-r:.3f} {cx:.3f} {cy-r:.3f} c "
            f"{cx+k:.3f} {cy-r:.3f} {cx+r:.3f} {cy-k:.3f} {cx+r:.3f} {cy:.3f} c h"
        )

    def ellipse_path(self, cx, cy_top, rx, ry):
        cy = self._y(cy_top)
        kx = 0.5522847498 * rx
        ky = 0.5522847498 * ry
        self.cmds.append(
            f"{cx+rx:.3f} {cy:.3f} m "
            f"{cx+rx:.3f} {cy+ky:.3f} {cx+kx:.3f} {cy+ry:.3f} {cx:.3f} {cy+ry:.3f} c "
            f"{cx-kx:.3f} {cy+ry:.3f} {cx-rx:.3f} {cy+ky:.3f} {cx-rx:.3f} {cy:.3f} c "
            f"{cx-rx:.3f} {cy-ky:.3f} {cx-kx:.3f} {cy-ry:.3f} {cx:.3f} {cy-ry:.3f} c "
            f"{cx+kx:.3f} {cy-ry:.3f} {cx+rx:.3f} {cy-ky:.3f} {cx+rx:.3f} {cy:.3f} c h"
        )

    def poly_path(self, pts, close=True):
        s = []
        for i, (x, yt) in enumerate(pts):
            op = "m" if i == 0 else "l"
            s.append(f"{x:.3f} {self._y(yt):.3f} {op}")
        if close:
            s.append("h")
        self.cmds.append(" ".join(s))

    def rect(self, x, y_top, w, h, fill=None, stroke=None, lw=1.0):
        self.save()
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.line_width(lw)
        self.cmds.append(f"{x:.3f} {self._y(y_top+h):.3f} {w:.3f} {h:.3f} re")
        if fill and stroke: self.cmds.append("B")
        elif fill: self.cmds.append("f")
        elif stroke: self.cmds.append("S")
        self.restore()

    def rounded_rect(self, x, y_top, w, h, r, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0:
            self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.line_width(lw)
        self.rounded_rect_path(x, y_top, w, h, r)
        if fill and stroke: self.cmds.append("B")
        elif fill: self.cmds.append("f")
        elif stroke: self.cmds.append("S")
        self.restore()

    def circle(self, cx, cy_top, r, fill=None, stroke=None, lw=1.0, alpha=1.0):
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if fill: self.fill_rgb(fill)
        if stroke: self.stroke_rgb(stroke); self.line_width(lw)
        self.circle_path(cx, cy_top, r)
        if fill and stroke: self.cmds.append("B")
        elif fill: self.cmds.append("f")
        elif stroke: self.cmds.append("S")
        self.restore()

    def line(self, x1, y1_t, x2, y2_t, stroke="#000000", lw=1.0, alpha=1.0, cap=1, dash=None):
        self.save()
        if alpha < 1.0: self.set_alpha(1.0, alpha)
        self.stroke_rgb(stroke); self.line_width(lw); self.line_cap(cap)
        if dash: self.dash(dash)
        self.cmds.append(f"{x1:.3f} {self._y(y1_t):.3f} m {x2:.3f} {self._y(y2_t):.3f} l S")
        self.restore()

    def text(self, s, x, y_baseline_top, font_alias, size_pt, color="#2E2014",
             align="left", tracking_pt=0.0, stroke=None, stroke_lw=0.0, alpha=1.0,
             rotate_deg=0.0, rot_cx=None, rot_cy_top=None):
        f = self.fonts[font_alias]
        w = f.measure_pt(s, size_pt, tracking_pt)
        if align == "center":
            tx = x - w / 2.0
        elif align == "right":
            tx = x - w
        else:
            tx = x
        ty = self._y(y_baseline_top)
        self.save()
        if alpha < 1.0: self.set_alpha(alpha)
        if rotate_deg != 0.0:
            rcx = x if rot_cx is None else rot_cx
            rcy = self._y(y_baseline_top if rot_cy_top is None else rot_cy_top)
            rad = math.radians(-rotate_deg)  # clockwise visually
            c, sn = math.cos(rad), math.sin(rad)
            # translate to origin, rotate, translate back
            self.cmds.append(f"1 0 0 1 {rcx:.3f} {rcy:.3f} cm {c:.5f} {sn:.5f} {-sn:.5f} {c:.5f} 0 0 cm 1 0 0 1 {-rcx:.3f} {-rcy:.3f} cm")
        self.fill_rgb(color)
        mode = 0
        if stroke and stroke_lw > 0:
            self.stroke_rgb(stroke)
            self.line_width(stroke_lw)
            self.line_join(1)
            mode = 2  # fill then stroke
        self.cmds.append("BT")
        self.cmds.append(f"/{font_alias} {size_pt:.3f} Tf")
        if tracking_pt != 0.0:
            self.cmds.append(f"{tracking_pt:.3f} Tc")
        if mode != 0:
            self.cmds.append(f"{mode} Tr")
        self.cmds.append(f"1 0 0 1 {tx:.3f} {ty:.3f} Tm")
        self.cmds.append(encode_winansi(s).decode("latin1") + " Tj")
        self.cmds.append("ET")
        self.restore()

    def text_stroke_under(self, s, x, y_baseline_top, font_alias, size_pt,
                          fill_color, halo_color, halo_lw, align="center", tracking_pt=0.0):
        """Draw crisp thick halo stroke first, then sharp clean fill on top."""
        f = self.fonts[font_alias]
        w = f.measure_pt(s, size_pt, tracking_pt)
        tx = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
        ty = self._y(y_baseline_top)
        # Pass 1: stroke only
        self.save()
        self.stroke_rgb(halo_color); self.line_width(halo_lw); self.line_join(1)
        self.cmds.append(f"BT /{font_alias} {size_pt:.3f} Tf {tracking_pt:.3f} Tc 1 Tr 1 0 0 1 {tx:.3f} {ty:.3f} Tm {encode_winansi(s).decode('latin1')} Tj ET")
        self.restore()
        # Pass 2: crisp fill
        self.text(s, x, y_baseline_top, font_alias, size_pt, color=fill_color, align=align, tracking_pt=tracking_pt)

    def build_pdf(self, out_path):
        objs = []
        def add_obj(body_bytes):
            objs.append(body_bytes)
            return len(objs)

        # 1: Catalog placeholder, 2: Pages placeholder
        add_obj(b"")  # 1
        add_obj(b"")  # 2

        # Fonts (embed full static TrueType FontFile2 compressed via FlateDecode!)
        font_refs = {}
        for alias, f in self.fonts.items():
            comp_ttf = zlib.compress(f.data, 9)
            ff_id = add_obj(
                f"<< /Length {len(comp_ttf)} /Length1 {len(f.data)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
                + comp_ttf + b"\nendstream"
            )
            scale = 1000.0 / f.units_per_em
            bbox = [int(round(v * scale)) for v in f.bbox]
            asc = int(round(f.ascent * scale))
            desc = int(round(f.descent * scale))
            ch = int(round(f.cap_height * scale))
            fd_id = add_obj(
                f"<< /Type /FontDescriptor /FontName /{f.ps_name} /Flags 32 "
                f"/FontBBox [{bbox[0]} {bbox[1]} {bbox[2]} {bbox[3]}] "
                f"/ItalicAngle 0 /Ascent {asc} /Descent {desc} /CapHeight {ch} "
                f"/StemV 80 /FontFile2 {ff_id} 0 R >>".encode("ascii")
            )
            widths = " ".join(str(w) for w in f.winansi_widths_array())
            w_id = add_obj(f"[ {widths} ]".encode("ascii"))
            font_id = add_obj(
                f"<< /Type /Font /Subtype /TrueType /BaseFont /{f.ps_name} "
                f"/Encoding /WinAnsiEncoding /FirstChar 32 /LastChar 255 "
                f"/Widths {w_id} 0 R /FontDescriptor {fd_id} 0 R >>".encode("ascii")
            )
            font_refs[alias] = font_id

        # ExtGState
        gs_refs = {}
        for (name, dstr) in self.extgstates.values():
            gs_refs[name] = add_obj(dstr.encode("ascii"))

        # Images
        img_refs = {}
        for name, (data, pw, ph, flt) in self.images.items():
            img_refs[name] = add_obj(
                f"<< /Type /XObject /Subtype /Image /Width {pw} /Height {ph} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter {flt} /Length {len(data)} >>\nstream\n".encode("ascii")
                + data + b"\nendstream"
            )

        # Page content stream
        raw_content = "\n".join(self.cmds).encode("latin1")
        comp_content = zlib.compress(raw_content, 9)
        content_id = add_obj(
            f"<< /Length {len(comp_content)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
            + comp_content + b"\nendstream"
        )

        # Resources
        f_res = " ".join(f"/{k} {v} 0 R" for k, v in font_refs.items())
        gs_res = " ".join(f"/{k} {v} 0 R" for k, v in gs_refs.items())
        im_res = " ".join(f"/{k} {v} 0 R" for k, v in img_refs.items())
        page_id = add_obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.W:.3f} {self.H:.3f}] "
            f"/Resources << /Font << {f_res} >> /ExtGState << {gs_res} >> /XObject << {im_res} >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )

        objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objs[1] = f"<< /Type /Pages /Kids [{page_id} 0 R] /Count 1 >>".encode("ascii")

        # Write PDF
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for idx, body in enumerate(objs, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(body)
            out.extend(b"\nendobj\n")
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objs)+1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        out.extend(
            f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )
        with open(out_path, "wb") as f:
            f.write(out)


# ---------------------------------------------------------------------------
# 3. Hand-Drawn Storybook Vector Icons (shared between PDF & SVG!)
# ---------------------------------------------------------------------------

def draw_pdf_icon(pdf, kind, cx, cy, s, color):
    """Draw delicate sepia-ink + watercolor-accented icon centered at (cx, cy), radius ~s."""
    ink = "#3B2818"
    pdf.save()
    pdf.line_cap(1); pdf.line_join(1)
    if kind == "paper":
        # Paper wall with tiny star + poke ripple (Step 1: some walls are just paper!)
        w, h = s * 1.48, s * 1.72
        pdf.rounded_rect(cx - w/2 + 2.2, cy - h/2 + 2.2, w, h, 3.0, fill="#D8C8AE", alpha=0.55)
        pdf.rounded_rect(cx - w/2, cy - h/2, w, h, 3.0, fill="#FFFBF2", stroke=ink, lw=1.7)
        # Folded corner
        fx, fy = cx + w/2 - s*0.42, cy - h/2
        pdf.poly_path([(fx, fy), (cx+w/2, fy+s*0.42), (fx, fy+s*0.42)])
        pdf.fill_rgb("#EADCC4"); pdf.cmds.append("B")
        # Gentle horizontal rule lines
        pdf.line(cx - w*0.30, cy - s*0.30, cx + w*0.08, cy - s*0.30, stroke="#9E8264", lw=1.1)
        pdf.line(cx - w*0.30, cy - s*0.08, cx + w*0.28, cy - s*0.08, stroke="#9E8264", lw=1.1)
        # Small torn poke star / burst at bottom
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rr = s * (0.40 if i % 2 == 0 else 0.19)
            pts.append((cx + math.cos(ang)*rr, cy + s*0.30 + math.sin(ang)*rr))
        pdf.fill_rgb(color); pdf.stroke_rgb(ink); pdf.line_width(1.3)
        pdf.poly_path(pts); pdf.cmds.append("B")

    elif kind == "steps":
        # Two tiny brave footprints stepping forward & upward (Step 2)
        for dx, dy, rot in [(-s*0.42, s*0.24, -14), (s*0.40, -s*0.22, -8)]:
            pdf.save()
            rcx, rcy = cx + dx, pdf._y(cy + dy)
            rad = math.radians(-rot)
            c, sn = math.cos(rad), math.sin(rad)
            pdf.cmds.append(f"1 0 0 1 {rcx:.3f} {rcy:.3f} cm {c:.5f} {sn:.5f} {-sn:.5f} {c:.5f} 0 0 cm 1 0 0 1 {-rcx:.3f} {-rcy:.3f} cm")
            # sole
            pdf.fill_rgb(color); pdf.stroke_rgb(ink); pdf.line_width(1.4)
            pdf.ellipse_path(cx+dx, cy+dy+s*0.18, s*0.29, s*0.40); pdf.cmds.append("B")
            # heel
            pdf.ellipse_path(cx+dx, cy+dy+s*0.64, s*0.21, s*0.20); pdf.cmds.append("B")
            # toes
            for td, tr in [(-0.22, 0.085), (-0.06, 0.095), (0.10, 0.09), (0.24, 0.075)]:
                pdf.circle(cx+dx+s*td, cy+dy-s*0.30 - (0.04*s if abs(td)<0.12 else 0), s*tr, fill=color, stroke=ink, lw=1.1)
            pdf.restore()

    elif kind == "mountain":
        # Mountain peak with waving pennant flag (Step 3)
        pdf.fill_rgb("#D8E2DB"); pdf.stroke_rgb(ink); pdf.line_width(1.6)
        pdf.poly_path([(cx - s*0.95, cy + s*0.72), (cx - s*0.02, cy - s*0.58), (cx + s*0.95, cy + s*0.72)])
        pdf.cmds.append("B")
        # Snow cap
        pdf.fill_rgb("#FFFBF3"); pdf.stroke_rgb(ink); pdf.line_width(1.2)
        pdf.poly_path([(cx - s*0.02, cy - s*0.58), (cx - s*0.34, cy - s*0.12), (cx - s*0.12, cy - s*0.20),
                       (cx + s*0.04, cy - s*0.08), (cx + s*0.30, cy - s*0.14)])
        pdf.cmds.append("B")
        # Shaded ridge
        pdf.fill_rgb("#9EB1A7"); pdf.set_alpha(0.55)
        pdf.poly_path([(cx - s*0.02, cy - s*0.58), (cx + s*0.95, cy + s*0.72), (cx + s*0.14, cy + s*0.72)])
        pdf.cmds.append("f"); pdf.set_alpha(1.0)
        # Flag pole + flag
        pdf.line(cx - s*0.02, cy - s*0.58, cx - s*0.02, cy - s*1.12, stroke=ink, lw=1.6)
        pdf.fill_rgb(color); pdf.stroke_rgb(ink); pdf.line_width(1.2)
        pdf.poly_path([(cx - s*0.02, cy - s*1.10), (cx + s*0.56, cy - s*0.94), (cx - s*0.02, cy - s*0.78)])
        pdf.cmds.append("B")

    elif kind == "clue":
        # Brass magnifying glass with curious question mark (Step 4)
        # Handle
        pdf.line(cx + s*0.38, cy + s*0.38, cx + s*0.88, cy + s*0.88, stroke=ink, lw=5.5, cap=1)
        pdf.line(cx + s*0.38, cy + s*0.38, cx + s*0.88, cy + s*0.88, stroke="#B77E49", lw=3.0, cap=1)
        # Rim & lens
        pdf.circle(cx - s*0.12, cy - s*0.12, s*0.66, fill=color, stroke=ink, lw=1.6)
        pdf.circle(cx - s*0.12, cy - s*0.12, s*0.50, fill="#F3F9F8", stroke=ink, lw=1.2)
        # Question mark
        pdf.text("?", cx - s*0.12, cy + s*0.14, "FrauncesXB", s*0.74, color="#2D5A5C", align="center")

    elif kind == "blocks":
        # Charming wooden A / B / C toy blocks (Step 5)
        bw = s * 0.68
        # C top
        pdf.rounded_rect(cx - bw/2, cy - bw - 1.5, bw, bw, 3.0, fill="#E8BE5A", stroke=ink, lw=1.4)
        pdf.text("C", cx, cy - bw*0.26 - 1.5, "NunitoXB", s*0.42, color=ink, align="center")
        # A bottom-left
        pdf.rounded_rect(cx - bw - 2.0, cy + 1.5, bw, bw, 3.0, fill="#D57359", stroke=ink, lw=1.4)
        pdf.text("A", cx - bw/2 - 2.0, cy + bw*0.74 + 1.5, "NunitoXB", s*0.42, color="#FFFDF8", align="center")
        # B bottom-right
        pdf.rounded_rect(cx + 2.0, cy + 1.5, bw, bw, 3.0, fill="#588996", stroke=ink, lw=1.4)
        pdf.text("B", cx + bw/2 + 2.0, cy + bw*0.74 + 1.5, "NunitoXB", s*0.42, color="#FFFDF8", align="center")

    elif kind == "hand":
        # Friendly waving/raised hand with gentle energy rays (Step 6)
        # Energy rays
        for ang_deg in [-132, -104, -76, -48]:
            a = math.radians(ang_deg)
            pdf.line(cx + math.cos(a)*s*0.78, cy - s*0.05 + math.sin(a)*s*0.78,
                     cx + math.cos(a)*s*1.02, cy - s*0.05 + math.sin(a)*s*1.02,
                     stroke=color, lw=1.8, cap=1)
        # Palm
        pdf.rounded_rect(cx - s*0.42, cy - s*0.08, s*0.84, s*0.82, s*0.30, fill="#EAC096", stroke=ink, lw=1.5)
        # Fingers
        fingers = [(-0.34, -0.58, 0.21, 0.62), (-0.12, -0.72, 0.21, 0.72),
                   (0.10, -0.66, 0.21, 0.66), (0.31, -0.48, 0.19, 0.50)]
        for fx, fy, fw, fh in fingers:
            pdf.rounded_rect(cx + s*fx - s*fw/2, cy + s*fy, s*fw, s*fh, s*fw/2, fill="#EAC096", stroke=ink, lw=1.4)
        # Thumb
        pdf.save()
        tx, ty = cx - s*0.46, cy + s*0.26
        rcx, rcy = tx, pdf._y(ty)
        rad = math.radians(32)
        c, sn = math.cos(rad), math.sin(rad)
        pdf.cmds.append(f"1 0 0 1 {rcx:.3f} {rcy:.3f} cm {c:.5f} {sn:.5f} {-sn:.5f} {c:.5f} 0 0 cm 1 0 0 1 {-rcx:.3f} {-rcy:.3f} cm")
        pdf.rounded_rect(tx - s*0.11, ty - s*0.24, s*0.22, s*0.50, s*0.11, fill="#EAC096", stroke=ink, lw=1.4)
        pdf.restore()
        # Small heart accent in palm
        pdf.circle(cx, cy + s*0.30, s*0.14, fill=color, alpha=0.82)
    pdf.restore()


def svg_icon_markup(kind, cx, cy, s, color):
    ink = "#3B2818"
    if kind == "paper":
        w, h = s * 1.48, s * 1.72
        fx, fy = cx + w/2 - s*0.42, cy - h/2
        pts = " ".join(
            f"{cx + math.cos(math.radians(-90+i*36))*s*(0.40 if i%2==0 else 0.19):.1f},"
            f"{cy + s*0.30 + math.sin(math.radians(-90+i*36))*s*(0.40 if i%2==0 else 0.19):.1f}"
            for i in range(10)
        )
        return (
            f'<rect x="{cx-w/2+2.2:.1f}" y="{cy-h/2+2.2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="#D8C8AE" opacity="0.55"/>'
            f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="#FFFBF2" stroke="{ink}" stroke-width="1.7"/>'
            f'<polygon points="{fx:.1f},{fy:.1f} {cx+w/2:.1f},{fy+s*0.42:.1f} {fx:.1f},{fy+s*0.42:.1f}" fill="#EADCC4" stroke="{ink}" stroke-width="1.2"/>'
            f'<line x1="{cx-w*0.30:.1f}" y1="{cy-s*0.30:.1f}" x2="{cx+w*0.08:.1f}" y2="{cy-s*0.30:.1f}" stroke="#9E8264" stroke-width="1.1"/>'
            f'<line x1="{cx-w*0.30:.1f}" y1="{cy-s*0.08:.1f}" x2="{cx+w*0.28:.1f}" y2="{cy-s*0.08:.1f}" stroke="#9E8264" stroke-width="1.1"/>'
            f'<polygon points="{pts}" fill="{color}" stroke="{ink}" stroke-width="1.3"/>'
        )
    if kind == "steps":
        parts = []
        for dx, dy, rot in [(-s*0.42, s*0.24, -14), (s*0.40, -s*0.22, -8)]:
            toes = "".join(
                f'<circle cx="{cx+dx+s*td:.1f}" cy="{cy+dy-s*0.30-(0.04*s if abs(td)<0.12 else 0):.1f}" r="{s*tr:.1f}" fill="{color}" stroke="{ink}" stroke-width="1.1"/>'
                for td, tr in [(-0.22,0.085),(-0.06,0.095),(0.10,0.09),(0.24,0.075)]
            )
            parts.append(
                f'<g transform="rotate({rot} {cx+dx:.1f} {cy+dy:.1f})">'
                f'<ellipse cx="{cx+dx:.1f}" cy="{cy+dy+s*0.18:.1f}" rx="{s*0.29:.1f}" ry="{s*0.40:.1f}" fill="{color}" stroke="{ink}" stroke-width="1.4"/>'
                f'<ellipse cx="{cx+dx:.1f}" cy="{cy+dy+s*0.64:.1f}" rx="{s*0.21:.1f}" ry="{s*0.20:.1f}" fill="{color}" stroke="{ink}" stroke-width="1.4"/>'
                f'{toes}</g>'
            )
        return "".join(parts)
    if kind == "mountain":
        return (
            f'<polygon points="{cx-s*0.95:.1f},{cy+s*0.72:.1f} {cx-s*0.02:.1f},{cy-s*0.58:.1f} {cx+s*0.95:.1f},{cy+s*0.72:.1f}" fill="#D8E2DB" stroke="{ink}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<polygon points="{cx-s*0.02:.1f},{cy-s*0.58:.1f} {cx-s*0.34:.1f},{cy-s*0.12:.1f} {cx-s*0.12:.1f},{cy-s*0.20:.1f} {cx+s*0.04:.1f},{cy-s*0.08:.1f} {cx+s*0.30:.1f},{cy-s*0.14:.1f}" fill="#FFFBF3" stroke="{ink}" stroke-width="1.2"/>'
            f'<line x1="{cx-s*0.02:.1f}" y1="{cy-s*0.58:.1f}" x2="{cx-s*0.02:.1f}" y2="{cy-s*1.12:.1f}" stroke="{ink}" stroke-width="1.6"/>'
            f'<polygon points="{cx-s*0.02:.1f},{cy-s*1.10:.1f} {cx+s*0.56:.1f},{cy-s*0.94:.1f} {cx-s*0.02:.1f},{cy-s*0.78:.1f}" fill="{color}" stroke="{ink}" stroke-width="1.2"/>'
        )
    if kind == "clue":
        return (
            f'<line x1="{cx+s*0.38:.1f}" y1="{cy+s*0.38:.1f}" x2="{cx+s*0.88:.1f}" y2="{cy+s*0.88:.1f}" stroke="{ink}" stroke-width="5.5" stroke-linecap="round"/>'
            f'<line x1="{cx+s*0.38:.1f}" y1="{cy+s*0.38:.1f}" x2="{cx+s*0.88:.1f}" y2="{cy+s*0.88:.1f}" stroke="#B77E49" stroke-width="3.0" stroke-linecap="round"/>'
            f'<circle cx="{cx-s*0.12:.1f}" cy="{cy-s*0.12:.1f}" r="{s*0.66:.1f}" fill="{color}" stroke="{ink}" stroke-width="1.6"/>'
            f'<circle cx="{cx-s*0.12:.1f}" cy="{cy-s*0.12:.1f}" r="{s*0.50:.1f}" fill="#F3F9F8" stroke="{ink}" stroke-width="1.2"/>'
            f'<text x="{cx-s*0.12:.1f}" y="{cy+s*0.14:.1f}" text-anchor="middle" font-family="Fraunces, Georgia, serif" font-weight="800" font-size="{s*0.74:.1f}" fill="#2D5A5C">?</text>'
        )
    if kind == "blocks":
        bw = s * 0.68
        return (
            f'<rect x="{cx-bw/2:.1f}" y="{cy-bw-1.5:.1f}" width="{bw:.1f}" height="{bw:.1f}" rx="3" fill="#E8BE5A" stroke="{ink}" stroke-width="1.4"/>'
            f'<text x="{cx:.1f}" y="{cy-bw*0.26-1.5:.1f}" text-anchor="middle" font-family="Nunito, sans-serif" font-weight="800" font-size="{s*0.42:.1f}" fill="{ink}">C</text>'
            f'<rect x="{cx-bw-2:.1f}" y="{cy+1.5:.1f}" width="{bw:.1f}" height="{bw:.1f}" rx="3" fill="#D57359" stroke="{ink}" stroke-width="1.4"/>'
            f'<text x="{cx-bw/2-2:.1f}" y="{cy+bw*0.74+1.5:.1f}" text-anchor="middle" font-family="Nunito, sans-serif" font-weight="800" font-size="{s*0.42:.1f}" fill="#FFFDF8">A</text>'
            f'<rect x="{cx+2:.1f}" y="{cy+1.5:.1f}" width="{bw:.1f}" height="{bw:.1f}" rx="3" fill="#588996" stroke="{ink}" stroke-width="1.4"/>'
            f'<text x="{cx+bw/2+2:.1f}" y="{cy+bw*0.74+1.5:.1f}" text-anchor="middle" font-family="Nunito, sans-serif" font-weight="800" font-size="{s*0.42:.1f}" fill="#FFFDF8">B</text>'
        )
    # hand
    rays = "".join(
        f'<line x1="{cx+math.cos(math.radians(a))*s*0.78:.1f}" y1="{cy-s*0.05+math.sin(math.radians(a))*s*0.78:.1f}" '
        f'x2="{cx+math.cos(math.radians(a))*s*1.02:.1f}" y2="{cy-s*0.05+math.sin(math.radians(a))*s*1.02:.1f}" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>'
        for a in [-132, -104, -76, -48]
    )
    fingers = "".join(
        f'<rect x="{cx+s*fx-s*fw/2:.1f}" y="{cy+s*fy:.1f}" width="{s*fw:.1f}" height="{s*fh:.1f}" rx="{s*fw/2:.1f}" fill="#EAC096" stroke="{ink}" stroke-width="1.4"/>'
        for fx, fy, fw, fh in [(-0.34,-0.58,0.21,0.62),(-0.12,-0.72,0.21,0.72),(0.10,-0.66,0.21,0.66),(0.31,-0.48,0.19,0.50)]
    )
    return (
        rays
        + f'<rect x="{cx-s*0.42:.1f}" y="{cy-s*0.08:.1f}" width="{s*0.84:.1f}" height="{s*0.82:.1f}" rx="{s*0.30:.1f}" fill="#EAC096" stroke="{ink}" stroke-width="1.5"/>'
        + fingers
        + f'<rect x="{cx-s*0.57:.1f}" y="{cy+s*0.02:.1f}" width="{s*0.22:.1f}" height="{s*0.50:.1f}" rx="{s*0.11:.1f}" fill="#EAC096" stroke="{ink}" stroke-width="1.4" transform="rotate(-32 {cx-s*0.46:.1f} {cy+s*0.26:.1f})"/>'
        + f'<circle cx="{cx:.1f}" cy="{cy+s*0.30:.1f}" r="{s*0.14:.1f}" fill="{color}" opacity="0.82"/>'
    )


# ---------------------------------------------------------------------------
# 4. Layout Spec (Exact Verbatim Copy from Original #1583 Poster!)
# ---------------------------------------------------------------------------

STEPS = [
    {
        "num": 1, "side": "right", "icon": "paper", "accent": "#C85A47",
        "title_lines": ["What's REALLY", "stopping me?"],
        "highlight_word": "REALLY",
        "body_lines": ["Some walls are just paper.", "Poke them."],
        "x_pct": 63.0, "y_pct": 72.3, "w_pct": 34.4, "h_pct": 8.6,
    },
    {
        "num": 2, "side": "left", "icon": "steps", "accent": "#CE7B32",
        "title_lines": ["Try one tiny step", "NOW!"],
        "highlight_word": "NOW!",
        "body_lines": ["Small moves beat", "big waiting."],
        "x_pct": 2.6, "y_pct": 61.5, "w_pct": 34.4, "h_pct": 8.6,
    },
    {
        "num": 3, "side": "right", "icon": "mountain", "accent": "#C99A2E",
        "title_lines": ["Hard isn't", "impossible"],
        "highlight_word": None,
        "body_lines": ["Ask: what would", "need to change?"],
        "x_pct": 63.0, "y_pct": 52.2, "w_pct": 34.4, "h_pct": 8.6,
    },
    {
        "num": 4, "side": "left", "icon": "clue", "accent": "#5A8B4F",
        "title_lines": ["Oops = clues"],
        "highlight_word": None,
        "body_lines": ["Every mistake teaches", "you something."],
        "x_pct": 2.6, "y_pct": 48.2, "w_pct": 34.4, "h_pct": 8.6,
    },
    {
        "num": 5, "side": "right", "icon": "blocks", "accent": "#427791",
        "title_lines": ["Grown-ups are", "figuring it out too"],
        "highlight_word": None,
        "body_lines": ["Nobody has it all solved.", "You can build things too!"],
        "x_pct": 63.0, "y_pct": 41.2, "w_pct": 34.4, "h_pct": 8.8,
    },
    {
        "num": 6, "side": "left", "icon": "hand", "accent": "#6E5887",
        "title_lines": ["Ask for help,", "then keep going"],
        "highlight_word": None,
        "body_lines": ["Asking is a power move."],
        "x_pct": 2.6, "y_pct": 35.6, "w_pct": 34.4, "h_pct": 8.6,
    },
]

SWAMP_SIGNS = [
    {"lines": ["Someone else", "will fix it"], "cx_pct": 12.8, "cy_pct": 85.8, "w_pct": 16.8, "h_pct": 4.9, "rot": -2.8},
    {"lines": ["I can't"], "cx_pct": 29.8, "cy_pct": 86.2, "w_pct": 12.4, "h_pct": 4.2, "rot": 2.0},
    {"lines": ["I'll wait until", "someone says yes"], "cx_pct": 48.0, "cy_pct": 85.7, "w_pct": 18.8, "h_pct": 4.9, "rot": -1.8},
    {"lines": ["That's just", "how it is"], "cx_pct": 66.4, "cy_pct": 85.2, "w_pct": 13.8, "h_pct": 4.9, "rot": 2.4},
]


def render_poster_pdf(out_path, bg_jpg, bg_w, bg_h, fonts, bleed_pt=0.0):
    # Trim size: 18 × 24 inches = 1296 × 1728 pt
    TW, TH = 1296.0, 1728.0
    W, H = TW + 2 * bleed_pt, TH + 2 * bleed_pt
    ox, oy = bleed_pt, bleed_pt  # origin of trim box inside page

    pdf = PosterPDF(W, H, fonts)
    pdf.add_jpeg("BG_ART", bg_jpg, bg_w, bg_h)

    # Full archival cream paper background (fills entire bleed area too!)
    pdf.rect(0, 0, W, H, fill="#FBF6EC")

    # Museum mat margins inside trim box
    MAT_L, MAT_R, MAT_T, MAT_B = 26.0, 26.0, 26.0, 56.0
    AX = ox + MAT_L
    AY = oy + MAT_T
    AW = TW - MAT_L - MAT_R  # 1244 pt
    AH = TH - MAT_T - MAT_B  # 1646 pt (ratio 0.7557 ≈ 0.7467 of 896×1200!)

    # Draw watercolor art clipped neatly to inner frame
    pdf.save()
    pdf.cmds.append(f"{AX:.3f} {pdf._y(AY + AH):.3f} {AW:.3f} {AH:.3f} re W n")
    # Cover-fit preserving aspect ratio strictly
    img_aspect = bg_w / float(bg_h)
    box_aspect = AW / AH
    if img_aspect > box_aspect:
        dh = AH
        dw = AH * img_aspect
        dx = AX - (dw - AW) / 2.0
        dy = AY
    else:
        dw = AW
        dh = AW / img_aspect
        dx = AX
        dy = AY - (dh - AH) / 2.0
    pdf.draw_image("BG_ART", dx, dy, dw, dh)

    # Very subtle sunlit sky wash at the very top so the serif title reads effortlessly
    for i in range(14):
        t = i / 13.0
        band_h = AH * 0.012
        pdf.save()
        pdf.set_alpha(0.32 * (1.0 - t) ** 1.7)
        pdf.fill_rgb("#FCF8EE")
        pdf.cmds.append(f"{AX:.2f} {pdf._y(AY + t * AH * 0.14 + band_h):.2f} {AW:.2f} {band_h + 1:.2f} re f")
        pdf.restore()

    # Very subtle warm vignette edge along inside bottom so signs feel grounded
    for i in range(10):
        t = i / 9.0
        bh = AH * 0.010
        pdf.save()
        pdf.set_alpha(0.16 * (t ** 1.8))
        pdf.fill_rgb("#243120")
        pdf.cmds.append(f"{AX:.2f} {pdf._y(AY + AH * 0.90 + t * AH * 0.10):.2f} {AW:.2f} {bh + 1:.2f} re f")
        pdf.restore()

    # Helper: convert art-box % to PDF pt
    def px(xp): return AX + AW * xp / 100.0
    def py(yp): return AY + AH * yp / 100.0
    def pw(wp): return AW * wp / 100.0
    def ph(hp): return AH * hp / 100.0

    # --- A. TITLE & SUBTITLE (clean open morning sky above castle flags!) ---
    cx = px(50.0)
    title_str = "THE HIGH AGENCY QUEST"
    title_sz = 64.0
    title_y = py(5.85)
    # Soft warm shadow + crisp cream halo + deep sepia-espresso display serif
    pdf.text(title_str, cx + 1.8, title_y + 2.6, "FrauncesXB", title_sz,
             color="#7A5B3A", align="center", tracking_pt=1.0, alpha=0.22)
    pdf.text_stroke_under(title_str, cx, title_y, "FrauncesXB", title_sz,
                          fill_color="#2D1F13", halo_color="#FCF8EE", halo_lw=7.5,
                          align="center", tracking_pt=1.0)

    # Delicate gold hairline flourish beneath title
    rule_y = py(7.05)
    pdf.line(cx - 335, rule_y, cx - 18, rule_y, stroke="#B58949", lw=1.2, alpha=0.75)
    pdf.line(cx + 18, rule_y, cx + 335, rule_y, stroke="#B58949", lw=1.2, alpha=0.75)
    pdf.fill_rgb("#C99A2E")
    pdf.poly_path([(cx, rule_y - 4.8), (cx + 5.6, rule_y), (cx, rule_y + 4.8), (cx - 5.6, rule_y)])
    pdf.cmds.append("f")

    # Subtitle with multi-color STUCK (moss) and DOING (terracotta)
    sub_sz = 25.0
    sub_y = py(9.55)
    parts = [
        ("Find your way from ", "NunitoXB", "#3B2818"),
        ("STUCK", "NunitoXB", "#35663A"),
        (" to ", "NunitoXB", "#3B2818"),
        ("DOING", "NunitoXB", "#B9442A"),
        (", one brave step at a time!", "NunitoXB", "#3B2818"),
    ]
    total_sw = sum(fonts[fa].measure_pt(txt, sub_sz, 0.2) for txt, fa, _ in parts)
    cur_x = cx - total_sw / 2.0
    for txt, fa, col in parts:
        # soft cream backing halo for supreme legibility over sky clouds
        pdf.text_stroke_under(txt, cur_x, sub_y, fa, sub_sz, fill_color=col,
                              halo_color="#FCF8EE", halo_lw=4.5, align="left", tracking_pt=0.2)
        cur_x += fonts[fa].measure_pt(txt, sub_sz, 0.2)

    # --- B. CASTLE SWALLOWTAIL RIBBON ("I can make things happen.") ---
    # Sits delicately centered right ABOVE the tallest yellow pennant (pennant top y ≈ 14.3%)!
    rib_cx = px(50.0)
    rib_w = 500.0
    rib_h = 44.0
    rib_top = py(10.85)
    # Shadow tails & ribbon
    def draw_ribbon(dx, dy, fill_c, tail_c, stroke_c=None, alpha=1.0):
        pdf.save()
        if alpha < 1.0: pdf.set_alpha(alpha)
        rx0, rx1 = rib_cx - rib_w/2 + dx, rib_cx + rib_w/2 + dx
        ry0, ry1 = rib_top + dy, rib_top + rib_h + dy
        # Left swallowtail
        pdf.fill_rgb(tail_c)
        if stroke_c: pdf.stroke_rgb(stroke_c); pdf.line_width(1.6); pdf.line_join(1)
        pdf.poly_path([
            (rx0 + 18, ry0 + 6), (rx0 - 38, ry0 + 6),
            (rx0 - 18, ry0 + rib_h/2 + 4), (rx0 - 38, ry1 + 6),
            (rx0 + 18, ry1 + 6)
        ])
        pdf.cmds.append("B" if stroke_c else "f")
        # Right swallowtail
        pdf.poly_path([
            (rx1 - 18, ry0 + 6), (rx1 + 38, ry0 + 6),
            (rx1 + 18, ry0 + rib_h/2 + 4), (rx1 + 38, ry1 + 6),
            (rx1 - 18, ry1 + 6)
        ])
        pdf.cmds.append("B" if stroke_c else "f")
        # Main ribbon body
        pdf.rounded_rect(rx0, ry0, rib_w, rib_h, 6.0, fill=fill_c, stroke=stroke_c, lw=1.8 if stroke_c else 0)
        pdf.restore()

    draw_ribbon(2.0, 3.5, "#3B2818", "#3B2818", alpha=0.18)
    draw_ribbon(0, 0, "#C4543B", "#9D3B26", stroke_c="#4B2819")
    # Inner delicate stitched gold border
    pdf.rounded_rect(rib_cx - rib_w/2 + 4.5, rib_top + 4.5, rib_w - 9.0, rib_h - 9.0, 3.5,
                     stroke="#F3D999", lw=0.9, alpha=0.75)
    pdf.text("I can make things happen.", rib_cx, rib_top + 30.5, "LoraI", 26.5,
             color="#FFF9EE", align="center", tracking_pt=0.4)

    # --- C. PETITE BRASS CASTLE PLAQUE ("DO-IT CASTLE") ---
    # Tucked neatly at the castle hill crest directly beneath the open wooden gate (x≈57%, y≈40.7%)
    pl_cx, pl_cy = px(57.1), py(41.55)
    pl_w, pl_h = 152.0, 27.0
    pdf.rounded_rect(pl_cx - pl_w/2 + 1.5, pl_cy - pl_h/2 + 2.2, pl_w, pl_h, 5.0, fill="#2E2014", alpha=0.22)
    pdf.rounded_rect(pl_cx - pl_w/2, pl_cy - pl_h/2, pl_w, pl_h, 5.0, fill="#F3C961", stroke="#4A3219", lw=1.7)
    pdf.rounded_rect(pl_cx - pl_w/2 + 3.0, pl_cy - pl_h/2 + 3.0, pl_w - 6.0, pl_h - 6.0, 3.0,
                     stroke="#FFF3C9", lw=0.9, alpha=0.8)
    pdf.text("DO-IT CASTLE", pl_cx, pl_cy + 5.6, "NunitoXB", 15.2, color="#3A2512", align="center", tracking_pt=1.2)

    # --- D. SIX BRAVE STEPS (Archival Parchment Plaques + Sepia Ink + Vector Icons!) ---
    for st in STEPS:
        x = px(st["x_pct"])
        y = py(st["y_pct"])
        w = pw(st["w_pct"])
        h = ph(st["h_pct"])
        accent = st["accent"]
        side = st["side"]

        # Soft painterly drop shadow
        pdf.rounded_rect(x + 3.5, y + 5.0, w, h, 14.0, fill="#2E2216", alpha=0.14)
        pdf.rounded_rect(x + 1.5, y + 2.5, w, h, 14.0, fill="#2E2216", alpha=0.10)

        # Cream parchment card body
        pdf.rounded_rect(x, y, w, h, 14.0, fill="#FDF8EE", alpha=0.96)
        # Outer colored watercolor-trim border + dark sepia hairline ink edge
        pdf.rounded_rect(x, y, w, h, 14.0, stroke=accent, lw=3.6)
        pdf.rounded_rect(x + 4.5, y + 4.5, w - 9.0, h - 9.0, 10.5, stroke="#D8C8AE", lw=0.9, alpha=0.9)

        # Icon area & text area layout (keeps icon on outer edge, medallion on inner edge facing the golden path!)
        if side == "left":
            med_cx = x + w - 2.0
            med_cy = y + h / 2.0
            text_x = x + 22.0
            icon_cx = x + w - 72.0
            icon_cy = y + h / 2.0
        else:
            med_cx = x + 2.0
            med_cy = y + h / 2.0
            text_x = x + 44.0
            icon_cx = x + w - 52.0
            icon_cy = y + h / 2.0

        # Draw crisp vector icon
        draw_pdf_icon(pdf, st["icon"], icon_cx, icon_cy, 27.0, accent)

        # Vertical centering math for title + body
        t_lines = st["title_lines"]
        b_lines = st["body_lines"]
        t_sz = 23.6
        t_lh = 27.0
        b_sz = 16.4
        b_lh = 20.6
        block_h = len(t_lines) * t_lh + 7.5 + len(b_lines) * b_lh
        cur_y = y + (h - block_h) / 2.0 + t_sz * 0.80

        hw = st["highlight_word"]
        for line_txt in t_lines:
            if hw and hw in line_txt:
                idx = line_txt.index(hw)
                pre = line_txt[:idx]
                post = line_txt[idx + len(hw):]
                tx = text_x
                if pre:
                    pdf.text(pre, tx, cur_y, "FrauncesXB", t_sz, color="#2D1F13")
                    tx += fonts["FrauncesXB"].measure_pt(pre, t_sz)
                pdf.text(hw, tx, cur_y, "FrauncesXB", t_sz, color=accent)
                tx += fonts["FrauncesXB"].measure_pt(hw, t_sz)
                if post:
                    pdf.text(post, tx, cur_y, "FrauncesXB", t_sz, color="#2D1F13")
            else:
                pdf.text(line_txt, text_x, cur_y, "FrauncesXB", t_sz, color="#2D1F13")
            cur_y += t_lh

        cur_y += 2.0
        for btxt in b_lines:
            pdf.text(btxt, text_x, cur_y, "NunitoSB", b_sz, color="#4E3B2B")
            cur_y += b_lh

        # Numbered brass/parchment medallion anchored to inner edge pointing to the path
        pdf.circle(med_cx + 1.5, med_cy + 2.8, 25.0, fill="#2E2014", alpha=0.22)
        pdf.circle(med_cx, med_cy, 25.0, fill=accent, stroke="#3B2818", lw=2.3)
        pdf.circle(med_cx, med_cy, 20.5, stroke="#FFF6E5", lw=1.1, alpha=0.75)
        pdf.text(str(st["num"]), med_cx, med_cy + 9.8, "FrauncesXB", 28.0, color="#FFFBF2", align="center")

    # --- E. STUCK SWAMP & 4 HAND-PAINTED WOODEN SIGNPOSTS ---
    for sg in SWAMP_SIGNS:
        scx, scy = px(sg["cx_pct"]), py(sg["cy_pct"])
        sw, sh = pw(sg["w_pct"]), ph(sg["h_pct"])
        rot = sg["rot"]
        pdf.save()
        rcx, rcy = scx, pdf._y(scy)
        rad = math.radians(-rot)
        c, sn = math.cos(rad), math.sin(rad)
        pdf.cmds.append(f"1 0 0 1 {rcx:.3f} {rcy:.3f} cm {c:.5f} {sn:.5f} {-sn:.5f} {c:.5f} 0 0 cm 1 0 0 1 {-rcx:.3f} {-rcy:.3f} cm")
        # Wooden post going down into the swamp
        pdf.rounded_rect(scx - 6.0, scy + sh/2 - 4.0, 12.0, 46.0, 2.0, fill="#7D5836", stroke="#3B2818", lw=1.4)
        # Drop shadow
        pdf.rounded_rect(scx - sw/2 + 2.5, scy - sh/2 + 3.5, sw, sh, 6.0, fill="#1E281B", alpha=0.24)
        # Warm weathered wood board
        pdf.rounded_rect(scx - sw/2, scy - sh/2, sw, sh, 6.0, fill="#DEC092", stroke="#3B2818", lw=1.8)
        # Subtle plank grain line
        pdf.line(scx - sw/2 + 10, scy + sh*0.18, scx + sw/2 - 12, scy + sh*0.18, stroke="#B99463", lw=0.8, alpha=0.5)
        # Two tiny iron nail dots
        pdf.circle(scx - sw/2 + 9.0, scy - sh/2 + 9.0, 2.1, fill="#5D4228")
        pdf.circle(scx + sw/2 - 9.0, scy + sh/2 - 9.0, 2.1, fill="#5D4228")
        # Sign copy
        s_lines = sg["lines"]
        sz = 16.2 if len(s_lines) == 2 else 18.8
        lh = 19.2
        start_y = scy - ((len(s_lines) - 1) * lh) / 2.0 + sz * 0.34
        for idx_l, lt in enumerate(s_lines):
            pdf.text(lt, scx, start_y + idx_l * lh, "NunitoXB", sz, color="#332114", align="center")
        pdf.restore()

    # STUCK SWAMP emblem label tucked bottom-left (above mat, clear of lotus flower!)
    ss_cx, ss_y = px(15.2), py(97.2)
    pdf.text_stroke_under("STUCK SWAMP", ss_cx, ss_y, "FrauncesXB", 31.0,
                          fill_color="#FFF7E6", halo_color="#253421", halo_lw=7.5,
                          align="center", tracking_pt=1.0)

    # Restore from inner clip box!
    pdf.restore()

    # --- F. ARCHIVAL MUSEUM MAT FRAME BORDER (double sepia/gold hairline) ---
    pdf.rounded_rect(AX, AY, AW, AH, 0.0, stroke="#5C442C", lw=1.6)
    pdf.rounded_rect(AX - 4.5, AY - 4.5, AW + 9.0, AH + 9.0, 0.0, stroke="#C69F63", lw=0.8, alpha=0.75)

    # --- G. MANDATORY CC BY 4.0 FOOTER ON ARCHIVAL CREAM MAT ---
    fcx = ox + TW / 2.0
    pdf.text(
        'Inspired by "High Agency" by George Mack  ·  highagency.com',
        fcx, oy + TH - 32.0, "NunitoXB", 13.0, color="#3B2818", align="center", tracking_pt=0.35
    )
    pdf.text(
        "Watercolor Atlas Edition  ·  Adapted from The High Agency Quest Map by webski101 (high-agency-quest.vercel.app)  ·  Licensed CC BY 4.0",
        fcx, oy + TH - 15.0, "NunitoSB", 11.2, color="#6B5642", align="center", tracking_pt=0.2
    )

    # --- H. OPTIONAL PRINT-SHOP CROP MARKS (STRICTLY IN BLEED MARGIN!) ---
    if bleed_pt > 0:
        mk_len = 7.0
        gap = 1.5
        for cx0, sx in [(ox, -1), (ox + TW, 1)]:
            for cy0, sy in [(oy, -1), (oy + TH, 1)]:
                pdf.line(cx0 + sx * gap, cy0, cx0 + sx * (gap + mk_len), cy0, stroke="#332215", lw=0.5)
                pdf.line(cx0, cy0 + sy * gap, cx0, cy0 + sy * (gap + mk_len), stroke="#332215", lw=0.5)

    pdf.build_pdf(out_path)


def build_editable_svg(out_path, bg_jpg_small):
    """Build clean, layered, editable SVG source matching the exact print layout."""
    with open(bg_jpg_small, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    TW, TH = 1296.0, 1728.0
    MAT_L, MAT_R, MAT_T, MAT_B = 26.0, 26.0, 26.0, 56.0
    AX, AY, AW, AH = MAT_L, MAT_T, TW - MAT_L - MAT_R, TH - MAT_T - MAT_B
    def px(xp): return AX + AW * xp / 100.0
    def py(yp): return AY + AH * yp / 100.0
    def pw(wp): return AW * wp / 100.0
    def ph(hp): return AH * hp / 100.0

    # Fonts CSS note for browser / Illustrator editing
    lines = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {TW:.0f} {TH:.0f}" width="18in" height="24in">',
        '  <defs>',
        '    <style>',
        '      @import url("https://fonts.googleapis.com/css2?family=Fraunces:wght@800&amp;family=Lora:ital,wght@1,600&amp;family=Nunito:wght@600;800&amp;display=swap");',
        '      .display { font-family: "Fraunces", Georgia, serif; font-weight: 800; }',
        '      .ribbon-txt { font-family: "Lora", Georgia, serif; font-style: italic; font-weight: 600; }',
        '      .body { font-family: "Nunito", "Helvetica Neue", Arial, sans-serif; font-weight: 600; }',
        '      .bold { font-family: "Nunito", "Helvetica Neue", Arial, sans-serif; font-weight: 800; }',
        '    </style>',
        f'    <clipPath id="artClip"><rect x="{AX}" y="{AY}" width="{AW}" height="{AH}"/></clipPath>',
        '    <linearGradient id="skyWash" x1="0" y1="0" x2="0" y2="1">',
        '      <stop offset="0%" stop-color="#FCF8EE" stop-opacity="0.34"/>',
        '      <stop offset="100%" stop-color="#FCF8EE" stop-opacity="0"/>',
        '    </linearGradient>',
        '    <linearGradient id="pondShade" x1="0" y1="0" x2="0" y2="1">',
        '      <stop offset="0%" stop-color="#243120" stop-opacity="0"/>',
        '      <stop offset="100%" stop-color="#243120" stop-opacity="0.18"/>',
        '    </linearGradient>',
        '    <filter id="cardShadow" x="-10%" y="-10%" width="125%" height="130%">',
        '      <feDropShadow dx="2" dy="4" stdDeviation="4" flood-color="#2E2216" flood-opacity="0.18"/>',
        '    </filter>',
        '  </defs>',
        '',
        '  <!-- Layer 1: Archival Mat Paper -->',
        f'  <g id="layer-paper"><rect x="0" y="0" width="{TW:.0f}" height="{TH:.0f}" fill="#FBF6EC"/></g>',
        '',
        '  <!-- Layer 2: Bespoke Watercolor Illustration -->',
        '  <g id="layer-artwork" clip-path="url(#artClip)">',
        f'    <image href="data:image/jpeg;base64,{b64}" x="{AX}" y="{AY}" width="{AW}" height="{AH}" preserveAspectRatio="xMidYMid slice"/>',
        f'    <rect x="{AX}" y="{AY}" width="{AW}" height="{AH*0.14:.1f}" fill="url(#skyWash)"/>',
        f'    <rect x="{AX}" y="{AY+AH*0.90:.1f}" width="{AW}" height="{AH*0.10:.1f}" fill="url(#pondShade)"/>',
        '  </g>',
        '',
        '  <!-- Layer 3: Header Title, Subtitle & Ribbons -->',
        '  <g id="layer-header">',
    ]
    cx = px(50.0)
    ty = py(5.85)
    lines.append(f'    <text x="{cx}" y="{ty:.1f}" text-anchor="middle" class="display" font-size="64" letter-spacing="1" fill="#2D1F13" stroke="#FCF8EE" stroke-width="7" paint-order="stroke fill">THE HIGH AGENCY QUEST</text>')
    ry = py(7.05)
    lines.append(f'    <line x1="{cx-335}" y1="{ry:.1f}" x2="{cx-18}" y2="{ry:.1f}" stroke="#B58949" stroke-width="1.2" opacity="0.75"/>')
    lines.append(f'    <line x1="{cx+18}" y1="{ry:.1f}" x2="{cx+335}" y2="{ry:.1f}" stroke="#B58949" stroke-width="1.2" opacity="0.75"/>')
    lines.append(f'    <polygon points="{cx},{ry-4.8:.1f} {cx+5.6},{ry:.1f} {cx},{ry+4.8:.1f} {cx-5.6},{ry:.1f}" fill="#C99A2E"/>')
    sy = py(9.55)
    lines.append(
        f'    <text x="{cx}" y="{sy:.1f}" text-anchor="middle" class="bold" font-size="25" letter-spacing="0.2" fill="#3B2818" stroke="#FCF8EE" stroke-width="4.5" paint-order="stroke fill">'
        f'Find your way from <tspan fill="#35663A">STUCK</tspan> to <tspan fill="#B9442A">DOING</tspan>, one brave step at a time!</text>'
    )
    # Swallowtail ribbon
    rib_w, rib_h, rib_top = 500.0, 44.0, py(10.85)
    rx0, rx1 = cx - rib_w/2, cx + rib_w/2
    lines.append(f'    <g id="castle-ribbon" filter="url(#cardShadow)">')
    lines.append(f'      <polygon points="{rx0+18},{rib_top+6:.1f} {rx0-38},{rib_top+6:.1f} {rx0-18},{rib_top+rib_h/2+4:.1f} {rx0-38},{rib_top+rib_h+6:.1f} {rx0+18},{rib_top+rib_h+6:.1f}" fill="#9D3B26" stroke="#4B2819" stroke-width="1.6"/>')
    lines.append(f'      <polygon points="{rx1-18},{rib_top+6:.1f} {rx1+38},{rib_top+6:.1f} {rx1+18},{rib_top+rib_h/2+4:.1f} {rx1+38},{rib_top+rib_h+6:.1f} {rx1-18},{rib_top+rib_h+6:.1f}" fill="#9D3B26" stroke="#4B2819" stroke-width="1.6"/>')
    lines.append(f'      <rect x="{rx0}" y="{rib_top:.1f}" width="{rib_w}" height="{rib_h}" rx="6" fill="#C4543B" stroke="#4B2819" stroke-width="1.8"/>')
    lines.append(f'      <rect x="{rx0+4.5}" y="{rib_top+4.5:.1f}" width="{rib_w-9}" height="{rib_h-9}" rx="3.5" fill="none" stroke="#F3D999" stroke-width="0.9" opacity="0.75"/>')
    lines.append(f'      <text x="{cx}" y="{rib_top+30.5:.1f}" text-anchor="middle" class="ribbon-txt" font-size="26.5" letter-spacing="0.4" fill="#FFF9EE">I can make things happen.</text>')
    lines.append(f'    </g>')
    # Castle plaque
    pl_cx, pl_cy, pl_w, pl_h = px(57.1), py(41.55), 152.0, 27.0
    lines.append(f'    <g id="castle-plaque" filter="url(#cardShadow)">')
    lines.append(f'      <rect x="{pl_cx-pl_w/2:.1f}" y="{pl_cy-pl_h/2:.1f}" width="{pl_w}" height="{pl_h}" rx="5" fill="#F3C961" stroke="#4A3219" stroke-width="1.7"/>')
    lines.append(f'      <rect x="{pl_cx-pl_w/2+3:.1f}" y="{pl_cy-pl_h/2+3:.1f}" width="{pl_w-6}" height="{pl_h-6}" rx="3" fill="none" stroke="#FFF3C9" stroke-width="0.9" opacity="0.8"/>')
    lines.append(f'      <text x="{pl_cx:.1f}" y="{pl_cy+5.6:.1f}" text-anchor="middle" class="bold" font-size="15.2" letter-spacing="1.2" fill="#3A2512">DO-IT CASTLE</text>')
    lines.append(f'    </g>')
    lines.append('  </g>')
    lines.append('')

    # Layer 4: 6 Step Cards
    lines.append('  <!-- Layer 4: Six Brave Steps (1 to 6) -->')
    lines.append('  <g id="layer-steps">')
    for st in STEPS:
        x, y, w, h = px(st["x_pct"]), py(st["y_pct"]), pw(st["w_pct"]), ph(st["h_pct"])
        acc = st["accent"]
        if st["side"] == "left":
            med_cx, text_x, icon_cx = x + w - 2.0, x + 22.0, x + w - 72.0
        else:
            med_cx, text_x, icon_cx = x + 2.0, x + 44.0, x + w - 52.0
        med_cy = icon_cy = y + h / 2.0
        lines.append(f'    <g id="step-{st["num"]}" filter="url(#cardShadow)">')
        lines.append(f'      <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14" fill="#FDF8EE" fill-opacity="0.96" stroke="{acc}" stroke-width="3.6"/>')
        lines.append(f'      <rect x="{x+4.5:.1f}" y="{y+4.5:.1f}" width="{w-9:.1f}" height="{h-9:.1f}" rx="10.5" fill="none" stroke="#D8C8AE" stroke-width="0.9"/>')
        lines.append(f'      {svg_icon_markup(st["icon"], icon_cx, icon_cy, 27.0, acc)}')
        t_lines, b_lines = st["title_lines"], st["body_lines"]
        t_sz, t_lh, b_sz, b_lh = 23.6, 27.0, 16.4, 20.6
        block_h = len(t_lines)*t_lh + 7.5 + len(b_lines)*b_lh
        cy_t = y + (h - block_h)/2.0 + t_sz*0.80
        hw = st["highlight_word"]
        for lt in t_lines:
            if hw and hw in lt:
                i = lt.index(hw)
                esc = f'{html.escape(lt[:i])}<tspan fill="{acc}">{html.escape(hw)}</tspan>{html.escape(lt[i+len(hw):])}'
            else:
                esc = html.escape(lt)
            lines.append(f'      <text x="{text_x:.1f}" y="{cy_t:.1f}" class="display" font-size="{t_sz}" fill="#2D1F13">{esc}</text>')
            cy_t += t_lh
        cy_t += 2.0
        for bt in b_lines:
            lines.append(f'      <text x="{text_x:.1f}" y="{cy_t:.1f}" class="body" font-size="{b_sz}" fill="#4E3B2B">{html.escape(bt)}</text>')
            cy_t += b_lh
        lines.append(f'      <circle cx="{med_cx:.1f}" cy="{med_cy:.1f}" r="25" fill="{acc}" stroke="#3B2818" stroke-width="2.3"/>')
        lines.append(f'      <circle cx="{med_cx:.1f}" cy="{med_cy:.1f}" r="20.5" fill="none" stroke="#FFF6E5" stroke-width="1.1" opacity="0.75"/>')
        lines.append(f'      <text x="{med_cx:.1f}" y="{med_cy+9.8:.1f}" text-anchor="middle" class="display" font-size="28" fill="#FFFBF2">{st["num"]}</text>')
        lines.append('    </g>')
    lines.append('  </g>')
    lines.append('')

    # Layer 5: Stuck Swamp Signposts
    lines.append('  <!-- Layer 5: Stuck Swamp & Wooden Signposts -->')
    lines.append('  <g id="layer-swamp">')
    for idx_s, sg in enumerate(SWAMP_SIGNS, start=1):
        scx, scy = px(sg["cx_pct"]), py(sg["cy_pct"])
        sw, sh = pw(sg["w_pct"]), ph(sg["h_pct"])
        lines.append(f'    <g id="sign-{idx_s}" transform="rotate({sg["rot"]} {scx:.1f} {scy:.1f})" filter="url(#cardShadow)">')
        lines.append(f'      <rect x="{scx-6:.1f}" y="{scy+sh/2-4:.1f}" width="12" height="46" rx="2" fill="#7D5836" stroke="#3B2818" stroke-width="1.4"/>')
        lines.append(f'      <rect x="{scx-sw/2:.1f}" y="{scy-sh/2:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="6" fill="#DEC092" stroke="#3B2818" stroke-width="1.8"/>')
        lines.append(f'      <circle cx="{scx-sw/2+9:.1f}" cy="{scy-sh/2+9:.1f}" r="2.1" fill="#5D4228"/>')
        lines.append(f'      <circle cx="{scx+sw/2-9:.1f}" cy="{scy-sh/2+9:.1f}" r="2.1" fill="#5D4228"/>')
        sl = sg["lines"]
        sz = 16.2 if len(sl) == 2 else 18.8
        lh = 19.2
        start_y = scy - ((len(sl)-1)*lh)/2.0 + sz*0.34
        for j, lt in enumerate(sl):
            lines.append(f'      <text x="{scx:.1f}" y="{start_y+j*lh:.1f}" text-anchor="middle" class="bold" font-size="{sz}" fill="#332114">{html.escape(lt)}</text>')
        lines.append('    </g>')
    lines.append(f'    <text x="{px(15.2):.1f}" y="{py(97.2):.1f}" text-anchor="middle" class="display" font-size="31" letter-spacing="1" fill="#FFF7E6" stroke="#253421" stroke-width="7.5" paint-order="stroke fill">STUCK SWAMP</text>')
    lines.append('  </g>')
    lines.append('')

    # Layer 6: Frame & Mandatory CC BY 4.0 Footer
    lines.append('  <!-- Layer 6: Gallery Frame & CC BY 4.0 Attribution -->')
    lines.append('  <g id="layer-frame-and-credits">')
    lines.append(f'    <rect x="{AX}" y="{AY}" width="{AW}" height="{AH}" fill="none" stroke="#5C442C" stroke-width="1.6"/>')
    lines.append(f'    <rect x="{AX-4.5}" y="{AY-4.5}" width="{AW+9}" height="{AH+9}" fill="none" stroke="#C69F63" stroke-width="0.8" opacity="0.75"/>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-32:.1f}" text-anchor="middle" class="bold" font-size="13" letter-spacing="0.35" fill="#3B2818">Inspired by "High Agency" by George Mack  ·  highagency.com</text>')
    lines.append(f'    <text x="{TW/2:.1f}" y="{TH-15:.1f}" text-anchor="middle" class="body" font-size="11.2" letter-spacing="0.2" fill="#6B5642">Watercolor Atlas Edition  ·  Adapted from The High Agency Quest Map by webski101 (high-agency-quest.vercel.app)  ·  Licensed CC BY 4.0</text>')
    lines.append('  </g>')
    lines.append('</svg>')

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def build_og_card(poster_preview_png, out_og_png):
    """Build custom 1200×630 Open Graph card explicitly referencing poidh bounty #1650."""
    # Compose warm archival gallery canvas with framed poster on right & crisp typography on left
    tmp_poster = ".work/b1650/og_poster_framed.png"
    subprocess.run([
        "convert", poster_preview_png,
        "-resize", "x550",
        "(", "+clone", "-background", "#2E2014", "-shadow", "35x14+0+10", ")",
        "+swap", "-background", "none", "-layers", "merge", "+repage",
        tmp_poster
    ], check=True)

    subprocess.run([
        "convert", "-size", "1200x630", "xc:#F7F1E5",
        # Subtle warm radial light + hairline outer gallery border
        "-fill", "none", "-stroke", "#D5C6AE", "-strokewidth", "2",
        "-draw", "rectangle 24,24 1176,606",
        # Composite framed poster cleanly on right side
        tmp_poster, "-gravity", "East", "-geometry", "+58+6", "-composite",
        # Subtle terracotta rule accent
        "-fill", "#C4543B", "-stroke", "none",
        "-draw", "rectangle 76,120 144,125",
        # Kicker (explicit bounty reference!)
        "-gravity", "NorthWest",
        "-font", ".work/fonts/Nunito-ExtraBold.ttf", "-pointsize", "18",
        "-fill", "#9D3B26", "-kerning", "2.2",
        "-annotate", "+76+82", "POIDH BOUNTY #1650  ·  FREE PRINTABLE",
        # Hero serif title
        "-kerning", "0",
        "-font", ".work/fonts/Fraunces-ExtraBold.ttf", "-pointsize", "58",
        "-fill", "#2D1F13",
        "-annotate", "+76+156", "The High Agency\nQuest Map",
        # Subtitle
        "-font", ".work/fonts/Lora-Italic.ttf", "-pointsize", "24",
        "-fill", "#6B523B",
        "-annotate", "+76+314", "Watercolor Atlas Edition for Kids",
        # Specs line
        "-font", ".work/fonts/Nunito-SemiBold.ttf", "-pointsize", "20",
        "-fill", "#4E3B2B",
        "-annotate", "+76+388", "18 × 24 in  ·  300 DPI (5400 × 7200 px)\nPrint-Ready PDF, Bleed PDF, PNG & Editable SVG",
        # Horizontal hairline above credit
        "-stroke", "#D5C6AE", "-strokewidth", "1.5",
        "-draw", "line 76,480 620,480",
        # CC BY 4.0 Attribution
        "-stroke", "none",
        "-font", ".work/fonts/Nunito-Bold.ttf", "-pointsize", "15",
        "-fill", "#6E5A46",
        "-annotate", "+76+504", "Adapted from webski101 (CC BY 4.0)  ·  highagency.com",
        "-font", ".work/fonts/Nunito-SemiBold.ttf", "-pointsize", "14",
        "-fill", "#8A7662",
        "-annotate", "+76+532", "Submitted for poidh bounty #1650 on Base  ·  Free to print & share",
        "-depth", "8", "-strip",
        out_og_png
    ], check=True)


def main():
    os.makedirs("public/downloads", exist_ok=True)
    os.makedirs(".work/b1650", exist_ok=True)

    # Step 1: Prepare silky-smooth high-resolution watercolor background
    # (Upscale 896×1200 -> 2688×3600 via Lanczos + very gentle cold-press crispness!)
    src_bg = "app/src/main/res/drawable/quest_watercolor_bg_1798756131661.jpg"
    hi_bg = ".work/b1650/bg_hi.jpg"
    sm_bg = ".work/b1650/bg_svg.jpg"
    print("Preparing high-res watercolor canvas...")
    subprocess.run([
        "convert", src_bg,
        "-filter", "Lanczos", "-resize", "3000x4018",
        "-unsharp", "0x0.65+0.45+0.02",
        "-quality", "93", hi_bg
    ], check=True)
    subprocess.run([
        "convert", src_bg,
        "-filter", "Lanczos", "-resize", "1500x2009",
        "-quality", "86", sm_bg
    ], check=True)

    # Get exact dimensions
    wh = subprocess.check_output(["identify", "-format", "%w %h", hi_bg]).decode().split()
    bg_w, bg_h = int(wh[0]), int(wh[1])

    # Load static TrueType fonts
    fonts = {
        "FrauncesXB": TTFont(".work/fonts/Fraunces-ExtraBold.ttf", "Fraunces-ExtraBold"),
        "LoraI":      TTFont(".work/fonts/Lora-Italic.ttf", "Lora-Italic"),
        "NunitoXB":   TTFont(".work/fonts/Nunito-ExtraBold.ttf", "Nunito-ExtraBold"),
        "NunitoSB":   TTFont(".work/fonts/Nunito-SemiBold.ttf", "Nunito-SemiBold"),
    }

    pdf_trim = "public/downloads/high-agency-quest-18x24.pdf"
    pdf_bleed = "public/downloads/high-agency-quest-18x24-bleed.pdf"
    svg_path = "public/downloads/high-agency-quest-watercolor.svg"
    png_300 = "public/downloads/high-agency-quest-18x24-300dpi.png"
    png_prev = "public/downloads/high-agency-quest-preview.png"
    og_path = "public/og.png"

    print("Generating vector-text 18×24 PDF...")
    render_poster_pdf(pdf_trim, hi_bg, bg_w, bg_h, fonts, bleed_pt=0.0)

    print("Generating 18.25×24.25 PDF with 0.125\" bleed & crop marks...")
    render_poster_pdf(pdf_bleed, hi_bg, bg_w, bg_h, fonts, bleed_pt=9.0)

    print("Generating editable layered SVG...")
    build_editable_svg(svg_path, sm_bg)

    print("Rendering exact 5400×7200 px (300 DPI) PNG via Ghostscript...")
    subprocess.run([
        "gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER",
        "-sDEVICE=png16m", "-r300",
        "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
        f"-sOutputFile={png_300}", pdf_trim
    ], check=True)

    print("Generating crisp 1500×2000 preview PNG...")
    subprocess.run([
        "convert", png_300, "-filter", "Lanczos", "-resize", "1500x2000!",
        "-strip", png_prev
    ], check=True)

    print("Generating 1200×630 custom Open Graph card...")
    build_og_card(png_prev, og_path)

    # Generate zoomed-in QA crops (top header, middle steps/fox, bottom swamp/frog/credits)
    subprocess.run(["convert", png_300, "-crop", "5400x1100+0+0", "-resize", "1350x", ".work/b1650/qa_top.jpg"], check=True)
    subprocess.run(["convert", png_300, "-crop", "5400x2400+0+2500", "-resize", "1350x", ".work/b1650/qa_mid.jpg"], check=True)
    subprocess.run(["convert", png_300, "-crop", "5400x1500+0+5700", "-resize", "1350x", ".work/b1650/qa_bot.jpg"], check=True)
    # 100% real-pixel crop of Step 6 title/icon for true 300-DPI sharpness inspection!
    subprocess.run(["convert", png_300, "-crop", "1200x700+250+2500", ".work/b1650/qa_100pct.jpg"], check=True)

    print("DONE!")
    for p in [pdf_trim, pdf_bleed, svg_path, png_300, png_prev, og_path]:
        sz = os.path.getsize(p)
        print(f"  {p}: {sz/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
