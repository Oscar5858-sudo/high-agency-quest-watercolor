"""
FINAL MASTER TRAILER — "ROAR" (POIDH Bounty #1640)
1080x1920 (9:16), 30.000 fps, 447 frames = 14.900s, H.264 High + AAC 256kbps stereo.
BIGGER TEXT. FEWER WORDS. STRONGER MUSIC. POWERFUL OPENING. SMOOTH CINEMATIC TRANSITIONS.
Sources: ONLY original files from Zaal's Day 1 Google Drive folder (ZERO external/AI footage).
Voices: ONLY Zaal's real unaltered voice (IMG_5068 & IMG_5096) + authentic environmental sound (axe thud, Youth Mixer).
        ZERO unidentified monorail narration (IMG_5088 excluded completely).
Score: "ROAR" Original Trailer Score (120 BPM, pure Python DSP, CC0, zero samples, zero 8-bit).
"""
import os, json, math, struct, subprocess, wave

OUT_MP4 = 'public/singapore_day1_final.mp4'
SEG_DIR = '/tmp/seg_final'
os.makedirs(SEG_DIR, exist_ok=True)

ANTON = '/tmp/fonts/Anton-Regular.ttf'
SANS = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

# Crisp, rich Hollywood travel-trailer color grade (warm golden highlights, deep cool shadows, natural skin tones)
GRADE = (
    "eq=contrast=1.11:saturation=1.14:brightness=0.012:gamma=0.975,"
    "colorbalance=rs=-0.018:gs=-0.006:bs=0.026:rm=0.012:gm=0.004:bm=-0.008:rh=0.036:gh=0.016:bh=-0.018,"
    "unsharp=3:3:0.38:3:3:0.0,"
    "vignette=PI/7.0"
)

def esc(txt):
    return txt.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")

def trailer_title(font, text, size, y_expr, color='#FAF7F0', t0=0.04, t1=1.40, fin=0.09, fout=0.18):
    """Fast, punchy movie-trailer entrance (scale snap 1.24x -> 1.00x in 0.14s) + silky smooth fade exit."""
    sz = f"{size}*(1.24-0.24*min(1,max(0,(t-{t0})/0.14)))"
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+fin}),(t-{t0})/{fin},if(lt(t,{t1-fout}),1,if(lt(t,{t1}),({t1}-t)/{fout},0))))"
    return (
        f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize='{sz}':"
        f"fontcolor={color}:alpha='{alpha}':x=(w-text_w)/2:y={y_expr}:"
        f"borderw=4:bordercolor=black@0.38:shadowcolor=black@0.88:shadowx=0:shadowy=8"
    )

def micro_billing(text, size, y_expr, color='#FAF7F0', t0=0.12, t1=1.80, fin=0.20, fout=0.28):
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+fin}),(t-{t0})/{fin},if(lt(t,{t1-fout}),1,if(lt(t,{t1}),({t1}-t)/{fout},0))))"
    return (
        f"drawtext=fontfile='{SANS}':text='{esc(text)}':fontsize={size}:"
        f"fontcolor={color}:alpha='{alpha}':x=(w-text_w)/2:y={y_expr}:"
        f"shadowcolor=black@0.88:shadowx=0:shadowy=3"
    )

XFADE_F = 8  # 0.267s silky cross-dissolves
XFADE_S = XFADE_F / 30.0

