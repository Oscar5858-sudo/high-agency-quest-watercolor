"""
"Across Borders" — v5 Original Cinematic Documentary Edit (POIDH #1640)
1080x1920 (9:16), 30.000 fps, 447 frames = 14.900s, H.264 High + AAC 256kbps stereo.
10-shot seamless cross-dissolve arc woven around 3 authentic, unaltered voices:
  1. Zaal (IMG_5068): "We got a youth mixer tonight."
  2. 13th WZC speaker (IMG_5095): "You'll hear a lot of compelling stories of people, their lives, their experiences."
  3. Zaal (IMG_5096): "The booklet. Let's go."
Score: "Across Borders" — original felt piano & bowed strings (pure Python DSP, CC0, zero samples).
"""
import os, json, math, struct, subprocess, wave

OUT_MP4 = 'public/singapore_day1_final.mp4'
SEG_DIR = '/tmp/seg_v5'
os.makedirs(SEG_DIR, exist_ok=True)

SERIF = '/tmp/fonts/DMSerifDisplay-Regular.ttf'
SERIF_I = '/tmp/fonts/DMSerifDisplay-Italic.ttf'
SANS = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

# Cohesive warm-editorial Portra-inspired grade (clean, natural skin tones, soft film depth)
GRADE = (
    "eq=contrast=1.06:saturation=1.08:brightness=0.015:gamma=0.985,"
    "colorbalance=rs=-0.012:gs=-0.004:bs=0.020:rm=0.014:gm=0.006:bm=-0.008:rh=0.032:gh=0.016:bh=-0.016,"
    "unsharp=3:3:0.32:3:3:0.0,"
    "vignette=PI/7.2"
)

def esc(txt):
    return txt.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")

def soft_text(font, text, size, y_expr, color='#F8F4EC', t0=0.0, t1=1.5, fin=0.22, fout=0.22, drift=14):
    """Minimal, elegant film title: soft vertical drift + gentle cosine-like alpha fade."""
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+fin}),(t-{t0})/{fin},if(lt(t,{t1-fout}),1,if(lt(t,{t1}),({t1}-t)/{fout},0))))"
    y_anim = f"({y_expr})+{drift}*(1-min(1,max(0,(t-{t0})/{max(0.01,fin+0.25)})))"
    return (
        f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize={size}:"
        f"fontcolor={color}:alpha='{alpha}':x=(w-text_w)/2:y='{y_anim}':"
        f"shadowcolor=black@0.72:shadowx=0:shadowy=4"
    )

def subtitle(text, y_expr, t0=0.0, t1=1.5, size=38):
    """Clean, understated cinema caption — crisp, readable, zero distracting boxes."""
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+0.12}),(t-{t0})/0.12,if(lt(t,{t1-0.12}),1,if(lt(t,{t1}),({t1}-t)/0.12,0))))"
    return (
        f"drawtext=fontfile='{SANS}':text='{esc(text)}':fontsize={size}:"
        f"fontcolor=#FAF7F0:alpha='{alpha}':x=(w-text_w)/2:y={y_expr}:"
        f"borderw=2:bordercolor=black@0.35:shadowcolor=black@0.85:shadowx=0:shadowy=3"
    )

XFADE_F = 8  # 0.267s silky cross-dissolve between every shot!
XFADE_S = XFADE_F / 30.0

