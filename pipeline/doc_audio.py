"""Narration (Edge neural TTS per shot), procedural ambient score, SFX, ducking + mix."""
import os, sys, time, subprocess, pathlib, asyncio
import numpy as np
from scipy.signal import butter, sosfilt, oaconvolve
from scipy.ndimage import uniform_filter1d
from scipy.io import wavfile

SR = 44100
sys.path.insert(0, str(pathlib.Path(__file__).parent))


def probe(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


def load_audio(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def narrate(shots, voice, rate, workdir):
    """Per shot: (samples, words[(start,end,word)]). Falls back to silence + proportional words if TTS is unreachable."""
    import edge_tts
    out = []
    for i, sh in enumerate(shots):
        mp3 = str(pathlib.Path(workdir) / f"vo{i:03d}.mp3")
        words = []
        ok = False
        voices = [voice] * 6 + ["en-US-AndrewNeural"] * 2
        for attempt, vname in enumerate(voices):
            words = []
            try:
                async def go():
                    c = edge_tts.Communicate(sh["say"], vname, rate=rate, boundary="WordBoundary")
                    with open(mp3, "wb") as f:
                        async for ch in c.stream():
                            if ch["type"] == "audio":
                                f.write(ch["data"])
                            elif ch["type"] == "WordBoundary":
                                s = ch["offset"] / 1e7
                                words.append([s, s + ch["duration"] / 1e7, ch["text"]])
                asyncio.run(go())
                if os.path.getsize(mp3) > 2000:
                    ok = True
                    if vname != voice: print("shot", i, "used fallback voice", vname)
                    break
            except Exception as e:
                print("tts retry", i, attempt, type(e).__name__)
                time.sleep(2.5 * (attempt + 1))
        time.sleep(0.6)
        if ok:
            x = load_audio(mp3)
            # trim leading/trailing near-silence but keep a natural breath
            nz = np.where(np.abs(x) > 0.004)[0]
            if len(nz):
                a = max(0, nz[0] - int(0.05 * SR)); b = min(len(x), nz[-1] + int(0.12 * SR))
                lead = a / SR
                x = x[a:b]
                words = [[max(0, s - lead), max(0, e - lead), w] for s, e, w in words]
        else:
            print("TTS unavailable for shot", i, "- silent placeholder")
            n = max(1, len(sh["say"].split()))
            x = np.zeros(int(n * 0.38 * SR), dtype=np.float32)
        dur = len(x) / SR
        toks = sh["say"].split()
        if words and len(words) == len(toks):
            words = [[a, b, t] for (a, b, _), t in zip(words, toks)]
        elif words:
            t0, t1 = words[0][0], words[-1][1]; L = sum(len(t) + 1 for t in toks); c = 0; nw = []
            for t in toks:
                nw.append([t0 + (t1 - t0) * c / L, t0 + (t1 - t0) * (c + len(t)) / L, t]); c += len(t) + 1
            words = nw
        if not words:  # proportional timing by characters
            ws = sh["say"].split(); L = sum(len(w) + 1 for w in ws); c = 0; words = []
            for w in ws:
                words.append([dur * c / L, dur * (c + len(w)) / L, w]); c += len(w) + 1
        out.append((x, words))
    return out


# ------------------------------------------------------------------ music
def _midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)



def score(total_s, seed=7):
    """Slow, dark-but-warm documentary bed: detuned saw pad (A minor loop), sub, sparse bell arpeggio, hall reverb."""
    rng = np.random.default_rng(seed)
    n = int(total_s * SR); t = np.arange(n) / SR
    chords = [[45, 52, 57, 60, 64], [41, 48, 53, 57, 60], [48, 55, 60, 64, 67], [43, 50, 55, 59, 62]]
    chord_len = 8.0
    pad = np.zeros(n, dtype=np.float64)
    nch = int(np.ceil(total_s / chord_len)) + 1
    for k in range(nch):
        s0 = k * chord_len - 1.5; e0 = (k + 1) * chord_len + 1.5
        i0, i1 = max(0, int(s0 * SR)), min(n, int(e0 * SR))
        if i1 <= i0:
            continue
        tt = t[i0:i1]
        env = np.clip(np.minimum((tt - s0) / 3.0, (e0 - tt) / 3.0), 0, 1)
        env = 0.5 - 0.5 * np.cos(np.pi * env)
        layer = np.zeros_like(tt)
        for note in chords[k % 4]:
            f = _midi(note)
            for dt in (-7, 0, 6):  # cents
                ff = f * 2 ** (dt / 1200)
                ph = rng.random()
                layer += 2 * ((tt * ff + ph) % 1.0) - 1  # saw
        pad[i0:i1] += layer * env
    sos = butter(2, 650, btype="low", fs=SR, output="sos")
    pad = sosfilt(sos, pad)
    # slow filter-ish swell via amplitude LFO
    pad *= 0.8 + 0.2 * np.sin(2 * np.pi * t / 16.0)
    sub = np.zeros(n)
    for k in range(nch):
        i0, i1 = int(k * chord_len * SR), min(n, int((k + 1) * chord_len * SR))
        if i1 <= i0:
            continue
        root = _midi(chords[k % 4][0] - 12)
        tt = t[i0:i1]; e = np.minimum(1, np.minimum((tt - tt[0]) / 1.5, (tt[-1] - tt) / 1.5))
        sub[i0:i1] += np.sin(2 * np.pi * root * tt) * e
    # bell arpeggio (sparse)
    bells = np.zeros(n)
    step = 60 / 66.0
    k = 0
    pent = [69, 72, 76, 79, 81, 84]
    while k * step < total_s - 2:
        if rng.random() < 0.55:
            ch = chords[int((k * step) // chord_len) % 4]
            note = [x + 12 for x in ch][int(rng.integers(0, len(ch)))] + 12 * int(rng.integers(0, 2))
            f = _midi(note); L = int(2.8 * SR); i0 = int(k * step * SR); i1 = min(n, i0 + L)
            tt = np.arange(i1 - i0) / SR
            b = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) + 0.12 * np.sin(2 * np.pi * f * 3.97 * tt)) * np.exp(-tt * 1.8)
            bells[i0:i1] += b * (0.5 + 0.5 * rng.random())
        k += 1
    dry = pad / (np.abs(pad).max() + 1e-9) * 0.55 + sub / (np.abs(sub).max() + 1e-9) * 0.30 + bells / (np.abs(bells).max() + 1e-9) * 0.16
    # hall reverb
    ir_n = int(2.6 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 2.4)
    ir = sosfilt(butter(2, 3500, btype="low", fs=SR, output="sos"), ir); ir /= np.abs(ir).sum() ** 0.5 * 12
    wet = oaconvolve(dry, ir)[:n]
    mix = dry * 0.7 + wet * 0.9
    fade = int(3 * SR)
    mix[:fade] *= np.linspace(0, 1, fade); mix[-fade:] *= np.linspace(1, 0, fade)
    return (mix / (np.abs(mix).max() + 1e-9)).astype(np.float32)


def impact(dur=1.8):
    n = int(dur * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (48 + 40 * np.exp(-t * 9)) * t) * np.exp(-t * 2.6)
    noise = np.random.default_rng(3).standard_normal(n)
    noise = sosfilt(butter(2, 900, btype="low", fs=SR, output="sos"), noise) * np.exp(-t * 3.5) * 0.35
    return ((thump + noise) * 0.9).astype(np.float32)


def riser(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(5).standard_normal(n)
    noise = sosfilt(butter(2, [200, 4000], btype="band", fs=SR, output="sos"), noise)
    env = (t / dur) ** 2.2
    return (noise * env * 0.25).astype(np.float32)


def whoosh(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(11).standard_normal(n)
    noise = sosfilt(butter(2, [300, 2500], btype="band", fs=SR, output="sos"), noise)
    env = np.sin(np.pi * t / dur) ** 2
    return (noise * env * 0.18).astype(np.float32)


def mix(voice, music, sfx, out_wav, speech_gain=0.032, gap_gain=0.11):
    n = len(voice)
    music = np.resize(music, n) if len(music) < n else music[:n]
    env = uniform_filter1d(np.abs(voice), size=int(0.35 * SR))
    active = np.clip(env / 0.02, 0, 1)
    active = uniform_filter1d(active, size=int(0.7 * SR))
    gain = gap_gain + (speech_gain - gap_gain) * np.clip(active * 1.4, 0, 1)
    m = music * gain
    s = np.zeros(n, dtype=np.float32)
    for at, x in sfx:
        i0 = int(at * SR); i1 = min(n, i0 + len(x))
        if i0 < n:
            s[i0:i1] += x[: i1 - i0]
    v = voice / (np.abs(voice).max() + 1e-9) * 0.9
    y = v + m + s * 0.5
    y = np.tanh(y * 1.0)
    wavfile.write(out_wav, SR, (y * 32767).astype(np.int16))
    return out_wav
