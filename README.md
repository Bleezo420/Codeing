# HumanTone Audio Humanizer

HumanTone is a local command-line program for adding subtle musical movement to
finished WAV and MP3 mixes. It introduces small variations in dynamics, stereo
balance, delay/pitch feel, and harmonic character without changing the song's
arrangement or overall duration.

This tool is for creative audio processing. It is not designed to bypass
copyright, provenance, or AI-detection systems.

## What it changes

- Slow, low-level dynamic movement
- Tiny wow-style timing and pitch movement
- Gentle stereo balance drift on stereo files
- Soft harmonic saturation
- Peak-safe output normalization

Three presets are included:

- `subtle`: mastering-safe, barely noticeable movement
- `balanced`: a natural default for most finished tracks
- `loose`: more audible movement for rigid or synthetic mixes

## Install

Python 3.9 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e .
```

## Use

```bash
humantone input.wav output.wav
humantone input.mp3 output.mp3 --preset balanced --amount 65
humantone input.wav --preset subtle --seed 42
```

If the output path is omitted, HumanTone creates a file beside the original
with `-humanized` added to its name.

### Main controls

```text
--preset subtle|balanced|loose
--amount 0..100
--seed INTEGER
--ceiling-db -1.0
--mp3-quality 192
```

The seed makes the result repeatable. The same file, preset, amount, and seed
produce the same processing pattern.

## Recommended workflow

1. Start with `balanced --amount 50`.
2. Compare at matched loudness.
3. Reduce the amount if cymbals or stereo placement move too much.
4. Use `subtle` for mastered songs and `loose` for intentionally rigid mixes.
5. Keep the original file; HumanTone always writes a separate output.

Finished stereo audio cannot be humanized as precisely as MIDI or individual
stems. For the most realistic result, apply performance variation before the
final mix whenever stems or MIDI are available.

## Development

```bash
python -m pip install -e '.[dev]'
ruff check .
pytest
```
