"""Render dec30.json with toon3.html (parallel frame capture), then append the game outro.
Usage: python qissati/samples/render_dec30.py [video ids]   env: CHROME=/path/to/chrome JOBS=4 TEMPO=1.08"""
import sys, os, json, pathlib, subprocess, shutil
from concurrent.futures import ProcessPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'pipeline'))
sys.modules.setdefault('media', type(sys)('media')); sys.modules['media'].tts = None  # no TTS fallback here
import make_toon as m
from playwright.sync_api import sync_playwright
FPS = m.FPS; JOBS = int(os.environ.get('JOBS', 4)); TEMPO = os.environ.get('TEMPO', '1.08'); sh = m.sh

def frames(a):
    page, out, i0, i1 = a
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=os.environ.get('CHROME')); pg = br.new_page(viewport={'width': 1080, 'height': 1920})
        pg.goto(page); pg.evaluate('Promise.all([...document.fonts].map(f=>f.load()))'); st = pg.locator('#st')
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for i in range(i0, i1):
            pg.evaluate(f'render({i / FPS})'); ff.stdin.write(st.screenshot(type='jpeg', quality=92))
        ff.stdin.close(); ff.wait(); br.close()
    return out

def build(v):
    w = ROOT / 'build_toon' / v['id']; shutil.rmtree(w, ignore_errors=True); w.mkdir(parents=True)
    B, au, ev, t = [], [], [], .12
    for i, b in enumerate(v['beats']):
        f = str(w / f'b{i}.wav'); sh('ffmpeg', '-y', '-loglevel', 'error', '-i', str(ROOT / 'qissati/toon/audio' / b['audio']), '-af', f'atempo={TEMPO}', '-ar', '24000', '-ac', '1', f)
        d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
        ws = b['say'].split(); s = [x * d for x in b['wt']] + [d]
        B.append(dict(who=b['who'], t0=round(t, 3), t1=round(t + d, 3), env=m.envelope(f, d), words=[[s[k], s[k + 1], x] for k, x in enumerate(ws)], rtl=True, card=b['card'], cheer=bool(b.get('cheer'))))
        au.append((f, t)); seen = set()
        for o in b['card']['board']['ops']:  # soft pops on visual events
            if o.get('f') and not o.get('out') and round(o['f'], 2) not in seen: seen.add(round(o['f'], 2)); ev.append((t + o['f'] * d, 520 + 60 * (len(seen) % 6)))
        if b.get('cheer'): ev += [(t + .92 * d, 1318), (t + .92 * d + .07, 1976)]
        t += d + b['gap']
    dur = round(t + .4, 2); n = round(dur * FPS)
    data = dict(beats=B, headline=v['headline'], teaser=None, teacher=None, dur=dur)
    pg = w / 'page.html'; pg.write_text((ROOT / 'qissati/toon3.html').read_text().replace('<script>', '<script>window.DATA=' + json.dumps(data, ensure_ascii=False) + ';', 1).replace('../assets/', (ROOT / 'assets').as_uri() + '/'))
    cut = [n * j // JOBS for j in range(JOBS + 1)]
    with ProcessPoolExecutor(JOBS) as ex: parts = list(ex.map(frames, [(pg.as_uri(), str(w / f'p{j}.mp4'), cut[j], cut[j + 1]) for j in range(JOBS)]))
    (w / 'l.txt').write_text(''.join(f"file '{x}'\n" for x in parts)); sh('ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(w / 'l.txt'), '-c', 'copy', str(w / 'v.mp4'))
    sh(sys.executable, str(m.MUSIC), str(w / 'music.wav'), str(dur), '')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(w / 'v.mp4'), '-i', str(w / 'music.wav')]; fl = [f'[1:a]volume={m.MUSIC_VOL}[m]']
    for f, _ in au: cmd += ['-i', f]
    for _, h in ev: cmd += ['-f', 'lavfi', '-i', f'sine=frequency={h}:duration=0.2']
    for j, (_, o) in enumerate(au): fl.append(f'[{j + 2}:a]volume=1.6,adelay={int(o * 1000)}:all=1[a{j}]')
    for j, (o, _) in enumerate(ev): fl.append(f'[{j + 2 + len(au)}:a]volume=0.22,afade=t=out:st=0.02:d=0.18,adelay={int(o * 1000)}:all=1[e{j}]')
    k = ['[m]'] + [f'[a{j}]' for j in range(len(au))] + [f'[e{j}]' for j in range(len(ev))]
    fl.append(''.join(k) + f'amix=inputs={len(k)}:normalize=0:duration=first,alimiter=limit=0.95,apad[o]')
    # main + outro in one pass (outro is 48 kHz stereo)
    cmd += ['-i', str(ROOT / 'qissati/outro/outro-lab.mp4')]; z = 2 + len(au) + len(ev)
    fl[-1] = fl[-1].replace('[o]', f',atrim=0:{n / FPS},aresample=48000,aformat=channel_layouts=stereo[o]')
    fl.append(f'[0:v]setsar=1,fps={FPS},format=yuv420p[v0];[{z}:v]setsar=1,fps={FPS},format=yuv420p[v1];[{z}:a]aresample=48000,aformat=channel_layouts=stereo[a_o];[v0][o][v1][a_o]concat=n=2:v=1:a=1[V][A]')
    out = ROOT / 'qissati/renders' / f"{v['id']}.mp4"
    sh(*cmd, '-filter_complex', ';'.join(fl), '-map', '[V]', '-map', '[A]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(out)); print('done', out, dur)

if __name__ == '__main__':
    for v in json.loads((ROOT / 'qissati/samples/dec30.json').read_text()):
        if len(sys.argv) < 2 or v['id'] in sys.argv[1:]: build(v)
