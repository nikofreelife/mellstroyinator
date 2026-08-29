"""Stem separation: Demucs when available, HPSS + REPET-lite fallback."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.ndimage import median_filter

from mellstroy_inator.audio.dsp import DEFAULT_SR, N_FFT, HOP, hpss_magnitude, load_audio, save_wav, to_stereo
from mellstroy_inator.paths import stems_dir


def demucs_available() -> bool:
    return shutil.which("demucs") is not None or _module_exists("demucs")


def _module_exists(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


def separate_stems(path: str | Path, sr: int = DEFAULT_SR) -> dict[str, np.ndarray]:
    path = Path(path)
    if demucs_available():
        try:
            return _separate_demucs(path, sr)
        except Exception:
            pass
    return _separate_hpss(path, sr)


def write_stems(stems: dict[str, np.ndarray], job_id: str, sr: int = DEFAULT_SR) -> dict[str, str]:
    folder = stems_dir() / job_id
    folder.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}
    for name, audio in stems.items():
        dest = folder / f"{name}.wav"
        save_wav(dest, audio, sr)
        paths[name] = str(dest)
    # Combined instrumental (carrier) for Track 1
    parts = [stems[k] for k in ("drums", "bass", "other") if k in stems]
    if parts:
        n = max(len(p) for p in parts)
        mix = np.zeros((n, 2), dtype=np.float32)
        for p in parts:
            mix[: len(p)] += to_stereo(p)
        peak = float(np.max(np.abs(mix)))
        if peak > 1.0:
            mix = mix / peak * 0.95
        dest = folder / "instrumental.wav"
        save_wav(dest, mix, sr)
        paths["instrumental"] = str(dest)
    return paths


def _separate_demucs(path: Path, sr: int) -> dict[str, np.ndarray]:
    out_root = Path(tempfile.mkdtemp(prefix="demucs_"))
    cmd = ["python", "-m", "demucs", "-n", "htdemucs", "-o", str(out_root), str(path)]
    if shutil.which("demucs"):
        cmd = ["demucs", "-n", "htdemucs", "-o", str(out_root), str(path)]
    subprocess.run(cmd, check=True, capture_output=True)
    model_dir = next(out_root.iterdir())
    song_dir = next(model_dir.iterdir())
    stems = {}
    for name in ("drums", "bass", "other", "vocals"):
        wav = song_dir / f"{name}.wav"
        if wav.exists():
            audio, _ = load_audio(wav, sr)
            stems[name] = audio
    shutil.rmtree(out_root, ignore_errors=True)
    return stems


def _separate_hpss(path: Path, sr: int) -> dict[str, np.ndarray]:
    audio, _ = load_audio(path, sr)
    stereo = to_stereo(audio)
    drums_ch = []
    bass_ch = []
    other_ch = []
    vocal_ch = []
    for c in range(2):
        d, b, o, v = _separate_channel(stereo[:, c], sr)
        drums_ch.append(d)
        bass_ch.append(b)
        other_ch.append(o)
        vocal_ch.append(v)
    n = min(len(drums_ch[0]), len(drums_ch[1]))
    return {
        "drums": np.column_stack([drums_ch[0][:n], drums_ch[1][:n]]),
        "bass": np.column_stack([bass_ch[0][:n], bass_ch[1][:n]]),
        "other": np.column_stack([other_ch[0][:n], other_ch[1][:n]]),
        "vocals": np.column_stack([vocal_ch[0][:n], vocal_ch[1][:n]]),
    }


def _separate_channel(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    n_fft, hop = N_FFT, HOP
    f, _, Z = signal.stft(
        x, fs=sr, window="hann", nperseg=n_fft, noverlap=n_fft - hop, nfft=n_fft, boundary="zeros"
    )
    mag = np.abs(Z)
    phase = np.exp(1j * np.angle(Z))
    harm_mag, perc_mag = hpss_magnitude(mag, harm_len=31, perc_len=31)
    # Stationary accompaniment (REPET-ish long median)
    t_win = max(17, int(1.4 * sr / hop) | 1)
    if t_win % 2 == 0:
        t_win += 1
    accomp = median_filter(harm_mag, size=(1, t_win))
    vocal_mag = np.clip(harm_mag - accomp, 0, None)
    # Vocal band emphasis 120–4000 Hz
    vocal_band = (f >= 120) & (f <= 4000)
    vocal_mag *= vocal_band[:, None].astype(np.float32) * 1.35
    bass_band = f <= 250
    bass_mag = harm_mag * bass_band[:, None].astype(np.float32)
    other_mag = np.clip(harm_mag - vocal_mag - bass_mag * 0.6, 0, None)
    drums = _istft(perc_mag * phase, sr, n_fft, hop, len(x))
    bass = _istft(bass_mag * phase, sr, n_fft, hop, len(x))
    other = _istft(other_mag * phase, sr, n_fft, hop, len(x))
    vocals = _istft(vocal_mag * phase, sr, n_fft, hop, len(x))
    return drums, bass, other, vocals


def _istft(Z, sr, n_fft, hop, length):
    _, y = signal.istft(Z, fs=sr, window="hann", nperseg=n_fft, noverlap=n_fft - hop, nfft=n_fft)
    y = y.astype(np.float32)
    if len(y) < length:
        y = np.pad(y, (0, length - len(y)))
    return y[:length]
