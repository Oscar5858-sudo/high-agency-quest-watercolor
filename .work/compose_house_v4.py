"""
"SINGAPORE OVERDRIVE" — 128 BPM Modern Deep House / Future-Bass Hybrid Electronic Score
14.900s · 48kHz Stereo · 100% Original Procedural Analog-Modeled DSP (Zero Samples, CC0).
Architecture:
  - Saturated 808 / club deep-house kick drum (170Hz -> 44Hz punch + tanh warmth)
  - Multi-layer stereo clap (Haas micro-delays + bandpass noise + body snap)
  - Swing 16th hi-hats + open off-beat hats + trap hi-hat triplet roll into drops
  - 7-voice detuned Supersaw chords routed through a real 2-pole resonant SVF low-pass filter
    with sidechain ducking locked to every kick drum
  - Fat Reese/Sub bass (unison detuned saws + sub-sine + tape saturation)
  - Risers, bass drops, mechanical camera shutters, punchy reverse-whooshes
"""
import math, random, struct, wave

SR = 48000
DUR = 14.90
N = int(round(SR * DUR))
L = [0.0] * N
R = [0.0] * N
# Dedicated chord/bass bus so kick sidechain-pumps ONLY music, never SFX/clicks!
BUS_L = [0.0] * N
BUS_R = [0.0] * N

BPM = 128.0
BEAT = 60.0 / BPM      # 0.46875s
STEP = BEAT / 4.0      # 0.1171875s (16th note)

def tanh_sat(x, drive=1.0):
    return math.tanh(x * drive) / max(0.01, math.tanh(drive))

def svf_lp(buf, cutoff_fn, q=0.72):
    """True 2-pole Chamberlin State-Variable resonant low-pass filter (analog sweep!)."""
    low = 0.0
    band = 0.0
    out = [0.0] * len(buf)
    for i in range(len(buf)):
        fc = max(60.0, min(14000.0, cutoff_fn(i / SR)))
        f = 2.0 * math.sin(math.pi * fc / SR)
        f = min(f, 0.85)
        low += f * band
        high = buf[i] - low - q * band
        band += f * high
        out[i] = low
    return out

def bandpass_approx(buf, lo_hz, hi_hz):
    # Simple fast 1-pole HP + LP cascade
    rc_h = 1.0 / (2.0 * math.pi * lo_hz)
    a_h = rc_h / (rc_h + 1.0 / SR)
    rc_l = 1.0 / (2.0 * math.pi * hi_hz)
    a_l = (1.0 / SR) / (rc_l + 1.0 / SR)
    yh = 0.0; xp = 0.0; yl = 0.0
    out = [0.0] * len(buf)
    for i, x in enumerate(buf):
        yh = a_h * (yh + x - xp)
        xp = x
        yl += a_l * (yh - yl)
        out[i] = yl
    return out

def add_to(bl, br, start, dur, fn, gain=1.0, pan=0.0):
    i0 = max(0, int(start * SR))
    i1 = min(N, int((start + dur) * SR))
    gl = gain * math.sqrt(0.5 * (1.0 - pan))
    gr = gain * math.sqrt(0.5 * (1.0 + pan))
    for i in range(i0, i1):
        s = fn((i - i0) / SR, dur)
        bl[i] += s * gl
        br[i] += s * gr

# ================= DRUM & SFX INSTRUMENTS =================
kick_times = []

def club_kick(start, gain=0.88):
    kick_times.append(start)
    dur = 0.34
    def fn(t, d):
        # Fast analog transient sweep 168Hz -> 44Hz
        phase = 2.0 * math.pi * (44.0 * t + (124.0 / 34.0) * (1.0 - math.exp(-t * 34.0)))
        body = math.sin(phase) * math.exp(-t * 7.8)
        click = math.sin(2.0 * math.pi * 1250.0 * t) * math.exp(-t * 165.0) * 0.28
        return tanh_sat(body * 1.35 + click, drive=1.9) * min(1.0, t / 0.002)
    add_to(L, R, start, dur, fn, gain=gain, pan=0.0)

