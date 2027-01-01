"""
FINAL CINEMATIC TRAILER SCORE — "ROAR" (POIDH #1640)
Pure Python stdlib DSP (48 kHz stereo, 14.900 s, zero samples, CC0).
Hollywood / IMAX trailer architecture at 120 BPM (0.500s per beat):
  - Deep analog sub-boom impacts & subtle brass BRAAAM swells (0.00s, 4.53s, 9.47s, 12.90s)
  - Rolling orchestral taiko / cinematic low toms building real tension
  - Wide warm string + horn ensemble chords (Dm -> Bb -> F -> C -> radiant D MAJOR finale!)
  - Reverse-cymbal risers & airy dissolves (ZERO harshness, ZERO 8-bit/chiptune!)
"""
import math, random, struct, subprocess, wave

SR = 48000
DUR = 14.900
N = int(round(DUR * SR))
rng = random.Random(1640)

def mhz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))

def sat(x, k=1.35):
    return math.tanh(x * k) / math.tanh(k)

L = [0.0] * N
R = [0.0] * N
REV_L = [0.0] * N
REV_R = [0.0] * N

def mix_sample(i, sl, sr, rev=0.40):
    if 0 <= i < N:
        L[i] += sl
        R[i] += sr
        REV_L[i] += sl * rev
        REV_R[i] += sr * rev

# 1) Massive IMAX Trailer Sub-Boom Impact
def add_boom(t0, amp=0.58, dur=1.45, f_start=118.0, f_end=34.0):
    i0 = int(t0 * SR)
    i1 = min(N, int((t0 + dur) * SR))
    ph = 0.0; lp = 0.0
    for i in range(i0, i1):
        dt = (i - i0) / SR
        f = f_end + (f_start - f_end) * math.exp(-dt * 12.0)
        ph += 2.0 * math.pi * f / SR
        body = math.sin(ph) + 0.25 * math.sin(ph * 0.5)
        env = min(1.0, dt / 0.008) * math.exp(-dt * 2.35)
        # Warm low-passed transient thump (no harsh click)
        n = rng.uniform(-1.0, 1.0)
        lp += 0.09 * (n - lp)
        punch = lp * math.exp(-dt * 19.0) * 0.90
        v = sat((body * env + punch) * amp, 1.45)
        mix_sample(i, v, v, rev=0.38)

# 2) Orchestral Taiko / Cinematic Tom Drum
def add_taiko(t0, amp=0.34, pitch=76.0, pan=0.0):
    i0 = int(t0 * SR)
    dur = 0.58
    i1 = min(N, int((t0 + dur) * SR))
    gl = amp * math.cos((pan + 1.0) * math.pi * 0.25)
    gr = amp * math.sin((pan + 1.0) * math.pi * 0.25)
    ph = 0.0; lp = 0.0
    for i in range(i0, i1):
        dt = (i - i0) / SR
        f = pitch * (1.0 + 0.85 * math.exp(-dt * 28.0))
        ph += 2.0 * math.pi * f / SR
        env = min(1.0, dt / 0.005) * math.exp(-dt * 6.2)
        n = rng.uniform(-1.0, 1.0)
        lp += 0.065 * (n - lp)
        skin = lp * math.exp(-dt * 26.0) * 0.65
        v = sat((math.sin(ph) * 0.95 + 0.18 * math.sin(2*ph) + skin) * env, 1.25)
        mix_sample(i, v * gl, v * gr, rev=0.45)

# 3) Reverse-Cymbal / Cinema Riser Sweep (warm band-limited noise + rising pitch hum!)
def add_riser(t0, dur, amp=0.22):
    i0 = int(t0 * SR)
    i1 = min(N, int((t0 + dur) * SR))
    lp1 = 0.0; lp2 = 0.0; ph = 0.0
    for i in range(i0, i1):
        u = (i - i0) / max(1, i1 - i0)
        env = (u ** 2.6) * (1.0 if u < 0.96 else (1.0 - u) / 0.04)
        n = rng.uniform(-1.0, 1.0)
        cut = 0.02 + 0.16 * (u ** 2.0)  # stays warm, never harsh!
        lp1 += cut * (n - lp1)
        lp2 += (cut * 0.35) * (lp1 - lp2)
        band = lp1 - lp2
        f = 73.4 * (1.0 + 0.95 * (u ** 1.7))
        ph += 2.0 * math.pi * f / SR
        tone = math.sin(ph) * 0.28 * (u ** 1.8)
        pan = math.sin(u * math.pi * 2.0) * 0.45
        gl = math.cos((pan + 1.0) * math.pi * 0.25)
        gr = math.sin((pan + 1.0) * math.pi * 0.25)
        v = (band * 2.2 + tone) * env * amp
        mix_sample(i, v * gl, v * gr, rev=0.58)

