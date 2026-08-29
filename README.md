# Mellstroy-inator

Desktop mashup studio for rapid edits with Mellstroy-style voice phrases.

**Mellstroy-inator** / **Меллстрой-инатор** follows a 4-step (plus extract + export) DAW workflow: drop a song, split stems, razor the original vocal, drop a phrase, morph through an internal Morph SC-style engine, and bounce.

## Stack

- Python 3.10+
- PyQt6 UI
- NumPy / SciPy DSP (phase vocoder, HPSS stems, spectral morph)
- Optional [Demucs](https://github.com/facebookresearch/demucs) for higher-quality 4-stem splits
- Optional [Pedalboard](https://github.com/spotify/pedalboard) VST3 host if `Morph SC.vst3` is installed
- FFmpeg for MP3 import/export

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
python -m mellstroy_inator
```

or `mellstroy-inator` after an editable install.

On first launch the app synthesizes a Mellstroy phrase pack (`Баба чай`, `Колбаска`, …) under `~/.local/share/mellstroy-inator/samples`. Use **File → Open Demo Song** for a generated beat + vocal to try the pipeline without a library.

## Workflow

1. Drop a `.wav` / `.mp3` on **Track 1 · Бит & Драмка** (or open from the file browser).
2. **Extract Stems** runs in a background thread (Demucs if present, otherwise HPSS + REPET-lite). Instrumental → Track 1, vocals → Track 2. Drums / bass / other files are kept in the stems folder.
3. **Razor (S)** splits Track 2. Drag regions, pull fade handles, Delete unwanted vocal.
4. Drag a phrase from **Mellstroy Samples** onto **Track 3** into the gap.
5. Mixer routing is fixed: CH1 music → Morph MAIN, CH2 phrases → SIDECHAIN, CH3 Morph SC XY default `(0.5, 0.5)`, master = morph + remaining dry vocals.
6. **Export Mashup** writes 16-bit WAV or MP3.

Clip context menu: pitch shift (−12…+12 st, tempo preserved), Make Unique, Time-Warp / Fit to Tempo, Split, Delete.

## Tests

```bash
pytest
```

Built-in stem separation is a production fallback, not a substitute for Demucs on real mixes. The Morph SC bus uses a spectral envelope mapper when the commercial VST is absent.
