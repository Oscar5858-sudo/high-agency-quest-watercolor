"""
FINAL BROADCAST-GRADE SEPARATE-STEM AUDIO MIX — "ROAR" (POIDH Bounty #1640)
Returns to original raw camera source files and separate continuous ROAR music stem.
Key guarantees:
  1. Authentic, natural, non-robotic Zaal voice (IMG_5068 & IMG_5096 ONLY; zero IMG_5088).
  2. Music NEVER stops, mutes, pauses, or cuts during dialogue (smooth -6.0 dB duck + -4.8 dB @ 1.85 kHz pocket EQ).
  3. Natural environmental sounds preserved (real axe wood thud, Youth Mixer warmth, hall & city beds).
  4. Two-pass linear loudnorm (-14.0 LUFS / -1.2 dBTP) for zero pumping and zero clipping.
  5. Preserves approved pixel-perfect visual edit (/tmp/video_master_final.mp4, 1080x1920, 30 fps, 447 frames).
"""
import json, math, os, re, struct, subprocess, wave

SR = 48000
TOTAL_FRAMES = 447
DUR = TOTAL_FRAMES / 30.0
N = int(round(DUR * SR))
WORK = '/tmp/final_stems'
os.makedirs(WORK, exist_ok=True)

VIDEO_IN = '/tmp/video_master_final.mp4'
MUSIC_IN = '/tmp/trailer_continuous.wav'
OUT_MP4 = 'public/singapore_day1_final.mp4'


def read_wav(path):
    with wave.open(path, 'rb') as wf:
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f'<{len(raw)//2}h', raw)
    return [v / 32768.0 for v in vals[0::2]], [v / 32768.0 for v in vals[1::2]]


def write_wav(path, l, r):
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for xl, xr in zip(l, r):
            buf += struct.pack(
                '<hh',
                int(max(-1.0, min(1.0, xl)) * 32767),
                int(max(-1.0, min(1.0, xr)) * 32767),
            )
        wf.writeframes(buf)


def rms_db(samples):
    if not samples:
        return -99.0
    return 20.0 * math.log10(max(math.sqrt(sum(x * x for x in samples) / len(samples)), 1e-9))


def active_rms_db(l, r, thresh_db=-38.0):
    mono = [0.5 * (a + b) for a, b in zip(l, r)]
    step = int(SR * 0.05)
    active = []
    for i in range(0, len(mono), step):
        seg = mono[i:i + step]
        if seg and rms_db(seg) > thresh_db:
            active.extend(seg)
    return rms_db(active if active else mono)


