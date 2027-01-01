#!/usr/bin/env python3
"""
High-precision 3D clay sprite extractor, alpha-matte de-fringer, and packager.
Outputs 13 separate PNGs (>= 1500px longest side) into public/clay-assets/:
  - castle.png      (transparent)
  - tree1.png..6    (transparent, matching scale progression!)
  - hero.png        (transparent)
  - frog.png        (transparent)
  - mountain.png    (transparent)
  - magnifier.png   (transparent)
  - blocks.png      (transparent)
  - background.png  (1500×2000 full-bleed rectified vertical clay landscape)
Plus public/clay-assets/clay-poster-assets-pack.zip
"""

import collections
import os
import struct
import subprocess
import zipfile
import zlib

OUT_DIR = "public/clay-assets"
WORK_DIR = ".work/clay_tmp"


def read_rgba_raw(src_path, crop_geom=None):
    """Use ImageMagick to read exact RGBA bytes from an image (with optional crop)."""
    cmd = ["convert", src_path]
    if crop_geom:
        cmd += ["-crop", crop_geom, "+repage"]
    w, h = map(int, subprocess.check_output(
        ["identify", "-format", "%w %h", src_path] if not crop_geom else
        ["convert", src_path, "-crop", crop_geom, "+repage", "-format", "%w %h", "info:"]
    ).decode().split())
    cmd += ["-depth", "8", "rgba:-"]
    raw = subprocess.check_output(cmd)
    assert len(raw) == w * h * 4, f"len mismatch {len(raw)} vs {w*h*4}"
    return w, h, bytearray(raw)


