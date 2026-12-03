"""Synth a punchy 120 bpm beat with impacts/whooshes at scene cuts. Usage: beat.py out.wav duration cuts(comma s)"""
import sys, wave, numpy as np
SR = 44100
out, dur = sys.argv[1], float(sys.argv[2])
cuts = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else []
N = int(SR * dur); mix = np.zeros(N)
rng = np.random.default_rng(7)
def add(sig, t, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: mix[i:j] += g * sig[: j - i]
def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)
def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.16) * 1.1
def clap():
    n = int(0.25 * SR); x = rng.standard_normal(n)
    x = np.convolve(x, [1, -0.6], "same")
    return x * env(n, 0.001, 0.06) * 0.35
def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); x = rng.standard_normal(n)
    x = np.diff(np.r_[0, x])
    return x * env(n, 0.0005, 0.05 if open_ else 0.012) * 0.18
def bass(freq, length):
    n = int(length * SR); t = np.arange(n) / SR
    s = np.tanh(2.2 * np.sin(2 * np.pi * freq * t)) * env(n, 0.005, length * 0.6)
    return s * 0.32
def impact():
    n = int(1.4 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(30 + 80 * np.exp(-t * 6)) / SR) * np.exp(-t * 2.2)
    noise = rng.standard_normal(n) * np.exp(-t * 9) * 0.4
    return (boom + noise) * 0.9
def whoosh(length=0.45):
    n = int(length * SR); x = rng.standard_normal(n); t = np.linspace(0, 1, n)
    # crude rising band: smooth then emphasise via moving diff
    k = 40; sm = np.convolve(x, np.ones(k) / k, "same")
    y = sm * (1 - t) + np.diff(np.r_[0, x]) * t * 0.3
    return y * np.sin(np.pi * t) ** 2 * 0.9
bpm = 120; beat = 60 / bpm
notes = [55, 55, 65.4, 49]  # A1 A1 C2 G1 per bar
b = 0
while b * beat < dur - 0.05:
    t = b * beat
    if t >= 0.0:
        add(kick(), t)
        if b % 2 == 1: add(clap(), t)
        add(hat(), t + beat / 2); add(hat(b % 4 == 3), t + beat * 0.75)
        if b % 2 == 0: add(bass(notes[(b // 4) % 4], beat * 1.8), t)
    b += 1
for c in cuts:
    add(whoosh(), max(0, c - 0.4), 0.8); add(impact(), c, 0.55)
add(impact(), 0.0, 0.8)
mix = np.tanh(mix * 1.2) * 0.85
fade = int(0.6 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
pcm = (mix * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok", out, dur)
