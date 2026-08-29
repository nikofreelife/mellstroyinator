from __future__ import annotations

import numpy as np
import pytest

from mellstroy_inator.audio.dsp import (
    DEFAULT_SR,
    apply_fades,
    peak_normalize,
    pitch_shift,
    resample,
    save_wav,
    time_stretch,
    to_stereo,
    waveform_peaks,
)


def _tone(freq: float, dur: float = 0.5, sr: int = DEFAULT_SR) -> np.ndarray:
    t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
    return to_stereo(0.4 * np.sin(2 * np.pi * freq * t))


def test_to_stereo_mono_and_multi():
    mono = np.ones(8, dtype=np.float32)
    st = to_stereo(mono)
    assert st.shape == (8, 2)
    assert np.allclose(st[:, 0], st[:, 1])


def test_resample_doubles_length_when_upsampling():
    x = _tone(440, 0.2)
    y = resample(x, DEFAULT_SR, DEFAULT_SR * 2)
    assert abs(len(y) - len(x) * 2) <= 8


def test_fades_start_and_end_near_zero():
    x = np.ones((1000, 2), dtype=np.float32)
    y = apply_fades(x, 1000, fade_in=0.1, fade_out=0.1)
    assert y[0, 0] == pytest.approx(0.0, abs=1e-5)
    assert y[-1, 0] == pytest.approx(0.0, abs=1e-5)
    assert y[500, 0] == pytest.approx(1.0, abs=1e-5)


def test_time_stretch_faster_is_shorter():
    x = _tone(220, 1.0)
    y = time_stretch(x, 2.0)
    assert len(y) < len(x) * 0.7
    assert len(y) > len(x) * 0.3


def test_pitch_shift_preserves_duration():
    x = _tone(220, 0.4)
    y = pitch_shift(x, 7)
    assert abs(len(y) - len(x)) <= 4
    assert float(np.max(np.abs(y))) > 0.01


def test_waveform_peaks_count_and_range():
    x = _tone(100, 0.3)
    peaks = waveform_peaks(x, 64)
    assert peaks.shape == (64,)
    assert float(peaks.max()) > 0
    assert float(peaks.min()) >= 0


def test_peak_normalize_and_roundtrip_wav(tmp_path):
    x = _tone(330, 0.1) * 0.1
    y = peak_normalize(x, 0.89)
    assert float(np.max(np.abs(y))) == pytest.approx(0.89, abs=0.02)
    path = tmp_path / "t.wav"
    save_wav(path, y, DEFAULT_SR)
    assert path.stat().st_size > 100