def write_png_rgba(path, w, h, rgba_bytes):
    """Write a lossless 8-bit RGBA PNG using pure Python stdlib zlib/struct."""
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    scan = bytearray()
    stride = w * 4
    for y in range(h):
        scan.append(0)  # filter type 0
        scan.extend(rgba_bytes[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(scan), 6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", idat))
        f.write(chunk(b"IEND", b""))


def sample_bg_color(w, h, buf):
    """Robustly sample outer corner medians for exact backdrop RGB."""
    rs, gs, bs = [], [], []
    pts = []
    for y in range(0, min(12, h)):
        for x in range(0, min(12, w)):
            pts += [(x, y), (w - 1 - x, y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)]
    for x, y in pts:
        i = (y * w + x) * 4
        rs.append(buf[i]); gs.append(buf[i + 1]); bs.append(buf[i + 2])
    rs.sort(); gs.sort(); bs.sort()
    m = len(rs) // 2
    return (rs[m], gs[m], bs[m])


def color_dist(r, g, b, br, bg, bb):
    return ((r - br) ** 2 + (g - bg) ** 2 + (b - bb) ** 2) ** 0.5


def cutout_floodfill(w, h, buf, tol_hard=28.0, tol_soft=56.0,
                     punch_interior_pockets=False, pocket_tol=20.0, pocket_min_area=18):
    """
    Edge-seeded BFS floodfill against sampled flat background color,
    optional disconnected interior background-pocket removal (for tree branches!),
    smooth alpha feathering, and anti-halo RGB edge decontamination.
    """
    br, bg, bb = sample_bg_color(w, h, buf)
    n = w * h
    is_bg = bytearray(n)
    visited = bytearray(n)
    q = collections.deque()

    # Seed from all 4 edges
    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx]:
                visited[idx] = 1
                q.append(idx)
    for y in range(1, h - 1):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx]:
                visited[idx] = 1
                q.append(idx)

    while q:
        idx = q.popleft()
        i4 = idx * 4
        d = color_dist(buf[i4], buf[i4 + 1], buf[i4 + 2], br, bg, bb)
        if d <= tol_hard:
            is_bg[idx] = 1
            y, x = divmod(idx, w)
            if x > 0 and not visited[idx - 1]:
                visited[idx - 1] = 1; q.append(idx - 1)
            if x + 1 < w and not visited[idx + 1]:
                visited[idx + 1] = 1; q.append(idx + 1)
            if y > 0 and not visited[idx - w]:
                visited[idx - w] = 1; q.append(idx - w)
            if y + 1 < h and not visited[idx + w]:
                visited[idx + w] = 1; q.append(idx + w)

    # Optional: punch isolated pure-bg pockets trapped inside tree canopies/branches
    if punch_interior_pockets:
        pvis = bytearray(n)
        for start in range(n):
            if is_bg[start] or pvis[start]:
                continue
            i4 = start * 4
            if color_dist(buf[i4], buf[i4 + 1], buf[i4 + 2], br, bg, bb) <= pocket_tol:
                comp = []
                pq = collections.deque([start])
                pvis[start] = 1
                while pq:
                    cur = pq.popleft()
                    comp.append(cur)
                    y, x = divmod(cur, w)
                    for nb in ((cur - 1 if x > 0 else -1),
                               (cur + 1 if x + 1 < w else -1),
                               (cur - w if y > 0 else -1),
                               (cur + w if y + 1 < h else -1)):
                        if nb >= 0 and not is_bg[nb] and not pvis[nb]:
                            j4 = nb * 4
                            if color_dist(buf[j4], buf[j4 + 1], buf[j4 + 2], br, bg, bb) <= pocket_tol:
                                pvis[nb] = 1
                                pq.append(nb)
                if len(comp) >= pocket_min_area:
                    for cidx in comp:
                        is_bg[cidx] = 1

    # Soft alpha band (2-pixel distance from bg) + clean color decontamination!
    alpha = bytearray([255] * n)
    for idx in range(n):
        if is_bg[idx]:
            alpha[idx] = 0

    # First pass border pixels touching bg
    ring1 = []
    for y in range(h):
        row = y * w
        for x in range(w):
            idx = row + x
            if is_bg[idx]:
                continue
            if ((x > 0 and is_bg[idx - 1]) or (x + 1 < w and is_bg[idx + 1]) or
                (y > 0 and is_bg[idx - w]) or (y + 1 < h and is_bg[idx + w])):
                ring1.append(idx)

    for idx in ring1:
        i4 = idx * 4
        r, g, b = buf[i4], buf[i4 + 1], buf[i4 + 2]
        d = color_dist(r, g, b, br, bg, bb)
        if d < tol_soft:
            # Compute smooth matte alpha
            t = max(0.0, min(1.0, (d - tol_hard * 0.45) / max(1.0, (tol_soft - tol_hard * 0.45))))
            a = int(round(t * 255))
            alpha[idx] = a
            # Un-premultiply background color out of edge pixel (zero white/gray halo!)
            if a > 12:
                af = a / 255.0
                nr = max(0, min(255, int(round((r - br * (1.0 - af)) / af))))
                ng = max(0, min(255, int(round((g - bg * (1.0 - af)) / af))))
                nb = max(0, min(255, int(round((b - bb * (1.0 - af)) / af))))
                buf[i4], buf[i4 + 1], buf[i4 + 2] = nr, ng, nb
        else:
            alpha[idx] = 240  # gentle anti-alias corner

    # Clean tiny stray 1-2px specks & compute tight subject bbox
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        row = y * w
        for x in range(w):
            idx = row + x
            a = alpha[idx]
            buf[idx * 4 + 3] = a
            if a > 25:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y

    # Tighten crop cleanly
    if max_x < min_x:
        return w, h, buf
    cw = max_x - min_x + 1
    ch = max_y - min_y + 1
    out = bytearray(cw * ch * 4)
    for y in range(ch):
        src_start = ((min_y + y) * w + min_x) * 4
        dst_start = y * cw * 4
        out[dst_start:dst_start + cw * 4] = buf[src_start:src_start + cw * 4]
    return cw, ch, out