# 4) Warm Orchestral Brass + String Ensemble Chord (detuned harmonic layers, heavily warmed)
def add_ensemble(t0, dur, midi_notes, amp=0.14, att=0.28, rel=0.45, brass=0.0):
    i0 = int(t0 * SR)
    i1 = min(N, int((t0 + dur) * SR))
    freqs = []
    for j, m in enumerate(midi_notes):
        pan = -0.52 + 1.04 * (j / max(1, len(midi_notes) - 1))
        gl = math.cos((pan + 1.0) * math.pi * 0.25)
        gr = math.sin((pan + 1.0) * math.pi * 0.25)
        freqs.append((mhz(m), gl, gr, 1.15 if j == 0 else 0.78))
    lp_l = 0.0; lp_r = 0.0
    for i in range(i0, i1):
        dt = (i - i0) / SR
        if dt < att:
            env = 0.5 * (1.0 - math.cos(math.pi * dt / max(0.01, att)))
        elif dt > dur - rel:
            env = 0.5 * (1.0 - math.cos(math.pi * max(0.0, dur - dt) / max(0.01, rel)))
        else:
            env = 1.0
        vib = 1.0 + 0.0024 * math.sin(2.0 * math.pi * 4.5 * dt) * min(1.0, dt / 0.45)
        sl = 0.0; sr = 0.0
        for f, gl, gr, w in freqs:
            w1 = 2.0 * math.pi * f * 0.9975 * vib * dt
            w2 = 2.0 * math.pi * f * 1.0025 * vib * dt
            # Warm saw-like orchestral overtones limited to low 4 partials (zero harsh aliasing!)
            br = 0.22 + 0.24 * brass
            sig = 0.5 * (
                math.sin(w1) + br * math.sin(2*w1) + (br*0.38) * math.sin(3*w1) + (br*0.14) * math.sin(4*w1)
                + math.sin(w2) + br * math.sin(2*w2) + (br*0.38) * math.sin(3*w2) + (br*0.14) * math.sin(4*w2)
            )
            sl += sig * gl * w
            sr += sig * gr * w
        # Subtle warm low-pass smoothing
        c = 0.14 + 0.16 * brass
        lp_l += c * (sl * env * amp - lp_l)
        lp_r += c * (sr * env * amp - lp_r)
        mix_sample(i, lp_l, lp_r, rev=0.56)

# 5) Warm Low Cinema Brass BRAAAM (short visceral trailer sting!)
def add_braaam(t0, dur=1.25, midi=38, amp=0.22):
    i0 = int(t0 * SR)
    i1 = min(N, int((t0 + dur) * SR))
    f0 = mhz(midi)
    lp = 0.0
    for i in range(i0, i1):
        dt = (i - i0) / SR
        env = min(1.0, dt / 0.045) * math.exp(-dt * 1.65)
        s = 0.0
        for det in (0.995, 1.0, 1.005):
            w = 2.0 * math.pi * f0 * det * dt
            s += (math.sin(w) + 0.52 * math.sin(2*w) + 0.28 * math.sin(3*w) + 0.14 * math.sin(4*w)) / 3.0
        cut = 0.055 + 0.14 * math.exp(-dt * 2.2)
        lp += cut * (sat(s * 1.6) - lp)
        mix_sample(i, lp * env * amp, lp * env * amp, rev=0.52)

# 6) Subtle Driving Ostinato Pulse (warm muted cello spiccato — cinema motion!)
def add_spiccato(t0, midi, amp=0.14, pan=0.0):
    i0 = int(t0 * SR)
    dur = 0.22
    i1 = min(N, int((t0 + dur) * SR))
    f = mhz(midi)
    gl = amp * math.cos((pan + 1.0) * math.pi * 0.25)
    gr = amp * math.sin((pan + 1.0) * math.pi * 0.25)
    for i in range(i0, i1):
        dt = (i - i0) / SR
        env = min(1.0, dt / 0.008) * math.exp(-dt * 14.5)
        w = 2.0 * math.pi * f * dt
        v = (0.78 * math.sin(w) + 0.19 * math.sin(2*w) + 0.05 * math.sin(3*w)) * env
        mix_sample(i, v * gl, v * gr, rev=0.35)

