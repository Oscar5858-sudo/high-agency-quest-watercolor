"""
Director's Cut Score v3: "Autopilot & Breath (Uplifting Edit)"
118 BPM · 14.900s · 48kHz Stereo · 100% original pure Python DSP (zero samples, CC0).
Continuous, modern, cinematic hybrid-orchestral & minimal-electronic score:
  - ZERO awkward silent gaps
  - Smooth energetic build from 0.00s to the axe thud impact at 8.15s
  - Radiant D-major bowed-string & felt-piano bloom from 8.44s to 14.90s
  - Subtle textured air-whooshes locked precisely to every cut and dissolve
"""
import math, random, struct, wave

SR = 48000
DUR = 14.90
N = int(SR * DUR)
L = [0.0] * N
R = [0.0] * N

def clamp(x):
    return -1.0 if x < -1.0 else (1.0 if x > 1.0 else x)

def add_note(start, dur, fn, gain=1.0, pan=0.0):
    i0 = max(0, int(start * SR))
    i1 = min(N, int((start + dur) * SR))
    gl = gain * math.sqrt(0.5 * (1.0 - pan))
    gr = gain * math.sqrt(0.5 * (1.0 + pan))
    for i in range(i0, i1):
        t = (i - i0) / SR
        s = fn(t, dur)
        L[i] += s * gl
        R[i] += s * gr

def one_pole_lp(buf, cutoff_hz):
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    y = 0.0
    for i in range(len(buf)):
        y += a * (buf[i] - y)
        buf[i] = y

def warm_strings(start, dur, freqs, gain=0.18, attack=0.55, release=0.90, detune=0.0028, cutoff=1200):
    tmp_l = [0.0] * int((dur + release + 0.1) * SR)
    tmp_r = [0.0] * len(tmp_l)
    n_len = len(tmp_l)
    for fi, f in enumerate(freqs):
        ph1 = random.uniform(0, 6.283)
        ph2 = random.uniform(0, 6.283)
        ph3 = random.uniform(0, 6.283)
        pan = -0.38 + 0.76 * (fi / max(1, len(freqs) - 1))
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        vr = 4.4 + 0.3 * fi
        for i in range(n_len):
            t = i / SR
            if t < attack:
                env = 0.5 * (1.0 - math.cos(math.pi * t / attack))
            elif t < dur:
                env = 1.0
            else:
                tr = (t - dur) / max(0.01, release)
                if tr >= 1.0:
                    break
                env = 0.5 * (1.0 + math.cos(math.pi * tr))
            vib = 1.0 + 0.0019 * math.sin(2.0 * math.pi * vr * t)
            f1 = f * (1.0 - detune) * vib
            f2 = f * (1.0 + detune) * vib
            s1 = 0.65 * math.sin(2*math.pi*f1*t + ph1) + 0.25 * math.sin(4*math.pi*f1*t + ph2) + 0.10 * math.sin(6*math.pi*f1*t + ph3)
            s2 = 0.65 * math.sin(2*math.pi*f2*t + ph2) + 0.25 * math.sin(4*math.pi*f2*t + ph3) + 0.10 * math.sin(6*math.pi*f2*t + ph1)
            val = (s1 + s2) * 0.5 * env * gain / len(freqs)
            tmp_l[i] += val * gl
            tmp_r[i] += val * gr
    one_pole_lp(tmp_l, cutoff)
    one_pole_lp(tmp_r, cutoff)
    i0 = max(0, int(start * SR))
    for i in range(min(n_len, N - i0)):
        L[i0 + i] += tmp_l[i]
        R[i0 + i] += tmp_r[i]

def felt_piano(start, dur, freq, gain=0.14, pan=0.0):
    def fn(t, d):
        atk = min(1.0, t / 0.011)
        env = atk * math.exp(-t * 1.38) * max(0.0, min(1.0, (d - t) / 0.16))
        return (0.76 * math.sin(2*math.pi*freq*t)
                + 0.19 * math.sin(4*math.pi*freq*t) * math.exp(-t * 2.5)
                + 0.05 * math.sin(6*math.pi*freq*t) * math.exp(-t * 4.5)) * env
    add_note(start, dur, fn, gain=gain, pan=pan)

def shimmer_arp(start, dur, freq, gain=0.08, pan=0.0):
    def fn(t, d):
        atk = min(1.0, t / 0.008)
        env = atk * math.exp(-t * 4.2) * max(0.0, min(1.0, (d - t) / 0.08))
        return (0.85 * math.sin(2*math.pi*freq*t) + 0.15 * math.sin(4*math.pi*freq*t)) * env
    add_note(start, dur, fn, gain=gain, pan=pan)