def save_upscaled_asset(name, src_path, crop_geom=None, target_longest=1600,
                        tol_hard=28.0, tol_soft=56.0, punch_pockets=False,
                        pocket_tol=18.0, pocket_min_area=18, pad_frac=0.05):
    w, h, buf = read_rgba_raw(src_path, crop_geom)
    cw, ch, out = cutout_floodfill(
        w, h, buf, tol_hard=tol_hard, tol_soft=tol_soft,
        punch_interior_pockets=punch_pockets,
        pocket_tol=pocket_tol, pocket_min_area=pocket_min_area
    )
    tmp_png = os.path.join(WORK_DIR, f"raw_{name}.png")
    write_png_rgba(tmp_png, cw, ch, out)

    # Upscale cleanly with Lanczos + gentle padding (longest side EXACTLY >= 1500px!)
    inner_max = int(round(target_longest * (1.0 - 2 * pad_frac)))
    if cw >= ch:
        rw = inner_max
        rh = max(1, int(round(ch * inner_max / cw)))
        pad_x = (target_longest - rw) // 2
        pad_y = max(pad_x, 24)
        final_w, final_h = target_longest, rh + 2 * pad_y
    else:
        rh = inner_max
        rw = max(1, int(round(cw * inner_max / ch)))
        pad_y = (target_longest - rh) // 2
        pad_x = max(pad_y, 24)
        final_w, final_h = rw + 2 * pad_x, target_longest

    dst = os.path.join(OUT_DIR, f"{name}.png")
    # Note: resize RGB & Alpha separately via ImageMagick -alpha background to prevent fringe!
    subprocess.run([
        "convert", tmp_png,
        "-alpha", "background",
        "-filter", "Lanczos", "-resize", f"{rw}x{rh}!",
        "-gravity", "center", "-background", "none", "-extent", f"{final_w}x{final_h}",
        "-depth", "8", "-strip",
        dst
    ], check=True)
    print(f"OK {name}.png  crop={cw}x{ch} -> final={final_w}x{final_h}  ({os.path.getsize(dst)/1024:.0f} KB)")
    return dst


