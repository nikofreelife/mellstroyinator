from __future__ import annotations

import numpy as np

from mellstroy_inator.audio.dsp import DEFAULT_SR, save_wav, to_stereo
from mellstroy_inator.audio.stems import separate_stems, write_stems


def _demo_mix(sr=DEFAULT_SR, dur=1.5):
    n = int(sr * dur)
    t = np.arange(n) / sr
    # kick-like clicks
    drums = np.zeros(n, dtype=np.float32)
    for i in range(int(dur * 2)):
        a = int(i * 0.5 * sr)
        k = np.arange(int(0.05 * sr)) / sr
        burst = (np.sin(2 * np.pi * 80 * k) * np.exp(-k * 40)).astype(np.float32)
        drums[a : a + len(burst)] += burst
    bass = 0.4 * np.sin(2 * np.pi * 55 * t).astype(np.float32)
    vocals = 0.35 * np.sin(2 * np.pi * 900 * t).astype(np.float32) * (
        0.5 + 0.5 * np.sin(2 * np.pi * 3 * t)
    )
    other = 0.15 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
    mix = to_stereo(drums * 0.9 + bass + vocals + other)
    return mix


def test_hpss_returns_four_stems(tmp_path):
    wav = tmp_path / "mix.wav"
    save_wav(wav, _demo_mix(), DEFAULT_SR)
    stems = separate_stems(wav)
    assert set(stems) >= {"drums", "bass", "other", "vocals"}
    n = len(stems["vocals"])
    for name, audio in stems.items():
        assert audio.ndim == 2
        assert abs(len(audio) - n) < 8
        assert float(np.max(np.abs(audio))) > 0.0, name


def test_write_stems_builds_instrumental(tmp_path, monkeypatch):
    monkeypatch.setenv("MELLSTROY_INATOR_DATA", str(tmp_path / "data"))
    wav = tmp_path / "mix.wav"
    save_wav(wav, _demo_mix(), DEFAULT_SR)
    stems = separate_stems(wav)
    paths = write_stems(stems, "job1")
    assert "instrumental" in paths
    from pathlib import Path

    assert Path(paths["instrumental"]).is_file()
    assert Path(paths["vocals"]).is_file()
