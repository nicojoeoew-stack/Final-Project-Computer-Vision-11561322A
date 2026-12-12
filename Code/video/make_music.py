"""Synthesise a calm electronic background track for the GestureSense video.

No external samples: the music is built from sine partials, a soft bass,
and a slow arpeggio.  Output: video/music.wav (44.1 kHz, stereo, 16 bit).
"""

import wave
from pathlib import Path

import numpy as np

SR = 44100
DURATION = 190.0
BPM = 64.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
ROOT = Path(__file__).resolve().parent

# A minor 9, F major 7, C major 7, G6 - a gentle four-chord loop.
CHORDS = [
    [110.00, 220.00, 261.63, 329.63, 392.00, 493.88],
    [87.31, 174.61, 220.00, 261.63, 329.63, 392.00],
    [130.81, 196.00, 261.63, 329.63, 392.00, 493.88],
    [98.00, 196.00, 246.94, 293.66, 329.63, 392.00],
]
ROOTS = [55.00, 43.65, 65.41, 49.00]

N = int(SR * DURATION)
L = np.zeros(N, dtype=np.float64)
R = np.zeros(N, dtype=np.float64)
t_all = np.arange(N) / SR


def add(signal, start, left=1.0, right=1.0):
    i = int(start * SR)
    if i >= N:
        return
    n = min(len(signal), N - i)
    L[i:i + n] += signal[:n] * left
    R[i:i + n] += signal[:n] * right


def env(n, attack, release, sustain=1.0):
    e = np.ones(n) * sustain
    a = min(int(attack * SR), n)
    r = min(int(release * SR), n)
    if a:
        e[:a] = np.linspace(0, 1, a) ** 1.5
    if r:
        e[-r:] *= np.linspace(1, 0, r) ** 1.3
    return e


def pad(freqs, dur, amp=0.11):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out_l = np.zeros(n)
    out_r = np.zeros(n)
    for k, f in enumerate(freqs):
        det = 1.0 + 0.0007 * (k - 2)
        vib = 1.0 + 0.0012 * np.sin(2 * np.pi * 0.13 * t + k)
        ph = 2 * np.pi * f * det * vib * t
        tone = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
        out_l += tone * (0.5 + 0.5 * np.cos(k))
        out_r += tone * (0.5 + 0.5 * np.sin(k))
    e = env(n, 0.8, 1.1, 1.0)
    # short moving-average low-pass removes the sine "fizz"
    kernel = np.ones(9) / 9.0
    out_l = np.convolve(out_l, kernel, mode="same")
    out_r = np.convolve(out_r, kernel, mode="same")
    norm = amp / len(freqs)
    return out_l * e * norm, out_r * e * norm


def pluck(freq, dur, amp=0.10, bright=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * freq * t)
    tone += bright * np.sin(2 * np.pi * 2 * freq * t)
    tone += 0.12 * bright * np.sin(2 * np.pi * 3 * freq * t)
    e = np.exp(-t * 3.1) * (1 - np.exp(-t * 120))
    return tone * e * amp


def bass(freq, dur, amp=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * 2 * freq * t)
    e = np.exp(-t * 1.4) * (1 - np.exp(-t * 40))
    return tone * e * amp


# Lay the chord bed.
loop_len = BAR * len(CHORDS)
n_loops = int(np.ceil(DURATION / loop_len)) + 1
for loop in range(n_loops):
    for ci, chord in enumerate(CHORDS):
        start = loop * loop_len + ci * BAR
        l, r = pad(chord, BAR + 0.5)
        add(l, start, 1.0, 0.0)
        add(r, start, 0.0, 1.0)
        add(bass(ROOTS[ci], BAR * 0.9, 0.19), start)

# Slow arpeggio, eighth notes, alternating pan.
pattern = [0, 2, 1, 3, 2, 4, 3, 1]
step = BEAT / 2
n_steps = int(DURATION / step)
for s in range(n_steps):
    ci = (s // 8) % len(CHORDS)
    chord = CHORDS[ci]
    idx = pattern[s % len(pattern)] % len(chord)
    freq = chord[idx] * 2
    start = s * step
    p = pluck(freq, 1.6, amp=0.055, bright=0.25)
    pan = 0.35 if s % 2 == 0 else 0.65
    add(p, start, pan, 1.0 - pan)
    if s % 8 == 0:
        add(pluck(chord[0] * 4, 2.4, amp=0.025, bright=0.15),
            start, 0.5, 0.5)

# Gentle high shimmer.
for loop in range(n_loops):
    for ci, chord in enumerate(CHORDS):
        start = loop * loop_len + ci * BAR
        n = int(BAR * SR)
        t = np.arange(n) / SR
        f = chord[-1] * 4
        e = np.sin(np.pi * t / BAR) ** 2
        shimmer = (np.sin(2 * np.pi * f * t) * 0.6 +
                   np.sin(2 * np.pi * f * 1.005 * t) * 0.4)
        add(shimmer * e * 0.012, start, 0.5, 0.5)

# Fades, stereo width, normalisation.
fade_in = int(3.0 * SR)
fade_out = int(4.0 * SR)
L[:fade_in] *= np.linspace(0, 1, fade_in)
R[:fade_in] *= np.linspace(0, 1, fade_in)
L[-fade_out:] *= np.linspace(1, 0, fade_out)
R[-fade_out:] *= np.linspace(1, 0, fade_out)

peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
L = L / peak * 0.68
R = R / peak * 0.68
stereo = np.stack([L, R], axis=1)
pcm = np.clip(stereo * 32767, -32768, 32767).astype(np.int16)

with wave.open(str(ROOT / "music.wav"), "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

print(f"wrote {ROOT / 'music.wav'} ({DURATION:.1f} s)")