def build_rectified_background():
    """Rectify the sculpted 3D clay diorama background cleanly into a 1500×2000 full-bleed PNG."""
    src = "app/src/main/res/drawable/clay_background_1798757175116.jpg"
    wall_png = os.path.join(WORK_DIR, "bg_wall.png")
    swamp_png = os.path.join(WORK_DIR, "bg_swamp.png")
    out = os.path.join(OUT_DIR, "background.png")

    # 1. Perspective-rectify the vertical clay wall (empty sky + golden hills + spring meadow + mist edge)
    # Corners read accurately from .work/clay_bg_grid.jpg (896×1200):
    #   TL (256,96) -> (0,0)
    #   TR (772,78) -> (1500,0)
    #   BR (762,748) -> (1500,1480)
    #   BL (274,738) -> (0,1480)
    subprocess.run([
        "convert", src,
        "-virtual-pixel", "Edge", "-filter", "Lanczos",
        "-set", "option:distort:viewport", "1500x1480+0+0",
        "-distort", "Perspective",
        "256,96 0,0  772,78 1500,0  762,748 1500,1480  274,738 0,1480",
        "+repage",
        wall_png
    ], check=True)

    # 2. Perspective-rectify the horizontal winter swamp floor (curving seamlessly into the mist!)
    #   TL (246,740) -> (0,0)
    #   TR (766,748) -> (1500,0)
    #   BR (680,1016) -> (1500,660)
    #   BL (96,948) -> (0,660)
    subprocess.run([
        "convert", src,
        "-virtual-pixel", "Edge", "-filter", "Lanczos",
        "-set", "option:distort:viewport", "1500x660+0+0",
        "-distort", "Perspective",
        "246,740 0,0  766,748 1500,0  680,1016 1500,660  96,948 0,660",
        "+repage",
        swamp_png
    ], check=True)

    # 3. Create soft vertical mist-feather alpha mask for swamp top edge (140px seamless blend!)
    mask_png = os.path.join(WORK_DIR, "bg_swamp_mask.png")
    subprocess.run([
        "convert", "-size", "1500x660",
        "gradient:white-white",
        "(", "-size", "1500x140", "gradient:black-white", ")",
        "-gravity", "North", "-composite",
        mask_png
    ], check=True)

    # Composite seamless full-bleed 1500×2000 clay landscape with subtle mist veil along seam!
    swamp_masked = os.path.join(WORK_DIR, "bg_swamp_masked.png")
    subprocess.run([
        "convert", swamp_png, mask_png, "-alpha", "off", "-compose", "CopyOpacity", "-composite",
        swamp_masked
    ], check=True)

    mist_mask = os.path.join(WORK_DIR, "bg_mist_mask.png")
    mist_layer = os.path.join(WORK_DIR, "bg_mist_layer.png")
    subprocess.run([
        "convert",
        "(", "-size", "1500x120", "gradient:black-white", ")",
        "(", "-size", "1500x120", "gradient:white-black", ")",
        "-append", "-evaluate", "multiply", "0.32",
        mist_mask
    ], check=True)
    subprocess.run([
        "convert", "-size", "1500x240", "xc:#DAE4E9",
        mist_mask, "-alpha", "off", "-compose", "CopyOpacity", "-composite",
        mist_layer
    ], check=True)
    subprocess.run([
        "convert", "-size", "1500x2000", "xc:#CBE0E6",
        wall_png, "-gravity", "North", "-composite",
        swamp_masked, "-gravity", "North", "-geometry", "+0+1340", "-composite",
        mist_layer, "-gravity", "North", "-geometry", "+0+1275", "-composite",
        "-depth", "8", "-strip",
        out
    ], check=True)
    # Simpler clean mist puff if IM6 syntax needs explicit paren grouping
    # Check image dims
    dims = subprocess.check_output(["identify", "-format", "%w %h", out]).decode().strip()
    print(f"OK background.png  {dims}  ({os.path.getsize(out)/1024:.0f} KB)")
    return out