# Sum of frames = 519; minus 9 * 8 overlaps (72) = 447 frames = EXACTLY 14.900s!
SHOTS = [
    {
        'id': 's01_hook_zaal', 'file': '/tmp/clips/IMG_5068.mp4',
        'ss': 13.86, 'frames': 60, 'speed': 1.0,  # out 0.00 -> 2.00 (dissolve @ 1.73)
        'zoom': (1.02, 1.09, 0.50, 0.44), 'top_scrim': True, 'bot_scrim': True,
        'audio_mode': 'none',  # Speech placed with exact master track control below
        'overlays': [
            soft_text(SANS, "SINGAPORE  \u00b7  DEC 28", 24, "165", "#F0B982", 0.08, 1.92, fin=0.20, fout=0.25, drift=6),
            soft_text(SERIF_I, "Day one.", 96, "h-425", "#FAF7F0", 0.14, 1.88, fin=0.26, fout=0.24, drift=14),
            subtitle("\u201cWe got a youth mixer tonight.\u201d", "h-285", 0.08, 1.85, 38),
        ],
    },
    {
        'id': 's02_balcony', 'file': '/tmp/clips/IMG_5076.mp4',
        'ss': 12.15, 'frames': 40, 'speed': 1.0,  # out 1.73 -> 3.07 (dissolve @ 2.80)
        'zoom': (1.00, 1.07, 0.52, 0.45), 'stabilize': True,
        'audio_mode': 'ambient', 'audio_gain': 0.12,
        'overlays': [],
    },
    {
        'id': 's03_shophouses', 'file': '/tmp/clips/IMG_5073.mp4',
        'ss': 2.05, 'frames': 40, 'speed': 1.0,  # out 2.80 -> 4.13 (dissolve @ 3.87)
        'zoom': (1.03, 1.08, 0.50, 0.48), 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.10,
        'overlays': [
            soft_text(SERIF_I, "Across Singapore.", 78, "h-340", "#FAF7F0", 0.18, 1.25, fin=0.24, fout=0.22, drift=12),
        ],
    },
    {
        'id': 's04_skybridge', 'file': '/tmp/clips/IMG_5079.mp4',
        'ss': 13.50, 'frames': 39, 'speed': 1.45,  # out 3.87 -> 5.17 (dissolve @ 4.90)
        'zoom': (1.02, 1.10, 0.50, 0.46), 'stabilize': True,
        'audio_mode': 'ambient', 'audio_gain': 0.08,
        'overlays': [],
    },
    {
        'id': 's05_wzc_hall', 'file': '/tmp/clips/IMG_5095.mp4',
        'ss': 0.50, 'frames': 74, 'speed': 1.0,  # out 4.90 -> 7.37 (dissolve @ 7.10)
        'zoom': (1.02, 1.10, 0.58, 0.42), 'top_scrim': True, 'bot_scrim': True,
        'audio_mode': 'none',  # Continuous speaker audio placed from 4.20 -> 9.85s
        'overlays': [
            soft_text(SANS, "13TH WORLD ZOROASTRIAN CONGRESS", 28, "165", "#F2BE86", 0.15, 2.38, fin=0.26, fout=0.24, drift=6),
            subtitle("\u201cYou\u2019ll hear lots of compelling stories...\u201d", "h-285", 0.12, 2.40, 36),
        ],
    },
    {
        'id': 's06_booklet_flip', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 0.35, 'frames': 54, 'speed': 1.0,  # out 7.10 -> 8.90 (dissolve @ 8.63)
        'zoom': (1.08, 1.01, 0.50, 0.48), 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.08,
        'overlays': [
            subtitle("\u201c...of people, their lives, their experiences.\u201d", "h-285", 0.08, 1.78, 36),
        ],
    },
    {
        'id': 's07_youth_pages', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 2.85, 'frames': 46, 'speed': 1.0,  # out 8.63 -> 10.17 (dissolve @ 9.90)
        'zoom': (1.03, 1.11, 0.52, 0.50), 'bot_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.06,
        'overlays': [
            soft_text(SERIF_I, "Across borders.", 86, "h-340", "#FAF7F0", 0.14, 1.45, fin=0.22, fout=0.22, drift=12),
        ],
    },
    {
        'id': 's08_zaal_portrait', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 5.42, 'frames': 62, 'speed': 1.0,  # out 9.90 -> 11.97 (dissolve @ 11.70)
        'zoom': (1.05, 1.16, 0.50, 0.62), 'bot_scrim': True,
        'audio_mode': 'none',  # Authentic Zaal voice placed at 9.90 -> 11.90s
        'overlays': [
            soft_text(SANS, "ZARATHUSHTI YOUTH ACROSS BORDERS  \u00b7  PAGE 37", 25, "h-275", "#FAF7F0", 0.18, 1.98, fin=0.24, fout=0.22, drift=6),
        ],
    },
    {
        'id': 's09_mixer_payoff', 'file': '/tmp/clips/IMG_5098.mp4',
        'ss': 3.35, 'frames': 50, 'speed': 1.0,  # out 11.70 -> 13.37 (dissolve @ 13.10)
        'zoom': (1.02, 1.09, 0.52, 0.44), 'top_scrim': True,
        'audio_mode': 'ambient', 'audio_gain': 0.24,
        'overlays': [
            soft_text(SANS, "YOUTH MIXER  \u00b7  ROAR 2026", 28, "165", "#F2BE86", 0.15, 1.56, fin=0.22, fout=0.22, drift=6),
        ],
    },
    {
        'id': 's10_river_finale', 'file': '/tmp/clips/IMG_5097.mp4',
        'ss': 0.40, 'frames': 54, 'speed': 1.0,  # out 13.10 -> 14.90
        'zoom': (1.09, 1.01, 0.50, 0.42), 'top_scrim': True, 'bot_scrim': True, 'fade_out': 0.30,
        'audio_mode': 'ambient', 'audio_gain': 0.10,
        'overlays': [
            soft_text(SERIF, "Stories worth the trip.", 78, "245", "#FAF7F0", 0.10, 1.80, fin=0.24, fout=0.28, drift=10),
            soft_text(SANS, "13TH WORLD ZOROASTRIAN CONGRESS  \u00b7  SINGAPORE 2026", 25, "358", "#F2BE86", 0.20, 1.80, fin=0.24, fout=0.28, drift=6),
            soft_text(SANS, "FOOTAGE: ZAAL PANTHAKI  \u00b7  EDIT & SCORE: AI AGENT", 22, "h-165", "#FAF7F0@0.90", 0.24, 1.80, fin=0.24, fout=0.28, drift=4),
        ],
    },
]

