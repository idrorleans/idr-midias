"""Trilhas instrumentais sintetizadas (100% geradas aqui, sem amostras nem direitos de terceiros).

Cada post ganha uma trilha diferente: o gênero roda por dia (nunca repete em dias seguidos) e a
semente muda tom, progressão de acordes, melodia, andamento, timbres e batida.

Uso:
    import trilha
    trilha.compor("saida.wav", segundos, humor="corporativo", semente=123, genero=None)
    python3 trilha.py amostras/ 22            # gera uma amostra de cada gênero

humor: "tensao" | "corporativo" | "lofi" | "neutro" (só define modo maior/menor e puxa o andamento).
genero: força um gênero de GENEROS; None = escolhido pela semente.
Só usa numpy.
"""
import math, wave, zlib, datetime
import numpy as np

SR = 44100
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- osciladores
def _t(n): return np.arange(n) / SR
def _blep(ph, dt):
    y = np.zeros_like(ph)
    a = ph < dt; x = ph[a] / dt; y[a] = x + x - x * x - 1
    b = ph > 1 - dt; x = (ph[b] - 1) / dt; y[b] = x * x + x + x + 1
    return y
def saw(f, n, rng, vib=0.0):
    dt = f / SR; inc = np.full(n, dt)
    if vib: inc *= 1 + vib * np.sin(2 * np.pi * 5.2 * _t(n))
    ph = (np.cumsum(inc) + rng.random()) % 1
    return 2 * ph - 1 - _blep(ph, dt)
def pulse(f, n, rng, pw=0.5):
    dt = f / SR; ph = (np.arange(n) * dt + rng.random()) % 1
    p2 = (ph + pw) % 1
    return (2 * ph - 1 - _blep(ph, dt)) - (2 * p2 - 1 - _blep(p2, dt))
def env(n, a=0.005, d=0.0, s=1.0, r=0.05, decay=None):
    t = _t(n); e = np.minimum(1, t / max(a, 1e-4))
    if decay is not None: e = e * np.exp(-t * decay)
    elif d: e = e * (s + (1 - s) * np.exp(-np.maximum(0, t - a) / d))
    rr = int(r * SR)
    if rr and rr < n: e[-rr:] *= np.linspace(1, 0, rr)
    return e
def lowpass(x, fc, q=0.0):
    """Filtro passa-baixas pelo espectro (sem scipy). q>0 dá um leve pico na frequência de corte."""
    if len(x) < 8: return x
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    h = 1 / np.sqrt(1 + (fr / fc) ** 4)
    if q: h = h * (1 + q * np.exp(-((fr - fc) / (0.25 * fc)) ** 2))
    return np.fft.irfft(X * h, len(x))
def highpass(x, fc):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / np.sqrt(1 + (fr / fc) ** 4)), len(x))

# ---------------------------------------------------------------- instrumentos (f, dur, rng) -> mono
def i_epiano(f, d, rng):
    n = int((d + 0.6) * SR); t = _t(n)
    mod = (1.6 * np.exp(-t * 4) + 0.15) * np.sin(2 * np.pi * f * t)
    y = np.sin(2 * np.pi * f * t + mod) + 0.12 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 25)
    return y * env(n, 0.003, decay=1.4, r=0.25)
def i_piano(f, d, rng):
    n = int((d + 0.9) * SR); t = _t(n); y = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * math.sqrt(1 + 0.0004 * k * k)
        if fk > 16000: break
        y += np.sin(2 * np.pi * fk * t) * np.exp(-t * (1.2 + 0.9 * k)) / k ** 1.1
    return y * env(n, 0.002, r=0.3)
def i_pluck(f, d, rng, bright=0.5):
    """Karplus-Strong (violão/nylon)."""
    n = int((d + 0.8) * SR); p = max(2, int(SR / f)); y = np.zeros(n + p)
    y[:p] = lowpass(rng.uniform(-1, 1, p * 4), 1500 + 6000 * bright)[:p]
    g = 0.996 if f < 300 else 0.993
    for k in range(p, n + p, p):
        prev = y[k - p:k]; seg = 0.5 * (prev + np.concatenate(([prev[-1]], prev[:-1]))) * g
        y[k:k + p] = seg[:len(y[k:k + p])]
    return y[p:] * env(n, 0.001, r=0.2)
def i_marimba(f, d, rng):
    n = int(min(d + 0.5, 1.2) * SR); t = _t(n)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 14) \
        + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 30)
    return y * env(n, 0.002, r=0.05)
