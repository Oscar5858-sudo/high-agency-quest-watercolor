"""
FINAL MASTER AUDIO MIX — "ROAR" (POIDH Bounty #1640)
Real studio-recorded orchestral soundtrack ("Heroic Age" by Kevin MacLeod, incompetech.com, CC-BY 4.0)
paired with separate original camera stems (Zaal's real voice + natural environmental sounds).
  - Visuals: EXACT untouched approved video master (/tmp/video_master_final.mp4, 1080x1920, 30 fps, 447f).
  - Music: 49.00s - 63.90s of "Heroic Age" (14.900s exact downbeat match, continuous frame 1 -> final frame!).
  - Ducking: Smooth -7.0 dB cosine S-curve + -4.0 dB @ 1.9 kHz vocal-pocket EQ underneath Zaal's voice.
             Music NEVER stops, mutes, pauses, or cuts out!
  - Dialogue: Natural, clean, unaltered Zaal voice (IMG_5068 & IMG_5096 ONLY; zero IMG_5088).
  - Mastering: Two-pass linear loudnorm (-14.0 LUFS / -1.6 dBTP) + safety limiter (level=disabled).
"""
import json, math, os, re, struct, subprocess, wave

SR = 48000
TOTAL_FRAMES = 447
DUR = TOTAL_FRAMES / 30.0
N = int(round(DUR * SR))
WORK = '/tmp/heroic_stems'
os.makedirs(WORK, exist_ok=True)

VIDEO_IN = '/tmp/video_master_final.mp4'
MUSIC_MP3 = '/tmp/test_c2.mp3'  # Kevin MacLeod - "Heroic Age" (320 kbps, CC-BY 4.0)
MUSIC_SS = 49.00  # Massive orchestral downbeat right at 0.00s!
OUT_MP4 = 'public/singapore_day1_final.mp4'


def read_wav(path):
    with wave.open(path, 'rb') as wf:
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f'<{len(raw)//2}h', raw)
    return [v / 32768.0 for v in vals[0::2]], [v / 32768.0 for v in vals[1::2]]


def write_wav(path, l, r):
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        buf = bytearray()
        for xl, xr in zip(l, r):
            buf += struct.pack(
                '<hh',
                int(max(-1.0, min(1.0, xl)) * 32767),
                int(max(-1.0, min(1.0, xr)) * 32767),
            )
        wf.writeframes(buf)


def rms_db(s):
    if not s:
        return -99.0
    return 20.0 * math.log10(max(math.sqrt(sum(x * x for x in s) / len(s)), 1e-9))


def biquad_peak(l, r, freq, q, gain_db):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cosw = math.cos(w0)
    b0 = 1.0 + alpha * A; b1 = -2.0 * cosw; b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A; a1 = -2.0 * cosw; a2 = 1.0 - alpha / A
    b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0

    def run(x):
        y = [0.0] * len(x)
        x1 = x2 = y1 = y2 = 0.0
        for i, xn in enumerate(x):
            yn = b0 * xn + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            y[i] = yn; x2 = x1; x1 = xn; y2 = y1; y1 = yn
        return y

    return run(l), run(r)


def duck_env(t):
    """Smooth cosine S-curve ducking: 0 = full music, 1 = smooth vocal-pocket duck."""
    def s_curve(u):
        u = max(0.0, min(1.0, u))
        return 0.5 * (1.0 - math.cos(math.pi * u))

    windows = [
        (1.22, 3.12, 0.20, 0.34),   # Zaal #1 (IMG_5068): "We got a youth mixer tonight."
        (9.24, 11.24, 0.22, 0.36),  # Zaal #2 (IMG_5096): "The booklet. Let's go."
    ]
    m = 0.0
    for a, b, atk, rel in windows:
        if a - atk <= t < a:
            m = max(m, s_curve((t - (a - atk)) / atk))
        elif a <= t < b:
            m = max(m, 1.0)
        elif b <= t < b + rel:
            m = max(m, 1.0 - s_curve((t - b) / rel))
    return m


# 1) Prepare clean real orchestral music stem ("Heroic Age" 49.00s - 63.90s = 14.900s!)
print("1) Extracting real studio orchestral soundtrack (Heroic Age, 49.00s-63.90s)...")
music_wav = f'{WORK}/heroic_clean.wav'
subprocess.run(
    ['ffmpeg', '-y', '-ss', f'{MUSIC_SS:.3f}', '-t', f'{DUR:.4f}', '-i', MUSIC_MP3,
     '-vn', '-ac', '2', '-ar', str(SR),
     '-af', f'highpass=f=32,afade=t=in:st=0:d=0.04,afade=t=out:st={DUR-0.95:.3f}:d=0.95',
     music_wav],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)