# 10 shots: raw sum = 519 frames; minus 9 * 8 overlaps (72) = 447 frames = EXACTLY 14.900s!
SHOTS = [
    {
        'id': 's01_hook_booklet', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 0.35, 'frames': 45, 'speed': 1.0,  # out 0.00 -> 1.50 (xfade @ 1.23)
        'zoom': (1.14, 1.02, 0.50, 0.48), 'flash_in': 0.26, 'top_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.14,
        'overlays': [
            trailer_title(ANTON, "SINGAPORE", 184, "195", "#FAF7F0", 0.04, 1.38, fin=0.06, fout=0.18),
        ],
    },
    {
        'id': 's02_zaal_live', 'file': '/tmp/clips/IMG_5068.mp4',
        'ss': 13.86, 'frames': 55, 'speed': 1.0,  # out 1.23 -> 3.07 (xfade @ 2.80)
        'zoom': (1.02, 1.09, 0.50, 0.44), 'bot_scrim': True,
        'audio_mode': 'none',  # Authentic Zaal voice placed precisely 1.23 -> 3.03s
        'overlays': [],  # Clean charismatic face & real voice!
    },
    {
        'id': 's03_balcony', 'file': '/tmp/clips/IMG_5076.mp4',
        'ss': 12.15, 'frames': 34, 'speed': 1.0,  # out 2.80 -> 3.93 (xfade @ 3.67)
        'zoom': (1.00, 1.08, 0.52, 0.45), 'stabilize': True,
        'audio_mode': 'ambient', 'audio_gain': 0.14,
        'overlays': [],
    },
    {
        'id': 's04_axe_action', 'file': '/tmp/clips/IMG_5093.mp4',
        'ss': 11.82, 'frames': 30, 'speed': 1.15,  # out 3.67 -> 4.67 (xfade @ 4.40) -> real thud ~4.42s!
        'zoom': (1.04, 1.14, 0.46, 0.50), 'bot_scrim': True,
        'audio_mode': 'fx', 'audio_gain': 1.55,
        'overlays': [],
    },
    {
        'id': 's05_skybridge', 'file': '/tmp/clips/IMG_5079.mp4',
        'ss': 13.50, 'frames': 36, 'speed': 1.50,  # out 4.40 -> 5.60 (xfade @ 5.33)
        'zoom': (1.02, 1.12, 0.50, 0.46), 'stabilize': True, 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.10,
        'overlays': [
            trailer_title(ANTON, "ONE CITY.", 160, "h-420", "#F4BE76", 0.06, 1.14, fin=0.08, fout=0.18),
        ],
    },
    {
        'id': 's06_wzc_hall', 'file': '/tmp/clips/IMG_5095.mp4',
        'ss': 0.50, 'frames': 78, 'speed': 1.0,  # out 5.33 -> 7.93 (xfade @ 7.67)
        'zoom': (1.02, 1.11, 0.58, 0.42), 'flash_in': 0.18, 'top_scrim': True, 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.16,
        'overlays': [
            trailer_title(ANTON, "ONE GATHERING.", 124, "195", "#FAF7F0", 0.12, 2.48, fin=0.10, fout=0.22),
        ],
    },
    {
        'id': 's07_youth_spread', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 2.75, 'frames': 54, 'speed': 1.0,  # out 7.67 -> 9.47 (xfade @ 9.20)
        'zoom': (1.03, 1.12, 0.52, 0.50), 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.08,
        'overlays': [],
    },
    {
        'id': 's08_zaal_portrait', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 5.42, 'frames': 68, 'speed': 1.0,  # out 9.20 -> 11.47 (xfade @ 11.20)
        'zoom': (1.05, 1.17, 0.50, 0.62), 'bot_scrim': True,
        'audio_mode': 'none',  # Authentic Zaal voice placed precisely 9.30 -> 11.30s
        'overlays': [
            trailer_title(ANTON, "13TH WZC", 148, "h-360", "#F4BE76", 0.16, 2.15, fin=0.10, fout=0.22),
        ],
    },
    {
        'id': 's09_youth_mixer', 'file': '/tmp/clips/IMG_5098.mp4',
        'ss': 3.35, 'frames': 56, 'speed': 1.0,  # out 11.20 -> 13.07 (xfade @ 12.80)
        'zoom': (1.02, 1.10, 0.52, 0.44), 'flash_in': 0.20, 'top_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.28,
        'overlays': [],
    },
    {
        'id': 's10_river_roar', 'file': '/tmp/clips/IMG_5097.mp4',
        'ss': 0.40, 'frames': 63, 'speed': 1.0,  # out 12.80 -> 14.90
        'zoom': (1.11, 1.01, 0.50, 0.42), 'flash_in': 0.24, 'top_scrim': True, 'bot_scrim': True, 'fade_out': 0.28,
        'audio_mode': 'ambient', 'audio_gain': 0.12,
        'overlays': [
            trailer_title(ANTON, "ROAR.", 224, "215", "#FAF7F0", 0.06, 2.08, fin=0.07, fout=0.24),
            micro_billing("13TH WORLD ZOROASTRIAN CONGRESS  \u00b7  SINGAPORE 2026", 25, "480", "#F4BE76", 0.18, 2.08, fin=0.18, fout=0.24),
            micro_billing("FOOTAGE: ZAAL PANTHAKI  \u00b7  EDIT & SCORE: AI AGENT", 22, "h-165", "#FAF7F0@0.90", 0.22, 2.08, fin=0.18, fout=0.24),
        ],
    },
]

