from __future__ import annotations

from pathlib import Path

from mellstroy_inator.audio.dsp import save_mp3, save_wav
from mellstroy_inator.audio.session import Session


def export_mashup(session: Session, path: str | Path, normalize: bool = True) -> Path:
    path = Path(path)
    audio = session.render_all()
    if normalize:
        peak = float(abs(audio).max()) if audio.size else 0.0
        if peak > 1e-6:
            audio = audio * (0.89 / peak)
    suffix = path.suffix.lower()
    if suffix == ".mp3":
        save_mp3(path, audio, session.sr)
    else:
        if suffix != ".wav":
            path = path.with_suffix(".wav")
        save_wav(path, audio, session.sr)
    return path
