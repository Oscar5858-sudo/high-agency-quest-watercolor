"""
Original Cinematic Documentary Score — "Across Borders" (v5, POIDH #1640)
Pure Python stdlib DSP (48 kHz stereo, 14.900 s, zero samples, CC0).
Warm felt piano + breathing bowed cello/strings + delicate organic pulse + lush concert-hall reverb.
Key: D major / B minor (warm, nostalgic, human, uplifting — ZERO harshness, ZERO 8-bit).
"""
import math, random, struct, subprocess, wave

SR = 48000
DUR = 14.900
N = int(round(DUR * SR))
rng = random.Random(20261228)

def midi_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))

def soft_sat(x, k=1.18):
    return math.tanh(x * k) / math.tanh(k)

buf_l = [0.0] * N
buf_r = [0.0] * N
rev_l = [0.0] * N
rev_r = [0.0] * N

def add_note(t0, dur, freq, amp, pan=0.0, rev_send=0.45, fn=None):
    i0 = max(0, int(t0 * SR))
    i1 = min(N, int((t0 + dur) * SR))
    gl = amp * math.cos((pan + 1.0) * math.pi * 0.25)
    gr = amp * math.sin((pan + 1.0) * math.pi * 0.25)
    for i in range(i0, i1):
        dt = (i - i0) / SR
        v = fn(dt, dur, freq)
        sl = v * gl; sr = v * gr
        buf_l[i] += sl
        buf_r[i] += sr
        rev_l[i] += sl * rev_send
        rev_r[i] += sr * rev_send

def felt_piano(dt, dur, f):
    """Warm, muted, intimate felt-piano hammer + soft woody harmonics (no piercing highs!)."""
    if dt < 0.0: return 0.0
    att = min(1.0, dt / 0.012)
    tau = max(0.35, min(2.4, 240.0 / max(f, 80.0)))
    env = att * math.exp(-dt / tau)
    # Soft fade near clip end
    if dt > dur - 0.14:
        env *= max(0.0, (dur - dt) / 0.14)
    w = 2.0 * math.pi * f * dt
    # Subtle warm inharmonicity & low-order felt partials only
    s = (
        0.74 * math.sin(w)
        + 0.20 * math.sin(w * 2.0005) * math.exp(-dt * 2.2)
        + 0.055 * math.sin(w * 3.0018) * math.exp(-dt * 5.0)
        + 0.015 * math.sin(w * 4.004) * math.exp(-dt * 9.0)
    )
    # Delicate felt thump on attack
    thump = math.exp(-dt * 120.0) * math.sin(2.0 * math.pi * 115.0 * dt) * 0.08
    return s * env + thump

def bowed_string(dt, dur, f, vib_rate=4.6, vib_depth=0.0028, bright=0.16):
    """Smooth, breathing ensemble cello/viola/violin voice (detuned unison pair)."""
    att_t = min(0.65, dur * 0.30)
    rel_t = min(0.75, dur * 0.32)
    if dt < att_t:
        env = 0.5 * (1.0 - math.cos(math.pi * dt / max(0.01, att_t)))
    elif dt > dur - rel_t:
        env = 0.5 * (1.0 - math.cos(math.pi * max(0.0, dur - dt) / max(0.01, rel_t)))
    else:
        env = 1.0
    vib = 1.0 + vib_depth * math.sin(2.0 * math.pi * vib_rate * dt) * min(1.0, dt / 0.5)
    w1 = 2.0 * math.pi * f * 0.9982 * vib * dt
    w2 = 2.0 * math.pi * f * 1.0018 * vib * dt
    s = 0.5 * (
        math.sin(w1) + bright * math.sin(2*w1) + bright*0.28 * math.sin(3*w1)
        + math.sin(w2) + bright * math.sin(2*w2) + bright*0.28 * math.sin(3*w2)
    )
    return s * env

def add_airy_swell(t0, dur, amp=0.065):
    """Subtle, warm breathy air sweep for seamless cross-dissolves."""
    i0 = max(0, int(t0 * SR))
    i1 = min(N, int((t0 + dur) * SR))
    lp1 = 0.0; lp2 = 0.0
    for i in range(i0, i1):
        u = (i - i0) / max(1, i1 - i0)
        env = math.sin(math.pi * u) ** 1.8
        n = rng.uniform(-1.0, 1.0)
        lp1 += 0.032 * (n - lp1)
        lp2 += 0.012 * (lp1 - lp2)
        band = lp1 - lp2
        pan = -0.35 + 0.70 * u
        gl = math.cos((pan + 1.0) * math.pi * 0.25)
        gr = math.sin((pan + 1.0) * math.pi * 0.25)
        v = band * env * amp * 4.0
        buf_l[i] += v * gl
        buf_r[i] += v * gr
        rev_l[i] += v * gl * 0.65
        rev_r[i] += v * gr * 0.65