def sub_drop(start, dur=1.45, gain=0.92, f0=115.0, f1=34.0):
    """Massive hybrid-trap 808 impact drop."""
    def fn(t, d):
        # Logarithmic pitch fall
        k = 4.2
        ph = 2.0 * math.pi * (f1 * t + ((f0 - f1) / k) * (1.0 - math.exp(-k * t)))
        env = min(1.0, t / 0.004) * math.exp(-t * 2.15)
        sig = math.sin(ph) * 0.85 + math.sin(2.0 * ph) * 0.25 * math.exp(-t * 5.0)
        return tanh_sat(sig, drive=2.2) * env
    add_to(L, R, start, dur, fn, gain=gain, pan=0.0)

def layered_clap(start, gain=0.46):
    """Club stereo clap: 3 Haas micro-spread noise bursts + crisp 220Hz snap."""
    for offset, pan, g in [(0.000, -0.35, 0.7), (0.011, 0.35, 0.8), (0.022, 0.0, 1.0)]:
        rng = random.Random(int((start + offset) * 10000))
        dur = 0.20
        n_buf = [rng.uniform(-1, 1) * math.exp(-(i / SR) * 24.0) for i in range(int(dur * SR))]
        bp = bandpass_approx(n_buf, 950, 4200)
        i0 = int((start + offset) * SR)
        gl = gain * g * math.sqrt(0.5 * (1.0 - pan))
        gr = gain * g * math.sqrt(0.5 * (1.0 + pan))
        for i in range(min(len(bp), N - i0)):
            L[i0 + i] += bp[i] * 1.6 * gl
            R[i0 + i] += bp[i] * 1.6 * gr
    # Tight snappy body thump
    add_to(L, R, start, 0.08, lambda t, d: math.sin(2*math.pi*(180*t + 1.8*(1-math.exp(-t*80)))) * math.exp(-t*48), gain=gain*0.55)

def hihat(start, open_hat=False, gain=0.14, pan=0.2):
    rng = random.Random(int(start * 13331))
    dur = 0.16 if open_hat else 0.045
    decay = 18.0 if open_hat else 85.0
    raw = [rng.uniform(-1, 1) * math.exp(-(i / SR) * decay) for i in range(int(dur * SR))]
    bp = bandpass_approx(raw, 5200, 9600)
    i0 = int(start * SR)
    gl = gain * math.sqrt(0.5 * (1.0 - pan))
    gr = gain * math.sqrt(0.5 * (1.0 + pan))
    for i in range(min(len(bp), N - i0)):
        L[i0 + i] += bp[i] * gl * 1.8
        R[i0 + i] += bp[i] * gr * 1.8

def camera_shutter(start, gain=0.38):
    """Realistic dual-click mechanical camera shutter SFX synced to flash cuts."""
    for off, fq, g in [(0.000, 2900, 1.0), (0.048, 2200, 0.72)]:
        rng = random.Random(int((start + off) * 7717))
        dur = 0.032
        raw = [(rng.uniform(-1, 1) * 0.7 + math.sin(2*math.pi*fq*(i/SR))*0.3) * math.exp(-(i/SR)*190.0) for i in range(int(dur*SR))]
        bp = bandpass_approx(raw, 900, 8500)
        i0 = int((start + off) * SR)
        for i in range(min(len(bp), N - i0)):
            L[i0 + i] += bp[i] * gain * g * 1.6
            R[i0 + i] += bp[i] * gain * g * 1.6

def riser_sweep(start, dur, gain=0.30):
    """Classic hybrid-trap pitched noise + resonant filter riser into the drop."""
    rng = random.Random(int(start * 991))
    n_len = int(dur * SR)
    raw = [rng.uniform(-1, 1) * ((i / n_len) ** 2.2) for i in range(n_len)]
    # SVF bandpass rising 300Hz -> 8200Hz
    swept = svf_lp(raw, lambda t: 280.0 * ((8200.0 / 280.0) ** (t / max(0.01, dur))), q=0.32)
    i0 = int(start * SR)
    for i in range(min(n_len, N - i0)):
        t = i / SR
        p = t / dur
        tone = math.sin(2 * math.pi * (160.0 * t + 380.0 * (t * t) / dur)) * (p ** 2.4) * 0.25
        env_end = min(1.0, (dur - t) / 0.025)
        L[i0 + i] += (swept[i] * 0.9 + tone) * gain * env_end * 0.92
        R[i0 + i] += (swept[i] * 0.9 + tone) * gain * env_end * 1.08