total_raw = sum(s['frames'] for s in SHOTS)
total_out = total_raw - (len(SHOTS) - 1) * XFADE_F
print(f"Shots: {len(SHOTS)} | Raw: {total_raw}f | Final output: {total_out}f = {total_out/30:.3f}s")
assert total_out == 447, f"Expected 447 frames, got {total_out}"

# 1) Render each shot segment cleanly (with text rendered after dissolve? Better: render text directly onto segment!)
seg_paths = []
timeline = []
cur_out = 0.0

for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    src_dur = dur * s['speed']
    out_v = f"{SEG_DIR}/{idx:02d}_{s['id']}.mp4"
    seg_paths.append(out_v)
    z0, z1, ax, ay = s['zoom']
    W_SUP, H_SUP = 1280, 2276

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

    post_parts = list(s['overlays'])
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
    print(f"  [{idx+1:02d}/{len(SHOTS)}] {s['id']:17s} | {os.path.basename(s['file'])} {s['ss']:5.2f}s ({s['speed']}x) -> out {cur_out:5.2f}-{out_end:5.2f}s ({s['frames']}f)")
    cur_out = out_end - XFADE_S

# 2) Build silky cross-dissolve video master (exact 447 frames!)
inputs = sum([['-i', p] for p in seg_paths], [])
xf_chain = []
prev = '[0:v]'
acc_offset = SHOTS[0]['frames'] / 30.0 - XFADE_S
for i in range(1, len(SHOTS)):
    out_lbl = '[vfinal]' if i == len(SHOTS) - 1 else f'[vx{i}]'
    xf_chain.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XFADE_S:.4f}:offset={acc_offset:.4f}{out_lbl}")
    prev = out_lbl
    if i < len(SHOTS) - 1:
        acc_offset += SHOTS[i]['frames'] / 30.0 - XFADE_S