def extract_clean_speech(src_mp4, ss, dur, target_active_db, fin, fout, out_wav):
    """Gentle, natural film-dialogue cleanup directly from raw camera clip."""
    af = (
        f"highpass=f=80,lowpass=f=11000,"
        f"afftdn=nf=-30:tn=1,"
        f"equalizer=f=260:t=q:w=1.2:g=-1.5,"
        f"equalizer=f=2800:t=q:w=1.0:g=1.8,"
        f"acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160,"
        f"afade=t=in:st=0:d={fin:.3f},afade=t=out:st={max(0, dur - fout):.3f}:d={fout:.3f}"
    )
    tmp = out_wav + '.pre.wav'
    subprocess.run(
        ['ffmpeg', '-y', '-ss', f'{ss:.3f}', '-t', f'{dur:.3f}', '-i', src_mp4,
         '-vn', '-ac', '2', '-ar', str(SR), '-af', af, tmp],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    sl, sr = read_wav(tmp)
    cur_db = active_rms_db(sl, sr, thresh_db=-44.0)
    gain = 10.0 ** ((target_active_db - cur_db) / 20.0)
    # Soft safety ceiling so natural consonants never clip
    peak = max(max(abs(x) for x in sl), max(abs(x) for x in sr), 1e-6)
    if peak * gain > 0.85:
        gain = 0.85 / peak
    sl = [x * gain for x in sl]
    sr = [x * gain for x in sr]
    write_wav(out_wav, sl, sr)
    print(f"  SPEECH {os.path.basename(src_mp4)} [{ss:.2f}-{ss+dur:.2f}s]: raw_act={cur_db:.1f}dB -> gain={gain:.2f}x -> out_act={active_rms_db(sl, sr, -40.0):.1f}dB | peak={20*math.log10(max(max(abs(x) for x in sl),max(abs(x) for x in sr),1e-6)):.1f}dB")
    return sl, sr


def extract_bed(src_mp4, ss, dur, gain, mode='ambient', speed=1.0, out_wav=''):
    if mode == 'fx':
        af = (
            f"highpass=f=60,lowpass=f=6000,"
            f"acompressor=threshold=-16dB:ratio=2.2:attack=5:release=90,"
            f"volume={gain},afade=t=in:st=0:d=0.025,afade=t=out:st={max(0, dur - 0.08):.3f}:d=0.08"
        )
    else:
        af = (
            f"highpass=f=120,lowpass=f=5200,"
            f"volume={gain},afade=t=in:st=0:d=0.14,afade=t=out:st={max(0, dur - 0.18):.3f}:d=0.18"
        )
    if speed != 1.0:
        af = f"atempo={min(2.0, max(0.5, speed)):.3f}," + af
    subprocess.run(
        ['ffmpeg', '-y', '-ss', f'{ss:.3f}', '-t', f'{dur * speed:.4f}', '-i', src_mp4,
         '-vn', '-ac', '2', '-ar', str(SR), '-af', af, out_wav],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    return read_wav(out_wav)


def biquad_peak(l, r, freq, q, gain_db):
    """Smooth RBJ peaking EQ filter for creating a warm voice pocket in the music stem."""
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cosw = math.cos(w0)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * cosw
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cosw
    a2 = 1.0 - alpha / A
    b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0

    def run_ch(x):
        y = [0.0] * len(x)
        x1 = x2 = y1 = y2 = 0.0
        for i, xn in enumerate(x):
            yn = b0 * xn + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            y[i] = yn
            x2 = x1; x1 = xn; y2 = y1; y1 = yn
        return y

    return run_ch(l), run_ch(r)


def duck_env(t):
    """Smooth cosine S-curve envelope: 0 = full music, 1 = speech-pocket ducked."""
    def s_curve(u):
        u = max(0.0, min(1.0, u))
        return 0.5 * (1.0 - math.cos(math.pi * u))

    # Aligned precisely to Zaal's two verified spoken windows
    windows = [
        (1.22, 3.12, 0.22, 0.32),   # IMG_5068: "Uh, we had a youth mixer tonight."
        (9.24, 11.24, 0.22, 0.34),  # IMG_5096: "The booklet. Let's go."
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


# 1) Build CLEAN VOICE STEM (separate track!)
print("1) Extracting clean authentic voice stems from raw source clips...")
v_l = [0.0] * N
v_r = [0.0] * N

# Zaal #1 — IMG_5068.mp4 [13.82-15.72s] placed at 1.24s (ends 3.14s, right before balcony glide settles)
s1_l, s1_r = extract_clean_speech(
    '/tmp/clips/IMG_5068.mp4', 13.82, 1.90,
    target_active_db=-14.6, fin=0.045, fout=0.120,
    out_wav=f'{WORK}/zaal_5068.wav',
)
i0 = int(1.24 * SR)
for i in range(min(len(s1_l), N - i0)):
    v_l[i0 + i] += s1_l[i]
    v_r[i0 + i] += s1_r[i]

# Zaal #2 — IMG_5096.mp4 [5.42-7.42s] placed at 9.26s (ends 11.26s, right on Page 37 portrait!)
s2_l, s2_r = extract_clean_speech(
    '/tmp/clips/IMG_5096.mp4', 5.42, 2.00,
    target_active_db=-15.0, fin=0.055, fout=0.140,
    out_wav=f'{WORK}/zaal_5096.wav',
)
i0 = int(9.26 * SR)
for i in range(min(len(s2_l), N - i0)):
    v_l[i0 + i] += s2_l[i]
    v_r[i0 + i] += s2_r[i]

# 2) Build NATURAL AMBIENCE & FX STEM (separate track!)
print("2) Extracting natural documentary ambience & live axe thud...")
a_l = [0.0] * N
a_r = [0.0] * N

beds = [
    ('/tmp/clips/IMG_5096.mp4', 0.35, 1.50, 0.00, 0.11, 'ambient', 1.0),
    ('/tmp/clips/IMG_5076.mp4', 12.15, 1.13, 2.80, 0.12, 'ambient', 1.0),
    ('/tmp/clips/IMG_5093.mp4', 11.82, 1.00, 3.67, 0.95, 'fx', 1.15),
    ('/tmp/clips/IMG_5093.mp4', 12.66, 0.38, 4.42, 0.65, 'fx', 1.0),  # crisp real wood thud accent
    ('/tmp/clips/IMG_5079.mp4', 13.50, 1.20, 4.40, 0.09, 'ambient', 1.50),
    ('/tmp/clips/IMG_5095.mp4', 0.50, 2.60, 5.33, 0.14, 'ambient', 1.0),
    ('/tmp/clips/IMG_5096.mp4', 2.75, 1.80, 7.67, 0.06, 'ambient', 1.0),
    ('/tmp/clips/IMG_5098.mp4', 3.35, 1.87, 11.20, 0.28, 'ambient', 1.0),  # real Youth Mixer warmth
    ('/tmp/clips/IMG_5097.mp4', 0.40, 2.10, 12.80, 0.12, 'ambient', 1.0),
]
for idx, (src, ss, dur, out_s, g, mode, spd) in enumerate(beds):
    bl, br = extract_bed(src, ss, dur, g, mode, spd, f'{WORK}/bed_{idx}.wav')
    j0 = int(out_s * SR)
    for i in range(min(len(bl), N - j0)):
        a_l[j0 + i] += bl[i]
        a_r[j0 + i] += br[i]

# 3) Load CONTINUOUS MUSIC STEM and apply smooth -6.0 dB duck + -4.8 dB @ 1.85 kHz vocal pocket
print("3) Applying smooth broadcast ducking (-6.0 dB + midrange vocal pocket EQ) to continuous ROAR score...")
m_raw_l, m_raw_r = read_wav(MUSIC_IN)
m_raw_l = (m_raw_l + [0.0] * N)[:N]
m_raw_r = (m_raw_r + [0.0] * N)[:N]
# Pre-compute pocket-carved copy so we smoothly crossfade EQ with zero filter zipper noise!
m_pkt_l, m_pkt_r = biquad_peak(m_raw_l, m_raw_r, freq=1850.0, q=0.85, gain_db=-4.8)

m_l = [0.0] * N
m_r = [0.0] * N
for i in range(N):
    env = duck_env(i / SR)
    # 1.00 (0 dB) full trailer power -> 0.50 (-6.0 dB) smooth continuous bed under Zaal!
    gain = 1.00 - 0.50 * env
    # Smooth blend from untouched full-range score to vocal-pocket EQ score
    m_l[i] = ((1.0 - env) * m_raw_l[i] + env * m_pkt_l[i]) * gain
    m_r[i] = ((1.0 - env) * m_raw_r[i] + env * m_pkt_r[i]) * gain

# Keep separate pre-master stems for verification
write_wav(f'{WORK}/stem_voice.wav', v_l, v_r)
write_wav(f'{WORK}/stem_music_ducked.wav', m_l, m_r)
write_wav(f'{WORK}/stem_ambience.wav', a_l, a_r)

# Print exact Dialogue-to-Music ratio during BOTH spoken sections!
def win_db(l, r, a, b):
    s = [0.5 * (l[i] + r[i]) for i in range(int(a * SR), min(N, int(b * SR)))]
    return rms_db(s)

for lbl, a, b in [("Zaal #1 (1.30-2.95s)", 1.30, 2.95), ("Zaal #2 (9.35-11.10s)", 9.35, 11.10)]:
    vd = win_db(v_l, v_r, a, b)
    md = win_db(m_l, m_r, a, b)
    ad = win_db(a_l, a_r, a, b)
    print(f"  {lbl}: VOICE={vd:5.1f} dB | DUCKED MUSIC={md:5.1f} dB | AMB={ad:5.1f} dB | D/M RATIO={vd-md:+4.1f} dB")

print(f"  Music outside speech: 0.00-1.00s={win_db(m_l,m_r,0.0,1.0):.1f} dB | 3.50-9.00s={win_db(m_l,m_r,3.5,9.0):.1f} dB | 11.50-14.20s={win_db(m_l,m_r,11.5,14.2):.1f} dB")

# 4) Sum separate stems gently (pre-master headroom)
sum_l = [0.0] * N
sum_r = [0.0] * N
for i in range(N):
    sum_l[i] = v_l[i] * 0.90 + m_l[i] * 0.88 + a_l[i] * 0.80
    sum_r[i] = v_r[i] * 0.90 + m_r[i] * 0.88 + a_r[i] * 0.80

peak = max(max(abs(x) for x in sum_l), max(abs(x) for x in sum_r), 1e-6)
if peak > 0.90:
    sc = 0.90 / peak
    sum_l = [x * sc for x in sum_l]
    sum_r = [x * sc for x in sum_r]

pre_mix = f'{WORK}/pre_master_sum.wav'
write_wav(pre_mix, sum_l, sum_r)

# 5) Two-pass linear loudnorm (-14.0 LUFS, -1.2 dBTP, ZERO dynamic pumping!)
print("4) Running two-pass linear broadcast loudnorm mastering...")
p1 = subprocess.run(
    ['ffmpeg', '-y', '-i', pre_mix,
     '-af', 'loudnorm=I=-14.0:TP=-1.2:LRA=9:print_format=json',
     '-f', 'null', '-'],
    capture_output=True, text=True, check=True,
)
m = re.search(r'\{[\s\S]*\}', p1.stderr)
stats = json.loads(m.group(0))
af_master = (
    f"loudnorm=I=-14.0:TP=-1.2:LRA=9:linear=true:"
    f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
    f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
    f"offset={stats['target_offset']},"
    f"alimiter=limit=0.89:attack=5:release=60"
)
final_wav = '/tmp/final_audio_master_v3.wav'
subprocess.run(
    ['ffmpeg', '-y', '-i', pre_mix, '-af', af_master, '-ar', str(SR), '-ac', '2', final_wav],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)

# 6) Mux cleanly with untouched approved visual master (/tmp/video_master_final.mp4)
subprocess.run(
    ['ffmpeg', '-y', '-i', VIDEO_IN, '-i', final_wav,
     '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR),
     '-shortest', '-movflags', '+faststart', OUT_MP4],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)

# Extract MP3 for independent critical-ear QA
subprocess.run(
    ['ffmpeg', '-y', '-i', OUT_MP4, '-vn', '-ar', '44100', '-b:a', '128k', '/tmp/final_qa_v3.mp3'],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)

sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"\nDONE! {OUT_MP4} ({sz:.2f} MB) | input_i={stats['input_i']} LUFS -> linear mastered -14.0 LUFS / -1.2 dBTP")
