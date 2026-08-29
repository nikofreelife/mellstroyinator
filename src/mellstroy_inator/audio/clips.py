from __future__ import annotations

import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from mellstroy_inator.audio.dsp import (
    DEFAULT_SR,
    apply_fades,
    load_audio,
    pitch_shift,
    time_stretch,
    to_stereo,
    waveform_peaks,
)
from mellstroy_inator.paths import unique_dir

TRACK_MUSIC = 0
TRACK_VOCALS = 1
TRACK_PHRASES = 2
TRACK_NAMES = ("Бит & Драмка", "Вокал", "Фразы Мелстроя")
TRACK_NAMES_EN = ("Music / Instrumental", "Original Vocals", "Mellstroy Phrases")

_audio_cache: dict[str, tuple[np.ndarray, int]] = {}
_processed_cache: dict[tuple, np.ndarray] = {}


def clear_audio_caches() -> None:
    _audio_cache.clear()
    _processed_cache.clear()


def cached_load(path: str, sr: int = DEFAULT_SR) -> np.ndarray:
    key = f"{path}::{sr}"
    if key not in _audio_cache:
        data, _ = load_audio(path, sr)
        _audio_cache[key] = (data, sr)
    return _audio_cache[key][0]


@dataclass
class AudioClip:
    path: str
    track: int
    start: float = 0.0
    offset: float = 0.0
    duration: float | None = None
    fade_in: float = 0.0
    fade_out: float = 0.0
    pitch: int = 0
    speed: float = 1.0
    gain: float = 1.0
    color: str = "#3de0c6"
    name: str = ""
    clip_id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])

    def __post_init__(self) -> None:
        if not self.name:
            self.name = Path(self.path).stem
        raw = cached_load(self.path)
        raw_dur = len(raw) / DEFAULT_SR
        max_dur = max(0.0, (raw_dur - self.offset) / max(self.speed, 1e-6))
        if self.duration is None:
            self.duration = max_dur
        else:
            self.duration = float(min(self.duration, max_dur)) if max_dur > 0 else 0.0

    @property
    def end(self) -> float:
        return self.start + float(self.duration or 0.0)

    def source_duration(self) -> float:
        return len(cached_load(self.path)) / DEFAULT_SR

    def processed_audio(self) -> np.ndarray:
        key = (self.path, round(self.offset, 4), round(self.duration or 0, 4), int(self.pitch), round(self.speed, 4))
        if key not in _processed_cache:
            raw = cached_load(self.path)
            sr = DEFAULT_SR
            start_i = int(self.offset * sr)
            src_len = int((self.duration or 0.0) * self.speed * sr)
            chunk = to_stereo(raw[start_i : start_i + max(src_len, 1)])
            if abs(self.speed - 1.0) > 1e-3:
                chunk = time_stretch(chunk, self.speed)
            if self.pitch:
                chunk = pitch_shift(chunk, self.pitch, sr)
            target_n = int(round((self.duration or 0.0) * sr))
            if target_n <= 0:
                _processed_cache[key] = np.zeros((1, 2), dtype=np.float32)
            else:
                if len(chunk) < target_n:
                    pad = np.zeros((target_n, 2), dtype=np.float32)
                    pad[: len(chunk)] = chunk
                    chunk = pad
                _processed_cache[key] = chunk[:target_n]
        audio = _processed_cache[key]
        faded = apply_fades(audio, DEFAULT_SR, self.fade_in, self.fade_out)
        if abs(self.gain - 1.0) > 1e-6:
            faded = faded * float(self.gain)
        return faded

    def peaks(self, bins: int) -> np.ndarray:
        return waveform_peaks(self.processed_audio(), bins)

    def split(self, at_time: float) -> tuple["AudioClip", "AudioClip"] | None:
        local = at_time - self.start
        if local <= 0.02 or local >= (self.duration or 0) - 0.02:
            return None
        left = AudioClip(
            path=self.path,
            track=self.track,
            start=self.start,
            offset=self.offset,
            duration=local,
            fade_in=self.fade_in,
            fade_out=min(self.fade_out, local * 0.25),
            pitch=self.pitch,
            speed=self.speed,
            gain=self.gain,
            color=self.color,
            name=self.name,
        )
        right_offset = self.offset + local * self.speed
        right_dur = (self.duration or 0.0) - local
        right = AudioClip(
            path=self.path,
            track=self.track,
            start=at_time,
            offset=right_offset,
            duration=right_dur,
            fade_in=min(self.fade_in, right_dur * 0.25),
            fade_out=self.fade_out,
            pitch=self.pitch,
            speed=self.speed,
            gain=self.gain,
            color=self.color,
            name=self.name,
        )
        return left, right

    def make_unique(self) -> "AudioClip":
        src = Path(self.path)
        dest = unique_dir() / f"{self.clip_id}_{src.name}"
        shutil.copy2(src, dest)
        clone = AudioClip(
            path=str(dest),
            track=self.track,
            start=self.start,
            offset=self.offset,
            duration=self.duration,
            fade_in=self.fade_in,
            fade_out=self.fade_out,
            pitch=self.pitch,
            speed=self.speed,
            gain=self.gain,
            color=self.color,
            name=f"{self.name} (unique)",
        )
        return clone

    def fit_to_tempo(self, project_bpm: float, native_bpm: float = 120.0) -> None:
        if native_bpm <= 1 or project_bpm <= 1:
            return
        self.speed = float(np.clip(project_bpm / native_bpm, 0.25, 4.0))
        raw = cached_load(self.path)
        max_dur = max(0.0, (len(raw) / DEFAULT_SR - self.offset) / self.speed)
        self.duration = max_dur


def mix_clips(
    clips: list[AudioClip],
    t0: float,
    n_samples: int,
    sr: int = DEFAULT_SR,
) -> np.ndarray:
    out = np.zeros((n_samples, 2), dtype=np.float32)
    t1 = t0 + n_samples / sr
    for clip in clips:
        if clip.end <= t0 or clip.start >= t1:
            continue
        audio = clip.processed_audio()
        clip_start_i = int(round(clip.start * sr))
        buf_start = int(round(t0 * sr))
        src_from = max(0, buf_start - clip_start_i)
        dst_from = max(0, clip_start_i - buf_start)
        n = min(len(audio) - src_from, n_samples - dst_from)
        if n <= 0:
            continue
        out[dst_from : dst_from + n] += audio[src_from : src_from + n]
    return out
