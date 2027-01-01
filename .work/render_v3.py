"""
Director's Cut v3 Renderer — "Not Automatic" (POIDH #1640, Zaal's Singapore Day 1)
Output: 1080x1920 (9:16), 30.000 fps, 447 frames = 14.900s, H.264 High + AAC 256kbps stereo.
Features:
  - 12 crisp, verified shots (zero blurry bus frames!)
  - Kinetic beat-locked hard cuts (Act I) + silky 0.20s xfade dissolves (Act II)
  - Subtle stabilization (deshake) on handheld outdoor clips
  - Unified warm-filmic color grade preserving natural skin tones
  - Feathered PNG gradient scrims (zero visible hard boxes)
  - Sample-accurate smooth cosine music ducking (zero abrupt volume steps, zero awkward silence)
  - Verified verbatim dialogue synced precisely with clean editorial captions
"""
import os, json, math, struct, subprocess, wave

OUT_MP4 = 'public/singapore_day1_final.mp4'
SEG_DIR = '/tmp/seg_v3'
os.makedirs(SEG_DIR, exist_ok=True)
os.makedirs('public', exist_ok=True)

SERIF_I = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf'
SERIF_B = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf'
SANS_R  = '/usr/share/fonts/truetype/noto/NotoSansDisplay-Regular.ttf'
SANS_B  = '/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf'

# Cohesive rich cinematic film grade (warm sunlit highlights, crisp contrast, natural skin tones)
GRADE = (
    "eq=contrast=1.08:saturation=1.10:brightness=0.012:gamma=0.98,"
    "colorbalance=rs=-0.016:gs=-0.008:bs=0.022:rm=0.010:gm=0.002:bm=-0.008:rh=0.028:gh=0.010:bh=-0.018,"
    "unsharp=3:3:0.36:3:3:0.0,"
    "vignette=PI/7.2"
)

def esc(txt):
    return (txt.replace("\\", "\\\\")
               .replace(":", "\\:")
               .replace("'", "\u2019")
               .replace("%", "\\%"))

def fade_a(t0, t1, fi=0.20, fo=0.20):
    return f"if(lt(t,{t0}),0,if(lt(t,{t0+fi}),(t-{t0})/{fi},if(lt(t,{t1-fo}),1,if(lt(t,{t1}),({t1}-t)/{fo},0))))"

def dt(font, text, size, x, y, color='white', alpha='1'):
    return (f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize={size}:"
            f"fontcolor={color}:alpha='{alpha}':x={x}:y={y}:"
            f"shadowcolor=black@0.70:shadowx=0:shadowy=3")

