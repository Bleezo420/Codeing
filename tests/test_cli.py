from pathlib import Path

import numpy as np
from pedalboard.io import AudioFile

from humantone.cli import main


def test_cli_processes_wav_file(tmp_path: Path) -> None:
    input_path = tmp_path / "input.wav"
    output_path = tmp_path / "output.wav"
    sample_rate = 22_050
    time = np.arange(sample_rate, dtype=np.float32) / sample_rate
    audio = (0.4 * np.sin(2 * np.pi * 220 * time))[np.newaxis, :]

    with AudioFile(
        str(input_path), "w", samplerate=sample_rate, num_channels=1
    ) as audio_file:
        audio_file.write(audio)

    result = main(
        [
            str(input_path),
            str(output_path),
            "--preset",
            "subtle",
            "--amount",
            "40",
        ]
    )

    assert result == 0
    assert output_path.is_file()
    with AudioFile(str(output_path)) as output_file:
        assert output_file.frames == sample_rate
        assert output_file.num_channels == 1
