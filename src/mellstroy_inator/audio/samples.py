"""Synthesize Mellstroy phrase pack + a demo beat/vocal song."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from mellstroy_inator.audio.dsp import DEFAULT_SR, peak_normalize, save_wav, to_stereo
from mellstroy_inator.paths import demo_dir, samples_dir

PHRASES: list[tuple[str, str, list[tuple[str, float]]]] = [
    ("baba_chay", "Баба чай", [("b", 0.06), ("a", 0.14), ("b", 0.06), ("a", 0.16), ("ch", 0.08), ("a", 0.12), ("i", 0.22)]),
    ("kolbaska", "Колбаска", [("k", 0.06), ("o", 0.12), ("l", 0.07), ("b", 0.06), ("a", 0.12), ("s", 0.08), ("k", 0.06), ("a", 0.2)]),
    ("nu_che", "Ну чё", [("n", 0.07), ("u", 0.16), ("ch", 0.08), ("o", 0.22)]),
    ("davai", "Давай", [("d", 0.06), ("a", 0.12), ("v", 0.07), ("a", 0.12), ("i", 0.22)]),
    ("pognali", "Погнали", [("p", 0.06), ("o", 0.1), ("g", 0.06), ("n", 0.07), ("a", 0.12), ("l", 0.07), ("i", 0.2)]),
    ("ya_zdes", "Я здесь", [("y", 0.08), ("a", 0.14), ("z", 0.08), ("d", 0.06), ("e", 0.12), ("s", 0.18)]),
    ("krutoy", "Крутой", [("k", 0.06), ("r", 0.07), ("u", 0.12), ("t", 0.06), ("o", 0.12), ("i", 0.2)]),
    ("op_opa", "Оп опа", [("o", 0.1), ("p", 0.08), ("o", 0.1), ("p", 0.07), ("a", 0.22)]),
]

# Rough Russian-ish formants (F1, F2, F3)
VOWELS = {
    "a": (750, 1200, 2500),
    "e": (500, 1800, 2500),
    "i": (300, 2200, 3000),
    "o": (500, 900, 2500),
    "u": (350, 700, 2300),
    "y": (400, 1700, 2500),
}
CONS_NOISE = {"b", "p", "d", "t", "k", "g", "ch", "s", "z", "l", "n", "r", "v"}


def _env(n: int, attack: float = 0.08, release: float = 0.18) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    a = max(1, int(n * attack))
    r = max(1, int(n * release))
    env[:a] = np.linspace(0, 1, a, dtype=np.float32)
    env[-r:] = np.linspace(1, 0, r, dtype=np.float32)
    return env


def _glottal(n: int, f0: float, sr: int) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / sr
    # slight vibrato
    f = f0 + 4.5 * np.sin(2 * np.pi * 5.2 * t)
    phase = np.cumsum(f) / sr * 2 * np.pi
    buzz = (np.sin(phase) + 0.35 * np.sin(2 * phase) + 0.12 * np.sin(3 * phase)).astype(np.float32)
    return buzz


def _formant_filter(x: np.ndarray, freqs: tuple[float, float, float], sr: int) -> np.ndarray:
    from scipy.signal import iirpeak, lfilter

    y = np.zeros_like(x)
    for f, q, g in zip(freqs, (8.0, 10.0, 12.0), (1.0, 0.7, 0.4)):
        f = min(f, sr * 0.45)
        b, a = iirpeak(f / (sr / 2), q)
        y += g * lfilter(b, a, x)
    return y.astype(np.float32)


def synth_phone(kind: str, dur: float, f0: float, sr: int) -> np.ndarray:
    n = max(1, int(dur * sr))
    if kind in VOWELS:
        src = _glottal(n, f0, sr)
        y = _formant_filter(src, VOWELS[kind], sr)
        y *= _env(n)
        return y * 0.35
    # consonant: filtered noise + optional residual buzz
    rng = np.random.default_rng(abs(hash(kind)) % (2**31))
    noise = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import butter, lfilter

    lo, hi = (800, 3500) if kind in {"s", "z", "ch"} else (200, 1800)
    b, a = butter(2, [lo / (sr / 2), min(hi, sr * 0.45) / (sr / 2)], btype="band")
    y = lfilter(b, a, noise).astype(np.float32)
    if kind in {"b", "d", "g", "l", "n", "r", "v"}:
        y += 0.25 * _glottal(n, f0, sr)
    y *= _env(n, 0.04, 0.35)
    return y * 0.28


def synth_phrase(phones: list[tuple[str, float]], sr: int = DEFAULT_SR, f0: float = 118.0) -> np.ndarray:
    parts = [synth_phone(k, d, f0, sr) for k, d in phones]
    gap = np.zeros(int(0.02 * sr), dtype=np.float32)
    seq: list[np.ndarray] = []
    for i, p in enumerate(parts):
        seq.append(p)
        if i != len(parts) - 1:
            seq.append(gap)
    mono = np.concatenate(seq) if seq else np.zeros(sr, dtype=np.float32)
    pad = np.zeros(int(0.05 * sr), dtype=np.float32)
    mono = np.concatenate([pad, mono, pad])
    return peak_normalize(to_stereo(mono), 0.8)


def ensure_phrase_pack(sr: int = DEFAULT_SR) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    folder = samples_dir()
    for slug, title, phones in PHRASES:
        path = folder / f"{slug}.wav"
        if not path.exists() or path.stat().st_size < 1000:
            audio = synth_phrase(phones, sr=sr, f0=110 + (abs(hash(slug)) % 40))
            save_wav(path, audio, sr)
        out.append({"id": slug, "title": title, "path": str(path)})
    return out


def _kick(sr: int, dur: float = 0.22) -> np.ndarray:
    t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
    freq = 140 * np.exp(-t * 18) + 35
    phase = np.cumsum(freq) / sr * 2 * np.pi
    return (np.sin(phase) * np.exp(-t * 14)).astype(np.float32)


def _snare(sr: int, dur: float = 0.18) -> np.ndarray:
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(3)
    noise = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import butter, lfilter

    b, a = butter(2, [800 / (sr / 2), 6000 / (sr / 2)], btype="band")
    body = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 20)
    return (0.7 * lfilter(b, a, noise) * np.exp(-t * 16) + 0.35 * body).astype(np.float32)


def _hat(sr: int, dur: float = 0.06) -> np.ndarray:
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(9)
    noise = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import butter, lfilter

    b, a = butter(2, 6000 / (sr / 2), btype="high")
    return (lfilter(b, a, noise) * np.exp(-t * 50)).astype(np.float32)


def _place(buf: np.ndarray, sound: np.ndarray, at: int) -> None:
    n = min(len(sound), len(buf) - at)
    if n > 0 and at >= 0:
        buf[at : at + n] += sound[:n]


def synth_demo_song(sr: int = DEFAULT_SR, bpm: float = 120.0, bars: int = 4) -> np.ndarray:
    beat = 60.0 / bpm
    dur = bars * 4 * beat
    n = int(dur * sr)
    drums = np.zeros(n, dtype=np.float32)
    bass = np.zeros(n, dtype=np.float32)
    other = np.zeros(n, dtype=np.float32)
    vocals = np.zeros(n, dtype=np.float32)
    kick, snare, hat = _kick(sr), _snare(sr), _hat(sr)
    t = np.arange(n, dtype=np.float32) / sr
    # simple two-note bass
    bass_freq = np.where(((t / beat).astype(int) % 4) < 2, 55.0, 73.0)
    bass[:] = 0.35 * np.sin(2 * np.pi * np.cumsum(bass_freq) / sr) * (0.6 + 0.4 * np.sin(2 * np.pi * t / beat))
    # pad
    other[:] = 0.12 * np.sin(2 * np.pi * 220 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * t / (beat * 4)))
    other += 0.08 * np.sin(2 * np.pi * 330 * t)
    phrase = synth_phrase(PHRASES[0][2], sr, f0=140)
    phrase_m = phrase.mean(axis=1)
    for i in range(int(dur / beat)):
        at = int(i * beat * sr)
        if i % 2 == 0:
            _place(drums, kick, at)
        else:
            _place(drums, snare, at)
        _place(drums, hat * 0.5, at)
        _place(drums, hat * 0.35, at + int(0.5 * beat * sr))
        if i % 4 == 0:
            _place(vocals, phrase_m * 0.9, at + int(0.5 * beat * sr))
    mix = np.stack(
        [
            drums * 0.95 + bass * 0.8 + other * 0.7 + vocals * 0.7,
            drums * 0.95 + bass * 0.8 + other * 0.55 + vocals * 0.7,
        ],
        axis=1,
    ).astype(np.float32)
    return peak_normalize(mix, 0.88)


def ensure_demo_song(sr: int = DEFAULT_SR) -> str:
    path = demo_dir() / "demo_song.wav"
    if not path.exists() or path.stat().st_size < 1000:
        save_wav(path, synth_demo_song(sr), sr)
    return str(path)