def i_bell(f, d, rng):
    n = int((d + 1.4) * SR); t = _t(n)
    y = np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 2.5) * np.sin(2 * np.pi * f * 3.5 * t))
    return y * env(n, 0.002, decay=2.0, r=0.3)
def i_flute(f, d, rng):
    n = int((d + 0.15) * SR); t = _t(n)
    v = 1 + 0.006 * np.sin(2 * np.pi * 5 * t) * np.minimum(1, t / 0.3)
    ph = 2 * np.pi * np.cumsum(f * v) / SR
    y = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    y += 0.08 * lowpass(rng.standard_normal(n), 3000) * np.exp(-t * 6)
    return y * env(n, 0.06, r=0.12)
def i_pad(f, d, rng, voices=3, cut=2200):
    n = int((d + 0.8) * SR); y = np.zeros(n)
    for v in range(voices): y += saw(f * (1 + (v - (voices - 1) / 2) * 0.006), n, rng)
    return lowpass(y / voices, cut) * env(n, 0.45, r=0.8)
def i_strings(f, d, rng):
    n = int((d + 0.8) * SR); y = sum(saw(f * (1 + c), n, rng, vib=0.004) for c in (-0.004, 0, 0.005))
    return lowpass(y / 3, 3200) * env(n, 0.3, r=0.7)
def i_supersaw(f, d, rng):
    n = int((d + 0.2) * SR); y = sum(saw(f * (1 + c), n, rng) for c in (-0.012, -0.005, 0, 0.006, 0.013))
    return lowpass(y / 5, 5000) * env(n, 0.01, 0.2, 0.7, 0.12)
def i_synthpluck(f, d, rng):
    n = int((d + 0.3) * SR); t = _t(n); s = saw(f, n, rng) + 0.5 * saw(f * 1.004, n, rng)
    dark = lowpass(s, f * 1.5); bright = lowpass(s, 7000); e = np.exp(-t * 14)
    return (dark + e * (bright - dark)) * env(n, 0.002, decay=4, r=0.08)
def i_chip(f, d, rng, pw=0.25):
    n = int(d * SR); return pulse(f, n, rng, pw) * env(n, 0.002, 0.15, 0.6, 0.02)
def i_organ(f, d, rng):
    n = int((d + 0.05) * SR); t = _t(n)
    y = sum(a * np.sin(2 * np.pi * f * k * t) for k, a in ((0.5, .5), (1, 1), (2, .6), (3, .35), (4, .25), (6, .12)))
    return y * env(n, 0.006, r=0.04)
def i_clav(f, d, rng):
    n = int((d + 0.1) * SR); t = _t(n); s = pulse(f, n, rng, 0.2)
    dark = lowpass(s, f * 2); return (dark + np.exp(-t * 25) * (s - dark)) * env(n, 0.001, decay=5, r=0.03)
def i_brass(f, d, rng):
    n = int((d + 0.12) * SR); t = _t(n); s = saw(f, n, rng) + saw(f * 1.003, n, rng)
    dark = lowpass(s, f * 1.2); e = np.minimum(1, t / 0.06) * (0.4 + 0.6 * np.exp(-t * 3))
    return (dark + e * (lowpass(s, 4000) - dark)) * env(n, 0.03, r=0.1)
# baixos
def b_sub(f, d, rng):
    n = int((d + 0.05) * SR); t = _t(n); return (np.sin(2 * np.pi * f * t) + 0.15 * np.sin(4 * np.pi * f * t)) * env(n, 0.005, r=0.04)
def b_synth(f, d, rng):
    n = int((d + 0.05) * SR); t = _t(n); s = saw(f, n, rng)
    dark = lowpass(s, f * 2.5, q=1.5); return (0.7 * dark + 0.5 * np.sin(2 * np.pi * f * t)) * env(n, 0.003, 0.2, 0.7, 0.04)
def b_acoustic(f, d, rng):
    return lowpass(i_pluck(f, d, rng, 0.1), 900) * 1.6
def b_808(f, d, rng):
    n = int((d + 0.2) * SR); t = _t(n); fr = f * (1 + 1.5 * np.exp(-t * 40))
    y = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(fr) / SR)); return y * env(n, 0.002, decay=0.9, r=0.1)
def b_slap(f, d, rng):
    n = int((d + 0.05) * SR); t = _t(n); s = saw(f, n, rng)
    return (lowpass(s, f * 3) + np.exp(-t * 30) * lowpass(s, 2500) * 0.7) * env(n, 0.002, 0.25, 0.5, 0.03)
def b_chip(f, d, rng):  # triângulo de videogame
    n = int(d * SR); return (2 * np.abs(2 * ((f * _t(n)) % 1) - 1) - 1) * env(n, 0.002, r=0.01)