# ==================== TRAILER ARRANGEMENT (14.900 s @ 120 BPM) ====================

# --- OPENING SLAM (0.00s): Massive boom + brass sting right as booklet flips open ("SINGAPORE")! ---
add_boom(0.00, amp=0.62, dur=1.55, f_start=122.0, f_end=33.0)
add_braaam(0.00, dur=1.30, midi=38, amp=0.22)  # D2 cinema horn sting!
add_ensemble(0.00, 1.65, [38, 50, 57, 62], amp=0.12, att=0.06, rel=0.45, brass=0.65)
add_taiko(0.00, 0.36, 70.0, 0.0)
add_taiko(0.75, 0.20, 92.0, -0.35)
add_taiko(1.00, 0.24, 82.0, 0.35)

# --- ZAAL'S OPENING VOICE POCKET (1.23–3.03s): warm atmospheric pad only! ---
add_ensemble(1.15, 2.15, [38, 50, 57, 65], amp=0.125, att=0.22, rel=0.45, brass=0.18)  # Dm warm continuous bed!
for k, t in enumerate([1.25, 1.50, 1.75, 2.00, 2.25, 2.50]):
    add_spiccato(t, 50 if k % 2 == 0 else 45, amp=0.095, pan=-0.22 if k % 2 == 0 else 0.22)
for t, p, pan, a in [(1.50, 74, -0.25, 0.16), (2.00, 70, 0.25, 0.18), (2.50, 78, 0.0, 0.20)]:
    add_taiko(t, a, p, pan)

# --- BUILD & SINGAPORE PROPULSION (2.80–5.53s): balcony -> axe thud -> sky-bridge! ---
add_riser(2.25, 0.85, amp=0.18)
add_ensemble(2.80, 1.65, [46, 53, 58, 62], amp=0.13, att=0.20, rel=0.35, brass=0.45)  # Bb major lift!
add_ensemble(4.25, 1.65, [48, 55, 60, 64], amp=0.14, att=0.18, rel=0.35, brass=0.58)  # C major drive!

# Driving cello spiccato + taiko heartbeat (2.80 -> 5.45s)
for k, t in enumerate([2.80, 3.05, 3.30, 3.55, 3.80, 4.05, 4.30, 4.55, 4.80, 5.05, 5.30]):
    note = 38 if k < 4 else (46 if k < 7 else 48)
    add_spiccato(t, note + 12, amp=0.13, pan=-0.25 if k % 2 == 0 else 0.25)

for t, p, pan, a in [
    (2.80, 74, 0.0, 0.30), (3.30, 88, -0.4, 0.22), (3.55, 96, 0.4, 0.20),
    (3.80, 72, 0.0, 0.32), (4.05, 86, -0.35, 0.24), (4.30, 94, 0.35, 0.26),
    (4.53, 68, 0.0, 0.38),  # Synced with axe release transition!
    (4.95, 84, -0.3, 0.24), (5.15, 92, 0.3, 0.26), (5.35, 100, -0.2, 0.28),
]:
    add_taiko(t, a, p, pan)

# Mid-film impact slamming into the 13th WZC hall ("ONE GATHERING.")
add_riser(4.75, 0.80, amp=0.20)
add_boom(5.53, amp=0.52, dur=1.40, f_start=110.0, f_end=35.0)
add_braaam(5.53, dur=1.15, midi=41, amp=0.16)  # F2 warm heroic swell

# --- ACT II: 13th WZC Hall & Youth Across Borders (5.53–11.40s) ---
# Heroic, spacious, deeply emotional chords that leave room for authentic Congress & Zaal voices!
add_ensemble(5.53, 2.65, [41, 48, 53, 57, 60], amp=0.105, att=0.25, rel=0.45, brass=0.22)  # Fmaj
add_ensemble(7.95, 1.95, [46, 53, 58, 62, 65], amp=0.115, att=0.22, rel=0.40, brass=0.28)  # Bbmaj
add_ensemble(9.45, 2.15, [45, 52, 57, 61, 64], amp=0.132, att=0.22, rel=0.45, brass=0.26)  # A major heroic continuous bed!
for k, t in enumerate([9.50, 9.75, 10.00, 10.25, 10.50, 10.75, 11.00]):
    add_spiccato(t, 57 if k < 4 else 52, amp=0.095, pan=-0.25 if k % 2 == 0 else 0.25)
