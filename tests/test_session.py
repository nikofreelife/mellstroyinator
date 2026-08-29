from __future__ import annotations

import numpy as np

from mellstroy_inator.audio.clips import TRACK_MUSIC, TRACK_PHRASES, TRACK_VOCALS, AudioClip
from mellstroy_inator.audio.dsp import DEFAULT_SR, save_wav, to_stereo
from mellstroy_inator.audio.render import export_mashup
from mellstroy_inator.audio.samples import ensure_demo_song, ensure_phrase_pack, synth_demo_song, synth_phrase, PHRASES
from mellstroy_inator.audio.session import Session
from mellstroy_inator.audio.stems import separate_stems, write_stems


def _tone(path, freq=180.0, dur=0.6):
    t = np.linspace(0, dur, int(DEFAULT_SR * dur), endpoint=False, dtype=np.float32)
    save_wav(path, to_stereo(0.4 * np.sin(2 * np.pi * freq * t)), DEFAULT_SR)


def test_mixer_mute_silences_music(tmp_path):
    wav = tmp_path / "m.wav"
    _tone(wav)
    session = Session()
    session.add_clip(AudioClip(path=str(wav), track=TRACK_MUSIC, start=0.0))
    session.mixer.phrases.mute = True
    session.mixer.vocals.mute = True
    live = session.render_all()
    session.mixer.music.mute = True
    muted = session.render_all()
    assert float(np.max(np.abs(live))) > 0.01
    assert float(np.max(np.abs(muted))) < 0.001


def test_master_contains_dry_vocals_when_morph_muted(tmp_path):
    music = tmp_path / "m.wav"
    vox = tmp_path / "v.wav"
    _tone(music, 80, 0.4)
    _tone(vox, 600, 0.4)
    session = Session()
    session.add_clip(AudioClip(path=str(music), track=TRACK_MUSIC, start=0.0))
    session.add_clip(AudioClip(path=str(vox), track=TRACK_VOCALS, start=0.0))
    session.mixer.morph.mute = True
    session.mixer.music.mute = True
    out = session.render_all()
    assert float(np.max(np.abs(out))) > 0.02


def test_workflow_split_phrase_export(tmp_path, monkeypatch):
    monkeypatch.setenv("MELLSTROY_INATOR_DATA", str(tmp_path / "data"))
    song = tmp_path / "song.wav"
    save_wav(song, synth_demo_song(bars=2), DEFAULT_SR)
    stems = separate_stems(song)
    paths = write_stems(stems, "wf")
    session = Session()
    session.stems_ready = True
    session.add_clip(AudioClip(path=paths["instrumental"], track=TRACK_MUSIC, start=0.0, name="inst"))
    vox = AudioClip(path=paths["vocals"], track=TRACK_VOCALS, start=0.0, name="vox")
    session.add_clip(vox)
    assert session.split_clip(vox, vox.start + (vox.duration or 0) * 0.4)
    session.vocals_edited = True
    # drop the later vocal fragment so a gap exists
    later = [c for c in session.clips_on(TRACK_VOCALS) if c.start > 0.05]
    for c in later:
        session.remove_clip(c)
    pack = ensure_phrase_pack()
    phrase = pack[0]["path"]
    session.add_clip(AudioClip(path=phrase, track=TRACK_PHRASES, start=0.5, name="Баба чай"))
    assert session.workflow_step() == 5
    dest = tmp_path / "mashup.wav"
    export_mashup(session, dest)
    assert dest.is_file()
    assert dest.stat().st_size > 1000


def test_phrase_pack_and_demo(tmp_path, monkeypatch):
    monkeypatch.setenv("MELLSTROY_INATOR_DATA", str(tmp_path / "data"))
    pack = ensure_phrase_pack()
    titles = {p["title"] for p in pack}
    assert "Баба чай" in titles
    assert "Колбаска" in titles
    demo = ensure_demo_song()
    from pathlib import Path

    assert Path(demo).is_file()
    audio = synth_phrase(PHRASES[1][2])
    assert audio.shape[1] == 2
    assert float(np.max(np.abs(audio))) > 0.1
