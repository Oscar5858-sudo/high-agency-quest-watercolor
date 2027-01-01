"""
Master assembly script for "Not Automatic" — Zaal's Singapore Day 1 (POIDH #1640)
Output: 1080x1920 (9:16), 30.000 fps, 444 frames = 14.800s, H.264 High + AAC 256k stereo.
All footage exclusively from Zaal's Day 1 Google Drive folder. Zero face/voice alteration.
"""
import os, subprocess, json

OUT_MP4 = 'public/singapore_day1_final.mp4'
os.makedirs('public', exist_ok=True)
os.makedirs('/tmp/seg', exist_ok=True)

SERIF_I = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf'
SERIF_B = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf'
SANS_R  = '/usr/share/fonts/truetype/noto/NotoSansDisplay-Regular.ttf'
SANS_B  = '/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf'

# Subtle unified cinematic color grade (natural skin tones, rich indigo shadows, warm highlights)
GRADE = (
    "eq=contrast=1.06:saturation=1.08:brightness=0.005,"
    "colorbalance=rs=-0.018:gs=-0.008:bs=0.025:rm=0.008:gm=0.002:bm=-0.008:rh=0.024:gh=0.008:bh=-0.018,"
    "unsharp=3:3:0.32:3:3:0.0,"
    "vignette=PI/6.5"
)

def esc(txt):
    return (txt.replace("\\", "\\\\")
               .replace(":", "\\:")
               .replace("'", "\u2019")
               .replace("%", "\\%"))

def dt(font, text, size, x, y, color='white', alpha_expr='1', shadow=True, border=0):
    s = (f"drawtext=fontfile='{font}':text='{esc(text)}':fontsize={size}:"
         f"fontcolor={color}:alpha='{alpha_expr}':x={x}:y={y}")
    if shadow:
        s += ":shadowcolor=black@0.72:shadowx=0:shadowy=3"
    if border > 0:
        s += f":borderw={border}:bordercolor=black@0.45"
    return s

def fade_alpha(t_in, t_out, fi=0.18, fo=0.18):
    # Safe nested min/max alpha envelope (0..1)
    return f"if(lt(t,{t_in}),0,if(lt(t,{t_in+fi}),(t-{t_in})/{fi},if(lt(t,{t_out-fo}),1,if(lt(t,{t_out}),({t_out}-t)/{fo},0))))"

