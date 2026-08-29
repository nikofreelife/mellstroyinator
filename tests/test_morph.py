from __future__ import annotations

import numpy as np

from mellstroy_inator.audio.dsp import DEFAULT_SR, to_stereo
from mellstroy_inator.audio.morph import MorphEngine, spectral_morph


def _burst_train(n, sr, hz=4.0):
    t = np.arange(n) / sr
    env = (np.sin(2 * np.pi * hz * t) > 0.3).astype(np.float32)
    carrier = env * np.random.default_rng(0).standard_normal(n).astype(np.float32) * 0.3
    return to_stereo(carrier)


def _vowel(n, sr, f1=700.0, f2=1800.0):
    t = np.arange(n, dtype=np.float32) / sr
    v = 0.25 * np.sin(2 * np.pi * 120 * t)
    v += 0.2 * np.sin(2 * np.pi * f1 * t)
    v += 0.15 * np.sin(2 * np.pi * f2 * t)
    return to_stereo(v)


def test_spectral_morph_output_shape_and_energy():
    sr = DEFAULT_SR
    n = sr // 2
    car = _burst_train(n, sr)
    mod = _vowel(n, sr)
    out = spectral_morph(car, mod, xy=(0.5, 0.5), sr=sr)
    assert out.shape == car.shape
    assert float(np.max(np.abs(out))) > 1e-3
    dry = spectral_morph(car, mod, xy=(0.0, 0.5), sr=sr)
    # dry should be closer to carrier than fully wet
    err_dry = float(np.mean((dry - car) ** 2))
    err_wet = float(np.mean((out - car) ** 2))
    assert err_dry < err_wet


def test_morph_engine_default_xy_center():
    eng = MorphEngine()
    assert eng.xy == (0.5, 0.5)
    eng.set_xy(1.5, -1)
    assert eng.xy == (1.0, 0.0)


def test_disabled_morph_returns_carrier():
    eng = MorphEngine()
    eng.enabled = False
    car = _burst_train(2048, DEFAULT_SR)
    mod = _vowel(2048, DEFAULT_SR)
    out = eng.process(car, mod)
    assert np.allclose(out[:2048], car[:2048], atol=1e-6)