def make_qa_sheet(asset_paths):
    """Compose a checkerboard + dark-slate QA grid of all 13 PNGs for visual inspection."""
    tiles = []
    # Checkerboard tile generator
    chk = os.path.join(WORK_DIR, "chk.png")
    subprocess.run([
        "convert", "-size", "40x40", "xc:#EAEAEA",
        "-fill", "#CFCFCF", "-draw", "rectangle 0,0 19,19",
        "-draw", "rectangle 20,20 39,39",
        chk
    ], check=True)

    for i, p in enumerate(asset_paths):
        name = os.path.basename(p)
        tile = os.path.join(WORK_DIR, f"qa_{i:02d}.png")
        bg_cmd = (
            ["-size", "340x360", f"tile:{chk}"] if name != "background.png"
            else ["-size", "340x360", "xc:#262A30"]
        )
        # Put dark strip on bottom half for halo check on transparent assets!
        if name != "background.png":
            subprocess.run([
                "convert", "-size", "340x360", f"tile:{chk}",
                "-fill", "#232830", "-draw", "rectangle 170,0 340,326",
                "(", p, "-resize", "300x295", ")",
                "-gravity", "center", "-geometry", "+0-14", "-composite",
                "-gravity", "south", "-fill", "#FFFFFF", "-undercolor", "#1B1E22",
                "-font", ".work/fonts/Nunito-Bold.ttf", "-pointsize", "18",
                "-annotate", "+0+6", f" {name} ",
                tile
            ], check=True)
        else:
            subprocess.run([
                "convert", "-size", "340x360", "xc:#1B1E22",
                "(", p, "-resize", "300x295", ")",
                "-gravity", "center", "-geometry", "+0-14", "-composite",
                "-gravity", "south", "-fill", "#FFFFFF",
                "-font", ".work/fonts/Nunito-Bold.ttf", "-pointsize", "18",
                "-annotate", "+0+6", f" {name} ",
                tile
            ], check=True)
        tiles.append(tile)

    # Pad to 5 cols × 3 rows = 15 slots
    qa_out = ".work/clay_qa_sheet.jpg"
    subprocess.run([
        "montage", *tiles,
        "-tile", "5x3", "-geometry", "340x360+10+10",
        "-background", "#15181C", "-quality", "90",
        qa_out
    ], check=True)
    print(f"QA SHEET OK -> {qa_out}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(WORK_DIR, exist_ok=True)

    f_castle = "app/src/main/res/drawable/clay_castle_1798757174272.jpg"
    f_t123 = "app/src/main/res/drawable/clay_trees_123_1798757175587.jpg"
    f_t456 = "app/src/main/res/drawable/clay_trees_456_1798757176459.jpg"
    f_chars = "app/src/main/res/drawable/clay_chars_1798757177419.jpg"
    f_props = "app/src/main/res/drawable/clay_props_1798757177566.jpg"

    paths = []
    # 1. Castle (1024×1024)
    paths.append(save_upscaled_asset("castle", f_castle, None, target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=False))

    # 2–4. Trees 1, 2, 3 (from 1376×768 horizontal trio — wide empty gaps!)
    paths.append(save_upscaled_asset("tree1", f_t123, "450x768+0+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=True, pocket_tol=18.0, pocket_min_area=12))
    paths.append(save_upscaled_asset("tree2", f_t123, "476x768+450+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=False))
    paths.append(save_upscaled_asset("tree3", f_t123, "450x768+926+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=True, pocket_tol=16.0, pocket_min_area=14))

    # 5–7. Trees 4, 5, 6 (from 1376×768 horizontal trio)
    paths.append(save_upscaled_asset("tree4", f_t456, "420x768+0+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=True, pocket_tol=18.0, pocket_min_area=10))
    paths.append(save_upscaled_asset("tree5", f_t456, "430x768+420+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=True, pocket_tol=18.0, pocket_min_area=10))
    paths.append(save_upscaled_asset("tree6", f_t456, "526x768+850+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=True, pocket_tol=20.0, pocket_min_area=10))

    # 8–9. Hero & Frog (from 1376×768 horizontal pair)
    paths.append(save_upscaled_asset("hero", f_chars, "620x768+0+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=False))
    paths.append(save_upscaled_asset("frog", f_chars, "680x768+696+0", target_longest=1600,
                                     tol_hard=24.0, tol_soft=52.0, punch_pockets=False))

    # 10–12. Mountain, Magnifier, Blocks (from 1376×768 cool gray #CCD3DD sheet!)
    # Lower tol_hard slightly for soft gray vs pale mountain snow & glass lens!
    paths.append(save_upscaled_asset("mountain", f_props, "460x768+0+0", target_longest=1600,
                                     tol_hard=22.0, tol_soft=46.0, punch_pockets=False))
    paths.append(save_upscaled_asset("magnifier", f_props, "456x768+460+0", target_longest=1600,
                                     tol_hard=22.0, tol_soft=46.0, punch_pockets=False))
    paths.append(save_upscaled_asset("blocks", f_props, "460x768+916+0", target_longest=1600,
                                     tol_hard=22.0, tol_soft=46.0, punch_pockets=False))

    # 13. Rectified full-bleed background.png (1500×2000)
    paths.append(build_rectified_background())

    # Build ZIP bundle of all 13 PNGs for convenient 1-tap phone download!
    zip_path = os.path.join(OUT_DIR, "clay-poster-assets-pack.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in paths:
            zf.write(p, arcname=os.path.basename(p))
    print(f"ZIP OK -> {zip_path} ({os.path.getsize(zip_path)/1024/1024:.2f} MB)")

    # Build visual QA contact sheet (half checkerboard, half dark slate!)
    make_qa_sheet(paths)


if __name__ == "__main__":
    main()