def add_soft_pulse(t0, amp=0.14):
    """Intimate warm heartbeat thump (never aggressive, just forward motion!)."""
    i0 = max(0, int(t0 * SR))
    d = 0.24
    i1 = min(N, int((t0 + d) * SR))
    ph = 0.0
    for i in range(i0, i1):
        dt = (i - i0) / SR
        f = 48.0 + 46.0 * math.exp(-dt * 28.0)
        ph += 2.0 * math.pi * f / SR
        env = math.exp(-dt * 12.5) * min(1.0, dt / 0.006)
        v = math.sin(ph) * env * amp
        buf_l[i] += v
        buf_r[i] += v

# ==================== ARRANGEMENT (14.900 s) ====================

# ACT I — Opening Hook (0.00–1.75s): intimate solitary Bm9 felt piano under Zaal's voice
for m, t_off, a, p in [(47, 0.00, 0.19, -0.15), (54, 0.06, 0.12, 0.10), (57, 0.11, 0.10, -0.05), (61, 0.17, 0.08, 0.20)]:
    add_note(t_off, 2.50, midi_hz(m), a, pan=p, rev_send=0.60, fn=felt_piano)

# ACT I — Singapore Balcony -> Shophouses -> Sky-Bridge (1.75–4.70s): warm flowering arpeggios!
# Gmaj7 (1.75s) -> Dmaj9 (3.00s) -> Aadd9 (4.10s)
arp_notes = [
    # Gmaj7
    (1.75, 43, 0.22, -0.20), (1.96, 50, 0.15, 0.10), (2.17, 59, 0.14, -0.10),
    (2.38, 62, 0.16, 0.22),  (2.59, 66, 0.14, -0.18), (2.80, 62, 0.11, 0.14),
    # Dmaj9
    (3.00, 50, 0.22, -0.12), (3.20, 57, 0.15, 0.15), (3.40, 61, 0.14, -0.15),
    (3.60, 66, 0.17, 0.20),  (3.80, 69, 0.15, -0.08),
    # Aadd9 -> gentle transition into Congress hall
    (4.02, 45, 0.21, -0.18), (4.22, 52, 0.15, 0.12), (4.42, 59, 0.15, -0.08), (4.62, 61, 0.14, 0.18),
]
for t, m, a, p in arp_notes:
    add_note(t, 2.0, midi_hz(m), a, pan=p, rev_send=0.58, fn=felt_piano)

# Warm cello bed swelling gently during Singapore journey
for t, d, ms, a in [
    (1.72, 1.55, [43, 55], 0.10),
    (2.96, 1.45, [50, 57], 0.11),
    (4.00, 1.45, [45, 52], 0.10),
]:
    for m in ms:
        add_note(t, d, midi_hz(m), a, pan=-0.10, rev_send=0.50,
                 fn=lambda dt, dur, f: bowed_string(dt, dur, f, vib_rate=4.3, vib_depth=0.0022, bright=0.14))

# Gentle organic forward-motion heartbeat pulses (travel section only!)
for t in [1.75, 2.38, 3.00, 3.60, 4.18]:
    add_soft_pulse(t, 0.12)

# ACT II — Heart of the 13th World Zoroastrian Congress (4.70–9.85s)
# Ultra-warm, spacious, reverent harmonic bed underneath the speaker's compelling-stories voice!
congress_chords = [
    (4.65, 2.35, [47, 54, 59, 62], 0.085),  # Bm7
    (6.80, 2.05, [43, 50, 55, 62], 0.090),  # Gmaj7
    (8.65, 1.60, [50, 57, 62, 66], 0.095),  # Dmaj (lifting warmly on "their experiences")
]
for t, d, ms, a in congress_chords:
    for j, m in enumerate(ms):
        pan = -0.35 + 0.70 * (j / max(1, len(ms) - 1))
        add_note(t, d, midi_hz(m), a * (1.15 if j == 0 else 0.80), pan=pan, rev_send=0.65,
                 fn=lambda dt, dur, f: bowed_string(dt, dur, f, vib_rate=4.4, vib_depth=0.0020, bright=0.11))

# Delicate sparse felt-piano droplets inside Congress pauses
for t, m, a, p in [
    (5.30, 69, 0.09, 0.18), (6.50, 66, 0.09, -0.16),
    (7.60, 69, 0.10, 0.22), (8.75, 74, 0.11, -0.10), (9.35, 73, 0.09, 0.16),
]:
    add_note(t, 2.1, midi_hz(m), a, pan=p, rev_send=0.68, fn=felt_piano)

# ACT IIb — Zaal Panthaki Page 37 Portrait (9.85–11.80s): warm hushed pedal A/D lift under "The booklet. Let's go."
for m, p, a in [(45, -0.25, 0.085), (52, 0.15, 0.065), (57, -0.10, 0.060), (64, 0.22, 0.055)]:
    add_note(9.75, 2.25, midi_hz(m), a, pan=p, rev_send=0.66,
             fn=lambda dt, dur, f: bowed_string(dt, dur, f, vib_rate=4.5, vib_depth=0.0024, bright=0.13))
add_note(10.05, 1.9, midi_hz(61), 0.09, pan=0.12, rev_send=0.65, fn=felt_piano)
add_note(11.15, 1.8, midi_hz(64), 0.10, pan=-0.12, rev_send=0.65, fn=felt_piano)