# Shot definitions: exact frame counts summing to 444 frames = 14.800s @ 30fps
SHOTS = [
    # 1. Cold-open hook: motionless orange-shirted driver in glowing blue monorail cockpit
    {
        'id': 's01_cockpit',
        'file': '/tmp/clips/IMG_5088.mp4',
        'ss': 76.08, 'frames': 84,  # 2.80s
        'crop_w': 1080, 'crop_h': 1920,
        'zoom': (1.02, 1.09, 0.52, 0.44),  # gentle push-in toward driver & glowing dash
        'audio_gain': 1.55, 'audio_mode': 'speech',
        'overlays': [
            dt(SANS_R, "SINGAPORE  \u00b7  SENTOSA MONORAIL", 28, "76", "148",
               "white@0.88", fade_alpha(0.08, 2.75, 0.25, 0.25)),
            dt(SANS_B, "Oh, it\u2019s automatic.", 58, "(w-text_w)/2", "h-390",
               "white", fade_alpha(0.12, 1.48, 0.14, 0.14)),
            dt(SANS_B, "He didn\u2019t touch anything.", 56, "(w-text_w)/2", "h-390",
               "white", fade_alpha(1.48, 2.78, 0.12, 0.16)),
        ],
    },
    # 2. Match cut (blue cockpit LED -> glowing blue robot luggage screen 100%)
    {
        'id': 's02_robot',
        'file': '/tmp/clips/IMG_5077.mp4',
        'ss': 0.55, 'frames': 23,  # 0.767s
        'zoom': (1.00, 1.08, 0.55, 0.46),
        'audio_gain': 0.45, 'audio_mode': 'ambient',
        'overlays': [
            dt(SERIF_I, "Automatic.", 78, "(w-text_w)/2", "220",
               "white", fade_alpha(0.04, 0.74, 0.10, 0.12)),
        ],
    },
    # 3. Color-graphic cut: red & green MRT platform arrows
    {
        'id': 's03_mrt',
        'file': '/tmp/clips/IMG_5084.mp4',
        'ss': 1.55, 'frames': 24,  # 0.80s
        'zoom': (1.02, 1.07, 0.48, 0.55),
        'audio_gain': 0.40, 'audio_mode': 'ambient',
        'overlays': [
            dt(SANS_B, "RED \u00b7 IN     GREEN \u00b7 OUT", 34, "(w-text_w)/2", "220",
               "white@0.95", fade_alpha(0.04, 0.78, 0.10, 0.12)),
        ],
    },
    # 4. Deadpan stillness beat: tighter crop on driver + 0.50s music silence drop!
    {
        'id': 's04_wait',
        'file': '/tmp/clips/IMG_5088.mp4',
        'ss': 78.88, 'frames': 15,  # 0.50s
        'zoom': (1.16, 1.18, 0.58, 0.40),
        'audio_gain': 0.55, 'audio_mode': 'ambient',
        'overlays': [
            dt(SERIF_I, "\u2026wait.", 72, "(w-text_w)/2", "h-390",
               "#FFD7A8", fade_alpha(0.04, 0.48, 0.08, 0.08)),
        ],
    },
    # 5. COMEDIC SMASH CUT: bus interior out of pocket darkness!
    {
        'id': 's05_bus',
        'file': '/tmp/clips/IMG_5072.mp4',
        'ss': 29.22, 'frames': 75,  # 2.50s
        'zoom': (1.02, 1.07, 0.50, 0.48),
        'audio_gain': 1.50, 'audio_mode': 'speech',
        'overlays': [
            dt(SANS_B, "Guys, I hit my head on this.", 54, "(w-text_w)/2", "h-390",
               "white", fade_alpha(0.28, 2.40, 0.14, 0.16)),
        ],
    },
    # 6. UNEXPECTED MID-POINT VISUAL TWIST: Giant Super Mario towering over glass!
    {
        'id': 's06_mario',
        'file': '/tmp/clips/IMG_5086.mp4',
        'ss': 1.85, 'frames': 21,  # 0.70s
        'zoom': (1.04, 1.14, 0.46, 0.52),
        'audio_gain': 0.35, 'audio_mode': 'ambient',
        'overlays': [
            dt(SANS_R, "ALSO DAY ONE", 30, "(w-text_w)/2", "210",
               "white@0.90", fade_alpha(0.05, 0.68, 0.10, 0.10)),
        ],
    },
    # 7. COLOR RHYME (orange shirt -> orange socks!) + CUT ON ACTION axe throw + REAL WOOD THUD!
    {
        'id': 's07_axe',
        'file': '/tmp/clips/IMG_5093.mp4',
        'ss': 11.55, 'frames': 44,  # 1.467s (real thud at src 12.70s -> shot 1.15s -> global ~9.21s!)
        'zoom': (1.00, 1.06, 0.48, 0.52),
        'audio_gain': 1.75, 'audio_mode': 'fx_lcut',  # loud real wood THUD!
        'overlays': [],  # Pure kinetic cinema — zero text clutter!
    },
    # 8. Emotional pivot: serene wide pan across the 13th WZC conference room (natural quiet room pause!)
    {
        'id': 's08_room',
        'file': '/tmp/clips/IMG_5095.mp4',
        'ss': 5.05, 'frames': 30,  # 1.00s (natural -48dB pause, no chopped speech!)
        'zoom': (1.00, 1.05, 0.50, 0.45),
        'audio_gain': 0.80, 'audio_mode': 'ambient',
        'overlays': [
            dt(SANS_R, "13TH WORLD ZOROASTRIAN CONGRESS", 30, "(w-text_w)/2", "210",
               "white@0.90", fade_alpha(0.08, 0.96, 0.16, 0.14)),
        ],
    },
    # 9. HUMAN PAYOFF: page 37 smiling circular portrait of Zaal Panthaki!
    {
        'id': 's09_booklet',
        'file': '/tmp/clips/IMG_5096.mp4',
        'ss': 5.40, 'frames': 61,  # 2.033s
        'zoom': (1.06, 1.15, 0.50, 0.62),  # push straight onto Zaal Panthaki's smiling circular portrait
        'audio_gain': 2.25, 'audio_mode': 'speech',
        'overlays': [
            dt(SANS_B, "The booklet. Let\u2019s go.", 54, "(w-text_w)/2", "h-360",
               "white", fade_alpha(0.18, 1.92, 0.14, 0.18)),
        ],
    },
    # 10. Living community: glowing Youth Mixer welcome screen + laughing delegates!
    {
        'id': 's10_mixer',
        'file': '/tmp/clips/IMG_5098.mp4',
        'ss': 3.95, 'frames': 39,  # 1.30s
        'zoom': (1.02, 1.07, 0.52, 0.46),
        'audio_gain': 0.65, 'audio_mode': 'ambient',
        'overlays': [
            dt(SANS_R, "YOUTH MIXER  \u00b7  SINGAPORE 2026", 30, "(w-text_w)/2", "210",
               "white@0.90", fade_alpha(0.10, 1.24, 0.16, 0.16)),
        ],
    },
    # 11. Serene dusk river finale + clean editorial title + honest AI agent credit
    {
        'id': 's11_river',
        'file': '/tmp/clips/IMG_5097.mp4',
        'ss': 0.50, 'frames': 28,  # 0.933s  (Total frames: 84+23+24+15+75+21+44+30+61+39+28 = 444 = 14.800s!)
        'zoom': (1.02, 1.08, 0.50, 0.42),
        'audio_gain': 0.35, 'audio_mode': 'ambient',
        'fade_out': 0.38,
        'overlays': [
            dt(SERIF_B, "Not automatic.", 88, "(w-text_w)/2", "290",
               "white", fade_alpha(0.06, 0.92, 0.16, 0.25)),
            dt(SANS_R, "SINGAPORE  \u00b7  DAY 1  \u00b7  13TH WZC", 28, "(w-text_w)/2", "404",
               "white@0.90", fade_alpha(0.12, 0.92, 0.16, 0.25)),
            dt(SANS_R, "Clips: Zaal Panthaki   \u00b7   Edit & score: AI agent", 23, "(w-text_w)/2", "h-175",
               "white@0.76", fade_alpha(0.16, 0.92, 0.16, 0.25)),
        ],
    },
]

