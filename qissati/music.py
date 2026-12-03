"""Soft original ukulele + glockenspiel loop (synthesised, no copyright). Usage: music.py out.wav duration [cuts]"""
import numpy as np, wave
SR = 44100
BPM = 96
B = 60 / BPM


def hz(m):  # midi -> hz
    return 440 * 2 ** ((m - 69) / 12)


def pluck(f, dur, vol):
    n = int(SR * dur)
    p = max(2, int(SR / f))
    rng = np.random.default_rng(int(f * 10))
    buf = rng.uniform(-1, 1, p)
    buf = np.convolve(buf, np.ones(3) / 3, mode="same")
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return vol * out


def bell(f, dur, vol):
    t = np.arange(int(SR * dur)) / SR
    w = np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 6) + .1 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 10)
    return vol * w * np.exp(-t * 2.6) * np.minimum(1, t / .004)


def soft_bass(f, dur, vol):
    t = np.arange(int(SR * dur)) / SR
    return vol * (np.sin(2 * np.pi * f * t) + .2 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 1.8) * np.minimum(1, t / .01)


CHORDS = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]  # C Am F G
ROOTS = [48, 45, 41, 43]
# catchy 2-bar motif + answer (per chord = 1 bar of 4 beats, eighth-note grid)
MEL = [
    [76, None, 79, None, 76, 74, 72, None],
    [72, None, 76, None, 74, 72, 69, None],
    [69, None, 72, None, 74, 72, 69, None],
    [71, None, 74, None, 76, None, None, None],
    [76, None, 79, None, 81, 79, 76, None],
    [72, None, 76, None, 74, 72, 69, None],
    [77, None, 76, None, 74, None, 72, None],
    [74, None, 71, None, 72, None, None, None],
]


def put(buf, x, t):
    s = int(t * SR); e = min(len(buf), s + len(x)); buf[s:e] += x[:e - s]


def build(seconds, path):
    n = int(SR * (seconds + 2))
    L = np.zeros(n); R = np.zeros(n)
    bar = 4 * B
    bars = int(seconds / bar) + 1
    for b in range(bars):
        t0 = b * bar
        ch = CHORDS[b % 4]
        put(L, soft_bass(hz(ROOTS[b % 4]), bar, .30), t0); put(R, soft_bass(hz(ROOTS[b % 4]), bar, .30), t0)
        # ukulele strum pattern: down on 1, 2.5, 3, 4
        for beat, v in [(0, .9), (1.5, .6), (2, .8), (3, .6)]:
            for k, m in enumerate(ch + [ch[0] + 12]):
                x = pluck(hz(m), 1.4, .11 * v)
                put(L, x, t0 + beat * B + k * .012); put(R, x * .8, t0 + beat * B + k * .014)
        if b >= 2:  # melody enters after an intro of 2 bars
            for i, m in enumerate(MEL[(b - 2) % 8]):
                if m:
                    x = bell(hz(m), 1.2, .13)
                    put(L, x * .8, t0 + i * B / 2); put(R, x, t0 + i * B / 2 + .01)
    st = np.stack([L, R], 1)[: int(SR * seconds)]
    st /= np.max(np.abs(st)) * 1.1
    fade = int(SR * 1.5)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(path, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    import sys
    build(float(sys.argv[2]), sys.argv[1])