# ACT III — Youth Mixer Full-Circle Radiant Bloom (11.75–13.45s): luminous D major -> Gmaj9!
for m, p, a in [(38, 0.0, 0.17), (50, -0.30, 0.14), (57, 0.30, 0.13), (62, -0.18, 0.14), (66, 0.18, 0.13), (74, 0.0, 0.11)]:
    add_note(11.72, 2.05, midi_hz(m), a, pan=p, rev_send=0.66,
             fn=lambda dt, dur, f: bowed_string(dt, dur, f, vib_rate=4.8, vib_depth=0.0030, bright=0.19))
for t, m, a, p in [(11.78, 66, 0.20, -0.14), (11.98, 69, 0.18, 0.16), (12.22, 74, 0.22, 0.0), (12.56, 73, 0.17, 0.18), (12.90, 74, 0.19, -0.10)]:
    add_note(t, 2.1, midi_hz(m), a, pan=p, rev_send=0.64, fn=felt_piano)
add_soft_pulse(11.78, 0.16)
add_soft_pulse(12.38, 0.13)
add_soft_pulse(12.98, 0.12)

# ACT III FINALE — Golden-Dusk Singapore River ("Stories worth the trip.", 13.30–14.90s): resolved Dadd9 cadence
for m, t_off, a, p in [
    (38, 13.30, 0.22, 0.00),
    (50, 13.33, 0.16, -0.18),
    (57, 13.37, 0.15, 0.18),
    (64, 13.42, 0.14, -0.10),
    (66, 13.47, 0.16, 0.14),
    (74, 13.53, 0.13, 0.02),
]:
    add_note(t_off, 1.58, midi_hz(m), a, pan=p, rev_send=0.72, fn=felt_piano)
for m, p, a in [(38, 0.0, 0.13), (50, -0.25, 0.09), (62, 0.25, 0.08)]:
    add_note(13.25, 1.65, midi_hz(m), a, pan=p, rev_send=0.70,
             fn=lambda dt, dur, f: bowed_string(dt, dur, f, vib_rate=4.3, vib_depth=0.0018, bright=0.12))

# Subtle airy cross-dissolve whooshes
for t in [1.55, 2.80, 3.80, 4.70, 6.75, 8.35, 9.65, 11.55, 13.10]:
    add_airy_swell(t, 0.42, amp=0.055)

# ==================== LUSH STEREO CONCERT-HALL REVERB (Schroeder/Moorer taps) ====================
def comb_allpass(inp, delays, feedback):
    out = [0.0] * len(inp)
    for d_ms, g in zip(delays, feedback):
        d = int(d_ms * SR / 1000.0)
        line = [0.0] * d
        lp = 0.0
        idx = 0
        for i, x in enumerate(inp):
            y = line[idx]
            lp = lp * 0.42 + y * 0.58  # warm damped hall tail
            line[idx] = x + lp * g
            out[i] += y * (1.0 / len(delays))
            idx = (idx + 1) % d
    return out

wl = comb_allpass(rev_l, [31.7, 37.9, 43.3, 51.1], [0.76, 0.74, 0.72, 0.70])
wr = comb_allpass(rev_r, [33.1, 39.7, 45.9, 53.3], [0.76, 0.74, 0.72, 0.70])

for i in range(N):
    # Clean gentle fade-in (0.04s) and smooth cinematic fade-out (0.65s)
    fade = 1.0
    if i < int(0.04 * SR):
        fade = i / (0.04 * SR)
    elif i > N - int(0.65 * SR):
        u = (N - i) / (0.65 * SR)
        fade = 0.5 * (1.0 - math.cos(math.pi * max(0.0, u)))
    buf_l[i] = soft_sat((buf_l[i] + wl[i] * 0.65) * 1.10) * fade
    buf_r[i] = soft_sat((buf_r[i] + wr[i] * 0.65) * 1.10) * fade

peak = max(max(abs(x) for x in buf_l), max(abs(x) for x in buf_r), 1e-6)
norm = 0.86 / peak

raw_wav = '/tmp/score_v5_raw.wav'
with wave.open(raw_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    data = bytearray()
    for i in range(N):
        data += struct.pack('<hh', int(max(-1, min(1, buf_l[i] * norm)) * 32767),
                                   int(max(-1, min(1, buf_r[i] * norm)) * 32767))
    wf.writeframes(data)

master_wav = '/tmp/score_v5_master.wav'
subprocess.run([
    'ffmpeg', '-y', '-i', raw_wav,
    '-af', 'highpass=f=32,equalizer=f=110:t=q:w=1.2:g=1.8,equalizer=f=3200:t=q:w=1.0:g=-2.8,lowpass=f=9600,acompressor=threshold=-18dB:ratio=2.2:attack=18:release=180',
    '-ar', str(SR), '-ac', '2', master_wav
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
print(f'SCORE V5 READY: {master_wav} ({DUR:.3f}s, 48kHz stereo)')
