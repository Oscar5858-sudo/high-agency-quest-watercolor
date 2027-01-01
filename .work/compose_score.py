"""
Original cinematic minimal-electronic / hybrid-orchestral score:
"Autopilot & Breath" — composed procedurally in pure Python stdlib (48kHz stereo WAV).
No samples, no third-party audio, zero licensing restrictions.
Synced frame-accurately to the 14.800s edit timeline.
"""
import math, random, struct, wave

SR = 48000
DUR = 14.80
N = int(SR * DUR)

L = [0.0] * N
R = [0.0] * N

def clamp(x):
    return -1.0 if x < -1.0 else (1.0 if x > 1.0 else x)

def add_note(buf_l, buf_r, start, dur, fn, gain=1.0, pan=0.0):
    i0 = max(0, int(start * SR))
    i1 = min(N, int((start + dur) * SR))
    gl = gain * math.sqrt(0.5 * (1.0 - pan))
    gr = gain * math.sqrt(0.5 * (1.0 + pan))
    for i in range(i0, i1):
        t = (i - i0) / SR
        s = fn(t, dur)
        buf_l[i] += s * gl
        buf_r[i] += s * gr

def one_pole_lp(buf, cutoff_hz):
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    y = 0.0
    for i in range(len(buf)):
        y += a * (buf[i] - y)
        buf[i] = y

def warm_pad_chord(start, dur, freqs, gain=0.14, attack=0.6, release=1.0, detune=0.0028, cutoff=950):
    """Lush detuned bowed-string / analog pad."""
    tmp_l = [0.0] * int((dur + release + 0.1) * SR)
    tmp_r = [0.0] * len(tmp_l)
    n_len = len(tmp_l)
    for fi, f in enumerate(freqs):
        ph1 = random.uniform(0, 6.28)
        ph2 = random.uniform(0, 6.28)
        ph3 = random.uniform(0, 6.28)
        pan = -0.35 + 0.7 * (fi / max(1, len(freqs) - 1))
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        vib_rate = 4.2 + 0.35 * fi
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
            vib = 1.0 + 0.0018 * math.sin(2.0 * math.pi * vib_rate * t)
            f1 = f * (1.0 - detune) * vib
            f2 = f * (1.0 + detune) * vib
            # Rich warm fundamental + soft 2nd & 3rd harmonics (bowed cello/viola feel)
            s1 = (0.68 * math.sin(2*math.pi*f1*t + ph1)
                  + 0.24 * math.sin(4*math.pi*f1*t + ph2)
                  + 0.08 * math.sin(6*math.pi*f1*t + ph3))
            s2 = (0.68 * math.sin(2*math.pi*f2*t + ph2)
                  + 0.24 * math.sin(4*math.pi*f2*t + ph3)
                  + 0.08 * math.sin(6*math.pi*f2*t + ph1))
            val = (s1 + s2) * 0.5 * env * gain / len(freqs)
            tmp_l[i] += val * gl
            tmp_r[i] += val * gr
    one_pole_lp(tmp_l, cutoff)
    one_pole_lp(tmp_r, cutoff)
    i0 = max(0, int(start * SR))
    for i in range(min(n_len, N - i0)):
        L[i0 + i] += tmp_l[i]
        R[i0 + i] += tmp_r[i]

def felt_piano_note(start, dur, freq, gain=0.14, pan=0.0):
    """Intimate muted felt-piano / Nils Frahm style hammer note."""
    def fn(t, d):
        atk = min(1.0, t / 0.012)
        env = atk * math.exp(-t * 1.45) * max(0.0, min(1.0, (d - t) / 0.15))
        # Soft hammer thump + warm harmonics
        body = (0.76 * math.sin(2*math.pi*freq*t)
                + 0.19 * math.sin(4*math.pi*freq*t) * math.exp(-t * 2.8)
                + 0.05 * math.sin(6*math.pi*freq*t) * math.exp(-t * 5.0))
        return body * env
    add_note(L, R, start, dur, fn, gain=gain, pan=pan)

def soft_pulse_kick(start, gain=0.22):
    """Deep warm muffled minimal-electronic heartbeat kick (no harsh click)."""
    def fn(t, d):
        f = 42.0 + 78.0 * math.exp(-t * 28.0)
        env = min(1.0, t / 0.004) * math.exp(-t * 9.5)
        return math.sin(2*math.pi*(42.0*t + (78.0/28.0)*(1.0 - math.exp(-t*28.0)))) * env
    add_note(L, R, start, 0.35, fn, gain=gain, pan=0.0)