INSTR = dict(epiano=i_epiano, piano=i_piano, pluck=i_pluck, marimba=i_marimba, bell=i_bell, flute=i_flute,
             pad=i_pad, strings=i_strings, supersaw=i_supersaw, synthpluck=i_synthpluck, chip=i_chip,
             organ=i_organ, clav=i_clav, brass=i_brass)
BASS = dict(sub=b_sub, synth=b_synth, acoustic=b_acoustic, b808=b_808, slap=b_slap, chip=b_chip)

# ---------------------------------------------------------------- bateria
def d_kick(rng, kind="punch"):
    if kind == "808": n = int(0.7 * SR); t = _t(n); f = 48 + 120 * np.exp(-t * 35); dec = 4
    elif kind == "soft": n = int(0.3 * SR); t = _t(n); f = 50 + 60 * np.exp(-t * 25); dec = 14
    else: n = int(0.35 * SR); t = _t(n); f = 52 + 140 * np.exp(-t * 32); dec = 11
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * dec)
    y[:200] += rng.uniform(-1, 1, 200) * np.linspace(0.5, 0, 200)
    return np.tanh(1.5 * y)
def d_snare(rng, tone=190, dec=16, bright=6000):
    n = int(0.35 * SR); t = _t(n)
    return 0.55 * lowpass(highpass(rng.standard_normal(n), 900), bright) * np.exp(-t * dec) + 0.5 * np.sin(2 * np.pi * tone * t) * np.exp(-t * 30)
def d_clap(rng):
    n = int(0.3 * SR); t = _t(n); nz = lowpass(highpass(rng.standard_normal(n), 1000), 5000); e = np.exp(-t * 18)
    for o in (0.0, 0.011, 0.022): e += (t >= o) * np.exp(-np.maximum(0, t - o) * 140)
    return 0.5 * nz * e
def d_hat(rng, dec=70):
    n = int(min(0.6, 6 / dec) * SR); t = _t(n)
    return highpass(rng.standard_normal(n), 7000) * np.exp(-t * dec) * 0.5
def d_shaker(rng):
    n = int(0.12 * SR); t = _t(n); return highpass(rng.standard_normal(n), 5000) * np.minimum(1, t / 0.03) * np.exp(-t * 35) * 0.4
def d_rim(rng):
    n = int(0.08 * SR); t = _t(n)
    return (np.sin(2 * np.pi * 820 * t) + 0.6 * np.sin(2 * np.pi * 1630 * t)) * np.exp(-t * 90) * 0.6
def d_conga(rng, f=210):
    n = int(0.35 * SR); t = _t(n); fr = f * (1 + 0.4 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 12) * 0.7
def d_tom(rng, f=110):
    n = int(0.6 * SR); t = _t(n); fr = f * (1 + 0.6 * np.exp(-t * 20))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 6) * 0.8