m_raw_l, m_raw_r = read_wav(music_wav)
m_raw_l = (m_raw_l + [0.0] * N)[:N]
m_raw_r = (m_raw_r + [0.0] * N)[:N]

# Gentle vocal-pocket EQ copy (carves ONLY -4.6 dB around 1.9 kHz during speech; full bass & sparkle remain!)
m_pkt_l, m_pkt_r = biquad_peak(m_raw_l, m_raw_r, freq=1900.0, q=0.9, gain_db=-4.6)

m_l = [0.0] * N
m_r = [0.0] * N
for i in range(N):
    t = i / SR
    env = duck_env(t)
    # Match BOTH spoken windows to ~-25.8 dB music bed (+6.5 to +7.5 dB D/M ratio!):
    # Window #1 (1.22-3.12s): smooth -7.0 dB duck (gain 0.45)
    # Window #2 (9.24-11.24s): smooth -10.2 dB duck (gain 0.31) because Heroic Age's climax sits hotter here!
    target_duck = 0.45 if t < 6.0 else 0.31
    # Boost opening orchestral hit (0.00-1.00s) +2.5 dB and keep 1.24-3.14s warm & continuous
    open_lift = 1.0 + 0.33 * max(0.0, 1.0 - t / 1.15)
    floor_lift = 1.0 + 0.34 * (1.0 - max(0.0, min(1.0, abs(t - 2.10) / 1.25)))
    gain = (1.00 - (1.00 - target_duck) * env) * open_lift * floor_lift
    m_l[i] = ((1.0 - env) * m_raw_l[i] + env * m_pkt_l[i]) * gain
    m_r[i] = ((1.0 - env) * m_raw_r[i] + env * m_pkt_r[i]) * gain

# 2) Load clean unaltered Zaal voice stem (extracted straight from raw IMG_5068 & IMG_5096!)
print("2) Loading authentic unaltered Zaal voice stem + original location sounds...")
v_l, v_r = read_wav('/tmp/final_stems/stem_voice.wav')
v_l = (v_l + [0.0] * N)[:N]
v_r = (v_r + [0.0] * N)[:N]

# 3) Build natural original location ambience & live axe impact (ZERO IMG_5088!)
a_l = [0.0] * N
a_r = [0.0] * N

