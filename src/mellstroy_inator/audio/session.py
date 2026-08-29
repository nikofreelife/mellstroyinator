from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from mellstroy_inator.audio.clips import (
    TRACK_MUSIC,
    TRACK_PHRASES,
    TRACK_VOCALS,
    AudioClip,
    mix_clips,
)
from mellstroy_inator.audio.dsp import DEFAULT_SR, db_to_gain, to_stereo
from mellstroy_inator.audio.morph import MorphEngine


@dataclass
class MixerChannel:
    name: str
    gain_db: float = 0.0
    mute: bool = False
    solo: bool = False
    pan: float = 0.0  # -1 left … +1 right

    def linear(self) -> float:
        if self.mute:
            return 0.0
        return db_to_gain(self.gain_db)


@dataclass
class MixerState:
    music: MixerChannel = field(default_factory=lambda: MixerChannel("CH1 Music / Carrier"))
    phrases: MixerChannel = field(default_factory=lambda: MixerChannel("CH2 Phrases / Sidechain"))
    morph: MixerChannel = field(default_factory=lambda: MixerChannel("CH3 Morph SC"))
    vocals: MixerChannel = field(default_factory=lambda: MixerChannel("Dry Vox"))
    master: MixerChannel = field(default_factory=lambda: MixerChannel("Master"))

    def channels(self) -> list[MixerChannel]:
        return [self.music, self.phrases, self.morph, self.vocals, self.master]


class Session:
    """Project graph: 3 tracks, Morph SC routing, master mix."""

    def __init__(self) -> None:
        self.sr = DEFAULT_SR
        self.bpm = 120.0
        self.clips: list[AudioClip] = []
        self.mixer = MixerState()
        self.morph = MorphEngine()
        self.song_path: str | None = None
        self.stem_paths: dict[str, str] = {}
        self.stems_ready = False
        self.vocals_edited = False

    def clips_on(self, track: int) -> list[AudioClip]:
        return [c for c in self.clips if c.track == track]

    def add_clip(self, clip: AudioClip) -> AudioClip:
        self.clips.append(clip)
        return clip

    def remove_clip(self, clip: AudioClip) -> None:
        self.clips = [c for c in self.clips if c.clip_id != clip.clip_id]
        if clip.track == TRACK_VOCALS:
            self.vocals_edited = True

    def replace_clip(self, old: AudioClip, *new: AudioClip) -> None:
        idx = next((i for i, c in enumerate(self.clips) if c.clip_id == old.clip_id), None)
        if idx is None:
            self.clips.extend(new)
            return
        self.clips[idx : idx + 1] = list(new)

    def split_clip(self, clip: AudioClip, at_time: float) -> bool:
        parts = clip.split(at_time)
        if not parts:
            return False
        self.replace_clip(clip, parts[0], parts[1])
        if clip.track == TRACK_VOCALS:
            self.vocals_edited = True
        return True

    def duration(self) -> float:
        if not self.clips:
            return 8.0
        return max(c.end for c in self.clips) + 0.5

    def workflow_step(self) -> int:
        if not self.clips_on(TRACK_MUSIC):
            return 1
        if not self.stems_ready:
            return 2
        if not self.vocals_edited:
            return 3
        if not self.clips_on(TRACK_PHRASES):
            return 4
        return 5

    def render_buses(self, t0: float, n_samples: int) -> dict[str, np.ndarray]:
        music = mix_clips(self.clips_on(TRACK_MUSIC), t0, n_samples, self.sr)
        vocals = mix_clips(self.clips_on(TRACK_VOCALS), t0, n_samples, self.sr)
        phrases = mix_clips(self.clips_on(TRACK_PHRASES), t0, n_samples, self.sr)
        music *= self.mixer.music.linear()
        phrases *= self.mixer.phrases.linear()
        vocals *= self.mixer.vocals.linear()
        music = _pan(music, self.mixer.music.pan)
        phrases = _pan(phrases, self.mixer.phrases.pan)
        vocals = _pan(vocals, self.mixer.vocals.pan)
        morphed = self.morph.process(music, phrases, self.sr)
        morphed = morphed * self.mixer.morph.linear()
        # Master = Morph SC bus + un-morphed backing (remaining original vocals)
        master = morphed + vocals
        master = master * self.mixer.master.linear()
        peak = float(np.max(np.abs(master)))
        if peak > 1.0:
            master = master / peak * 0.98
        return {
            "music": music,
            "phrases": phrases,
            "morph": morphed,
            "vocals": vocals,
            "master": to_stereo(master),
        }

    def render_range(self, t0: float, t1: float) -> np.ndarray:
        n = max(1, int(round((t1 - t0) * self.sr)))
        return self.render_buses(t0, n)["master"]

    def render_all(self) -> np.ndarray:
        return self.render_range(0.0, self.duration())


def _pan(audio: np.ndarray, pan: float) -> np.ndarray:
    audio = to_stereo(audio)
    pan = float(np.clip(pan, -1.0, 1.0))
    left = np.cos((pan + 1.0) * 0.25 * np.pi)
    right = np.sin((pan + 1.0) * 0.25 * np.pi)
    out = audio.copy()
    out[:, 0] *= left
    out[:, 1] *= right
    return out