def soft_tick(start, gain=0.045, pan=0.15):
    """Textured analog rim/brush transient."""
    rng = random.Random(int(start * 1000))
    def fn(t, d):
        env = min(1.0, t / 0.001) * math.exp(-t * 65.0)
        return (rng.uniform(-1, 1) * 0.55 + math.sin(2*math.pi*1650*t) * 0.45) * env
    add_note(L, R, start, 0.06, fn, gain=gain, pan=pan)

def subtle_whoosh(peak_time, half_dur=0.22, gain=0.09):
    """Airy soft cinematic transition whoosh."""
    start = max(0.0, peak_time - half_dur)
    dur = half_dur * 2.0
    rng = random.Random(int(peak_time * 100))
    y = 0.0
    i0 = int(start * SR)
    i1 = min(N, int((start + dur) * SR))
    for i in range(i0, i1):
        t = (i - i0) / SR
        p = t / dur
        env = math.sin(math.pi * p) ** 2.2
        y = 0.88 * y + 0.12 * rng.uniform(-1, 1)
        L[i] += y * env * gain * 0.95
        R[i] += y * env * gain * 1.05

def sub_boom(start, gain=0.34):
    """Deep restrained hybrid-trailer low-end bloom."""
    def fn(t, d):
        f = 36.0 + 48.0 * math.exp(-t * 8.0)
        env = min(1.0, t / 0.008) * math.exp(-t * 2.3)
        return math.sin(2*math.pi*(36.0*t + (48.0/8.0)*(1.0 - math.exp(-t*8.0)))) * env
    add_note(L, R, start, 1.4, fn, gain=gain, pan=0.0)

def plucked_bass(start, dur, freq, gain=0.14):
    """Warm muted pizzicato / synth bass pluck."""
    def fn(t, d):
        atk = min(1.0, t / 0.006)
        env = atk * math.exp(-t * 5.2) * max(0.0, min(1.0, (d - t) / 0.04))
        return (0.82 * math.sin(2*math.pi*freq*t) + 0.18 * math.sin(4*math.pi*freq*t) * math.exp(-t*10)) * env
    add_note(L, R, start, dur, fn, gain=gain, pan=0.0)

# ================= SECTION 1: "AUTOMATIC" (0.00 - 4.35s) =================
# D minor 9 ambient bed (warm, curious, hypnotic)
warm_pad_chord(0.0, 3.85, [73.42, 146.83, 174.61, 220.00, 261.63, 329.63], gain=0.16, attack=0.35, release=0.50, cutoff=780)
# Soft rhythmic 112 BPM pulse (0.5357s per beat)
beat = 60.0 / 112.0
for k in range(8):
    bt = 0.08 + k * beat
    if bt < 4.25:
        soft_pulse_kick(bt, gain=0.17 if k >= 5 else 0.10)
        soft_tick(bt + beat * 0.5, gain=0.032 if k >= 5 else 0.020, pan=0.18 if k % 2 == 0 else -0.18)

# Glassy felt-piano curiosity motif (D-A-E-F-C)
for t, f, g, p in [
    (0.10, 293.66, 0.065, -0.22),
    (1.17, 440.00, 0.060,  0.20),
    (2.24, 329.63, 0.070, -0.15),
    (2.82, 349.23, 0.085,  0.25),  # Robot cut
    (3.56, 523.25, 0.090, -0.20),  # MRT arrows cut
    (3.96, 440.00, 0.075,  0.15),
]:
    felt_piano_note(t, 1.35, f, gain=g, pan=p)

# Soft cut glues
subtle_whoosh(2.80, 0.18, gain=0.065)
subtle_whoosh(3.55, 0.16, gain=0.055)

# ================= 4.35 - 4.85s: HALF-SECOND DEADPAN SILENCE =================
# Intentional drop! Clean cut leaving subtle silence before comedic smash cut.
silence_i0 = int(4.35 * SR)
silence_i1 = int(4.85 * SR)
fade_len = int(0.06 * SR)
for i in range(fade_len):
    if silence_i0 - fade_len + i >= 0:
        w = 1.0 - (i / fade_len)
        L[silence_i0 - fade_len + i] *= w
        R[silence_i0 - fade_len + i] *= w
for i in range(silence_i0, silence_i1):
    L[i] *= 0.02
    R[i] *= 0.02