def place_env(src_mp4, ss, dur, out_s, gain, mode='ambient', speed=1.0):
    wpath = f'{WORK}/env_{os.path.basename(src_mp4)}_{int(out_s*1000)}.wav'
    if mode == 'fx':
        af = (
            f"highpass=f=60,lowpass=f=6800,"
            f"acompressor=threshold=-16dB:ratio=2.2:attack=5:release=90,"
            f"volume={gain},afade=t=in:st=0:d=0.025,afade=t=out:st={max(0, dur-0.09):.3f}:d=0.09"
        )
    else:
        af = (
            f"highpass=f=120,lowpass=f=5600,"
            f"volume={gain},afade=t=in:st=0:d=0.14,afade=t=out:st={max(0, dur-0.18):.3f}:d=0.18"
        )
    if speed != 1.0:
        af = f"atempo={min(2.0, max(0.5, speed)):.3f}," + af
    subprocess.run(
        ['ffmpeg', '-y', '-ss', f'{ss:.3f}', '-t', f'{dur * speed:.4f}', '-i', src_mp4,
         '-vn', '-ac', '2', '-ar', str(SR), '-af', af, wpath],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    bl, br = read_wav(wpath)
    j0 = max(0, int(out_s * SR))
    for i in range(min(len(bl), N - j0)):
        a_l[j0 + i] += bl[i]
        a_r[j0 + i] += br[i]

place_env('/tmp/clips/IMG_5096.mp4',  0.35, 1.50,  0.00, 0.24, 'ambient', 1.0)
place_env('/tmp/clips/IMG_5076.mp4', 12.15, 1.13,  2.80, 0.20, 'ambient', 1.0)
place_env('/tmp/clips/IMG_5093.mp4', 11.82, 1.00,  3.67, 0.85, 'fx',      1.15)  # authentic axe throw
place_env('/tmp/clips/IMG_5093.mp4', 12.66, 0.38,  4.42, 0.58, 'fx',      1.0)   # authentic wood thud
place_env('/tmp/clips/IMG_5079.mp4', 13.50, 1.20,  4.40, 0.14, 'ambient', 1.50)
place_env('/tmp/clips/IMG_5095.mp4',  0.50, 2.60,  5.33, 0.14, 'ambient', 1.0)   # subtle Congress hall warmth
place_env('/tmp/clips/IMG_5096.mp4',  2.75, 1.80,  7.67, 0.12, 'ambient', 1.0)
place_env('/tmp/clips/IMG_5098.mp4',  3.35, 1.87, 11.20, 0.34, 'ambient', 1.0)   # real Youth Mixer crowd warmth
place_env('/tmp/clips/IMG_5097.mp4',  0.40, 2.10, 12.80, 0.18, 'ambient', 1.0)

# Print exact D/M ratios & continuous music check!
def win_db(l, r, a, b):
    return rms_db([0.5 * (l[i] + r[i]) for i in range(int(a * SR), min(N, int(b * SR)))])

for lbl, a, b in [("Zaal #1 (1.30-2.95s)", 1.30, 2.95), ("Zaal #2 (9.35-11.10s)", 9.35, 11.10)]:
    vd = win_db(v_l, v_r, a, b)
    md = win_db(m_l, m_r, a, b)
    print(f"  {lbl}: VOICE={vd:5.1f} dB | DUCKED MUSIC={md:5.1f} dB | D/M RATIO={vd-md:+4.1f} dB")
print(f"  Music outside speech: 0.00-1.00s={win_db(m_l,m_r,0.0,1.0):.1f} dB | 3.50-9.00s={win_db(m_l,m_r,3.5,9.0):.1f} dB | 11.50-14.00s={win_db(m_l,m_r,11.5,14.0):.1f} dB")

# 4) Sum separate stems gently (pre-master headroom)
sum_l = [v_l[i] * 0.96 + m_l[i] * 0.95 + a_l[i] * 0.85 for i in range(N)]
sum_r = [v_r[i] * 0.96 + m_r[i] * 0.95 + a_r[i] * 0.85 for i in range(N)]
peak = max(max(abs(x) for x in sum_l), max(abs(x) for x in sum_r), 1e-6)
if peak > 0.90:
    sc = 0.90 / peak
    sum_l = [x * sc for x in sum_l]
    sum_r = [x * sc for x in sum_r]

pre_mix = f'{WORK}/pre_master_heroic.wav'
write_wav(pre_mix, sum_l, sum_r)

# 5) Two-pass linear loudnorm (-14.0 LUFS / -1.6 dBTP, level=disabled safety limiter -> zero clipping!)
print("3) Mastering with two-pass linear loudnorm (-14.0 LUFS / -1.6 dBTP)...")
p1 = subprocess.run(
    ['ffmpeg', '-y', '-i', pre_mix,
     '-af', 'loudnorm=I=-14.0:TP=-1.6:LRA=9:print_format=json',
     '-f', 'null', '-'],
    capture_output=True, text=True, check=True,
)
stats = json.loads(re.search(r'\{[\s\S]*\}', p1.stderr).group(0))
af_master = (
    f"loudnorm=I=-14.0:TP=-1.6:LRA=9:linear=true:"
    f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
    f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
    f"offset={stats['target_offset']},"
    f"alimiter=limit=0.83:attack=5:release=60:level=disabled"
)
final_wav = '/tmp/final_audio_heroic.wav'
subprocess.run(
    ['ffmpeg', '-y', '-i', pre_mix, '-af', af_master, '-ar', str(SR), '-ac', '2', final_wav],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)

# 6) Mux cleanly with EXACT untouched approved video master (/tmp/video_master_final.mp4)
subprocess.run(
    ['ffmpeg', '-y', '-i', VIDEO_IN, '-i', final_wav,
     '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
     '-shortest', '-movflags', '+faststart', OUT_MP4],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)
subprocess.run(
    ['ffmpeg', '-y', '-i', OUT_MP4, '-vn', '-ar', '44100', '-b:a', '128k', '/tmp/final_qa_heroic.mp3'],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)

sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"DONE! {OUT_MP4} ({sz:.2f} MB) | input_i={stats['input_i']} LUFS -> -14.0 LUFS / -1.6 dBTP")