# 12 curated, razor-sharp shots
SHOTS = [
    # ACT I — Kinetic city & curiosity (hard cuts locked to 118 BPM)
    {
        'id': 's01_cockpit', 'act': 1, 'file': '/tmp/clips/IMG_5088.mp4',
        'ss': 76.08, 'frames': 84,  # 2.800s (0.00 -> 2.80s)
        'zoom': (1.02, 1.09, 0.54, 0.44), 'stabilize': False,
        'audio_gain': 1.65, 'audio_mode': 'speech',
        'top_scrim': True, 'bot_scrim': True, 'fade_in': 0.20,
        'overlays': [
            dt(SERIF_B, "Not Automatic", 62, "(w-text_w)/2", "158", "white", fade_a(0.14, 2.65, 0.28, 0.30)),
            dt(SANS_R, "SINGAPORE  \u00b7  DAY ONE", 24, "(w-text_w)/2", "238", "white@0.88", fade_a(0.24, 2.65, 0.26, 0.30)),
            dt(SANS_B, "Oh, it\u2019s automatic.", 54, "(w-text_w)/2", "h-390", "white", fade_a(0.10, 1.46, 0.14, 0.14)),
            dt(SANS_B, "He didn\u2019t touch anything.", 52, "(w-text_w)/2", "h-390", "white", fade_a(1.44, 2.76, 0.14, 0.18)),
        ],
    },
    {
        'id': 's02_robot', 'act': 1, 'file': '/tmp/clips/IMG_5077.mp4',
        'ss': 0.55, 'frames': 26,  # 0.867s (2.80 -> 3.67s)
        'zoom': (1.01, 1.09, 0.54, 0.45), 'stabilize': False,
        'audio_gain': 0.30, 'audio_mode': 'ambient',
        'top_scrim': False, 'bot_scrim': False,
        'overlays': [],
    },
    {
        'id': 's03_mrt', 'act': 1, 'file': '/tmp/clips/IMG_5084.mp4',
        'ss': 1.55, 'frames': 26,  # 0.867s (3.67 -> 4.53s)
        'zoom': (1.02, 1.08, 0.48, 0.54), 'stabilize': False,
        'audio_gain': 0.28, 'audio_mode': 'ambient',
        'top_scrim': True, 'bot_scrim': False,
        'overlays': [
            dt(SANS_R, "RED \u00b7 ENTER     GREEN \u00b7 EXIT", 28, "(w-text_w)/2", "205", "white@0.92", fade_a(0.06, 0.82, 0.12, 0.14)),
        ],
    },
    {
        'id': 's04_bridge', 'act': 1, 'file': '/tmp/clips/IMG_5079.mp4',
        'ss': 13.70, 'frames': 26,  # 0.867s (4.53 -> 5.40s)
        'zoom': (1.04, 1.11, 0.50, 0.46), 'stabilize': True,
        'audio_gain': 0.22, 'audio_mode': 'ambient',
        'top_scrim': False, 'bot_scrim': False,
        'overlays': [],
    },
    {
        'id': 's05_city', 'act': 1, 'file': '/tmp/clips/IMG_5074.mp4',
        'ss': 2.15, 'frames': 26,  # 0.867s (5.40 -> 6.27s)
        'zoom': (1.03, 1.09, 0.52, 0.48), 'stabilize': True,
        'audio_gain': 0.22, 'audio_mode': 'ambient',
        'top_scrim': False, 'bot_scrim': False,
        'overlays': [],
    },
    {
        'id': 's06_mario', 'act': 1, 'file': '/tmp/clips/IMG_5086.mp4',
        'ss': 1.90, 'frames': 22,  # 0.733s (6.27 -> 7.00s)
        'zoom': (1.04, 1.13, 0.45, 0.52), 'stabilize': False,
        'audio_gain': 0.26, 'audio_mode': 'ambient',
        'top_scrim': True, 'bot_scrim': False,
        'overlays': [
            dt(SANS_R, "WAIT FOR IT\u2026", 26, "(w-text_w)/2", "205", "white@0.88", fade_a(0.06, 0.68, 0.12, 0.12)),
        ],
    },
    {
        'id': 's07_axe', 'act': 1, 'file': '/tmp/clips/IMG_5093.mp4',
        'ss': 11.52, 'frames': 42,  # 1.400s (7.00 -> 8.40s) — real thud at src 12.70s -> global 8.18s!
        'zoom': (1.00, 1.07, 0.48, 0.50), 'stabilize': False,
        'audio_gain': 1.65, 'audio_mode': 'fx',
        'top_scrim': False, 'bot_scrim': False,
        'overlays': [],
    },
    # ACT II — Warm human Congress resolution (silky 0.20s xfade dissolves!)
    {
        'id': 's08_cover', 'act': 2, 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 0.35, 'frames': 35,  # 1.167s (overlap 0.20s -> visible 8.20 -> 9.37s)
        'zoom': (1.04, 1.10, 0.50, 0.48), 'stabilize': False,
        'audio_gain': 0.22, 'audio_mode': 'ambient',
        'top_scrim': False, 'bot_scrim': False,
        'overlays': [],
    },
    {
        'id': 's09_room', 'act': 2, 'file': '/tmp/clips/IMG_5095.mp4',
        'ss': 4.95, 'frames': 33,  # 1.100s (overlap 0.20s -> visible 9.17 -> 10.27s)
        'zoom': (1.01, 1.06, 0.50, 0.44), 'stabilize': False,
        'audio_gain': 0.30, 'audio_mode': 'ambient',
        'top_scrim': True, 'bot_scrim': False,
        'overlays': [
            dt(SANS_R, "13TH WORLD ZOROASTRIAN CONGRESS", 27, "(w-text_w)/2", "205", "white@0.92", fade_a(0.18, 0.96, 0.18, 0.18)),
        ],
    },
    {
        'id': 's10_portrait', 'act': 2, 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 5.40, 'frames': 65,  # 2.167s (overlap 0.20s -> visible 10.07 -> 12.23s)
        'zoom': (1.06, 1.16, 0.50, 0.62), 'stabilize': False,
        'audio_gain': 2.25, 'audio_mode': 'speech',
        'top_scrim': False, 'bot_scrim': True,
        'overlays': [
            dt(SANS_B, "The booklet. Let\u2019s go.", 52, "(w-text_w)/2", "h-360", "white", fade_a(0.28, 1.98, 0.16, 0.20)),
        ],
    },
    {
        'id': 's11_mixer', 'act': 2, 'file': '/tmp/clips/IMG_5098.mp4',
        'ss': 4.42, 'frames': 38,  # 1.267s (overlap 0.20s -> visible 12.03 -> 13.30s)
        'zoom': (1.02, 1.08, 0.52, 0.45), 'stabilize': False,
        'audio_gain': 0.38, 'audio_mode': 'ambient',
        'top_scrim': True, 'bot_scrim': False,
        'overlays': [
            dt(SANS_R, "YOUTH MIXER  \u00b7  ROAR 2026", 27, "(w-text_w)/2", "205", "white@0.92", fade_a(0.18, 1.12, 0.18, 0.18)),
        ],
    },
    {
        'id': 's12_river', 'act': 2, 'file': '/tmp/clips/IMG_5097.mp4',
        'ss': 0.40, 'frames': 54,  # 1.800s (overlap 0.20s -> visible 13.10 -> 14.90s!)
        'zoom': (1.02, 1.09, 0.50, 0.40), 'stabilize': False,
        'audio_gain': 0.20, 'audio_mode': 'ambient',
        'top_scrim': True, 'bot_scrim': True, 'fade_out': 0.48,
        'overlays': [
            dt(SERIF_B, "Not automatic.", 90, "(w-text_w)/2", "290", "white", fade_a(0.18, 1.72, 0.26, 0.36)),
            dt(SANS_R, "SINGAPORE  \u00b7  13TH WZC  \u00b7  DAY 1", 27, "(w-text_w)/2", "404", "white@0.92", fade_a(0.28, 1.72, 0.24, 0.36)),
            dt(SANS_R, "Footage: Zaal Panthaki  \u00b7  Edit & score: AI agent", 23, "(w-text_w)/2", "h-175", "white@0.80", fade_a(0.32, 1.72, 0.24, 0.36)),
        ],
    },
]

