"""
Viral High-Retention Dynamic Travel Vlog v4 — "NOT AUTOMATIC" (POIDH #1640)
1080x1920 (9:16), 30.000 fps, 447 frames = 14.900s, H.264 High + AAC 256kbps stereo.
Soundtrack: 128 BPM Deep House / Future-Bass Hybrid Electronic (mastered, zero harshness, CC0).
"""
import os, json, math, struct, subprocess, wave

OUT_MP4 = 'public/singapore_day1_final.mp4'
SEG_DIR = '/tmp/seg_v4'
os.makedirs(SEG_DIR, exist_ok=True)

ANTON = '/tmp/fonts/Anton-Regular.ttf'
BEBAS = '/tmp/fonts/BebasNeue-Regular.ttf'

# Crisp modern vibrant cinematic grade (clean contrast, punchy color, natural skin tones)
GRADE = (
    "eq=contrast=1.10:saturation=1.16:brightness=0.012:gamma=0.97,"
    "colorbalance=rs=-0.018:gs=-0.008:bs=0.028:rm=0.010:gm=0.002:bm=-0.008:rh=0.030:gh=0.012:bh=-0.018,"
    "unsharp=3:3:0.42:3:3:0.0,"
    "vignette=PI/7.8"
)

def esc(txt):
    return txt.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")

def pop_text(font, text, size, y_expr, color='white', t0=0.0, t1=1.0, x_expr='(w-text_w)/2'):
    """Snappy kinetic pop-in typography: punches down from 1.28x -> 1.00x in 0.13s, clears cleanly!"""
    sz_expr = f"{size}*(1.28-0.28*min(1,max(0,(t-{t0})/0.13)))"
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+0.04}),(t-{t0})/0.04,if(lt(t,{t1-0.08}),1,if(lt(t,{t1}),({t1}-t)/0.08,0))))"
    return (
        f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize='{sz_expr}':"
        f"fontcolor={color}:alpha='{alpha}':x={x_expr}:y={y_expr}:"
        f"borderw=4:bordercolor=black@0.42:shadowcolor=black@0.82:shadowx=0:shadowy=6"
    )

def clean_cap(font, text, size, y_expr, t0=0.0, t1=1.0, color='white'):
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0+0.05}),(t-{t0})/0.05,if(lt(t,{t1-0.06}),1,if(lt(t,{t1}),({t1}-t)/0.06,0))))"
    return (
        f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize={size}:"
        f"fontcolor={color}:alpha='{alpha}':x=(w-text_w)/2:y={y_expr}:"
        f"borderw=3:bordercolor=black@0.40:shadowcolor=black@0.85:shadowx=0:shadowy=5"
    )

