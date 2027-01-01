import re, json, os, subprocess, urllib.request, concurrent.futures

FOLDER = '1A2_aDX6NTU3V5tPaM9yXDIPM5QBVZ4Un'
NEED = {
    'IMG_5088.MOV', 'IMG_5093.MOV', 'IMG_5086.MOV', 'IMG_5077.MOV',
    'IMG_5084.MOV', 'IMG_5079.MOV', 'IMG_5074.MOV', 'IMG_5096.MOV',
    'IMG_5095.MOV', 'IMG_5098.MOV', 'IMG_5097.MOV', 'IMG_5076.MOV',
}

req = urllib.request.Request(f'https://drive.google.com/embeddedfolderview?id={FOLDER}#list',
                             headers={'User-Agent': 'Mozilla/5.0'})
ef = urllib.request.urlopen(req, timeout=20).read().decode('utf-8', errors='replace')
entries = re.findall(r'<a[^>]+href="https://drive\.google\.com/file/d/([^/]+)/view[^"]*"[^>]*>.*?<div class="flip-entry-title">([^<]+)</div>', ef, re.S)
files = [(fid, name) for fid, name in entries if name in NEED]
print(f'Matched {len(files)} needed clips')

# Fetch API key once from first file's /preview
p_req = urllib.request.Request(f'https://drive.google.com/file/d/{files[0][0]}/preview',
                               headers={'User-Agent': 'Mozilla/5.0'})
p_html = urllib.request.urlopen(p_req, timeout=20).read().decode('utf-8', errors='replace')
KEY = re.search(r'"(AIza[0-9A-Za-z_\-]{30,})","https://workspacevideo-pa\.googleapis\.com"', p_html).group(1)

def dl_url(u, dest):
    rq = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://drive.google.com/'})
    with urllib.request.urlopen(rq, timeout=90) as r, open(dest, 'wb') as out:
        while True:
            ch = r.read(262144)
            if not ch: break
            out.write(ch)

def fetch_one(pair):
    fid, name = pair
    base = os.path.splitext(name)[0]
    out_mp4 = f'/tmp/clips/{base}.mp4'
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 50000:
        return f'{base} cached'
    api = f'https://workspacevideo-pa.googleapis.com/v1/drive/media/{fid}/playback?key={KEY}'
    rq = urllib.request.Request(api, headers={'User-Agent': 'Mozilla/5.0', 'Referer': f'https://drive.google.com/file/d/{fid}/preview', 'Origin': 'https://drive.google.com'})
    resp = json.loads(urllib.request.urlopen(rq, timeout=25).read().decode('utf-8'))
    pr = json.loads(resp['mediaStreamingData']['serializedHouseBrandPlayerResponse'])
    sd = pr['streamingData']
    vc = sorted([f for f in sd.get('adaptiveFormats', []) if f.get('mimeType','').startswith('video/mp4') and 'avc1' in f.get('mimeType','') and f.get('url')],
                key=lambda x: (x.get('height',0)*x.get('width',0), x.get('bitrate',0)), reverse=True)
    ac = sorted([f for f in sd.get('adaptiveFormats', []) if f.get('mimeType','').startswith('audio/mp4') and f.get('url')],
                key=lambda x: x.get('bitrate',0), reverse=True)
    pc = sorted([f for f in sd.get('formats', []) if f.get('url') and f.get('mimeType','').startswith('video/mp4')],
                key=lambda x: (x.get('height',0)*x.get('width',0), x.get('bitrate',0)), reverse=True)
    v_area = vc[0]['width']*vc[0]['height'] if vc else 0
    p_area = pc[0]['width']*pc[0]['height'] if pc else 0
    if vc and ac and v_area > p_area:
        vp, ap = f'/tmp/clips/{base}_v.mp4', f'/tmp/clips/{base}_a.m4a'
        dl_url(vc[0]['url'], vp); dl_url(ac[0]['url'], ap)
        subprocess.run(['ffmpeg','-y','-i',vp,'-i',ap,'-c','copy','-movflags','+faststart',out_mp4],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        os.remove(vp); os.remove(ap)
        return f'{base} {vc[0]["width"]}x{vc[0]["height"]} OK'
    dl_url(pc[0]['url'], out_mp4)
    return f'{base} prog {pc[0]["width"]}x{pc[0]["height"]} OK'

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for msg in ex.map(fetch_one, files):
        print(' ', msg)