total_frames = sum(s['frames'] for s in SHOTS)
print(f"Total shots: {len(SHOTS)} | Total frames: {total_frames} | Duration: {total_frames/30:.3f}s")

seg_paths = []
clip_meta = []
cur_t = 0.0

for idx, s in enumerate(SHOTS):
    dur = s['frames'] / 30.0
    out_v = f"/tmp/seg/{idx:02d}_{s['id']}.mp4"
    seg_paths.append(out_v)
    z0, z1, ax, ay = s['zoom']

    # Smooth silky push-in via scale + crop with linear time progress
    # Use a fixed 1.2x supersample base, then animate crop window cleanly
    W_SUP, H_SUP = 1320, 2346
    w_expr = f"trunc({W_SUP}/({z0}+({z1-z0:.4f})*t/{dur:.4f})/2)*2"
    h_expr = f"trunc({H_SUP}/({z0}+({z1-z0:.4f})*t/{dur:.4f})/2)*2"
    x_expr = f"(iw-ow)*{ax}"
    y_expr = f"(ih-oh)*{ay}"

    # Fallback-proof approach: zoompan smoothly evaluated on normalized 30fps stream
    # Note: zoompan with fps=30 and d=1 works cleanly on video input with exact frame count!
    vf_parts = [
        "fps=30",
        f"scale={W_SUP}:{H_SUP}:force_original_aspect_ratio=increase:flags=lanczos",
        f"crop={W_SUP}:{H_SUP}",
        (f"zoompan=z='{z0}+({z1-z0:.4f})*(on/{max(1,s['frames']-1)})'"
         f":x='(iw-iw/zoom)*{ax}':y='(ih-ih/zoom)*{ay}':d=1:s=1080x1920:fps=30"),
        GRADE,
    ]
    # Add gentle subtle dark scrim ONLY at bottom when captions exist (keeps text cinema-crisp without boxes!)
    has_bottom = any('h-3' in ov or 'h-175' in ov for ov in s['overlays'])
    has_top = any('"148"' in ov or '"210"' in ov or '"220"' in ov or '"290"' in ov for ov in s['overlays'])
    post_parts = list(s['overlays'])
    if s.get('fade_out'):
        fo = s['fade_out']
        post_parts.append(f"fade=t=out:st={max(0, dur-fo):.3f}:d={fo:.3f}")
    if idx == 0:
        post_parts.append("fade=t=in:st=0:d=0.18")
    post_parts.append("format=yuv420p")

    # Build filter_complex with feathered PNG gradient scrims (zero visible rectangle edges!)
    inputs = ['-ss', f"{s['ss']:.3f}", '-i', s['file']]
    fc_steps = [f"[0:v]{','.join(vf_parts)}[base]"]
    cur = '[base]'
    inp_idx = 1
    if has_top:
        inputs += ['-loop', '1', '-i', '/tmp/scrim_top.png']
        fc_steps.append(f"{cur}[{inp_idx}:v]overlay=0:0:shortest=1[t{inp_idx}]")
        cur = f'[t{inp_idx}]'
        inp_idx += 1
    if has_bottom:
        inputs += ['-loop', '1', '-i', '/tmp/scrim_bottom.png']
        fc_steps.append(f"{cur}[{inp_idx}:v]overlay=0:H-h:shortest=1[b{inp_idx}]")
        cur = f'[b{inp_idx}]'
        inp_idx += 1
    fc_steps.append(f"{cur}{','.join(post_parts)}[vout]")

    cmd = [
        'ffmpeg', '-y',
        *inputs,
        '-frames:v', str(s['frames']),
        '-filter_complex', ';'.join(fc_steps),
        '-map', '[vout]',
        '-an',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-r', '30', '-video_track_timescale', '15360',
        out_v
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ERROR rendering {s['id']}:\n{r.stderr[-1500:]}")
        raise SystemExit(1)

    # Extract corresponding raw audio track to 48kHz stereo WAV
    aud_wav = f"/tmp/seg/{idx:02d}_{s['id']}.wav"
    af_list = []
    if s['audio_mode'] == 'speech':
        af_list.append("highpass=f=85,lowpass=f=11000,acompressor=threshold=-20dB:ratio=3:attack=8:release=120")
    elif s['audio_mode'] == 'fx_lcut':
        af_list.append("highpass=f=55,acompressor=threshold=-16dB:ratio=2.5:attack=4:release=80")
    else:
        af_list.append("highpass=f=80,lowpass=f=9000")
    af_list.append(f"volume={s['audio_gain']}")
    af_list.append("afade=t=in:st=0:d=0.025")
    af_list.append(f"afade=t=out:st={max(0, dur-0.035):.3f}:d=0.035")
    subprocess.run([
        'ffmpeg', '-y',
        '-ss', f"{s['ss']:.3f}", '-t', f"{dur:.4f}",
        '-i', s['file'],
        '-vn', '-ac', '2', '-ar', '48000',
        '-af', ",".join(af_list),
        aud_wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    clip_meta.append({
        'index': idx + 1,
        'id': s['id'],
        'sourceFile': os.path.basename(s['file']),
        'srcStart': round(s['ss'], 2),
        'srcEnd': round(s['ss'] + dur, 2),
        'outStart': round(cur_t, 2),
        'outEnd': round(cur_t + dur, 2),
        'frames': s['frames'],
        'audioMode': s['audio_mode'],
    })
    print(f"  [{idx+1:02d}/{len(SHOTS)}] {s['id']:14s} | {os.path.basename(s['file'])} {s['ss']:5.2f}->{s['ss']+dur:5.2f}s | out {cur_t:5.2f}->{cur_t+dur:5.2f}s ({s['frames']}f)")
    cur_t += dur

# Concatenate all video segments cleanly (exact frame-locked stream copy)
list_txt = '/tmp/seg/concat.txt'
with open(list_txt, 'w') as f:
    for p in seg_paths:
        f.write(f"file '{p}'\n")
video_only = '/tmp/video_master.mp4'
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', list_txt, '-c', 'copy', video_only],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Concatenate real clip audio track
aud_txt = '/tmp/seg/aud_concat.txt'
with open(aud_txt, 'w') as f:
    for idx, s in enumerate(SHOTS):
        f.write(f"file '/tmp/seg/{idx:02d}_{s['id']}.wav'\n")
real_audio = '/tmp/real_audio_master.wav'
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', aud_txt, '-ar', '48000', '-ac', '2', real_audio],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Add subtle natural axe thud L-cut tail (0.28s overhang into Congress room cut!)
axe_tail = '/tmp/seg/axe_lcut.wav'
subprocess.run([
    'ffmpeg', '-y', '-ss', '12.66', '-t', '0.50', '-i', '/tmp/clips/IMG_5093.mp4',
    '-vn', '-ac', '2', '-ar', '48000',
    '-af', 'highpass=f=60,lowpass=f=3200,volume=0.85,afade=t=in:st=0:d=0.01,afade=t=out:st=0.08:d=0.40',
    axe_tail
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Compute ducked music volume curve: music ALWAYS ducks 14-16 dB under speech!
# Speech windows (global timeline):
#   0.00 - 2.80s (IMG_5088 cockpit)   -> music -15 dB (0.18)
#   2.80 - 4.35s (Robot + MRT)        -> music -5 dB  (0.56)
#   4.35 - 4.85s (...wait. silence)   -> music -40 dB (0.01)
#   4.85 - 7.35s (IMG_5072 bus speech)-> music -15 dB (0.18)
#   7.35 - 9.50s (Mario + Axe throw)  -> music -4 dB  (0.63)
#   9.50 - 10.50s (WZC room bloom)    -> music -4 dB  (0.63)
#  10.50 - 12.55s (Booklet speech)    -> music -14 dB (0.20)
#  12.55 - 14.80s (Mixer + dusk)      -> music -2 dB  (0.79)
vol_expr = (
    "if(lt(t,2.78),0.19,"
    "if(lt(t,4.35),0.56,"
    "if(lt(t,4.85),0.01,"
    "if(lt(t,7.32),0.19,"
    "if(lt(t,10.48),0.64,"
    "if(lt(t,12.52),0.21,"
    "0.78))))))"
)

# Mix: real clip audio + axe L-cut tail delayed to 9.16s + ducked original score -> broadcast loudnorm!
final_audio = '/tmp/final_audio.wav'
fc_aud = (
    f"[0:a]aresample=48000,apad=pad_dur=15[ra];"
    f"[1:a]aresample=48000,adelay=9160|9160,apad=pad_dur=15[axe];"
    f"[2:a]aresample=48000,volume='{vol_expr}':eval=frame,apad=pad_dur=15[mus];"
    f"[ra][axe][mus]amix=inputs=3:normalize=0:dropout_transition=0,"
    f"atrim=0:14.80,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
)
r = subprocess.run([
    'ffmpeg', '-y',
    '-i', real_audio,
    '-i', axe_tail,
    '-i', '/tmp/original_score.wav',
    '-filter_complex', fc_aud,
    '-map', '[aout]',
    '-ar', '48000', '-ac', '2',
    final_audio
], capture_output=True, text=True)
if r.returncode != 0:
    print("AUDIO MIX ERR:\n", r.stderr[-1500:])
    raise SystemExit(1)

# Final mux to H.264 High + AAC 256kbps + faststart (social-ready!)
subprocess.run([
    'ffmpeg', '-y',
    '-i', video_only,
    '-i', final_audio,
    '-c:v', 'copy',
    '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
    '-shortest', '-movflags', '+faststart',
    OUT_MP4
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

# Write clean EDL metadata for our delivery app
with open('public/edl_manifest.json', 'w') as f:
    json.dump({
        'title': 'Not Automatic',
        'subtitle': "Zaal's Singapore Day 1 — 13th World Zoroastrian Congress",
        'durationSeconds': round(total_frames / 30.0, 3),
        'resolution': '1080x1920',
        'fps': 30,
        'frames': total_frames,
        'bountyUrl': 'https://poidh.xyz/base/bounty/1640',
        'folderUrl': 'https://drive.google.com/drive/folders/1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un',
        'music': {
            'title': 'Autopilot & Breath',
            'artist': 'Original Procedural Score (Python DSP)',
            'source': 'Synthesized in pure Python stdlib (48kHz stereo, zero samples)',
            'licence': 'Original work — 100% cleared for commercial & social use (CC0)',
        },
        'shots': clip_meta,
    }, f, indent=2)

# Verify output
sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"\nDONE! {OUT_MP4} ({sz:.2f} MB)")