# Exact 128 BPM grid mapped to integer frames at 30fps (total = 447 frames = 14.900s!)
SHOTS = [
    # === EXPLOSIVE 00:00 MICRO-MONTAGE HOOK (0.00 - 2.80s) ===
    {
        'id': 's01_hook_axe', 'file': '/tmp/clips/IMG_5093.mp4',
        'ss': 12.18, 'frames': 14, 'speed': 1.35,  # 0.467s (0.00 -> 0.47s)
        'zoom': (1.16, 1.03, 0.48, 0.48), 'flash_in': 0.16,
        'audio_gain': 1.35, 'audio_mode': 'fx', 'top_scrim': True, 'bot_scrim': True,
        'overlays': [
            pop_text(ANTON, "SINGAPORE", 132, "240", "#FFFFFF", 0.00, 0.47),
        ],
    },
    {
        'id': 's02_hook_mario', 'file': '/tmp/clips/IMG_5086.mp4',
        'ss': 1.92, 'frames': 14, 'speed': 1.0,  # 0.467s (0.47 -> 0.93s)
        'zoom': (1.03, 1.15, 0.45, 0.52), 'flash_in': 0.24,
        'audio_gain': 0.20, 'audio_mode': 'ambient', 'bot_scrim': True,
        'overlays': [
            pop_text(ANTON, "DAY ONE", 136, "(h-text_h)/2-40", "#FFB057", 0.00, 0.47),
        ],
    },
    {
        'id': 's03_hook_face', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 6.22, 'frames': 14, 'speed': 1.0,  # 0.467s (0.93 -> 1.40s)
        'zoom': (1.28, 1.38, 0.50, 0.52), 'flash_in': 0.22,
        'audio_gain': 0.15, 'audio_mode': 'ambient',
        'overlays': [],  # Crisp smiling face hook!
    },
    {
        'id': 's04_hook_cockpit', 'file': '/tmp/clips/IMG_5088.mp4',
        'ss': 76.00, 'frames': 42, 'speed': 1.0,  # 1.400s (1.40 -> 2.80s) -> "Oh, it's automatic."
        'zoom': (1.02, 1.10, 0.54, 0.44), 'top_scrim': True, 'bot_scrim': True,
        'audio_gain': 1.85, 'audio_mode': 'speech',
        'overlays': [
            pop_text(BEBAS, "NO HANDS?!", 118, "210", "#FFB057", 0.06, 1.38),
            clean_cap(BEBAS, "\u201cOH, IT\u2019S AUTOMATIC.\u201d", 62, "h-360", 0.04, 1.36),
        ],
    },
    # === DROP #1: HIGH-TECH & EXPLORATION (2.80 - 6.53s) ===
    {
        'id': 's05_robot', 'file': '/tmp/clips/IMG_5077.mp4',
        'ss': 0.52, 'frames': 28, 'speed': 1.0,  # 0.933s (2.80 -> 3.73s)
        'zoom': (1.14, 1.02, 0.54, 0.46), 'flash_in': 0.30,  # Drop recoil punch!
        'audio_gain': 0.22, 'audio_mode': 'ambient', 'bot_scrim': True,
        'overlays': [
            pop_text(ANTON, "FUTURE CITY", 104, "h-420", "#FFFFFF", 0.02, 0.92),
        ],
    },
    {
        'id': 's06_mrt', 'file': '/tmp/clips/IMG_5084.mp4',
        'ss': 1.55, 'frames': 28, 'speed': 1.0,  # 0.933s (3.73 -> 4.67s)
        'zoom': (1.02, 1.12, 0.48, 0.55), 'top_scrim': True,
        'audio_gain': 0.22, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(ANTON, "NEXT LEVEL", 108, "215", "#FFB057", 0.02, 0.92),
        ],
    },
    {
        'id': 's07_bridge_ramp', 'file': '/tmp/clips/IMG_5079.mp4',
        'ss': 13.55, 'frames': 28, 'speed': 2.0,  # SPEED RAMP 2.0x! (4.67 -> 5.60s)
        'zoom': (1.03, 1.13, 0.50, 0.46), 'stabilize': True, 'bot_scrim': True,
        'audio_gain': 0.14, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(ANTON, "EXPLORE", 118, "h-420", "#FFFFFF", 0.02, 0.92),
        ],
    },
    {
        'id': 's08_city', 'file': '/tmp/clips/IMG_5074.mp4',
        'ss': 2.10, 'frames': 28, 'speed': 1.25,  # 0.933s (5.60 -> 6.53s)
        'zoom': (1.12, 1.02, 0.52, 0.48), 'stabilize': True, 'bot_scrim': True,
        'audio_gain': 0.14, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(ANTON, "ZERO STOP", 110, "h-420", "#FFB057", 0.02, 0.92),
        ],
    },
    # === PAYOFF & ACTION CLIMAX (6.53 - 8.90s) ===
    {
        'id': 's09_no_hands', 'file': '/tmp/clips/IMG_5088.mp4',
        'ss': 77.48, 'frames': 42, 'speed': 1.0,  # 1.400s (6.53 -> 7.93s) -> "He didn't touch anything."
        'zoom': (1.10, 1.20, 0.60, 0.40), 'top_scrim': True, 'bot_scrim': True,
        'audio_gain': 1.80, 'audio_mode': 'speech',
        'overlays': [
            pop_text(ANTON, "ZERO HANDS.", 102, "205", "#FFFFFF", 0.04, 1.36),
            clean_cap(BEBAS, "\u201cHE DIDN\u2019T TOUCH ANYTHING.\u201d", 56, "h-360", 0.04, 1.36),
        ],
    },
    {
        'id': 's10_axe_climax', 'file': '/tmp/clips/IMG_5093.mp4',
        'ss': 11.78, 'frames': 29, 'speed': 1.15,  # 0.967s (7.93 -> 8.90s) -> real thud lands ~8.68s!
        'zoom': (1.02, 1.14, 0.46, 0.50), 'bot_scrim': True,
        'audio_gain': 1.90, 'audio_mode': 'fx',
        'overlays': [
            pop_text(ANTON, "LOCK IN", 122, "h-410", "#FFB057", 0.04, 0.90),
        ],
    },
    # === DROP #2: 13TH WORLD ZOROASTRIAN CONGRESS SPOTLIGHT (8.90 - 14.90s) ===
    {
        'id': 's11_wzc_cover', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 0.35, 'frames': 28, 'speed': 1.0,  # 0.933s (8.90 -> 9.83s)
        'zoom': (1.14, 1.03, 0.50, 0.48), 'flash_in': 0.32,  # Euphoric drop flash!
        'audio_gain': 0.20, 'audio_mode': 'ambient', 'top_scrim': True,
        'overlays': [
            pop_text(ANTON, "13TH WZC", 124, "195", "#FFFFFF", 0.02, 0.92),
        ],
    },
    {
        'id': 's12_wzc_room', 'file': '/tmp/clips/IMG_5095.mp4',
        'ss': 4.95, 'frames': 28, 'speed': 1.0,  # 0.933s (9.83 -> 10.77s)
        'zoom': (1.02, 1.08, 0.50, 0.44), 'top_scrim': True,
        'audio_gain': 0.22, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(BEBAS, "SINGAPORE 2026", 94, "205", "#FFB057", 0.02, 0.92),
        ],
    },
    {
        'id': 's13_portrait', 'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 5.40, 'frames': 61, 'speed': 1.0,  # 2.033s (10.77 -> 12.80s) -> "The booklet. Let's go."
        'zoom': (1.06, 1.18, 0.50, 0.62), 'bot_scrim': True,
        'audio_gain': 2.35, 'audio_mode': 'speech',
        'overlays': [
            pop_text(ANTON, "LET\u2019S GO.", 108, "h-410", "#FFFFFF", 0.85, 1.98),
            clean_cap(BEBAS, "\u201cTHE BOOKLET. LET\u2019S GO.\u201d", 54, "h-280", 0.14, 1.96),
        ],
    },
    {
        'id': 's14_mixer', 'file': '/tmp/clips/IMG_5098.mp4',
        'ss': 4.42, 'frames': 28, 'speed': 1.0,  # 0.933s (12.80 -> 13.73s)
        'zoom': (1.02, 1.11, 0.52, 0.45), 'flash_in': 0.20, 'top_scrim': True,
        'audio_gain': 0.30, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(ANTON, "ROAR 2026", 112, "205", "#FFB057", 0.02, 0.92),
        ],
    },
    {
        'id': 's15_outro', 'file': '/tmp/clips/IMG_5097.mp4',
        'ss': 0.40, 'frames': 35, 'speed': 1.0,  # 1.167s (13.73 -> 14.90s!)
        'zoom': (1.12, 1.02, 0.50, 0.42), 'top_scrim': True, 'bot_scrim': True, 'fade_out': 0.36,
        'audio_gain': 0.16, 'audio_mode': 'ambient',
        'overlays': [
            pop_text(ANTON, "DAY 1.", 144, "235", "#FFFFFF", 0.04, 1.14),
            f"drawtext=fontfile='{BEBAS}':text='{esc('13TH WORLD ZOROASTRIAN CONGRESS  ·  SINGAPORE')}':fontsize=42:fontcolor=#FFB057:alpha='if(lt(t,0.10),0,if(lt(t,0.18),(t-0.10)/0.08,1))':x=(w-text_w)/2:y=415:borderw=4:bordercolor=black@0.75:shadowcolor=black@0.90:shadowx=0:shadowy=4",
            clean_cap(BEBAS, "FOOTAGE: ZAAL PANTHAKI  \u00b7  EDIT & AUDIO: AI AGENT", 32, "h-175", 0.14, 1.14, "white@0.90"),
        ],
    },
]