def kick(start, gain=0.22):
    def fn(t, d):
        env = min(1.0, t / 0.004) * math.exp(-t * 9.0)
        return math.sin(2*math.pi*(44.0*t + (82.0/26.0)*(1.0 - math.exp(-t*26.0)))) * env
    add_note(start, 0.36, fn, gain=gain, pan=0.0)

def brush_tick(start, gain=0.036, pan=0.16):
    rng = random.Random(int(start * 9973))
    def fn(t, d):
        env = min(1.0, t / 0.001) * math.exp(-t * 62.0)
        return (rng.uniform(-1, 1) * 0.62 + math.sin(2*math.pi*1750*t) * 0.38) * env
    add_note(start, 0.055, fn, gain=gain, pan=pan)

def bass_pluck(start, dur, freq, gain=0.16):
    def fn(t, d):
        atk = min(1.0, t / 0.007)
        env = atk * math.exp(-t * 4.6) * max(0.0, min(1.0, (d - t) / 0.05))
        return (0.80 * math.sin(2*math.pi*freq*t) + 0.20 * math.sin(4*math.pi*freq*t) * math.exp(-t * 9.0)) * env
    add_note(start, dur, fn, gain=gain, pan=0.0)

def whoosh(peak_time, half_dur=0.22, gain=0.085):
    start = max(0.0, peak_time - half_dur)
    dur = half_dur * 2.0
    rng = random.Random(int(peak_time * 1000))
    y = 0.0
    i0 = int(start * SR)
    i1 = min(N, int((start + dur) * SR))
    for i in range(i0, i1):
        t = (i - i0) / SR
        p = t / dur
        env = math.sin(math.pi * p) ** 2.1
        y = 0.87 * y + 0.13 * rng.uniform(-1, 1)
        L[i] += y * env * gain * 0.96
        R[i] += y * env * gain * 1.04

def boom(start, gain=0.38):
    def fn(t, d):
        env = min(1.0, t / 0.007) * math.exp(-t * 2.1)
        return math.sin(2*math.pi*(36.0*t + (52.0/7.5)*(1.0 - math.exp(-t*7.5)))) * env
    add_note(start, 1.5, fn, gain=gain, pan=0.0)

# Musical grid: 118 BPM
BEAT = 60.0 / 118.0  # 0.5085s

# === ACT I: CURIOSITY & MOTION (0.00 - 8.44s) — CONTINUOUS, NO GAPS ===
# Lush D minor 9 -> Bb maj7 -> G min9 -> A sus4 chord progression
warm_strings(0.00, 3.00, [73.42, 146.83, 220.00, 261.63, 329.63], gain=0.19, attack=0.28, release=0.65, cutoff=900)
warm_strings(2.75, 2.75, [58.27, 116.54, 174.61, 220.00, 293.66], gain=0.22, attack=0.35, release=0.60, cutoff=1150)
warm_strings(5.25, 2.00, [98.00, 146.83, 196.00, 233.08, 293.66], gain=0.23, attack=0.25, release=0.55, cutoff=1300)
warm_strings(7.00, 1.45, [55.00, 110.00, 164.81, 220.00, 293.66], gain=0.26, attack=0.25, release=0.45, cutoff=1450)

# Continuous 118 BPM rhythmic pulse from 0.05s straight to axe release!
k_idx = 0
t_b = 0.06
while t_b < 8.15:
    energy = 0.11 if t_b < 2.65 else (0.20 if t_b < 5.40 else 0.25)
    kick(t_b, gain=energy)
    if t_b + BEAT * 0.5 < 8.15:
        brush_tick(t_b + BEAT * 0.5, gain=0.022 if t_b < 2.65 else 0.042, pan=0.22 if k_idx % 2 == 0 else -0.22)
    # Warm driving bass notes on kinetic city act (2.80 - 7.10s)
    if 2.70 <= t_b < 7.80:
        bf = 73.42 if t_b < 4.55 else (58.27 if t_b < 6.32 else 98.00)
        bass_pluck(t_b, BEAT * 0.85, bf, gain=0.14)
    t_b += BEAT
    k_idx += 1

