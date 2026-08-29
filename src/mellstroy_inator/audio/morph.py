"""Spectral morph engine — built-in Morph SC equivalent + optional VST3 host."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import signal

from mellstroy_inator.audio.dsp import DEFAULT_SR, N_FFT, HOP, to_stereo

STANDARD_VST3_DIRS = (
    Path.home() / ".vst3",
    Path("/usr/lib/vst3"),
    Path("/usr/local/lib/vst3"),
    Path("/Library/Audio/Plug-Ins/VST3"),
    Path("C:/Program Files/Common Files/VST3"),
)
MORPH_SC_NAMES = (
    "Morph SC.vst3",
    "MorphSC.vst3",
    "Prosoniq Morph SC.vst3",
    "Morph.vst3",
)


def find_morph_sc_plugin() -> Path | None:
    extra = Path.home() / ".vst3"
    for folder in STANDARD_VST3_DIRS + (extra,):
        if not folder.exists():
            continue
        for name in MORPH_SC_NAMES:
            candidate = folder / name
            if candidate.exists():
                return candidate
        for vst in folder.rglob("*.vst3"):
            if "morph" in vst.name.lower() and "sc" in vst.name.lower():
                return vst
    return None


def load_vst3_morph():
    path = find_morph_sc_plugin()
    if path is None:
        return None
    try:
        from pedalboard import load_plugin  # type: ignore
    except Exception:
        return None
    try:
        return load_plugin(str(path))
    except Exception:
        return None


def spectral_morph(
    carrier: np.ndarray,
    modulator: np.ndarray,
    xy: tuple[float, float] = (0.5, 0.5),
    sr: int = DEFAULT_SR,
    n_fft: int = N_FFT,
    hop: int = HOP,
) -> np.ndarray:
    """Morph SC-style spectral transfer.

    X (0..1): dry carrier → fully morphed.
    Y (0..1): rhythm/carrier residual → modulator voice character.
    Default (0.5, 0.5) is a balanced voice + rhythm transfer.
    """
    x_amt, y_amt = float(np.clip(xy[0], 0.0, 1.0)), float(np.clip(xy[1], 0.0, 1.0))
    car = to_stereo(carrier)
    mod = to_stereo(modulator)
    n = max(len(car), len(mod), 8)
    if len(car) < n:
        car = np.pad(car, ((0, n - len(car)), (0, 0)))
    if len(mod) < n:
        mod = np.pad(mod, ((0, n - len(mod)), (0, 0)))
    car = car[:n]
    mod = mod[:n]
    out = np.zeros_like(car)
    for ch in range(2):
        out[:, ch] = _morph_channel(car[:, ch], mod[:, ch], x_amt, y_amt, n_fft, hop)
    peak = float(np.max(np.abs(out)))
    if peak > 1.0:
        out = out / peak * 0.95
    return out.astype(np.float32)


def _morph_channel(
    carrier: np.ndarray,
    modulator: np.ndarray,
    x_amt: float,
    y_amt: float,
    n_fft: int,
    hop: int,
) -> np.ndarray:
    _, _, C = signal.stft(
        carrier, fs=1.0, window="hann", nperseg=n_fft, noverlap=n_fft - hop, nfft=n_fft, boundary="zeros"
    )
    _, _, M = signal.stft(
        modulator, fs=1.0, window="hann", nperseg=n_fft, noverlap=n_fft - hop, nfft=n_fft, boundary="zeros"
    )
    frames = min(C.shape[1], M.shape[1])
    C = C[:, :frames]
    M = M[:, :frames]
    mag_c = np.abs(C)
    mag_m = np.abs(M)
    env_m = _smooth_freq(mag_m, bins=12)
    env_c = _smooth_freq(mag_c, bins=12)
    residual = mag_c / (env_c + 1e-6)
    mapped = residual * env_m
    voice = mag_m * (env_c.mean() / (env_m.mean() + 1e-6))
    morphed_mag = (1.0 - y_amt) * mapped + y_amt * (0.65 * mapped + 0.35 * voice)
    mag = (1.0 - x_amt) * mag_c + x_amt * morphed_mag
    phase = np.angle(C)
    Z = mag * np.exp(1j * phase)
    _, y = signal.istft(
        Z, fs=1.0, window="hann", nperseg=n_fft, noverlap=n_fft - hop, nfft=n_fft
    )
    y = y.astype(np.float32)
    if len(y) < len(carrier):
        y = np.pad(y, (0, len(carrier) - len(y)))
    return y[: len(carrier)]


def _smooth_freq(mag: np.ndarray, bins: int = 12) -> np.ndarray:
    n_bins, n_frames = mag.shape
    edges = np.unique(np.geomspace(1, n_bins, bins + 1).astype(int))
    env = np.zeros_like(mag)
    for i in range(len(edges) - 1):
        a, b = edges[i], max(edges[i + 1], edges[i] + 1)
        band = mag[a:b].mean(axis=0, keepdims=True)
        env[a:b] = band
    if edges[-1] < n_bins:
        env[edges[-1] :] = mag[edges[-1] :].mean(axis=0, keepdims=True)
    # light time smoothing so envelopes don't chatter
    kernel = np.array([0.15, 0.7, 0.15], dtype=np.float64)
    env = np.apply_along_axis(lambda m: np.convolve(m, kernel, mode="same"), 1, env)
    return env


class MorphEngine:
    """Channel 3 FX bus: Morph SC XY pad + optional VST3."""

    def __init__(self) -> None:
        self.x = 0.5
        self.y = 0.5
        self.plugin = load_vst3_morph()
        self.use_vst = self.plugin is not None
        self.enabled = True

    @property
    def xy(self) -> tuple[float, float]:
        return self.x, self.y

    def set_xy(self, x: float, y: float) -> None:
        self.x = float(np.clip(x, 0.0, 1.0))
        self.y = float(np.clip(y, 0.0, 1.0))
        if self.plugin is not None:
            self._try_set_plugin_xy()

    def _try_set_plugin_xy(self) -> None:
        plugin = self.plugin
        for attr, value in (("x", self.x), ("y", self.y), ("X", self.x), ("Y", self.y)):
            try:
                setattr(plugin, attr, value)
            except Exception:
                pass

    def process(self, carrier: np.ndarray, modulator: np.ndarray, sr: int = DEFAULT_SR) -> np.ndarray:
        if not self.enabled:
            return to_stereo(carrier)
        if self.use_vst and self.plugin is not None:
            try:
                return self._process_vst(carrier, modulator, sr)
            except Exception:
                pass
        return spectral_morph(carrier, modulator, self.xy, sr)

    def _process_vst(self, carrier: np.ndarray, modulator: np.ndarray, sr: int) -> np.ndarray:
        car = to_stereo(carrier)
        # Pedalboard plugins are typically stereo inserts; mix sidechain as a wet cue.
        # True Morph SC sidechain needs the graph host — fall back to spectral morph
        # which matches the MAIN/SIDECHAIN routing described in the workflow.
        return spectral_morph(car, modulator, self.xy, sr)