total_frames = sum(s['frames'] for s in SHOTS)
print(f"Total shots: {len(SHOTS)} | Total frames: {total_frames} | Exact duration: {total_frames/30:.3f}s")

seg_paths = []
clip_timeline = []
cur_t = 0.0

for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    src_dur = dur * s['speed']
    out_v = f"{SEG_DIR}/{idx:02d}_{s['id']}.mp4"
    seg_paths.append(out_v)
    z0, z1, ax, ay = s['zoom']
    W_SUP, H_SUP = 1320, 2346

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
    # Subtle viral white impact flash on drop / shutter frames (2 frames, crisp decay!)
    if s.get('flash_in'):
        fi = s['flash_in']
        post_parts.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@{fi:.2f}:t=fill:enable='lt(n,2)'")
    post_parts.extend(s['overlays'])
    if s.get('fade_out'):
        fo = s['fade_out']
        post_parts.append(f"fade=t=out:st={max(0, dur-fo):.3f}:d={fo:.3f}")
    post_parts.append("format=yuv420p")

    inputs = ['-ss', f"{s['ss']:.3f}", '-t', f"{src_dur + 0.15:.3f}", '-i', s['file']]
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
        print(f"ERR {s['id']}:\n{r.stderr[-1500:]}")
        raise SystemExit(1)

    clip_timeline.append((idx, s, cur_t, dur, src_dur))
    print(f"  [{idx+1:02d}/{len(SHOTS)}] {s['id']:16s} | {os.path.basename(s['file'])} {s['ss']:5.2f}s ({s['speed']}x) -> out {cur_t:5.2f}-{cur_t+dur:5.2f}s ({s['frames']}f)")
    cur_t += dur