total_raw = sum(s['frames'] for s in SHOTS)
total_out = total_raw - (len(SHOTS) - 1) * XFADE_F
print(f"Shots: {len(SHOTS)} | Raw: {total_raw}f | Final output: {total_out}f = {total_out/30:.3f}s")
assert total_out == 447, f"Expected 447 frames, got {total_out}"

# 1) Render each shot segment cleanly
seg_paths = []
timeline = []
cur_out = 0.0

for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    src_dur = dur * s['speed']
    out_v = f"{SEG_DIR}/{idx:02d}_{s['id']}.mp4"
    seg_paths.append(out_v)
    z0, z1, ax, ay = s['zoom']
    W_SUP, H_SUP = 1300, 2312

    vf_parts = []
    if s['speed'] != 1.0:
        vf_parts.append(f"setpts=PTS/{s['speed']:.4f}")
    vf_parts.append("fps=30")
    if s.get('stabilize'):
        vf_parts.append("deshake=rx=16:ry=16:edge=mirror")
    vf_parts += [
        f"scale={W_SUP}:{H_SUP}:force_original_aspect_ratio=increase:flags=lanczos",
        f"crop={W_SUP}:{H_SUP}",
        (f"zoompan=z='{z0}+({z1-z0:.4f})*(on/{max(1,s['frames']-1)})'"
         f":x='(iw-iw/zoom)*{ax}':y='(ih-ih/zoom)*{ay}':d=1:s=1080x1920:fps=30"),
        GRADE,
    ]

    post_parts = []
    if s.get('flash_in'):
        fi = s['flash_in']
        post_parts.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@{fi:.2f}:t=fill:enable='lt(n,2)'")
    post_parts.extend(s['overlays'])
    if s.get('fade_out'):
        fo = s['fade_out']
        post_parts.append(f"fade=t=out:st={max(0, dur-fo):.3f}:d={fo:.3f}")
    post_parts.append("format=yuv420p")

    inputs = ['-ss', f"{s['ss']:.3f}", '-t', f"{src_dur + 0.18:.3f}", '-i', s['file']]
    fc = [f"[0:v]{','.join(vf_parts)}[base]"]
    cur = '[base]'; k = 1
    if s.get('top_scrim'):
        inputs += ['-loop', '1', '-i', '/tmp/scrim_top.png']
        fc.append(f"{cur}[{k}:v]overlay=0:0:shortest=1[t{k}]")
        cur = f'[t{k}]'; k += 1
    if s.get('bot_scrim'):
        inputs += ['-loop', '1', '-i', '/tmp/scrim_bottom.png']
        fc.append(f"{cur}[{k}:v]overlay=0:H-h:shortest=1[b{k}]")
        cur = f'[b{k}]'; k += 1
    fc.append(f"{cur}{','.join(post_parts)}[vout]")

    cmd = [
        'ffmpeg', '-y', *inputs,
        '-frames:v', str(s['frames']),
        '-filter_complex', ';'.join(fc),
        '-map', '[vout]', '-an',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-r', '30', '-pix_fmt', 'yuv420p',
        out_v
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ERR {s['id']}:\n{r.stderr[-1500:]}")
        raise SystemExit(1)

    out_end = cur_out + dur
    timeline.append((idx, s, cur_out, out_end, dur, src_dur))
    print(f"  [{idx+1:02d}/{len(SHOTS)}] {s['id']:18s} | {os.path.basename(s['file'])} {s['ss']:5.2f}s ({s['speed']}x) -> out {cur_out:5.2f}-{out_end:5.2f}s ({s['frames']}f)")
    cur_out = out_end - XFADE_S

# 2) Build silky cross-dissolve video master (exact 447 frames!)
inputs = sum([['-i', p] for p in seg_paths], [])
xf_chain = []
prev = '[0:v]'
acc_offset = SHOTS[0]['frames'] / 30.0 - XFADE_S
for i in range(1, len(SHOTS)):
    out_lbl = '[vfinal]' if i == len(SHOTS) - 1 else f'[vx{i}]'
    # Mix subtle smooth directional glide on skybridge & Youth Mixer; silky fade elsewhere!
    trans = 'smoothleft' if i == 4 else ('fade' if i != 8 else 'fade')
    xf_chain.append(f"{prev}[{i}:v]xfade=transition={trans}:duration={XFADE_S:.4f}:offset={acc_offset:.4f}{out_lbl}")
    prev = out_lbl
    if i < len(SHOTS) - 1:
        acc_offset += SHOTS[i]['frames'] / 30.0 - XFADE_S

video_master = '/tmp/video_master_final.mp4'
subprocess.run([
    'ffmpeg', '-y', *inputs,
    '-filter_complex', ';'.join(xf_chain),
    '-map', '[vfinal]', '-an', '-frames:v', str(total_out),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-r', '30', '-pix_fmt', 'yuv420p',
    video_master
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("Cinematic xfade video master complete!")

# 3) PRECISION HOLLYWOOD TRAILER AUDIO MIX
SR = 48000
N = int(round((total_out / 30.0) * SR))

def read_wav(path):
    with wave.open(path, 'rb') as wf:
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f'<{len(raw)//2}h', raw)
    return [v / 32768.0 for v in vals[0::2]], [v / 32768.0 for v in vals[1::2]]

mix_l = [0.0] * N
mix_r = [0.0] * N

def place_audio(src_mp4, ss, dur, out_start, mode='ambient', gain=1.0, speed=1.0, fin=0.04, fout=0.08):
    wpath = f"{SEG_DIR}/a_{os.path.basename(src_mp4)}_{int(out_start*1000)}.wav"
    if mode == 'speech':
        af = (
            f"highpass=f=85,lowpass=f=9500,afftdn=nf=-24,"
            f"equalizer=f=2200:t=q:w=1.1:g=2.6,"
            f"acompressor=threshold=-22dB:ratio=3.2:attack=6:release=115,"
            f"volume={gain},afade=t=in:st=0:d={fin:.3f},afade=t=out:st={max(0,dur-fout):.3f}:d={fout:.3f}"
        )
    elif mode == 'fx':
        af = f"highpass=f=55,lowpass=f=5400,acompressor=threshold=-16dB:ratio=2.4:attack=4:release=85,volume={gain},afade=t=in:st=0:d=0.02,afade=t=out:st={max(0,dur-0.06):.3f}:d=0.06"
    else:
        af = f"highpass=f=130,lowpass=f=5000,volume={gain},afade=t=in:st=0:d=0.10,afade=t=out:st={max(0,dur-0.14):.3f}:d=0.14"
    if speed != 1.0 and mode != 'speech':
        af = f"atempo={min(2.0,max(0.5,speed)):.3f}," + af
    subprocess.run([
        'ffmpeg', '-y', '-ss', f"{ss:.3f}", '-t', f"{dur * speed:.4f}", '-i', src_mp4,
        '-vn', '-ac', '2', '-ar', str(SR), '-af', af, wpath
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    sl, sr = read_wav(wpath)
    i0 = max(0, int(out_start * SR))
    for i in range(min(len(sl), N - i0)):
        mix_l[i0 + i] += sl[i]
        mix_r[i0 + i] += sr[i]

# Natural environmental beds + real axe throw audio!
for idx, s, out_s, out_e, dur, _ in timeline:
    if s['audio_mode'] in ('ambient', 'fx'):
        place_audio(s['file'], s['ss'], dur, out_s, mode=s['audio_mode'], gain=s['audio_gain'], speed=s['speed'])

# Accent real woody axe impact thud right at 4.42s transitioning into ONE CITY.
place_audio('/tmp/clips/IMG_5093.mp4', 12.66, 0.36, 4.42, mode='fx', gain=0.80)

# === ZAAL'S TWO 100%-AUTHENTIC, UNALTERED, COMPLETE VOICES ===
# 1) Zaal live on camera (IMG_5068): "We got a youth mixer tonight."
place_audio('/tmp/clips/IMG_5068.mp4', 13.86, 1.80, 1.24, mode='speech', gain=2.25, fin=0.05, fout=0.10)
# 2) Zaal filming his booklet portrait (IMG_5096): "The booklet. Let's go."
place_audio('/tmp/clips/IMG_5096.mp4', 5.42, 2.02, 9.32, mode='speech', gain=3.10, fin=0.07, fout=0.12)

# Mix epic "ROAR" trailer soundtrack with smooth warm low-pass ducking under Zaal's real voices!
ml, mr = read_wav('/tmp/trailer_master.wav')

def speech_env(t):
    def ramp(x): x = max(0.0, min(1.0, x)); return 0.5 * (1.0 - math.cos(math.pi * x))
    m = 0.0
    for a, b in [(1.22, 3.02), (9.28, 11.30)]:
        if a - 0.16 <= t < a: m = max(m, ramp((t - (a - 0.16)) / 0.16))
        elif a <= t < b: m = max(m, 1.0)
        elif b <= t < b + 0.22: m = max(m, 1.0 - ramp((t - b) / 0.22))
    return m

lp_l = 0.0; lp_r = 0.0
for i in range(min(len(ml), N)):
    t = i / SR
    sm = speech_env(t)
    # Full thunderous trailer energy 0.96; respectfully ducks to 0.24 (-12 dB) + warm 1450Hz LPF under Zaal's voice!
    dg = 0.96 - (0.96 - 0.24) * sm
    fc = 9800.0 - (9800.0 - 1450.0) * sm
    alpha = min(1.0, (2.0 * math.pi * fc / SR) / (1.0 + 2.0 * math.pi * fc / SR))
    xl = ml[i] * dg; xr = mr[i] * dg
    lp_l += alpha * (xl - lp_l)
    lp_r += alpha * (xr - lp_r)
    mix_l[i] += lp_l
    mix_r[i] += lp_r

peak = max(max(abs(x) for x in mix_l), max(abs(x) for x in mix_r), 1e-6)
norm = min(1.0, 0.90 / peak)
raw_wav = '/tmp/mix_final_raw.wav'
with wave.open(raw_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    data = bytearray()
    for i in range(N):
        data += struct.pack('<hh', int(max(-1, min(1, mix_l[i] * norm)) * 32767),
                                   int(max(-1, min(1, mix_r[i] * norm)) * 32767))
    wf.writeframes(data)

final_wav = '/tmp/final_audio_master.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw_wav,
    '-af', 'equalizer=f=3600:t=q:w=1.2:g=-2.6,lowpass=f=10600,loudnorm=I=-13.8:TP=-1.5:LRA=9',
    '-ar', str(SR), '-ac', '2', final_wav
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

subprocess.run([
    'ffmpeg', '-y', '-i', video_master, '-i', final_wav,
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
    '-shortest', '-movflags', '+faststart',
    OUT_MP4
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Iconic cover poster from 0.25s (booklet flipping open + massive SINGAPORE trailer title!)
subprocess.run(['ffmpeg', '-y', '-ss', '0.25', '-i', OUT_MP4, '-frames:v', '1', '-q:v', '2', 'public/poster.jpg'],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Save updated EDL manifest
edl_shots = []
for idx, s, out_s, out_e, dur, src_dur in timeline:
    edl_shots.append({
        'index': idx + 1,
        'id': s['id'],
        'sourceFile': os.path.basename(s['file']),
        'srcStart': round(s['ss'], 2),
        'srcEnd': round(s['ss'] + src_dur, 2),
        'outStart': round(out_s, 2),
        'outEnd': round(out_e, 2),
        'frames': s['frames'],
        'speed': s['speed'],
        'audioMode': 'speech' if s['id'] in ('s02_zaal_live', 's08_zaal_portrait') else s['audio_mode'],
    })

with open('public/edl_manifest.json', 'w') as f:
    json.dump({
        'title': 'ROAR',
        'subtitle': 'Final Cinematic Trailer — 13th World Zoroastrian Congress · Singapore Day 1',
        'durationSeconds': round(total_out / 30.0, 2),
        'resolution': '1080x1920',
        'fps': 30,
        'frames': total_out,
        'bountyUrl': 'https://poidh.xyz/base/bounty/1640',
        'folderUrl': 'https://drive.google.com/drive/folders/1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un',
        'music': {
            'title': 'ROAR (Original 120 BPM Cinematic Trailer Score)',
            'artist': 'Original Procedural Production (Python DSP)',
            'source': 'Sub-boom impacts, brass BRAAAM swells, orchestral taiko drums, risers & D-major finale (48kHz stereo, zero samples)',
            'licence': 'Original work — 100% cleared for commercial & social use (CC0)',
        },
        'shots': edl_shots,
    }, f, indent=2)

print(f"\nFINAL MASTER TRAILER COMPLETE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
