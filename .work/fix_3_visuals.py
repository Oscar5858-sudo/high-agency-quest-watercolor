"""
SURGICAL 3-ISSUE VISUAL FIX — "ROAR" (POIDH Bounty #1640)
Fixes ONLY:
  1. Replaces repeated meeting/dining shot (s06 IMG_5095) with different original Day 1 clip IMG_5082.mp4 (Plaza Singapura).
  2. Eliminates blurry, stretched transitions around 10-11s (s08 IMG_5096 EOF fix + crisp steady framing + clean hard cuts).
  3. Eliminates overlapping ghosted images around 5-6s (clean hard cuts at s04->s05 and s05->s06, zero smoothleft/fade bleed).
Preserves EXACT audio (/tmp/preserved_audio.m4a via -c:a copy), 447 frames = 14.900s, text, colors, and style.
"""
import json, os, subprocess

SEG_DIR = '/tmp/seg_fixed'
os.makedirs(SEG_DIR, exist_ok=True)
ORIG_SEG = '/tmp/seg_final'
OUT_MP4 = 'public/singapore_day1_final.mp4'

ANTON = '/tmp/fonts/Anton-Regular.ttf'
SANS = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

GRADE = (
    "eq=contrast=1.11:saturation=1.14:brightness=0.012:gamma=0.975,"
    "colorbalance=rs=-0.018:gs=-0.006:bs=0.026:rm=0.012:gm=0.004:bm=-0.008:rh=0.036:gh=0.016:bh=-0.018,"
    "unsharp=3:3:0.38:3:3:0.0,"
    "vignette=PI/7.0"
)

def esc(txt):
    return txt.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")

def trailer_title(font, text, size, y_expr, color='#FAF7F0', t0=0.04, t1=1.40, fin=0.09, fout=0.18):
    sz = f"{size}*(1.24-0.24*min(1,max(0,(t-{t0})/0.14)))"
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+fin}),(t-{t0})/{fin},if(lt(t,{t1-fout}),1,if(lt(t,{t1}),({t1}-t)/{fout},0))))"
    return (
        f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize='{sz}':"
        f"fontcolor={color}:alpha='{alpha}':x=(w-text_w)/2:y={y_expr}:"
        f"borderw=4:bordercolor=black@0.38:shadowcolor=black@0.88:shadowx=0:shadowy=8"
    )