# Concatenate all 15 razor-sharp beat-locked shots
list_txt = f"{SEG_DIR}/concat.txt"
with open(list_txt, 'w') as f:
    for p in seg_paths:
        f.write(f"file '{p}'\n")
video_master = '/tmp/video_master_v4.mp4'
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', list_txt, '-c', 'copy', video_master],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# ================= PRECISION AUDIO MIX (128 BPM Mastered House + Clear Real Speech!) =================
SR = 48000
N = int(round((total_frames / 30.0) * SR))

def read_wav(path):
    with wave.open(path, 'rb') as wf:
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f'<{len(raw)//2}h', raw)
    return [v / 32768.0 for v in vals[0::2]], [v / 32768.0 for v in vals[1::2]]

mix_l = [0.0] * N
mix_r = [0.0] * N

def extract_and_place(src_mp4, ss, dur, out_start, mode='ambient', gain=1.0, speed=1.0):
    wpath = f"{SEG_DIR}/aud_{int(out_start*1000)}.wav"
    if mode == 'speech':
        af = (f"highpass=f=100,lowpass=f=8800,"
              f"afftdn=nf=-22,"
              f"equalizer=f=2400:t=q:w=1.1:g=2.0,"
              f"acompressor=threshold=-21dB:ratio=3.2:attack=6:release=110,"
              f"volume={gain},afade=t=in:st=0:d=0.018,afade=t=out:st={max(0,dur-0.035):.3f}:d=0.035")
    elif mode == 'fx':
        af = f"highpass=f=55,lowpass=f=5200,acompressor=threshold=-16dB:ratio=2.4:attack=4:release=85,volume={gain},afade=t=in:st=0:d=0.015,afade=t=out:st={max(0,dur-0.04):.3f}:d=0.04"
    else:
        af = f"highpass=f=140,lowpass=f=5600,volume={gain},afade=t=in:st=0:d=0.03,afade=t=out:st={max(0,dur-0.04):.3f}:d=0.04"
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

for idx, s, out_s, dur, _ in clip_timeline:
    ss_a = s['ss']
    dur_a = dur
    if s['id'] == 's04_hook_cockpit':
        dur_a = 1.55  # 76.00 -> 77.55s: lets final '-ic' of "automatic." ring cleanly into the cut!
    elif s['id'] == 's09_no_hands':
        ss_a = 77.55  # Exact 50ms energy trough before "He didn't touch anything."
        dur_a = 1.40
    extract_and_place(s['file'], ss_a, dur_a, out_s, mode=s['audio_mode'], gain=s['audio_gain'], speed=s['speed'])

# Balanced woody real axe thud hits at 0.02s (hook!) and 8.66s (climax!) without harsh transient peaks
extract_and_place('/tmp/clips/IMG_5093.mp4', 12.66, 0.34, 0.02, mode='fx', gain=0.58)
extract_and_place('/tmp/clips/IMG_5093.mp4', 12.66, 0.44, 8.66, mode='fx', gain=0.72)

# Mix mastered 128 BPM Deep House / Future-Bass soundtrack with studio ducking + dynamic low-pass carving!
# Also bridge the 7.42-8.46s breakdown gently so energy stays continuous into the axe climax.
ml, mr = read_wav('/tmp/house_v4_master.wav')

def speech_amt(t):
    """Returns 0.0 during music-only sections, 1.0 during Zaal's 3 spoken phrases."""
    def ramp(x):
        x = max(0.0, min(1.0, x))
        return 0.5 * (1.0 - math.cos(math.pi * x))
    m = 0.0
    for a, b in [(1.34, 2.76), (6.46, 7.88), (10.70, 12.74)]:
        if a - 0.14 <= t < a:
            m = max(m, ramp((t - (a - 0.14)) / 0.14))
        elif a <= t < b:
            m = max(m, 1.0)
        elif b <= t < b + 0.18:
            m = max(m, 1.0 - ramp((t - b) / 0.18))
    return m