# Render each normalized video segment at crisp 1080x1920 30fps
seg_paths = []
for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    out_v = f"{SEG_DIR}/{idx:02d}_{s['id']}.mp4"
    seg_paths.append(out_v)
    z0, z1, ax, ay = s['zoom']
    W_SUP, H_SUP = 1320, 2346

    vf_parts = ["fps=30"]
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
    if s.get('fade_in'):
        post_parts.append(f"fade=t=in:st=0:d={s['fade_in']:.3f}")
    if s.get('fade_out'):
        fo = s['fade_out']
        post_parts.append(f"fade=t=out:st={max(0, dur-fo):.3f}:d={fo:.3f}")
    post_parts.append("format=yuv420p")

    inputs = ['-ss', f"{s['ss']:.3f}", '-i', s['file']]
    fc = [f"[0:v]{','.join(vf_parts)}[base]"]
    cur = '[base]'
    k = 1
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
        '-r', '30', '-video_track_timescale', '15360',
        out_v
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"SEG ERR {s['id']}:\n{r.stderr[-1500:]}")
        raise SystemExit(1)
    print(f"  Rendered [{idx+1:02d}/12] {s['id']:14s} ({s['frames']}f / {dur:.3f}s)")

# Concatenate Act I with clean beat-locked hard cuts
act1_list = f"{SEG_DIR}/act1.txt"
with open(act1_list, 'w') as f:
    for idx in range(7):
        f.write(f"file '{seg_paths[idx]}'\n")
act1_mp4 = f"{SEG_DIR}/act1.mp4"
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', act1_list, '-c', 'copy', act1_mp4],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Chain Act I + Act II clips with silky 0.20s xfade dissolves!
XF = 0.20
chain_inputs = ['-i', act1_mp4]
for idx in range(7, 12):
    chain_inputs += ['-i', seg_paths[idx]]

cur_dur = sum(s['frames'] for s in SHOTS[:7]) / 30.0  # 8.400s
xf_steps = []
prev_label = '[0:v]'
for j, idx in enumerate(range(7, 12), start=1):
    offset = round(cur_dur - XF, 4)
    out_label = f'[x{j}]' if j < 5 else '[vfinal]'
    xf_steps.append(f"{prev_label}[{j}:v]xfade=transition=fade:duration={XF:.2f}:offset={offset:.4f}{out_label}")
    prev_label = out_label
    cur_dur = offset + SHOTS[idx]['frames'] / 30.0