def d_noise(rng, dec=30):
    n = int(0.15 * SR); t = _t(n); return np.sign(rng.standard_normal(n // 8 + 1)).repeat(8)[:n] * np.exp(-t * dec) * 0.35
def d_tick(rng):
    n = int(0.03 * SR); t = _t(n); return np.sin(2 * np.pi * 2500 * t) * np.exp(-t * 300) * 0.5

# ---------------------------------------------------------------- harmonia
MODOS = {"maior": [0, 2, 4, 5, 7, 9, 11], "menor": [0, 2, 3, 5, 7, 8, 10], "dorico": [0, 2, 3, 5, 7, 9, 10],
         "mixolidio": [0, 2, 4, 5, 7, 9, 10], "harmonica": [0, 2, 3, 5, 7, 8, 11]}
PROG = {"maior": [[0, 4, 5, 3], [0, 5, 3, 4], [5, 3, 0, 4], [0, 3, 4, 3], [3, 4, 2, 5], [0, 2, 3, 4], [1, 4, 0, 5], [0, 3, 0, 4], [3, 0, 4, 5]],
        "menor": [[0, 5, 2, 6], [0, 3, 4, 0], [0, 6, 5, 6], [0, 5, 3, 4], [0, 2, 6, 5], [5, 6, 0, 0], [0, 3, 6, 2], [3, 4, 0, 5]]}
def degree(scale, d, root):
    o, k = divmod(d, 7); return root + scale[k] + 12 * o
def chord(scale, deg, root, ext=0):
    return [degree(scale, deg + 2 * i, root) for i in range(3 + ext)]

# ---------------------------------------------------------------- gêneros
# drums: 16 passos por compasso. k=bumbo s=caixa c=palma h=chimbal o=chimbal aberto x=shaker r=aro g=conga t=tom n=ruído(chip) .=nada
GENEROS = {
 "lofi":      dict(bpm=(72, 86), swing=0.18, modo=("dorico", "menor", "maior"), ext=2, hr=1, kick="soft",
                  drums=[{"k": "k.....k...k.....", "s": "....s.......s...", "h": "h.h.h.h.h.h.h.h."},
                         {"k": "k......kk.......", "s": "....s.......s...", "h": "h.hhh.h.h.hhh.h."}],
                  comp=["epiano", "piano"], ritmo=["whole", "lazy"], bass=["sub"], baixo="root", lead=["pluck", "bell", "epiano"],
                  dens=0.35, crackle=True, rev=0.30, cut=3500),
 "synthwave": dict(bpm=(96, 112), swing=0, modo=("menor",), ext=0, hr=2, kick="punch",
                  drums=[{"k": "k.......k.......", "s": "....s.......s...", "h": "..h...h...h...h."},
                         {"k": "k.....k.k.......", "s": "....s.......s...", "h": "hhhhhhhhhhhhhhhh"}],
                  comp=["pad"], ritmo=["whole"], arp=["synthpluck", "chip"], bass=["synth"], baixo="eighths",
                  lead=["supersaw", "brass"], dens=0.3, rev=0.38, cut=9000),
 "house":     dict(bpm=(118, 124), swing=0.05, modo=("menor", "dorico", "maior"), ext=1, hr=1, kick="punch",
                  drums=[{"k": "k...k...k...k...", "c": "....c.......c...", "o": "..o...o...o...o.", "h": "hh.hhh.hhh.hhh.h"},
                         {"k": "k...k...k...k...", "c": "....c.......c...", "o": "..o...o...o...o.", "x": "x.xxx.xxx.xxx.xx"}],
                  comp=["organ", "piano", "epiano"], ritmo=["stabs", "house"], bass=["sub", "synth"], baixo="offbeat",
                  lead=["marimba", "synthpluck", "bell"], dens=0.25, rev=0.25, cut=12000),
 "bossa":     dict(bpm=(128, 140), swing=0.04, modo=("maior", "dorico"), ext=1, hr=2, kick="soft",
                  drums=[{"k": "k..k....k..k....", "r": "r..r..r...r..r..", "x": "xxxxxxxxxxxxxxxx"},
                         {"k": "k..k....k..k....", "r": "..r..r..r...r...", "x": "x.xxx.xxx.xxx.xx"}],
                  comp=["pluck"], ritmo=["bossa"], bass=["acoustic"], baixo="bossa", lead=["flute", "epiano", "marimba"],
                  dens=0.3, rev=0.28, cut=9000),
 "chiptune":  dict(bpm=(132, 150), swing=0, modo=("maior", "menor", "mixolidio"), ext=0, hr=1, kick="punch",
                  drums=[{"n": "n...n...n...n...", "k": "k.......k.k.....", "s": "....s.......s..."}],
                  comp=[], ritmo=[], arp=["chip"], bass=["chip"], baixo="octaves", lead=["chip"], dens=0.55, rev=0.12, cut=14000),
 "pop":       dict(bpm=(100, 116), swing=0, modo=("maior",), ext=0, hr=1, kick="punch",
                  drums=[{"k": "k.....k.k.......", "c": "....c.......c...", "h": "h.h.h.h.h.h.h.h."},
                         {"k": "k...k...k...k...", "c": "....c.......c...", "x": "xxxxxxxxxxxxxxxx"}],
                  comp=["piano", "pluck"], ritmo=["pop", "eighths"], bass=["synth", "sub"], baixo="root8",
                  lead=["bell", "synthpluck", "marimba"], pad=["strings"], dens=0.35, rev=0.3, cut=12000),
 "trap":      dict(bpm=(136, 150), swing=0, modo=("menor", "harmonica"), ext=0, hr=2, kick="808", half=True,
                  drums=[{"k": "k.........k.....", "c": "........c.......", "h": "h.h.h.h.hhh.h.hh"},
                         {"k": "k......k..k.....", "c": "........c.......", "h": "h.hhh.h.h.h.hhhh"}],
                  comp=["pad", "strings"], ritmo=["whole"], bass=["b808"], baixo="808", lead=["bell", "flute", "pluck"],
                  dens=0.2, rev=0.35, cut=4000),
 "cinema":    dict(bpm=(84, 98), swing=0, modo=("menor", "harmonica"), ext=0, hr=2, kick="punch",
                  drums=[{"k": "k.......k.......", "t": "......t.......tt", "h": "hhhhhhhhhhhhhhhh"},
                         {"k": "k..k....k..k....", "t": "....t.......t...", "x": "x.x.x.x.x.x.x.x."}],
                  comp=["strings", "pad"], ritmo=["whole"], arp=["synthpluck", "piano"], bass=["synth"], baixo="16ths",
                  lead=["brass", "piano"], dens=0.15, rev=0.45, cut=6000, tick=True),
 "dembow":    dict(bpm=(92, 100), swing=0, modo=("menor", "maior"), ext=0, hr=1, kick="punch",
                  drums=[{"k": "k...k...k...k...", "s": "...s..s....s..s.", "h": "h.h.h.h.h.h.h.h."},
                         {"k": "k...k...k...k...", "s": "...s..s....s..s.", "g": "..g...g...g..g.g"}],
                  comp=["pluck", "pad"], ritmo=["dembow", "whole"], bass=["sub", "b808"], baixo="dembow",
                  lead=["marimba", "bell", "flute"], dens=0.35, rev=0.25, cut=10000),
 "funk":      dict(bpm=(106, 118), swing=0.08, modo=("dorico", "mixolidio"), ext=1, hr=1, kick="punch",
                  drums=[{"k": "k.....k...k.....", "s": "....s.......s...", "h": "hhhhhhhhhhhhhhhh"},
                         {"k": "k..k..k...k..k..", "s": "....s.......s...", "o": "..o...o...o...o.", "h": "h...h...h...h..."}],
                  comp=["clav", "epiano"], ritmo=["funk"], bass=["slap"], baixo="disco", lead=["brass", "organ", "synthpluck"],
                  dens=0.4, rev=0.22, cut=11000),
}
# Ordem do rodízio diário: gêneros vizinhos soam bem diferentes entre si.
RODIZIO = ["pop", "lofi", "house", "cinema", "bossa", "synthwave", "dembow", "chiptune", "funk", "trap"]
HUMOR = {"tensao": dict(modo="menor", bpm=+4), "corporativo": dict(modo=None, bpm=+2),
         "lofi": dict(modo=None, bpm=-4), "neutro": dict(modo=None, bpm=0)}

COMP = {  # (passo, duração em passos)
 "whole": [(0, 16)], "lazy": [(0, 7), (7, 9)], "stabs": [(2, 1), (6, 1), (10, 1), (14, 1)],
 "house": [(0, 2), (3, 2), (6, 1), (10, 2), (14, 1)], "bossa": [(0, 2), (3, 2), (6, 2), (10, 2), (12, 2)],
 "pop": [(0, 3), (3, 3), (6, 2), (8, 3), (11, 3), (14, 2)], "eighths": [(i, 2) for i in range(0, 16, 2)],
 "dembow": [(0, 3), (3, 3), (6, 4), (11, 5)], "funk": [(0, 1), (3, 1), (6, 1), (7, 1), (10, 1), (12, 1), (14, 1)],
}

# ---------------------------------------------------------------- mixagem
class Mix:
    def __init__(s, secs):
        s.n = int(secs * SR) + SR; s.bus = {}
    def add(s, bus, sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i >= s.n or i < 0: return
        b = s.bus.setdefault(bus, np.zeros((2, s.n))); sig = sig[:s.n - i] * gain
        b[0, i:i + len(sig)] += sig * math.cos((pan + 1) * math.pi / 4) * 1.414
        b[1, i:i + len(sig)] += sig * math.sin((pan + 1) * math.pi / 4) * 1.414

def reverb(x, secs, rng):
    n = int(secs * SR); t = _t(n)
    ir = np.stack([rng.standard_normal(n), rng.standard_normal(n)]) * np.exp(-t * 6.9 / secs)
    ir = np.stack([lowpass(c, 5000) for c in ir]); ir[:, :int(0.02 * SR)] = 0
    L = x.shape[1] + n; N = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:, :x.shape[1]]
    return y / (np.max(np.abs(y)) + 1e-9) * np.max(np.abs(x))

# ---------------------------------------------------------------- composição
def _melodia(rng, scale, root, prog, bars, dens, hr, tom_lead):
    """Motivo de 2 compassos repetido com variação; notas fortes caem em notas do acorde."""
    def ritmo():
        steps = []; i = 0
        while i < 32:
            if rng.random() < dens or i % 8 == 0:
                L = int(rng.choice([1, 2, 2, 3, 4, 6], p=[.1, .35, .1, .2, .15, .1])) if dens < .5 else int(rng.choice([1, 2, 3], p=[.5, .35, .15]))
                steps.append((i, L)); i += L
            else: i += 1
        return steps
    mot = ritmo(); mot2 = ritmo() if rng.random() < 0.6 else mot
    lo, hi = root + 5 + tom_lead, root + 20 + tom_lead          # tessitura de ~1 oitava e meia
    notas = []; prev = degree(scale, 7 + int(rng.integers(0, 3)), root) + tom_lead
    for b in range(0, bars, 2):
        r = mot if (b // 2) % 2 == 0 else mot2
        last = b + 2 >= bars
        for j, (st, L) in enumerate(r):
            bar = b + st // 16
            if bar >= bars: break
            ch = chord(scale, prog[(bar // hr) % len(prog)], root + tom_lead)
            if st % 4 == 0 or rng.random() < 0.35:
                cand = [c + 12 * o for c in ch for o in (-1, 0, 1)]
            else:
                cand = [degree(scale, k, root + tom_lead) for k in range(0, 21)]
            cand = [c for c in cand if lo <= c <= hi] or [ch[0] + 12]
            cand = [c for c in cand if abs(c - prev) <= 7] or cand
            w = np.array([0.3 if c == prev else 1 / (0.5 + abs(abs(c - prev) - 2)) for c in cand])  # passos de 1-3 semitons
            m = int(rng.choice(cand, p=w / w.sum()))
            if last and j == len(r) - 1: m = ch[0] + 12 * round((prev - ch[0]) / 12)
            notas.append((bar * 16 + st % 16, L, m)); prev = m
    return notas

def compor(path, secs, humor="neutro", semente=0, genero=None):
    rng = np.random.default_rng(semente)
    g = genero or RODIZIO[semente % len(RODIZIO)]; G = GENEROS[g]; hm = HUMOR.get(humor, HUMOR["neutro"])
    modo = hm["modo"] if hm["modo"] and hm["modo"] in G["modo"] else str(rng.choice(G["modo"]))
    if hm["modo"] == "menor" and "menor" not in G["modo"]: modo = "dorico" if "dorico" in G["modo"] else modo
    scale = MODOS[modo]; base = "maior" if scale[2] == 4 else "menor"
    bpm = float(rng.uniform(*G["bpm"])) + hm["bpm"]; step = 60 / bpm / 4
    root = 36 + int(rng.integers(0, 12)); root -= 12 if root > 43 else 0          # tônica do baixo (C2..G2)
    prog = list(PROG[base][rng.integers(len(PROG[base]))]); hr = G["hr"]
    ext = G["ext"]; bars = int(math.ceil(secs / (16 * step))) + 1
    swing = G["swing"]
    def tt(s):  # passo -> segundos, com swing
        return s * step + (swing * step if s % 2 == 1 else 0)
    M = Mix(secs + 2)
    pick = lambda k: str(rng.choice(G[k])) if G.get(k) else None
    comp_i, ritmo_c, bass_i, lead_i = pick("comp"), pick("ritmo"), pick("bass"), pick("lead")
    arp_i, pad_i = pick("arp"), pick("pad"); pat = G["drums"][rng.integers(len(G["drums"]))]
    intro = 1; b_sec = bars // 2 + (1 if bars > 6 else 0)  # seção B: melodia uma oitava acima/arpejo
    kit = dict(k=lambda: d_kick(rng, G["kick"]), s=lambda: d_snare(rng, tone=float(rng.uniform(170, 230))), c=lambda: d_clap(rng),
               h=lambda: d_hat(rng, 70), o=lambda: d_hat(rng, 12), x=lambda: d_shaker(rng), r=lambda: d_rim(rng),
               g=lambda: d_conga(rng, float(rng.choice([200, 260, 320]))), t=lambda: d_tom(rng, float(rng.choice([90, 120, 150]))),
               n=lambda: d_noise(rng))
    hits = {k: kit[k]() for k in kit}
    gains = dict(k=0.9, s=0.45, c=0.45, h=0.16, o=0.14, x=0.16, r=0.3, g=0.3, t=0.35, n=0.25)
    pans = dict(h=0.3, o=0.3, x=-0.35, r=-0.2, g=0.4, t=-0.3)
    half = G.get("half")
    for bar in range(bars):
        fill = bar % 4 == 3 and bar != bars - 1
        for v, row in pat.items():
            if bar < intro and v in "kscg" and g not in ("cinema", "bossa"): continue
            for s, ch in enumerate(row):
                if ch == ".": continue
                if fill and s >= 12 and v in "kh" and rng.random() < 0.5: continue
                vel = 1.0 if s % 4 == 0 else 0.8 + 0.2 * rng.random()
                M.add("dr", hits[v] if v not in "hx" else hits[v] * vel, tt(bar * 16 + s), gains[v] * vel, pans.get(v, 0))
            if v == "h" and half and rng.random() < 0.5:  # rajada de chimbal (trap)
                s0 = int(rng.choice([12, 14]))
                for r_ in range(int(rng.choice([3, 4, 6]))): M.add("dr", hits["h"], tt(bar * 16 + s0) + r_ * step * 2 / 3, 0.12, 0.3)
        if fill:
            for s in (12, 13, 14, 15):
                if rng.random() < 0.6: M.add("dr", hits["s" if "s" in pat else "c" if "c" in pat else "t"], tt(bar * 16 + s), 0.3, -0.1)
        if G.get("tick"):
            for s in range(0, 16, 4): M.add("dr", d_tick(rng), tt(bar * 16 + s), 0.25, 0.5)
    # acordes, baixo, arpejo, pad
    for bar in range(bars):
        deg = prog[(bar // hr) % len(prog)]
        ch = chord(scale, deg, root + 24, ext); bnote = degree(scale, deg, root)
        if bar == bars - 1: ch = chord(scale, 0, root + 24, ext); bnote = root
        # voicing perto do centro
        ch = sorted([(n - 12 if n > root + 36 else n) for n in ch])
        if comp_i and ritmo_c:
            f = INSTR[comp_i]
            for st, L in COMP[ritmo_c]:
                for j, n in enumerate(ch):
                    M.add("comp", f(hz(n), L * step, rng), tt(bar * 16 + st) + j * (0.012 if comp_i in ("pluck", "piano") else 0), 0.18, -0.25 + 0.5 * j / len(ch))
        if pad_i:
            for j, n in enumerate(ch[:3]): M.add("pad", INSTR[pad_i](hz(n + 12), 16 * step, rng), tt(bar * 16), 0.07, -0.5 + 0.5 * j)
        bf = BASS[bass_i]; bs = G["baixo"]; fifth = degree(scale, deg + 4, root)
        notes = {"root": [(0, 16, bnote)], "eighths": [(s, 2, bnote) for s in range(0, 16, 2)],
                 "offbeat": [(s, 2, bnote) for s in (2, 6, 10, 14)], "root8": [(0, 3, bnote), (3, 3, bnote), (6, 2, bnote), (8, 3, bnote), (11, 3, bnote), (14, 2, fifth)],
                 "bossa": [(0, 6, bnote), (6, 2, fifth - 12 if fifth - 12 > root - 3 else fifth), (8, 6, bnote), (14, 2, fifth)],
                 "octaves": [(s, 2, bnote + (12 if s % 4 else 0)) for s in range(0, 16, 2)],
                 "808": [(0, 10, bnote), (10, 6, bnote if rng.random() < .5 else bnote + 12)],
                 "16ths": [(s, 1, bnote + (7 if s % 8 == 6 else 0)) for s in range(16)],
                 "dembow": [(0, 3, bnote), (3, 4, bnote), (8, 3, bnote), (11, 5, fifth)],
                 "disco": [(s, 1, bnote + (12 if (s // 2) % 2 else 0)) for s in range(0, 16, 2)] + [(15, 1, bnote + 10)]}[bs]
        if True:
            for st, L, n in notes: M.add("bass", bf(hz(n), L * step * 0.95, rng), tt(bar * 16 + st), 0.5 if bass_i != "b808" else 0.55)
        if arp_i and (bar >= b_sec or g in ("synthwave", "chiptune", "cinema")):
            order = [0, 1, 2, 1] if rng.random() < .5 else [0, 1, 2, 3]
            arp = sorted(ch + [ch[0] + 12])
            for s in range(0, 16, 1 if g != "cinema" else 2):
                n = arp[order[s % 4] % len(arp)] + (12 if g == "chiptune" else 0)
                M.add("arp", INSTR[arp_i](hz(n), step * 0.9, rng), tt(bar * 16 + s), 0.09, 0.45 if s % 2 else -0.45)
    if g == "chiptune":  # acordes de chip curtos no lugar do comp
        for bar in range(bars):
            ch = chord(scale, prog[(bar // hr) % len(prog)], root + 24)
            for s in (0, 6, 12): M.add("comp", sum(i_chip(hz(n), step * 1.5, rng, 0.5) for n in ch), tt(bar * 16 + s), 0.05, -0.3)
    # melodia (a partir da intro, mais densa na seção B)
    li = INSTR[lead_i]; lead_oct = 5 if lead_i in ("bell", "marimba", "chip", "flute") else 0
    mel = _melodia(rng, scale, root + 24, prog, bars - intro, G["dens"], hr, lead_oct)
    for st, L, n in mel:
        bar = intro + st // 16
        if bar >= bars: continue
        nn = n + (12 if bar >= b_sec and lead_i in ("synthpluck", "pluck", "epiano", "piano") and n < 72 else 0)
        M.add("lead", li(hz(nn), L * step * 0.92, rng), tt(intro * 16 + st), 0.22 if lead_i not in ("chip", "supersaw") else 0.12, 0.1)
        if bar >= b_sec and lead_i in ("bell", "marimba", "flute", "pluck"):  # eco/terça na seção B
            M.add("lead", li(hz(nn), L * step * 0.9, rng), tt(intro * 16 + st) + 3 * step, 0.08, -0.5)
    if G.get("crackle"):
        cr = np.zeros(M.n); idx = rng.integers(0, M.n, int(secs * 25)); cr[idx] = rng.uniform(-1, 1, len(idx))
        cr = lowpass(cr, 4000) * 3 + 0.004 * lowpass(rng.standard_normal(M.n), 1800)
        M.add("fx", cr, 0, 0.4, 0)
    # mix final
    alvo = dict(dr=0.20, comp=0.11, pad=0.05, bass=0.15, arp=0.06, lead=0.12, fx=0.012)  # RMS de cada grupo
    alvo.update(G.get("alvo", {}))
    rms = lambda b: float(np.sqrt(np.mean(b[:, b.any(0)] ** 2))) if b.any() else 1.0
    levels = {k: alvo[k] / rms(b) for k, b in M.bus.items()}
    out = np.zeros((2, M.n))
    for k, b in M.bus.items():
        if k == "bass": b = np.stack([lowpass(c, 1800) for c in b])
        if k in ("comp", "pad", "arp"): b = np.stack([highpass(c, 120) for c in b])
        out += b * levels[k]
    wet = np.zeros_like(out)
    for k in ("comp", "pad", "lead", "arp"):
        if k in M.bus: wet += M.bus[k] * levels[k]
    if "dr" in M.bus: wet += 0.15 * M.bus["dr"] * levels["dr"]
    if np.any(wet): out += G["rev"] * reverb(wet, 1.4 + G["rev"] * 3, rng)
    out = np.stack([lowpass(c, G["cut"]) for c in out]) if G["cut"] < 12000 else out
    # sidechain leve no house/synthwave/pop (bombeando com o bumbo)
    n = int(secs * SR); out = out[:, :n]; t = _t(n)
    if g in ("house", "synthwave", "pop"):
        beat = 4 * step; ph = (t % beat) / beat; duck = 1 - 0.25 * np.exp(-ph * 12)
        out *= duck
    out /= np.max(np.abs(out)) + 1e-9
    out = np.tanh(out * 1.6) / np.tanh(1.6)
    fade = np.minimum(1, np.minimum(t / 0.6, (secs - t) / 1.8)); out *= fade * 0.89
    info = dict(genero=g, bpm=round(bpm), modo=modo, tom=["Dó", "Dó#", "Ré", "Mib", "Mi", "Fá", "Fá#", "Sol", "Láb", "Lá", "Sib", "Si"][root % 12],
                timbres=[x for x in (comp_i, pad_i, arp_i, lead_i, bass_i) if x])
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out.T * 32767).astype(np.int16).tobytes())
    return info

def semente_do_post(post, outdir=""):
    """Gênero pelo dia (rodízio, nunca repete em dias seguidos) + variação pelo título."""
    import os
    try: dia = datetime.date.fromisoformat(os.path.basename(os.path.normpath(outdir))).toordinal()
    except ValueError: dia = zlib.crc32(post.get("titulo", "").encode())
    var = zlib.crc32((post.get("titulo") or json_dump(post)).encode()) % 997
    return dia + len(RODIZIO) * var  # semente % len(RODIZIO) == dia % len(RODIZIO)

def json_dump(o):
    import json; return json.dumps(o, sort_keys=True, ensure_ascii=False)

if __name__ == "__main__":
    import sys, os, subprocess
    out = sys.argv[1] if len(sys.argv) > 1 else "amostras"; secs = float(sys.argv[2]) if len(sys.argv) > 2 else 22
    os.makedirs(out, exist_ok=True)
    for i, g in enumerate(RODIZIO):
        humor = ["corporativo", "lofi", "neutro", "tensao", "corporativo"][i % 5]
        p = os.path.join(out, f"{i + 1:02d}-{g}.wav"); info = compor(p, secs, humor, semente=1000 + i * 37, genero=g)
        print(p, info)