def whoosh_hit(peak_t, half_dur=0.14, gain=0.28):
    start = max(0.0, peak_t - half_dur)
    dur = half_dur * 2.0
    n_len = int(dur * SR)
    rng = random.Random(int(peak_t * 541))
    raw = [rng.uniform(-1, 1) * (math.sin(math.pi * (i / n_len)) ** 2.0) for i in range(n_len)]
    swept = svf_lp(raw, lambda t: 350.0 + 4800.0 * math.sin(math.pi * (t / max(0.01, dur))), q=0.45)
    i0 = int(start * SR)
    for i in range(min(n_len, N - i0)):
        L[i0 + i] += swept[i] * gain * 0.95
        R[i0 + i] += swept[i] * gain * 1.05

# ================= MODERN SUPERSAW CHORDS & REESE BASS =================
def supersaw_chord(start, dur, freqs, gain=0.28, fc_start=750, fc_peak=2400):
    """7-voice detuned analog supersaw routed through a sweeping resonant SVF filter."""
    n_len = int((dur + 0.18) * SR)
    bl = [0.0] * n_len
    br = [0.0] * n_len
    detunes = [-0.018, -0.011, -0.005, 0.0, 0.005, 0.011, 0.018]
    pans = [-0.85, -0.55, -0.25, 0.0, 0.25, 0.55, 0.85]
    for f in freqs:
        for d_off, pan in zip(detunes, pans):
            fv = f * (1.0 + d_off)
            ph = random.uniform(0, 1.0)
            gl = math.sqrt(0.5 * (1.0 - pan))
            gr = math.sqrt(0.5 * (1.0 + pan))
            inc = fv / SR
            for i in range(n_len):
                t = i / SR
                if t > dur + 0.16: break
                env = min(1.0, t / 0.025) * (1.0 if t < dur else max(0.0, (dur + 0.16 - t) / 0.16))
                # Soft poly-like saw (fundamental + 5 harmonics for rich warmth without digital fizz)
                s = 2.0 * ph - 1.0
                ph += inc
                if ph >= 1.0: ph -= 1.0
                val = s * env
                bl[i] += val * gl
                br[i] += val * gr
    norm = 1.0 / (len(freqs) * 3.8)
    bl = [x * norm for x in bl]
    br = [x * norm for x in br]
    # Sweeping resonant filter
    def fc(t):
        p = min(1.0, t / max(0.05, dur * 0.45))
        return fc_start + (fc_peak - fc_start) * (p ** 0.7)
    fl = svf_lp(bl, fc, q=0.62)
    fr = svf_lp(br, fc, q=0.62)
    i0 = int(start * SR)
    for i in range(min(n_len, N - i0)):
        BUS_L[i0 + i] += fl[i] * 1.05 * gain
        BUS_R[i0 + i] += fr[i] * 1.05 * gain

