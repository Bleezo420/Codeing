import numpy as np
import pytest

from humantone.dsp import get_settings, humanize_audio


def test_humanization_is_deterministic() -> None:
    audio = _stereo_tone()
    settings = get_settings("balanced", 0.5, -1.0)

    first = humanize_audio(audio, 44_100, settings, seed=7)
    second = humanize_audio(audio, 44_100, settings, seed=7)

    np.testing.assert_array_equal(first, second)


def test_humanization_changes_audio_without_changing_shape() -> None:
    audio = _stereo_tone()
    settings = get_settings("balanced", 0.7, -1.0)

    processed = humanize_audio(audio, 44_100, settings, seed=9)

    assert processed.shape == audio.shape
    assert processed.dtype == np.float32
    assert not np.array_equal(processed, audio)


def test_output_respects_peak_ceiling() -> None:
    audio = _stereo_tone(amplitude=1.0)
    settings = get_settings("loose", 1.0, -3.0)

    processed = humanize_audio(audio, 44_100, settings)

    output_peak = float(np.max(np.abs(processed)))
    assert output_peak <= 10 ** (-3 / 20) + 1e-6


def test_silence_stays_silent() -> None:
    audio = np.zeros((2, 1000), dtype=np.float32)
    settings = get_settings("loose", 1.0, -1.0)

    processed = humanize_audio(audio, 44_100, settings)

    np.testing.assert_array_equal(processed, audio)


def test_invalid_amount_is_rejected() -> None:
    with pytest.raises(ValueError, match="amount"):
        get_settings("balanced", 1.1, -1.0)


def _stereo_tone(amplitude: float = 0.5) -> np.ndarray:
    time = np.arange(44_100, dtype=np.float32) / 44_100
    left = amplitude * np.sin(2 * np.pi * 220 * time)
    right = amplitude * np.sin(2 * np.pi * 330 * time)
    return np.stack((left, right)).astype(np.float32)