TOTAL_DUR = round(cur_dur, 4)
print(f"Final video duration after xfade chain: {TOTAL_DUR:.3f}s")

video_master = '/tmp/video_master_v3.mp4'
r = subprocess.run([
    'ffmpeg', '-y', *chain_inputs,
    '-filter_complex', ';'.join(xf_steps),
    '-map', '[vfinal]',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-pix_fmt', 'yuv420p', '-r', '30',
    '-t', '14.900',
    video_master
], capture_output=True, text=True)
if r.returncode != 0:
    print("XFADE ERR:\n", r.stderr[-1500:])
    raise SystemExit(1)

# ================= PRECISION MULTI-TRACK AUDIO MASTER (14.900s, 48kHz stereo) =================
SR = 48000
N = int(round(14.900 * SR))

def read_wav_stereo(path):
    with wave.open(path, 'rb') as wf:
        assert wf.getnchannels() == 2 and wf.getframerate() == SR
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f'<{len(raw)//2}h', raw)
    return [v / 32768.0 for v in vals[0::2]], [v / 32768.0 for v in vals[1::2]]

def extract_clip_wav(src_mp4, ss, dur, out_wav, mode='ambient', gain=1.0, fi=0.04, fo=0.05):
    if mode == 'speech':
        # Presence boost at 2.8kHz + clean high-pass + gentle broadcast vocal compression
        af = (f"highpass=f=85,lowpass=f=11000,"
              f"equalizer=f=2800:t=q:w=1.2:g=2.5,"
              f"acompressor=threshold=-22dB:ratio=3.2:attack=6:release=110,"
              f"volume={gain},afade=t=in:st=0:d={fi},afade=t=out:st={max(0,dur-fo):.3f}:d={fo}")
    elif mode == 'fx':
        af = (f"highpass=f=55,acompressor=threshold=-16dB:ratio=2.4:attack=4:release=90,"
              f"volume={gain},afade=t=in:st=0:d={fi},afade=t=out:st={max(0,dur-fo):.3f}:d={fo}")
    else:
        af = (f"highpass=f=100,lowpass=f=7500,volume={gain},"
              f"afade=t=in:st=0:d={fi},afade=t=out:st={max(0,dur-fo):.3f}:d={fo}")
    subprocess.run([
        'ffmpeg', '-y', '-ss', f"{ss:.3f}", '-t', f"{dur:.4f}", '-i', src_mp4,
        '-vn', '-ac', '2', '-ar', str(SR), '-af', af, out_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Timeline placement of each real clip's audio (matches exact visual positions!)
# Calculate exact visible start times
clip_timeline = []
t_cur = 0.0
for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    if idx < 7:
        out_s = t_cur
        t_cur += dur
    else:
        out_s = round(t_cur - XF, 4)
        t_cur = out_s + dur
    clip_timeline.append((idx, s, out_s, dur))

mix_l = [0.0] * N
mix_r = [0.0] * N

def place_wav(wav_path, out_start_s, extra_gain=1.0):
    sl, sr = read_wav_stereo(wav_path)
    i0 = max(0, int(out_start_s * SR))
    n_copy = min(len(sl), N - i0)
    for i in range(n_copy):
        mix_l[i0 + i] += sl[i] * extra_gain
        mix_r[i0 + i] += sr[i] * extra_gain

# Place real clip audio tracks
for idx, s, out_s, dur in clip_timeline:
    wpath = f"{SEG_DIR}/a_{idx:02d}_{s['id']}.wav"
    fi = 0.03 if s['audio_mode'] != 'ambient' else 0.08
    fo = 0.04 if s['audio_mode'] != 'ambient' else 0.12
    extract_clip_wav(s['file'], s['ss'], dur, wpath, mode=s['audio_mode'], gain=s['audio_gain'], fi=fi, fo=fo)
    place_wav(wpath, out_s)

# Add subtle natural axe thud L-cut tail ringing smoothly into the WZC cover dissolve!
axe_tail = f"{SEG_DIR}/axe_tail.wav"
extract_clip_wav('/tmp/clips/IMG_5093.mp4', 12.66, 0.52, axe_tail, mode='fx', gain=0.90, fi=0.01, fo=0.42)
place_wav(axe_tail, 8.14)

# Load original continuous uplifting score v3 and apply SMOOTH COSINE DUCKING under speech!
sc_l, sc_r = read_wav_stereo('/tmp/score_v3.wav')

def smooth_duck_gain(t):
    # Base level 0.86; duck cleanly with smooth 0.25s cosine transitions around speech windows:
    # Speech 1: 0.00 - 2.82s (IMG_5088 cockpit) -> duck to 0.22 (-12 dB relative)
    # Speech 2: 10.22 - 12.18s (IMG_5096 booklet) -> duck to 0.25 (-11 dB relative)
    def ramp(x):
        x = max(0.0, min(1.0, x))
        return 0.5 * (1.0 - math.cos(math.pi * x))
    g = 0.88
    # Speech 1 (starts at 0, smoothly releases 2.68 -> 3.05s)
    if t < 2.68:
        g = 0.22
    elif t < 3.05:
        g = 0.22 + (0.88 - 0.22) * ramp((t - 2.68) / 0.37)
    # Speech 2 (smoothly dips 9.96 -> 10.22, holds low to 12.02, swells smoothly 12.02 -> 12.42)
    elif 9.96 <= t < 10.22:
        g = 0.88 - (0.88 - 0.25) * ramp((t - 9.96) / 0.26)
    elif 10.22 <= t < 12.02:
        g = 0.25
    elif 12.02 <= t < 12.42:
        g = 0.25 + (0.94 - 0.25) * ramp((t - 12.02) / 0.40)
    elif t >= 12.42:
        g = 0.94
    return g

for i in range(min(len(sc_l), N)):
    dg = smooth_duck_gain(i / SR)
    mix_l[i] += sc_l[i] * dg
    mix_r[i] += sc_r[i] * dg

# Soft limiter/headroom before ffmpeg loudnorm
peak = max(max(abs(x) for x in mix_l), max(abs(x) for x in mix_r), 1e-6)
norm = min(1.0, 0.92 / peak)
raw_mix = '/tmp/mix_v3_raw.wav'
with wave.open(raw_mix, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    buf = bytearray()
    for i in range(N):
        buf += struct.pack('<hh', int(max(-1, min(1, mix_l[i] * norm)) * 32767),
                                  int(max(-1, min(1, mix_r[i] * norm)) * 32767))
    wf.writeframes(buf)

# Broadcast loudnorm (-14.0 LUFS / -1.5 dBTP)
final_wav = '/tmp/final_audio_v3.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw_mix,
    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=10',
    '-ar', str(SR), '-ac', '2', final_wav
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Final clean mux (faststart for instant web/social playback)
subprocess.run([
    'ffmpeg', '-y', '-i', video_master, '-i', final_wav,
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
    '-shortest', '-movflags', '+faststart',
    OUT_MP4
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Update crisp poster from 0.95s (opening title + glowing cockpit!)
subprocess.run([
    'ffmpeg', '-y', '-ss', '0.95', '-i', OUT_MP4, '-frames:v', '1', '-q:v', '2', 'public/poster.jpg'
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Save updated EDL manifest matching exact v3 director's cut!
edl_shots = []
for idx, s, out_s, dur in clip_timeline:
    edl_shots.append({
        'index': idx + 1,
        'id': s['id'],
        'sourceFile': os.path.basename(s['file']),
        'srcStart': round(s['ss'], 2),
        'srcEnd': round(s['ss'] + dur, 2),
        'outStart': round(out_s, 2),
        'outEnd': round(min(14.90, out_s + dur), 2),
        'frames': s['frames'],
        'transition': 'dissolve 0.20s' if s['act'] == 2 else 'beat cut',
        'audioMode': s['audio_mode'],
    })

with open('public/edl_manifest.json', 'w') as f:
    json.dump({
        'title': 'Not Automatic',
        'subtitle': "Director's Cut · Zaal's Singapore Day 1 — 13th World Zoroastrian Congress",
        'durationSeconds': 14.90,
        'resolution': '1080x1920',
        'fps': 30,
        'frames': 447,
        'bountyUrl': 'https://poidh.xyz/base/bounty/1640',
        'folderUrl': 'https://drive.google.com/drive/folders/1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un',
        'music': {
            'title': 'Autopilot & Breath (118 BPM Director’s Score)',
            'artist': 'Original Procedural Score (Python DSP)',
            'source': 'Synthesized in pure Python stdlib (48kHz stereo, zero samples)',
            'licence': 'Original work — 100% cleared for commercial & social use (CC0)',
        },
        'shots': edl_shots,
    }, f, indent=2)

print(f"\nDIRECTOR'S CUT V3 COMPLETE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
