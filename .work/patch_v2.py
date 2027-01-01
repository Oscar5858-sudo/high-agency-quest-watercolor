with open('.work/render_video.py', 'r') as f:
    src = f.read()

# 1. Clean start of IMG_5088 (skip "closed" syllable) + continuous deadpan beat
src = src.replace("'ss': 75.82, 'frames': 84", "'ss': 76.08, 'frames': 84")
src = src.replace("'ss': 78.62, 'frames': 15", "'ss': 78.88, 'frames': 15")

# 2. Tighten booklet push-in slightly onto Zaal Panthaki's circular portrait
src = src.replace("'zoom': (1.00, 1.09, 0.50, 0.56)", "'zoom': (1.06, 1.15, 0.50, 0.62)")

# 3. Move "Not automatic." + subtitle up into the clean dusk sky (zero visual clash with shophouses!)
src = src.replace(
    'dt(SERIF_B, "Not automatic.", 84, "(w-text_w)/2", "h*0.42",',
    'dt(SERIF_B, "Not automatic.", 88, "(w-text_w)/2", "290",'
)
src = src.replace(
    'dt(SANS_R, "SINGAPORE  \\u00b7  DAY 1  \\u00b7  13TH WZC", 27, "(w-text_w)/2", "h*0.42+108",',
    'dt(SANS_R, "SINGAPORE  \\u00b7  DAY 1  \\u00b7  13TH WZC", 28, "(w-text_w)/2", "404",'
)

# 4. Also tighten "Automatic." & "RED/GREEN" & "ALSO DAY ONE" & "YOUTH MIXER" vertically so all sit in serene breathing space
src = src.replace('dt(SANS_R, "ALSO DAY ONE", 28, "(w-text_w)/2", "200",', 'dt(SANS_R, "ALSO DAY ONE", 30, "(w-text_w)/2", "210",')
src = src.replace('dt(SANS_R, "13TH WORLD ZOROASTRIAN CONGRESS", 28, "(w-text_w)/2", "200",', 'dt(SANS_R, "13TH WORLD ZOROASTRIAN CONGRESS", 30, "(w-text_w)/2", "210",')
src = src.replace('dt(SANS_R, "YOUTH MIXER  \\u00b7  SINGAPORE 2026", 28, "(w-text_w)/2", "200",', 'dt(SANS_R, "YOUTH MIXER  \\u00b7  SINGAPORE 2026", 30, "(w-text_w)/2", "210",')

# 5. Move bus caption slightly higher & crisp for Reels/Shorts safe zone (above UI buttons!)
src = src.replace('"h-340"', '"h-390"')
src = src.replace('"h-360"', '"h-390"')
src = src.replace('"h-310"', '"h-360"')

# 6. Replace flat drawbox scrims with silky feathered PNG gradient overlays!
old_block = '''    has_bottom = any('h-3' in ov or 'h-175' in ov for ov in s['overlays'])
    if has_bottom:
        vf_parts.append("drawbox=x=0:y=ih-470:w=iw:h=470:color=black@0.18:t=fill")
    has_top = any('"148"' in ov or '"200"' in ov or '"220"' in ov for ov in s['overlays'])
    if has_top:
        vf_parts.append("drawbox=x=0:y=0:w=iw:h=340:color=black@0.14:t=fill")

    vf_parts.extend(s['overlays'])
    if s.get('fade_out'):
        fo = s['fade_out']
        vf_parts.append(f"fade=t=out:st={max(0, dur-fo):.3f}:d={fo:.3f}")
    if idx == 0:
        vf_parts.append("fade=t=in:st=0:d=0.18")
    vf_parts.append("format=yuv420p")

    vf = ",".join(vf_parts)

    # Render video segment (no audio yet — we mix a dedicated precision multi-track audio master!)
    cmd = [
        'ffmpeg', '-y',
        '-ss', f"{s['ss']:.3f}",
        '-i', s['file'],
        '-frames:v', str(s['frames']),
        '-vf', vf,
        '-an',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-r', '30', '-video_track_timescale', '15360',
        out_v
    ]'''

new_block = '''    has_bottom = any('h-3' in ov or 'h-175' in ov for ov in s['overlays'])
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
    ]'''

assert old_block in src, "old_block not found!"
src = src.replace(old_block, new_block)
with open('.work/render_video.py', 'w') as f:
    f.write(src)
print('Patched v2 OK')