for t, p, pan, a in [(10.00, 72, -0.25, 0.17), (10.50, 74, 0.25, 0.19), (11.00, 70, 0.0, 0.22)]:
    add_taiko(t, a, p, pan)

# Subtle deep taiko pulse keeping momentum alive under the Congress story
for t, a in [(6.50, 0.14), (7.50, 0.15), (8.50, 0.17), (9.47, 0.22)]:
    add_taiko(t, a, 70.0, 0.0)

# --- CLIMAX BUILD: Youth Mixer Payoff (11.40–12.90s): EPIC TRIUMPHANT D MAJOR! ---
add_riser(10.85, 0.65, amp=0.22)
add_boom(11.40, amp=0.56, dur=1.25, f_start=115.0, f_end=36.0)
add_ensemble(11.40, 1.75, [38, 50, 57, 62, 66, 74], amp=0.165, att=0.10, rel=0.35, brass=0.68)  # Radiant D major!
for t, p, pan, a in [
    (11.40, 68, 0.0, 0.36), (11.75, 86, -0.35, 0.26), (12.00, 94, 0.35, 0.28),
    (12.25, 82, -0.2, 0.30), (12.45, 92, 0.25, 0.30), (12.63, 102, -0.3, 0.32), (12.77, 108, 0.3, 0.34),
]:
    add_taiko(t, a, p, pan)
add_riser(12.15, 0.78, amp=0.26)

# --- FINAL ICONIC "ROAR." SLAM (12.90–14.90s): Unforgettable cinematic resolve! ---
add_boom(12.90, amp=0.68, dur=1.95, f_start=128.0, f_end=32.0)
add_braaam(12.90, dur=1.65, midi=38, amp=0.24)  # D2 monumental resolve!
add_ensemble(12.90, 2.00, [38, 50, 57, 62, 66, 69, 74], amp=0.165, att=0.06, rel=0.80, brass=0.62)

# ==================== STEREO CINEMA HALL REVERB ====================
def hall(inp, delays, gains):
    out = [0.0] * len(inp)
    for d_ms, g in zip(delays, gains):
        d = int(d_ms * SR / 1000.0)
        line = [0.0] * d
        lp = 0.0; idx = 0
        for i, x in enumerate(inp):
            y = line[idx]
            lp = lp * 0.45 + y * 0.55
            line[idx] = x + lp * g
            out[i] += y * (1.0 / len(delays))
            idx = (idx + 1) % d
    return out

wl = hall(REV_L, [32.3, 39.1, 46.7, 54.9], [0.75, 0.73, 0.71, 0.68])
wr = hall(REV_R, [34.1, 41.3, 49.2, 57.1], [0.75, 0.73, 0.71, 0.68])

for i in range(N):
    fade = 1.0
    if i > N - int(0.40 * SR):
        u = (N - i) / (0.40 * SR)
        fade = 0.5 * (1.0 - math.cos(math.pi * max(0.0, u)))
    L[i] = sat((L[i] + wl[i] * 0.58) * 1.15, 1.35) * fade
    R[i] = sat((R[i] + wr[i] * 0.58) * 1.15, 1.35) * fade

peak = max(max(abs(x) for x in L), max(abs(x) for x in R), 1e-6)
norm = 0.88 / peak

raw = '/tmp/trailer_continuous_raw.wav'
with wave.open(raw, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    data = bytearray()
    for i in range(N):
        data += struct.pack('<hh', int(max(-1, min(1, L[i] * norm)) * 32767),
                                   int(max(-1, min(1, R[i] * norm)) * 32767))
    wf.writeframes(data)

master = '/tmp/trailer_continuous.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw,
    '-af', 'highpass=f=28,equalizer=f=78:t=q:w=1.2:g=2.6,equalizer=f=3400:t=q:w=1.0:g=-3.0,lowpass=f=10200,acompressor=threshold=-16dB:ratio=2.8:attack=10:release=140',
    '-ar', str(SR), '-ac', '2', master
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
print(f'TRAILER SCORE MASTERED: {master} ({DUR:.3f}s, 48kHz stereo)')
