from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pedalboard.io import AudioFile

from humantone.dsp import PRESETS, get_settings, humanize_audio

SUPPORTED_EXTENSIONS = {".wav", ".mp3"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="humantone",
        description="Add subtle musical movement to a finished WAV or MP3 mix.",
    )
    parser.add_argument("input", type=Path, help="source WAV or MP3 file")
    parser.add_argument("output", type=Path, nargs="?", help="output WAV or MP3 file")
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="balanced",
        help="humanization character (default: balanced)",
    )
    parser.add_argument(
        "--amount",
        type=float,
        default=50,
        metavar="0-100",
        help="strength percentage (default: 50)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="repeatable variation seed (default: 42)",
    )
    parser.add_argument(
        "--ceiling-db",
        type=float,
        default=-1.0,
        help="maximum output peak in dBFS (default: -1.0)",
    )
    parser.add_argument(
        "--mp3-quality",
        type=float,
        default=192,
        metavar="KBPS",
        help="MP3 output bitrate (default: 192)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        input_path = args.input.expanduser().resolve()
        output_path = _resolve_output(input_path, args.output)
        _validate_paths(input_path, output_path)
        if not 0 <= args.amount <= 100:
            raise ValueError("--amount must be between 0 and 100")
        if args.mp3_quality <= 0:
            raise ValueError("--mp3-quality must be positive")

        settings = get_settings(args.preset, args.amount / 100, args.ceiling_db)
        _process_file(
            input_path,
            output_path,
            settings=settings,
            seed=args.seed,
            mp3_quality=args.mp3_quality,
        )
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(2, f"humantone: error: {error}\n")

    print(f"Created: {output_path}")
    print(f"Preset: {args.preset} | Amount: {args.amount:g}% | Seed: {args.seed}")
    return 0


def _resolve_output(input_path: Path, requested_output: Path | None) -> Path:
    if requested_output is not None:
        return requested_output.expanduser().resolve()
    return input_path.with_name(f"{input_path.stem}-humanized{input_path.suffix}")


def _validate_paths(input_path: Path, output_path: Path) -> None:
    if not input_path.is_file():
        raise ValueError(f"input file does not exist: {input_path}")
    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("input must be a WAV or MP3 file")
    if output_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("output must be a WAV or MP3 file")
    if input_path == output_path:
        raise ValueError("output path must be different from the input path")
    output_path.parent.mkdir(parents=True, exist_ok=True)


def _process_file(input_path, output_path, settings, seed, mp3_quality) -> None:
    with AudioFile(str(input_path)) as source:
        audio = source.read(source.frames)
        sample_rate = source.samplerate
        num_channels = source.num_channels

    processed = humanize_audio(audio, sample_rate, settings, seed)
    output_options = {
        "samplerate": sample_rate,
        "num_channels": num_channels,
    }
    if output_path.suffix.lower() == ".mp3":
        output_options["quality"] = mp3_quality

    with AudioFile(str(output_path), "w", **output_options) as destination:
        destination.write(processed)


if __name__ == "__main__":
    sys.exit(main())