def render_seg(out_v, src_file, ss, frames, speed, zoom, stabilize=False, top_scrim=False, bot_scrim=False, flash_in=0.0, overlays=None, use_zoompan=True):
    dur = frames / 30.0
    src_dur = dur * speed
    z0, z1, ax, ay = zoom
    vf_parts = []
    if speed != 1.0:
        vf_parts.append(f"setpts=PTS/{speed:.4f}")
    vf_parts.append("fps=30")
    if stabilize:
        vf_parts.append("deshake=rx=16:ry=16:edge=mirror")
    if use_zoompan:
        W_SUP, H_SUP = 1300, 2312
        vf_parts += [
            f"scale={W_SUP}:{H_SUP}:force_original_aspect_ratio=increase:flags=lanczos",
            f"crop={W_SUP}:{H_SUP}",
            (f"zoompan=z='{z0}+({z1-z0:.4f})*(on/{max(1,frames-1)})'"
             f":x='(iw-iw/zoom)*{ax}':y='(ih-ih/zoom)*{ay}':d=1:s=1080x1920:fps=30"),
        ]
    else:
        # Razor-sharp native 1080x1920 crop/scale with zero zoompan blur & zero edge stretch!
        vf_parts += [
            "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos",
            "crop=1080:1920",
        ]
    vf_parts.append(GRADE)

    post_parts = []
    if flash_in > 0:
        post_parts.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@{flash_in:.2f}:t=fill:enable='lt(n,2)'")
    if overlays:
        post_parts.extend(overlays)
    post_parts.append("format=yuv420p")

    inputs = ['-ss', f"{ss:.3f}", '-t', f"{src_dur + 0.12:.3f}", '-i', src_file]
    fc = [f"[0:v]{','.join(vf_parts)}[base]"]
    cur = '[base]'; k = 1
    if top_scrim:
        inputs += ['-loop', '1', '-i', '/tmp/scrim_top.png']
        fc.append(f"{cur}[{k}:v]overlay=0:0:shortest=1[t{k}]")
        cur = f'[t{k}]'; k += 1
    if bot_scrim:
        inputs += ['-loop', '1', '-i', '/tmp/scrim_bottom.png']
        fc.append(f"{cur}[{k}:v]overlay=0:H-h:shortest=1[b{k}]")
        cur = f'[b{k}]'; k += 1
    fc.append(f"{cur}{','.join(post_parts)}[vout]")

    cmd = [
        'ffmpeg', '-y', *inputs,
        '-frames:v', str(frames),
        '-filter_complex', ';'.join(fc),
        '-map', '[vout]', '-an',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-r', '30', '-pix_fmt', 'yuv420p',
        out_v,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {out_v}:\n{r.stderr[-1200:]}")
    print(f"  Rendered {os.path.basename(out_v)} ({frames}f)")

# Reuse s01, s02, s03, s10 UNTOUCHED from /tmp/seg_final/
for idx, name in [(0, '00_s01_hook_booklet.mp4'), (1, '01_s02_zaal_live.mp4'), (2, '02_s03_balcony.mp4'), (9, '09_s10_river_roar.mp4')]:
    src = f'{ORIG_SEG}/{name}'
    dst = f'{SEG_DIR}/{name}'
    subprocess.run(['cp', src, dst], check=True)
    print(f"  Kept untouched {name}")

# Re-render s04 (26f), s05 (28f), s06 (74f NEW IMG_5082 Plaza Singapura!), s07 (54f), s08 (56f razor-sharp IMG_5096 5.64-7.51s!), s09 (52f)
render_seg(f'{SEG_DIR}/03_s04_axe_action.mp4', '/tmp/clips/IMG_5093.mp4', 11.82, 26, 1.15, (1.04, 1.14, 0.46, 0.50), bot_scrim=True)
render_seg(f'{SEG_DIR}/04_s05_skybridge.mp4', '/tmp/clips/IMG_5079.mp4', 13.50, 28, 1.50, (1.02, 1.10, 0.50, 0.46), stabilize=True, bot_scrim=True,
           overlays=[trailer_title(ANTON, "ONE CITY.", 160, "h-420", "#F4BE76", 0.03, 0.90, fin=0.06, fout=0.14)])
render_seg(f'{SEG_DIR}/05_s06_singapura.mp4', '/tmp/clips/IMG_5082.mp4', 0.40, 74, 1.0, (1.01, 1.08, 0.50, 0.40), stabilize=True, top_scrim=True,
           overlays=[trailer_title(ANTON, "ONE GATHERING.", 124, "195", "#FAF7F0", 0.08, 2.38, fin=0.08, fout=0.20)])
render_seg(f'{SEG_DIR}/06_s07_youth_spread.mp4', '/tmp/clips/IMG_5096.mp4', 2.75, 54, 1.0, (1.03, 1.10, 0.52, 0.50), bot_scrim=True)
# s08: native 1080x1920 razor-sharp steady portrait of Zaal Panthaki (5.64s -> 7.51s, safely inside 7.547s!)
render_seg(f'{SEG_DIR}/07_s08_zaal_portrait.mp4', '/tmp/clips/IMG_5096.mp4', 5.64, 56, 1.0, (1.0, 1.0, 0.5, 0.5), bot_scrim=True, use_zoompan=False,
           overlays=[trailer_title(ANTON, "13TH WZC", 148, "h-360", "#F4BE76", 0.08, 1.84, fin=0.08, fout=0.12)])
render_seg(f'{SEG_DIR}/08_s09_youth_mixer.mp4', '/tmp/clips/IMG_5098.mp4', 3.35, 52, 1.0, (1.02, 1.09, 0.52, 0.44), top_scrim=True)

# Assemble into exact 447 frames (14.900s):
# Keep smooth 8f xfade on untouched transitions (s01->s02, s02->s03, s03->s04, s06->s07, s09->s10).
# Use ZERO-overlap crisp hard cuts (concat!) on s04->s05 (4.53s), s05->s06 (5.47s), s07->s08 (9.47s), s08->s09 (11.33s)!
def xfade_group(inputs_list, out_path, xf=8):
    dur_s = xf / 30.0
    if len(inputs_list) == 1:
        subprocess.run(['cp', inputs_list[0][0], out_path], check=True)
        return
    in_args = sum([['-i', p] for p, _ in inputs_list], [])
    chain = []
    prev = '[0:v]'
    off = inputs_list[0][1] / 30.0 - dur_s
    for i in range(1, len(inputs_list)):
        lbl = '[vout]' if i == len(inputs_list) - 1 else f'[x{i}]'
        chain.append(f"{prev}[{i}:v]xfade=transition=fade:duration={dur_s:.4f}:offset={off:.4f}{lbl}")
        prev = lbl
        if i < len(inputs_list) - 1:
            off += inputs_list[i][1] / 30.0 - dur_s
    total_f = sum(f for _, f in inputs_list) - (len(inputs_list) - 1) * xf
    subprocess.run([
        'ffmpeg', '-y', *in_args, '-filter_complex', ';'.join(chain),
        '-map', '[vout]', '-an', '-frames:v', str(total_f),
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-r', '30', '-pix_fmt', 'yuv420p',
        out_path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  Group {os.path.basename(out_path)} = {total_f}f ({total_f/30:.2f}s)")

g1 = f'{SEG_DIR}/g1.mp4'  # s01..s04 = 45+55+34+26 - 24 = 136f (0.00 -> 4.53s)
g2 = f'{SEG_DIR}/g2.mp4'  # s05 = 28f (4.53 -> 5.47s)
g3 = f'{SEG_DIR}/g3.mp4'  # s06..s07 = 74+54 - 8 = 120f (5.47 -> 9.47s)
g4 = f'{SEG_DIR}/g4.mp4'  # s08 = 56f (9.47 -> 11.33s)
g5 = f'{SEG_DIR}/g5.mp4'  # s09..s10 = 52+63 - 8 = 107f (11.33 -> 14.90s)
assert 136 + 28 + 120 + 56 + 107 == 447

xfade_group([(f'{SEG_DIR}/00_s01_hook_booklet.mp4', 45),
             (f'{SEG_DIR}/01_s02_zaal_live.mp4', 55),
             (f'{SEG_DIR}/02_s03_balcony.mp4', 34),
             (f'{SEG_DIR}/03_s04_axe_action.mp4', 26)], g1)
xfade_group([(f'{SEG_DIR}/04_s05_skybridge.mp4', 28)], g2)
xfade_group([(f'{SEG_DIR}/05_s06_singapura.mp4', 74),
             (f'{SEG_DIR}/06_s07_youth_spread.mp4', 54)], g3)
xfade_group([(f'{SEG_DIR}/07_s08_zaal_portrait.mp4', 56)], g4)
xfade_group([(f'{SEG_DIR}/08_s09_youth_mixer.mp4', 52),
             (f'{SEG_DIR}/09_s10_river_roar.mp4', 63)], g5)

concat_txt = f'{SEG_DIR}/concat.txt'
with open(concat_txt, 'w') as f:
    for g in [g1, g2, g3, g4, g5]:
        f.write(f"file '{g}'\n")

video_master = '/tmp/video_master_fixed.mp4'
subprocess.run([
    'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat_txt,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-r', '30', '-pix_fmt', 'yuv420p',
    '-frames:v', '447', '-an', video_master,
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Mux with BIT-FOR-BIT UNTOUCHED preserved audio (/tmp/preserved_audio.m4a)!
subprocess.run([
    'ffmpeg', '-y', '-i', video_master, '-i', '/tmp/preserved_audio.m4a',
    '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart',
    OUT_MP4,
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Refresh proof sheets & poster cleanly from final MP4
subprocess.run(['ffmpeg', '-y', '-ss', '0.25', '-i', OUT_MP4, '-frames:v', '1', '-q:v', '2', 'public/poster.jpg'],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

proofs = [
    ('01_s01_hook_booklet', 0.28), ('02_s02_zaal_live', 2.40), ('03_s03_balcony', 3.37),
    ('04_s04_axe_action', 4.10), ('05_s05_skybridge', 5.00),
    ('06_s06_singapura', 6.50), ('07_s07_youth_spread', 8.57), ('08_s08_zaal_portrait', 10.35),
    ('09_s09_youth_mixer', 12.15), ('10_s10_river_roar', 13.70),
]
for i, (lbl, ts) in enumerate(proofs):
    subprocess.run([
        'ffmpeg', '-y', '-ss', f'{ts:.2f}', '-i', OUT_MP4, '-frames:v', '1',
        '-vf', f"scale=360:640,drawtext=text='{lbl.upper()} ({ts:.2f}S)':x=14:y=14:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.75",
        '-q:v', '2', f'{SEG_DIR}/p_{i:02d}.jpg'
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

for sheet_idx, start in [(1, 0), (2, 5)]:
    ins = sum([['-i', f'{SEG_DIR}/p_{i:02d}.jpg'] for i in range(start, start + 5)], [])
    subprocess.run(['ffmpeg', '-y', *ins, '-filter_complex', 'hstack=inputs=5', '-q:v', '2', f'public/proof_{sheet_idx}.jpg'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Update manifest shot 6 & exact cut times (preserving music block!)
with open('public/edl_manifest.json', 'r') as f:
    edl = json.load(f)
edl['shots'] = [
    {'index': 1, 'id': 's01_hook_booklet', 'sourceFile': 'IMG_5096.mp4', 'srcStart': 0.35, 'srcEnd': 1.85, 'outStart': 0.00, 'outEnd': 1.50, 'frames': 45, 'speed': 1.0, 'audioMode': 'ambient'},
    {'index': 2, 'id': 's02_zaal_live', 'sourceFile': 'IMG_5068.mp4', 'srcStart': 13.86, 'srcEnd': 15.69, 'outStart': 1.23, 'outEnd': 3.07, 'frames': 55, 'speed': 1.0, 'audioMode': 'speech'},
    {'index': 3, 'id': 's03_balcony', 'sourceFile': 'IMG_5076.mp4', 'srcStart': 12.15, 'srcEnd': 13.28, 'outStart': 2.80, 'outEnd': 3.93, 'frames': 34, 'speed': 1.0, 'audioMode': 'ambient'},
    {'index': 4, 'id': 's04_axe_action', 'sourceFile': 'IMG_5093.mp4', 'srcStart': 11.82, 'srcEnd': 12.82, 'outStart': 3.67, 'outEnd': 4.53, 'frames': 26, 'speed': 1.15, 'audioMode': 'fx'},
    {'index': 5, 'id': 's05_skybridge', 'sourceFile': 'IMG_5079.mp4', 'srcStart': 13.50, 'srcEnd': 14.90, 'outStart': 4.53, 'outEnd': 5.47, 'frames': 28, 'speed': 1.5, 'audioMode': 'ambient'},
    {'index': 6, 'id': 's06_singapura', 'sourceFile': 'IMG_5082.mp4', 'srcStart': 0.40, 'srcEnd': 2.87, 'outStart': 5.47, 'outEnd': 7.93, 'frames': 74, 'speed': 1.0, 'audioMode': 'ambient'},
    {'index': 7, 'id': 's07_youth_spread', 'sourceFile': 'IMG_5096.mp4', 'srcStart': 2.75, 'srcEnd': 4.55, 'outStart': 7.67, 'outEnd': 9.47, 'frames': 54, 'speed': 1.0, 'audioMode': 'ambient'},
    {'index': 8, 'id': 's08_zaal_portrait', 'sourceFile': 'IMG_5096.mp4', 'srcStart': 5.64, 'srcEnd': 7.51, 'outStart': 9.47, 'outEnd': 11.33, 'frames': 56, 'speed': 1.0, 'audioMode': 'speech'},
    {'index': 9, 'id': 's09_youth_mixer', 'sourceFile': 'IMG_5098.mp4', 'srcStart': 3.35, 'srcEnd': 5.08, 'outStart': 11.33, 'outEnd': 13.07, 'frames': 52, 'speed': 1.0, 'audioMode': 'ambient'},
    {'index': 10, 'id': 's10_river_roar', 'sourceFile': 'IMG_5097.mp4', 'srcStart': 0.40, 'srcEnd': 2.50, 'outStart': 12.80, 'outEnd': 14.90, 'frames': 63, 'speed': 1.0, 'audioMode': 'ambient'},
]
with open('public/edl_manifest.json', 'w') as f:
    json.dump(edl, f, indent=2)

print(f"\nFIXED MASTER COMPLETE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/(1024*1024):.2f} MB)")