# Shimmering modern felt-piano / arpeggio motif building anticipation
arp_notes = [
    (0.08, 293.66, 0.065, -0.20),
    (1.10, 440.00, 0.060,  0.22),
    (2.12, 329.63, 0.072, -0.18),
    (2.80, 349.23, 0.095,  0.25),  # Robot match cut
    (3.24, 440.00, 0.075, -0.18),
    (3.68, 523.25, 0.098,  0.20),  # MRT arrows
    (4.12, 440.00, 0.080, -0.22),
    (4.56, 587.33, 0.105,  0.15),  # Sky-bridge reveal
    (5.00, 440.00, 0.082, -0.18),
    (5.44, 523.25, 0.105,  0.22),  # Neon crossroads
    (5.88, 659.25, 0.090, -0.20),
    (6.32, 587.33, 0.105,  0.18),  # Giant Mario twist
    (6.76, 440.00, 0.085, -0.15),
    (7.04, 523.25, 0.100,  0.18),  # Axe windup!
    (7.48, 587.33, 0.115, -0.18),
]
for t, f, g, p in arp_notes:
    shimmer_arp(t, 0.90, f, gain=g, pan=p)

# Soft cinematic transition whooshes synced to cuts
for pt, hd, g in [
    (2.80, 0.18, 0.075),
    (3.68, 0.15, 0.060),
    (4.56, 0.19, 0.080),
    (5.44, 0.16, 0.068),
    (6.32, 0.18, 0.085),
    (7.04, 0.20, 0.090),
    (8.02, 0.28, 0.125),  # Riser into axe thud
]:
    whoosh(pt, hd, g)

# Impact boom right on the REAL AXE THUD (~8.22s on final timeline!)
boom(8.22, gain=0.36)

# === ACT II: RADIANT HUMAN FINALE — D MAJOR BLOOM (8.35 - 14.90s) ===
warm_strings(8.30, 3.05, [73.42, 146.83, 185.00, 220.00, 277.18, 329.63], gain=0.25, attack=0.55, release=1.05, cutoff=1400)
warm_strings(11.15, 3.05, [98.00, 146.83, 185.00, 220.00, 293.66, 369.99], gain=0.27, attack=0.50, release=0.95, cutoff=1600)

# Warm uplifting felt-piano melody (emotional resolution over booklet, mixer & river dusk)
for t, f, g, p, d in [
    (8.46,  369.99, 0.125, -0.20, 1.80),  # F#4 — WZC Booklet cover
    (9.46,  440.00, 0.110,  0.18, 1.50),  # A4  — Congress room
    (10.30, 329.63, 0.105, -0.15, 1.40),  # E4  — Zaal portrait lead-in
    (11.05, 587.33, 0.100,  0.15, 1.60),  # D5  — "The booklet. Let's go." (gentle!)
    (12.26, 659.25, 0.125, -0.12, 1.80),  # E5  — Youth Mixer warmth
    (12.30, 293.66, 0.135, -0.22, 2.30),  # D4
    (13.30, 587.33, 0.140,  0.00, 1.60),  # D5  — River dusk title card
    (13.34, 440.00, 0.110,  0.22, 1.55),  # A4
    (13.38, 369.99, 0.105, -0.20, 1.50),  # F#4
]:
    felt_piano(t, d, f, gain=g, pan=p)

# Gentle stereo ambient tail (clean FDN-style shimmer)
rev_l = [0.0] * N
rev_r = [0.0] * N
for delay_ms, fb in [(53, 0.34), (89, 0.27), (137, 0.22), (211, 0.16)]:
    ds = int(SR * delay_ms / 1000.0)
    for i in range(ds, N):
        rev_l[i] += L[i - ds] * fb
        rev_r[i] += R[i - ds] * fb
for i in range(N):
    L[i] = L[i] * 0.76 + rev_r[i] * 0.24
    R[i] = R[i] * 0.76 + rev_l[i] * 0.24

# Smooth 0.55s outro fade
ef = int(0.55 * SR)
for i in range(ef):
    w = 0.5 * (1.0 + math.cos(math.pi * i / ef))
    L[N - ef + i] *= w
    R[N - ef + i] *= w

peak = max(max(abs(x) for x in L), max(abs(x) for x in R), 1e-6)
sc = (10 ** (-2.5 / 20.0)) / peak
out_wav = '/tmp/score_v3.wav'
with wave.open(out_wav, 'wb') as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    raw = bytearray()
    for i in range(N):
        raw += struct.pack('<hh', int(clamp(L[i] * sc) * 32767), int(clamp(R[i] * sc) * 32767))
    wf.writeframes(raw)

print(f'WROTE {out_wav} ({DUR:.2f}s, 48kHz stereo, peak -2.5 dBFS)')