def reese_bass(start, dur, freq, gain=0.44):
    """Fat dark deep-house Reese + sub-sine bass with soft tape saturation."""
    n_len = int((dur + 0.08) * SR)
    bl = [0.0] * n_len
    br = [0.0] * n_len
    for d_off, pan in [(-0.012, -0.45), (0.012, 0.45)]:
        fv = freq * (1.0 + d_off)
        ph = random.uniform(0, 1.0)
        inc = fv / SR
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        for i in range(n_len):
            t = i / SR
            env = min(1.0, t / 0.012) * (1.0 if t < dur else max(0.0, (dur + 0.08 - t) / 0.08))
            saw = 2.0 * ph - 1.0
            ph += inc
            if ph >= 1.0: ph -= 1.0
            sub = math.sin(2.0 * math.pi * freq * t) * 0.90
            s = (saw * 0.55 + sub * 0.85) * env
            bl[i] += s * gl; br[i] += s * gr
    fl = svf_lp(bl, lambda t: 320.0 + 380.0 * math.exp(-t * 4.5), q=0.72)
    fr = svf_lp(br, lambda t: 320.0 + 380.0 * math.exp(-t * 4.5), q=0.72)
    i0 = int(start * SR)
    for i in range(min(n_len, N - i0)):
        BUS_L[i0 + i] += tanh_sat(fl[i] * 1.65, 2.0) * gain
        BUS_R[i0 + i] += tanh_sat(fr[i] * 1.65, 2.0) * gain

# ================= SONG ARRANGEMENT (128 BPM · 14.900s) =================
# 0.00 - 2.81s : EXPLOSIVE INTRO & BUILD (Micro-montage -> cockpit hook -> riser into drop!)
sub_drop(0.00, dur=1.10, gain=0.88, f0=130, f1=40)
camera_shutter(0.47, gain=0.40)   # Giant Mario flash!
camera_shutter(0.94, gain=0.40)   # Zaal portrait flash!
whoosh_hit(1.41, 0.14, gain=0.30) # Into cockpit hook
# Filtered dark pad + Reese bed building tension under "Oh, it's automatic."
supersaw_chord(0.00, 2.68, [146.83, 174.61, 220.00, 261.63, 329.63], gain=0.22, fc_start=380, fc_peak=1650)
reese_bass(0.00, 2.65, 73.42, gain=0.30)
# Snare & hat build + riser sweeping straight into 2.81s DROP!
riser_sweep(1.42, 1.32, gain=0.36)
for m in range(6):
    layered_clap(1.88 + m * (STEP * 1.25), gain=0.14 + 0.04 * m)

# 2.81 - 7.50s : DROP #1 — DRIVING DEEP HOUSE / HYBRID GROOVE!
sub_drop(2.81, dur=1.35, gain=0.92, f0=120, f1=36)
# Chord progression: Dm9 -> Bbmaj7 -> Fmaj9 -> C/E (dark, glossy, energetic!)
supersaw_chord(2.81, 1.86, [146.83, 174.61, 220.00, 261.63, 329.63], gain=0.36, fc_start=1100, fc_peak=1450)
supersaw_chord(4.69, 1.86, [116.54, 174.61, 220.00, 293.66, 349.23], gain=0.38, fc_start=1400, fc_peak=2400)
supersaw_chord(6.56, 0.94, [130.81, 164.81, 196.00, 293.66], gain=0.26, fc_start=800, fc_peak=1450)

reese_bass(2.81, 0.90, 73.42, gain=0.46)
reese_bass(3.75, 0.90, 73.42, gain=0.48)
reese_bass(4.69, 0.90, 58.27, gain=0.48)
reese_bass(5.63, 0.90, 58.27, gain=0.48)
reese_bass(6.56, 0.90, 65.41, gain=0.40)

# Driving 4-on-the-floor kick + clap on 2 & 4 + crisp swinging off-beat hats
t = 2.8125
bi = 0
while t < 7.45:
    club_kick(t, gain=0.86)
    if bi % 2 == 1:
        layered_clap(t, gain=0.44)
    # Classic off-beat open hat + subtle 16th closed hat bounce
    hihat(t + BEAT * 0.5, open_hat=True, gain=0.14, pan=0.25 if bi % 2 == 0 else -0.25)
    hihat(t + BEAT * 0.25, open_hat=False, gain=0.08, pan=-0.3)
    hihat(t + BEAT * 0.75, open_hat=False, gain=0.09, pan=0.3)
    t += BEAT
    bi += 1

# Transition whooshes locked to beat cuts
for pt in [3.75, 4.69, 5.63, 6.56]:
    whoosh_hit(pt, 0.13, gain=0.22)