video_master = '/tmp/video_master_v5.mp4'
subprocess.run([
    'ffmpeg', '-y', *inputs,
    '-filter_complex', ';'.join(xf_chain),
    '-map', '[vfinal]', '-an', '-frames:v', str(total_out),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-r', '30', '-pix_fmt', 'yuv420p',
    video_master
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("Silky xfade video master complete!")

# 3) PRECISION CINEMA AUDIO MIX (Authentic Voices Lead, Music Always Respectful & Warm!)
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
            f"highpass=f=85,lowpass=f=9500,"
            f"afftdn=nf=-24,"
            f"equalizer=f=2200:t=q:w=1.1:g=2.4,"
            f"acompressor=threshold=-22dB:ratio=3.2:attack=6:release=120,"
            f"volume={gain},afade=t=in:st=0:d={fin:.3f},afade=t=out:st={max(0,dur-fout):.3f}:d={fout:.3f}"
        )
    else:
        af = f"highpass=f=130,lowpass=f=4800,volume={gain},afade=t=in:st=0:d=0.14,afade=t=out:st={max(0,dur-0.16):.3f}:d=0.16"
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

# Natural subtle room beds under travel & Youth Mixer shots
for idx, s, out_s, out_e, dur, _ in timeline:
    if s['audio_mode'] == 'ambient':
        place_audio(s['file'], s['ss'], dur, out_s, mode='ambient', gain=s['audio_gain'], speed=s['speed'])

# === THREE CRYSTAL-CLEAR, UNALTERED, STORY-CARRYING VOICES ===
# 1) Opening hook: Zaal live on camera -> "We got a youth mixer tonight."
place_audio('/tmp/clips/IMG_5068.mp4', 13.86, 1.80, 0.00, mode='speech', gain=1.95, fin=0.04, fout=0.12)
# 2) Heart of 13th WZC: real speaker (J-cut at 4.20s across sky-bridge -> hall -> booklet flip -> faces!)
#    "You'll hear lots of compelling stories of people, their lives, their experiences."
place_audio('/tmp/clips/IMG_5095.mp4', 0.00, 5.66, 4.20, mode='speech', gain=3.40, fin=0.12, fout=0.16)
# 3) Personal payoff: Zaal on Page 37 portrait -> "The booklet. Let's go."
place_audio('/tmp/clips/IMG_5096.mp4', 5.42, 2.02, 9.90, mode='speech', gain=2.95, fin=0.08, fout=0.12)

# Mix original cinematic documentary score ("Across Borders") with gentle low-pass speech carving!
ml, mr = read_wav('/tmp/score_v5_master.wav')

def speech_env(t):
    def ramp(x): x = max(0.0, min(1.0, x)); return 0.5 * (1.0 - math.cos(math.pi * x))
    m = 0.0
    for a, b in [(0.00, 1.78), (4.20, 9.84), (9.90, 11.86)]:
        if a - 0.22 <= t < a: m = max(m, ramp((t - (a - 0.22)) / 0.22))
        elif a <= t < b: m = max(m, 1.0)
        elif b <= t < b + 0.28: m = max(m, 1.0 - ramp((t - b) / 0.28))
    return m

lp_l = 0.0; lp_r = 0.0
for i in range(min(len(ml), N)):
    t = i / SR
    sm = speech_env(t)
    # Full score lushness 0.88 during visual breaths & Youth Mixer/finale; tenderly ducks to 0.21 (-12.5 dB!) under voices
    dg = 0.88 - (0.88 - 0.21) * sm
    fc = 9200.0 - (9200.0 - 1300.0) * sm
    alpha = min(1.0, (2.0 * math.pi * fc / SR) / (1.0 + 2.0 * math.pi * fc / SR))
    xl = ml[i] * dg; xr = mr[i] * dg
    lp_l += alpha * (xl - lp_l)
    lp_r += alpha * (xr - lp_r)
    mix_l[i] += lp_l
    mix_r[i] += lp_r

peak = max(max(abs(x) for x in mix_l), max(abs(x) for x in mix_r), 1e-6)
norm = min(1.0, 0.88 / peak)
raw_wav = '/tmp/mix_v5_raw.wav'
with wave.open(raw_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    data = bytearray()
    for i in range(N):
        data += struct.pack('<hh', int(max(-1, min(1, mix_l[i] * norm)) * 32767),
                                   int(max(-1, min(1, mix_r[i] * norm)) * 32767))
    wf.writeframes(data)

final_wav = '/tmp/final_audio_v5.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw_wav,
    '-af', 'equalizer=f=3600:t=q:w=1.2:g=-2.2,lowpass=f=10600,loudnorm=I=-14.5:TP=-1.6:LRA=10',
    '-ar', str(SR), '-ac', '2', final_wav
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

subprocess.run([
    'ffmpeg', '-y', '-i', video_master, '-i', final_wav,
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
    '-shortest', '-movflags', '+faststart',
    OUT_MP4
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Cover poster from frame 1.55s (Zaal smiling warmly in amber light with clean "Day one."!)
subprocess.run(['ffmpeg', '-y', '-ss', '1.45', '-i', OUT_MP4, '-frames:v', '1', '-q:v', '2', 'public/poster.jpg'],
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
        'audioMode': 'speech' if s['id'] in ('s01_hook_zaal', 's05_wzc_hall', 's08_zaal_portrait') else s['audio_mode'],
    })

with open('public/edl_manifest.json', 'w') as f:
    json.dump({
        'title': 'Across Borders',
        'subtitle': 'An intimate Day 1 short film — 13th World Zoroastrian Congress · Singapore',
        'durationSeconds': round(total_out / 30.0, 2),
        'resolution': '1080x1920',
        'fps': 30,
        'frames': total_out,
        'bountyUrl': 'https://poidh.xyz/base/bounty/1640',
        'folderUrl': 'https://drive.google.com/drive/folders/1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un',
        'music': {
            'title': 'Across Borders (Original Cinematic Score)',
            'artist': 'Original Procedural Production (Python DSP)',
            'source': 'Felt piano, bowed ensemble strings, organic pulse & concert-hall reverb (48kHz stereo, zero samples)',
            'licence': 'Original work — 100% cleared for commercial & social use (CC0)',
        },
        'shots': edl_shots,
    }, f, indent=2)

print(f"\nV5 ACROSS BORDERS COMPLETE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
