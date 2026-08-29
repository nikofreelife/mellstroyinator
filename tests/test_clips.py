from __future__ import annotations

import numpy as np

import pytest

from mellstroy_inator.audio.clips import TRACK_VOCALS, AudioClip, mix_clips
from mellstroy_inator.audio.dsp import DEFAULT_SR, save_wav, to_stereo


def _write_tone(path, freq=220.0, dur=1.0):
    t = np.linspace(0, dur, int(DEFAULT_SR * dur), endpoint=False, dtype=np.float32)
    save_wav(path, to_stereo(0.5 * np.sin(2 * np.pi * freq * t)), DEFAULT_SR)


def test_split_preserves_audio_continuity(tmp_path):
    wav = tmp_path / "c.wav"
    _write_tone(wav, dur=1.0)
    clip = AudioClip(path=str(wav), track=TRACK_VOCALS, start=1.0, duration=1.0)
    parts = clip.split(1.4)
    assert parts is not None
    left, right = parts
    assert left.duration == pytest.approx(0.4, abs=0.02)
    assert right.start == pytest.approx(1.4, abs=0.02)
    assert abs((left.duration + right.duration) - 1.0) < 0.02


def test_split_rejects_edges(tmp_path):
    wav = tmp_path / "c.wav"
    _write_tone(wav, dur=0.5)
    clip = AudioClip(path=str(wav), track=0, start=0.0)
    assert clip.split(0.0) is None
    assert clip.split(clip.end) is None


def test_mix_clips_places_at_start(tmp_path):
    wav = tmp_path / "c.wav"
    _write_tone(wav, dur=0.25)
    clip = AudioClip(path=str(wav), track=0, start=0.5)
    buf = mix_clips([clip], t0=0.0, n_samples=int(DEFAULT_SR * 1.0))
    early = float(np.max(np.abs(buf[: int(0.4 * DEFAULT_SR)])))
    late = float(np.max(np.abs(buf[int(0.5 * DEFAULT_SR) : int(0.7 * DEFAULT_SR)])))
    assert early < 0.02
    assert late > 0.1


def test_make_unique_copies_file(tmp_path, monkeypatch):
    monkeypatch.setenv("MELLSTROY_INATOR_DATA", str(tmp_path / "data"))
    wav = tmp_path / "src.wav"
    _write_tone(wav, dur=0.2)
    clip = AudioClip(path=str(wav), track=2, start=0.0)
    clone = clip.make_unique()
    assert clone.path != clip.path
    assert PathExists(clone.path)


def PathExists(p: str) -> bool:
    from pathlib import Path

    return Path(p).is_file()


def test_fit_to_tempo_changes_speed(tmp_path):
    wav = tmp_path / "c.wav"
    _write_tone(wav, dur=1.0)
    clip = AudioClip(path=str(wav), track=0, start=0.0)
    clip.fit_to_tempo(project_bpm=140.0, native_bpm=70.0)
    assert clip.speed == 2.0
