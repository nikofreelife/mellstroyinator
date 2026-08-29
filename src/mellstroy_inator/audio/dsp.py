"""Core DSP: IO, resampling, phase vocoder, waveforms."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import median_filter

DEFAULT_SR = 44100
N_FFT = 2048
HOP = 512


def to_stereo(audio: np.ndarray) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 1:
        return np.column_stack([audio, audio])
    if audio.shape[1] == 1:
        return np.repeat(audio, 2, axis=1)
    if audio.shape[1] > 2:
        return audio[:, :2].copy()
    return audio


def to_mono(audio: np.ndarray) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 1:
        return audio
    return audio.mean(axis=1).astype(np.float32)


def resample(audio: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr:
        return np.asarray(audio, dtype=np.float32)
    stereo = to_stereo(audio)
    g = np.gcd(src_sr, dst_sr)
    up, down = dst_sr // g, src_sr // g
    channels = [
        signal.resample_poly(stereo[:, c], up, down).astype(np.float32)
        for c in range(stereo.shape[1])
    ]
    return np.column_stack(channels)


def load_audio(path: str | Path, target_sr: int = DEFAULT_SR) -> tuple[np.ndarray, int]:
    path = Path(path)
    suffix = path.suffix.lower()
    tmp_name = None
    read_path = path
    if suffix in {".mp3", ".m4a", ".ogg", ".flac"} and suffix != ".flac":
        fd, tmp_name = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(path),
            "-ar",
            str(target_sr),
            "-ac",
            "2",
            tmp_name,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        read_path = Path(tmp_name)
    try:
        data, sr = sf.read(str(read_path), always_2d=True, dtype="float32")
    finally:
        if tmp_name:
            Path(tmp_name).unlink(missing_ok=True)
    data = to_stereo(data)
    if sr != target_sr:
        data = resample(data, sr, target_sr)
        sr = target_sr
    return data, sr


def save_wav(path: str | Path, audio: np.ndarray, sr: int = DEFAULT_SR) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), to_stereo(audio), sr, subtype="PCM_16")


def save_mp3(path: str | Path, audio: np.ndarray, sr: int = DEFAULT_SR) -> None:
    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        save_wav(tmp_name, audio, sr)
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            tmp_name,
            "-codec:a",
            "libmp3lame",
            "-qscale:a",
            "2",
            str(path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
    finally:
        Path(tmp_name).unlink(missing_ok=True)


def apply_fades(audio: np.ndarray, sr: int, fade_in: float, fade_out: float) -> np.ndarray:
    out = to_stereo(audio).copy()
    n = len(out)
    fade_in_n = int(max(0.0, fade_in) * sr)
    fade_out_n = int(max(0.0, fade_out) * sr)
    if fade_in_n > 0:
        fade_in_n = min(fade_in_n, n)
        ramp = np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)
        out[:fade_in_n] *= ramp[:, None]
    if fade_out_n > 0:
        fade_out_n = min(fade_out_n, n)
        ramp = np.linspace(1.0, 0.0, fade_out_n, dtype=np.float32)
        out[n - fade_out_n :] *= ramp[:, None]
    return out


def waveform_peaks(audio: np.ndarray, bins: int) -> np.ndarray:
    mono = np.abs(to_mono(audio))
    if len(mono) == 0 or bins <= 0:
        return np.zeros(max(bins, 1), dtype=np.float32)
    if len(mono) <= bins:
        padded = np.zeros(bins, dtype=np.float32)
        padded[: len(mono)] = mono
        return padded
    step = len(mono) / bins
    peaks = np.empty(bins, dtype=np.float32)
    for i in range(bins):
        a = int(i * step)
        b = int((i + 1) * step)
        peaks[i] = float(mono[a:b].max()) if b > a else 0.0
    return peaks


def _stft_mono(x: np.ndarray, n_fft: int = N_FFT, hop: int = HOP):
    f, t, z = signal.stft(
        x,
        fs=1.0,
        window="hann",
        nperseg=n_fft,
        noverlap=n_fft - hop,
        nfft=n_fft,
        boundary="zeros",
        padded=True,
    )
    return z


def _istft_mono(z: np.ndarray, n_fft: int = N_FFT, hop: int = HOP, length: int | None = None):
    _, x = signal.istft(
        z,
        fs=1.0,
        window="hann",
        nperseg=n_fft,
        noverlap=n_fft - hop,
        nfft=n_fft,
        input_onesided=True,
    )
    x = x.astype(np.float32)
    if length is not None:
        if len(x) < length:
            x = np.pad(x, (0, length - len(x)))
        else:
            x = x[:length]
    return x


def time_stretch(audio: np.ndarray, rate: float, n_fft: int = N_FFT, hop: int = HOP) -> np.ndarray:
    """Change duration/speed. rate > 1 is faster (shorter)."""
    stereo = to_stereo(audio)
    if abs(rate - 1.0) < 1e-4:
        return stereo
    rate = float(np.clip(rate, 0.25, 4.0))
    channels = []
    for c in range(stereo.shape[1]):
        z = _stft_mono(stereo[:, c], n_fft, hop)
        n_in = z.shape[1]
        n_out = max(2, int(np.round(n_in / rate)))
        idx = np.linspace(0, n_in - 1, n_out)
        mag = np.abs(z)
        phase = np.angle(z)
        mag_i = np.empty((z.shape[0], n_out), dtype=np.float64)
        for k in range(z.shape[0]):
            mag_i[k] = np.interp(idx, np.arange(n_in), mag[k])
        dphi = np.diff(phase, axis=1, prepend=phase[:, :1])
        dphi = (dphi + np.pi) % (2 * np.pi) - np.pi
        out_phase = np.zeros((z.shape[0], n_out), dtype=np.float64)
        out_phase[:, 0] = phase[:, 0]
        for i in range(1, n_out):
            src = min(int(idx[i]), n_in - 1)
            out_phase[:, i] = out_phase[:, i - 1] + dphi[:, src]
        z_out = mag_i * np.exp(1j * out_phase)
        out_len = int(round(len(stereo) / rate))
        channels.append(_istft_mono(z_out, n_fft, hop, length=out_len))
    n = min(len(ch) for ch in channels)
    return np.column_stack([ch[:n] for ch in channels]).astype(np.float32)


def pitch_shift(audio: np.ndarray, semitones: float, sr: int = DEFAULT_SR) -> np.ndarray:
    """Shift pitch in semitones without changing duration."""
    stereo = to_stereo(audio)
    if abs(semitones) < 1e-3:
        return stereo
    factor = 2.0 ** (float(semitones) / 12.0)
    stretched = time_stretch(stereo, 1.0 / factor)
    # Slower playback (longer) then resample down to original length → higher pitch.
    shifted = resample(stretched, int(round(sr * factor)), sr)
    n = len(stereo)
    if len(shifted) < n:
        out = np.zeros((n, 2), dtype=np.float32)
        out[: len(shifted)] = shifted
        return out
    return shifted[:n]


def db_to_gain(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def peak_normalize(audio: np.ndarray, peak: float = 0.89) -> np.ndarray:
    stereo = to_stereo(audio)
    m = float(np.max(np.abs(stereo)))
    if m < 1e-9:
        return stereo
    return (stereo * (peak / m)).astype(np.float32)


def hpss_magnitude(mag: np.ndarray, harm_len: int = 31, perc_len: int = 31) -> tuple[np.ndarray, np.ndarray]:
    harm = median_filter(mag, size=(1, harm_len))
    perc = median_filter(mag, size=(perc_len, 1))
    mask_h = harm / (harm + perc + 1e-8)
    mask_p = perc / (harm + perc + 1e-8)
    return mag * mask_h, mag * mask_p