# ================= SECTION 2: "NOT AUTOMATIC" (4.85 - 9.50s) =================
# Playful rhythmic bass ostinato (tucked cleanly low under bus speech!)
for k, (bt, fq) in enumerate([
    (4.92, 73.42), (5.45, 73.42), (5.98, 87.31), (6.52, 82.41),
    (7.05, 73.42), (7.38, 110.00), (7.72, 98.00), (8.08, 73.42),
    (8.62, 73.42),
]):
    plucked_bass(bt, 0.44, fq, gain=0.14 if bt >= 7.30 else 0.10)

for k in range(9):
    bt = 4.92 + k * 0.50
    if bt < 9.10:
        soft_tick(bt, gain=0.036 if bt >= 7.30 else 0.022, pan=-0.2 if k % 2 == 0 else 0.2)

# Subtle playful marimba/felt hits on Mario reveal (7.35s) and axe windup (8.05s)
subtle_whoosh(4.85, 0.14, gain=0.060)
subtle_whoosh(7.35, 0.18, gain=0.085)
felt_piano_note(7.36, 0.65, 587.33, gain=0.080, pan=0.22)
felt_piano_note(7.62, 0.60, 523.25, gain=0.070, pan=-0.18)
subtle_whoosh(8.98, 0.28, gain=0.115)  # Riser into axe release
# Restrained cinematic low-end boom RIGHT ON THE REAL AXE THUD (9.20s)!
sub_boom(9.20, gain=0.34)

# ================= SECTION 3: "THE CONGRESS — WARM HUMAN FINALE" (9.50 - 14.80s) =================
# Harmony transforms to radiant D major / B minor hybrid orchestral swell!
warm_pad_chord(9.42, 3.00, [73.42, 146.83, 185.00, 220.00, 277.18, 329.63], gain=0.24, attack=0.65, release=1.10, cutoff=1250)
warm_pad_chord(12.25, 2.15, [98.00, 146.83, 185.00, 220.00, 293.66, 369.99], gain=0.26, attack=0.45, release=0.80, cutoff=1500)

# Intimate felt-piano resolution melody (warm, uplifting, never cheesy)
for t, f, g, p, d in [
    (9.55,  369.99, 0.11, -0.20, 1.8),  # F#4
    (10.50, 440.00, 0.10,  0.18, 1.5),  # A4 (booklet!)
    (11.35, 329.63, 0.08, -0.14, 1.4),  # E4
    (12.55, 587.33, 0.13,  0.00, 2.0),  # D5 (youth mixer glow!)
    (12.58, 293.66, 0.12, -0.18, 2.1),  # D4
    (13.30, 440.00, 0.09,  0.22, 1.4),  # A4
    (13.85, 369.99, 0.11,  0.00, 0.95), # F#4 final dusk breath
]:
    felt_piano_note(t, d, f, gain=g, pan=p)

# Soft stereo reverb tail (simple multi-tap feedback delay network)
rev_l = [0.0] * N
rev_r = [0.0] * N
for delay_ms, fb in [(47, 0.34), (73, 0.28), (113, 0.24), (179, 0.18)]:
    d_samp = int(SR * delay_ms / 1000.0)
    for i in range(d_samp, N):
        rev_l[i] += L[i - d_samp] * fb
        rev_r[i] += R[i - d_samp] * fb
for i in range(N):
    # Mix gently — dry stays crisp and punchy
    L[i] = L[i] * 0.78 + rev_r[i] * 0.22
    R[i] = R[i] * 0.78 + rev_l[i] * 0.22

# Final soft tail fade (last 0.45s)
end_fade = int(0.45 * SR)
for i in range(end_fade):
    w = 0.5 * (1.0 + math.cos(math.pi * i / end_fade))
    idx = N - end_fade + i
    L[idx] *= w
    R[idx] *= w

# Peak normalize music bed cleanly to -3.0 dBFS (ffmpeg will duck it further under speech!)
peak = max(max(abs(x) for x in L), max(abs(x) for x in R), 1e-6)
target = 10 ** (-3.0 / 20.0)
sc = target / peak

out_wav = '/tmp/original_score.wav'
with wave.open(out_wav, 'wb') as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    frames = bytearray()
    for i in range(N):
        sl = int(clamp(L[i] * sc) * 32767)
        sr = int(clamp(R[i] * sc) * 32767)
        frames += struct.pack('<hh', sl, sr)
    wf.writeframes(frames)

print(f'SCORE WRITTEN: {out_wav} ({DUR:.2f}s, 48kHz stereo, peak -3.0 dBFS)')