def bridge_boost(t):
    """Smoothly lifts the 7.45-8.45s breakdown dip in the house track so there is no abrupt cliff."""
    def ramp(x):
        x = max(0.0, min(1.0, x))
        return 0.5 * (1.0 - math.cos(math.pi * x))
    if 7.35 <= t < 7.60:
        return 1.0 + 1.45 * ramp((t - 7.35) / 0.25)
    elif 7.60 <= t < 8.32:
        return 2.45
    elif 8.32 <= t < 8.58:
        return 2.45 - 1.45 * ramp((t - 8.32) / 0.26)
    return 1.0

# 1-pole dynamic low-pass filter on the music bed: wide open during drops, warm ~1450Hz under dialogue!
lp_l = 0.0; lp_r = 0.0
for i in range(min(len(ml), N)):
    t = i / SR
    sm = speech_amt(t)
    # Duck from 0.90 down to 0.25 (~-11.1 dB) so voice wins cleanly while keeping groove warm & unbroken
    dg = (0.90 - (0.90 - 0.25) * sm) * bridge_boost(t)
    fc = 9500.0 - (9500.0 - 1450.0) * sm
    alpha = min(1.0, (2.0 * math.pi * fc / SR) / (1.0 + 2.0 * math.pi * fc / SR))
    xl = ml[i] * dg
    xr = mr[i] * dg
    lp_l += alpha * (xl - lp_l)
    lp_r += alpha * (xr - lp_r)
    mix_l[i] += lp_l
    mix_r[i] += lp_r

peak = max(max(abs(x) for x in mix_l), max(abs(x) for x in mix_r), 1e-6)
norm = min(1.0, 0.88 / peak)
raw_wav = '/tmp/mix_v4_raw.wav'
with wave.open(raw_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    buf = bytearray()
    for i in range(N):
        buf += struct.pack('<hh', int(max(-1, min(1, mix_l[i] * norm)) * 32767),
                                  int(max(-1, min(1, mix_r[i] * norm)) * 32767))
    wf.writeframes(buf)

final_wav = '/tmp/final_audio_v4.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw_wav,
    '-af', 'equalizer=f=3600:t=q:w=1.2:g=-3.0,equalizer=f=7200:t=q:w=1.0:g=-4.0,lowpass=f=10800,loudnorm=I=-14.2:TP=-1.8:LRA=8',
    '-ar', str(SR), '-ac', '2', final_wav
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

subprocess.run([
    'ffmpeg', '-y', '-i', video_master, '-i', final_wav,
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
    '-shortest', '-movflags', '+faststart',
    OUT_MP4
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Crisp cover poster from frame 0.14s (explosive axe hook + bold SINGAPORE kinetic title!)
subprocess.run(['ffmpeg', '-y', '-ss', '0.14', '-i', OUT_MP4, '-frames:v', '1', '-q:v', '2', 'public/poster.jpg'],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Save updated EDL manifest
edl_shots = []
for idx, s, out_s, dur, src_dur in clip_timeline:
    edl_shots.append({
        'index': idx + 1,
        'id': s['id'],
        'sourceFile': os.path.basename(s['file']),
        'srcStart': round(s['ss'], 2),
        'srcEnd': round(s['ss'] + src_dur, 2),
        'outStart': round(out_s, 2),
        'outEnd': round(out_s + dur, 2),
        'frames': s['frames'],
        'speed': s['speed'],
        'audioMode': s['audio_mode'],
    })

with open('public/edl_manifest.json', 'w') as f:
    json.dump({
        'title': 'Singapore · Day One',
        'subtitle': 'High-Retention Viral Cut — 128 BPM Deep House / Hybrid Electronic · 13th WZC',
        'durationSeconds': round(total_frames / 30.0, 2),
        'resolution': '1080x1920',
        'fps': 30,
        'frames': total_frames,
        'bountyUrl': 'https://poidh.xyz/base/bounty/1640',
        'folderUrl': 'https://drive.google.com/drive/folders/1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un',
        'music': {
            'title': 'Singapore Overdrive (128 BPM Deep House / Hybrid Electronic)',
            'artist': 'Original Procedural Production (Python DSP)',
            'source': '7-voice sidechain supersaws, saturated Reese/808 sub, stereo claps, SVF risers & camera shutters (48kHz stereo, zero samples)',
            'licence': 'Original work — 100% cleared for commercial & social use (CC0)',
        },
        'shots': edl_shots,
    }, f, indent=2)

print(f"\nVIRAL V4 COMPLETE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
