#!/usr/bin/env python3
"""Generate an original, royalty-free ambient bed for the chapter 12 cut.

The bed is synthesized locally: warm pad, soft bass, plucked arpeggio, light
shaker, two scene whooshes and a quiet reading chime. No third-party samples.
"""
from __future__ import annotations

import argparse
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000
BPM = 72.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CHORDS = (
    (65.41, (130.81, 164.81, 196.00, 246.94)),  # Cmaj7
    (55.00, (110.00, 130.81, 164.81, 196.00)),  # Am7
    (43.65, (87.31, 110.00, 130.81, 164.81)),   # Fmaj7
    (49.00, (98.00, 123.47, 146.83, 196.00)),   # G6
)
DEFAULT_OUT = ROOT / ".tmp" / "bili" / "background.wav"


def lowpass(x: np.ndarray, fc: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    spec /= 1.0 + (freqs / fc) ** 2
    return np.fft.irfft(spec, len(x))


def highpass(x: np.ndarray, fc: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    spec *= (freqs / fc) ** 2 / (1.0 + (freqs / fc) ** 2)
    return np.fft.irfft(spec, len(x))


def add(buf: np.ndarray, start: float, sig: np.ndarray, pan: float = 0.5) -> None:
    i = int(start * SR)
    if i >= len(buf):
        return
    n = min(len(sig), len(buf) - i)
    buf[i:i + n, 0] += sig[:n] * (1.0 - pan)
    buf[i:i + n, 1] += sig[:n] * pan


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--duration", type=float, default=81.1)
    args = parser.parse_args()
    if args.duration <= 0:
        parser.error("--duration must be positive")

    rng = np.random.default_rng(12)
    n = int(args.duration * SR)
    pad = np.zeros((n, 2))
    bass = np.zeros((n, 2))
    arp = np.zeros((n, 2))
    kick = np.zeros((n, 2))
    shaker = np.zeros((n, 2))

    bars = int(math.ceil(args.duration / BAR))
    pattern = (0, 2, 1, 3, 2, 1, 0, 2)
    for bar in range(bars):
        start = bar * BAR
        root, notes = CHORDS[bar % len(CHORDS)]

        for j, f in enumerate(notes):
            dur = BAR + 0.9
            tt = np.arange(int(dur * SR)) / SR
            env = np.minimum(tt / 0.65, 1.0) * np.minimum((dur - tt) / 1.0, 1.0)
            sig = (np.sin(2 * np.pi * f * tt) + 0.22 * np.sin(2 * np.pi * 2 * f * tt)) * env
            add(pad, start, sig * 0.32, 0.32 + 0.12 * j)

        tt = np.arange(int(BAR * SR)) / SR
        env = np.minimum(tt / 0.3, 1.0) * np.minimum((BAR - tt) / 0.5, 1.0)
        add(bass, start, np.sin(2 * np.pi * (root / 2) * tt) * env * 0.45, 0.5)

        for k in range(8):
            note = notes[pattern[k % len(pattern)]]
            tt = np.arange(int(0.5 * SR)) / SR
            env = np.exp(-tt / 0.16) * np.minimum(tt / 0.008, 1.0)
            sig = (np.sin(2 * np.pi * note * tt) + 0.3 * np.sin(2 * np.pi * 2 * note * tt)) * env
            add(arp, start + k * BEAT / 2, sig * 0.13, 0.28 if k % 2 else 0.72)

        tt = np.arange(int(0.28 * SR)) / SR
        freq = 72.0 * np.exp(-tt / 0.06) + 38.0
        phase = 2 * np.pi * np.cumsum(freq) / SR
        add(kick, start, np.sin(phase) * np.exp(-tt / 0.10) * 0.30, 0.5)

        for k in range(8):
            tt = np.arange(int(0.09 * SR)) / SR
            noise = rng.standard_normal(len(tt))
            noise = highpass(noise, 5200.0) * np.exp(-tt / 0.025)
            add(shaker, start + (k + 0.5) * BEAT / 2, noise * 0.035, 0.62)

    pad = np.column_stack((lowpass(pad[:, 0], 1500), lowpass(pad[:, 1], 1500)))
    bass = np.column_stack((lowpass(bass[:, 0], 260), lowpass(bass[:, 1], 260)))
    arp = np.column_stack((lowpass(arp[:, 0], 3600), lowpass(arp[:, 1], 3600)))

    # Simple ping-pong delay on the arpeggio.
    delay = int(0.375 * SR)
    arp[delay:, 0] += arp[:-delay, 1] * 0.22
    arp[2 * delay:, 1] += arp[:-2 * delay, 0] * 0.10

    mix = pad * 0.55 + bass * 0.35 + arp * 0.55 + kick * 0.18 + shaker * 0.50

    def whoosh(at: float, gain: float) -> None:
        dur = 0.75
        tt = np.arange(int(dur * SR)) / SR
        noise = highpass(rng.standard_normal(len(tt)), 500.0)
        noise = lowpass(noise, 5200.0)
        env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2
        sig = noise * env * gain
        add(mix, at, sig, 0.45)

    def chime(at: float, f: float, gain: float) -> None:
        dur = 1.8
        tt = np.arange(int(dur * SR)) / SR
        env = np.exp(-tt / 0.45)
        sig = (np.sin(2 * np.pi * f * tt) + 0.45 * np.sin(2 * np.pi * 1.5 * f * tt)) * env
        add(mix, at, sig * gain, 0.38)

    # Global final times: scene cuts at ~32.4 / 62.1, readings at ~62.3.
    whoosh(32.15, 0.10)
    whoosh(61.80, 0.09)
    chime(62.30, 880.0, 0.05)
    chime(68.10, 660.0, 0.035)
    whoosh(2.45, 0.10)

    # Intro/outro fades and peak safety. Keep both fades within short renders.
    fi = min(int(1.6 * SR), n)
    fo = min(int(4.0 * SR), n)
    mix[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak:
        mix *= 0.70 / peak

    pcm = (np.clip(mix, -1.0, 1.0) * 32767).astype("<i2")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(args.out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean(mix ** 2)))
    print(f"OUTPUT={args.out} duration={len(mix)/SR:.3f}s rms={20*math.log10(max(rms,1e-9)):.1f}dBFS")


if __name__ == "__main__":
    main()