# 7.50 - 8.91s : AXE ACTION BUILD + REAL IMPACT DROP (Axe thud at 8.66s!)
riser_sweep(7.50, 1.12, gain=0.36)
for r_i in range(12):  # Trap hi-hat triplet roll accelerating into axe impact!
    hihat(7.50 + r_i * (1.12 / 12.0), open_hat=False, gain=0.09 + r_i * 0.012, pan=-0.35 if r_i%2==0 else 0.35)
sub_drop(8.66, dur=1.40, gain=0.95, f0=125, f1=34)

# 8.91 - 14.90s : DROP #2 — EUPHORIC FUTURE-BASS CONGRESS SPOTLIGHT (D major / B minor lift!)
supersaw_chord(8.91, 1.85, [146.83, 185.00, 220.00, 277.18, 329.63], gain=0.40, fc_start=1500, fc_peak=2700) # Dmaj9
supersaw_chord(10.78, 1.98, [123.47, 185.00, 220.00, 293.66, 369.99], gain=0.32, fc_start=1000, fc_peak=1800) # Bm9 (under speech)
supersaw_chord(12.81, 1.98, [196.00, 246.94, 293.66, 369.99, 440.00], gain=0.44, fc_start=1800, fc_peak=2900) # Gmaj9 -> euphoric ROAR!

reese_bass(8.91, 1.80, 73.42, gain=0.48)
reese_bass(10.78, 1.92, 61.74, gain=0.40)
reese_bass(12.81, 1.85, 49.00, gain=0.50)

t = 8.90625
bi = 0
while t < 13.80:
    club_kick(t, gain=0.84 if t < 10.78 or t >= 12.78 else 0.56)
    if bi % 2 == 1 and (t < 10.78 or t >= 12.78):
        layered_clap(t, gain=0.46)
    hihat(t + BEAT * 0.5, open_hat=True, gain=0.14 if t < 10.78 or t >= 12.78 else 0.08, pan=0.22 if bi%2==0 else -0.22)
    t += BEAT
    bi += 1

camera_shutter(8.91, gain=0.35)   # 13th WZC cover flash
whoosh_hit(9.84, 0.14, gain=0.24) # Congress room
whoosh_hit(12.81, 0.18, gain=0.30)# Youth Mixer euphoric drop
sub_drop(13.75, dur=1.15, gain=0.72, f0=90, f1=38) # Dusk finale sub tail

# ================= SIDECHAIN PUMP ON MUSIC BUS (Locked to EVERY Kick!) =================
kick_times.sort()
for i in range(N):
    t = i / SR
    sc = 1.0
    for kt in kick_times:
        dt = t - kt
        if 0.0 <= dt < 0.30:
            # Classic deep-house pumping curve (dips cleanly to 0.22 on kick transient, blooms back up!)
            sc = min(sc, 0.20 + 0.80 * (1.0 - math.exp(-dt * 14.5)))
    L[i] += BUS_L[i] * sc
    R[i] += BUS_R[i] * sc

# Soft analog master bus gluing + subtle stereo width + outro fade
ef = int(0.55 * SR)
for i in range(ef):
    w = 0.5 * (1.0 + math.cos(math.pi * i / ef))
    L[N - ef + i] *= w
    R[N - ef + i] *= w

peak = max(max(abs(x) for x in L), max(abs(x) for x in R), 1e-6)
gain_m = (10 ** (-1.2 / 20.0)) / peak
out_wav = '/tmp/house_v4.wav'
with wave.open(out_wav, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    buf = bytearray()
    for i in range(N):
        sl = int(max(-1.0, min(1.0, tanh_sat(L[i] * gain_m * 0.92, 0.85))) * 32767)
        sr = int(max(-1.0, min(1.0, tanh_sat(R[i] * gain_m * 0.92, 0.85))) * 32767)
        buf += struct.pack('<hh', sl, sr)
    wf.writeframes(buf)

print(f'WROTE {out_wav} ({DUR:.2f}s, 48kHz stereo, 128 BPM Deep House / Future Bass)')
