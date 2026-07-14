from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

AudioArray = NDArray[np.float32]


@dataclass(frozen=True)
class HumanizeSettings:
    """Parameters for subtle full-mix humanization."""

    amplitude_depth: float
    random_depth: float
    wow_depth_ms: float
    wow_rate_hz: float
    stereo_depth: float
    saturation_drive: float
    ceiling_db: float = -1.0

    def scaled(self, amount: float) -> "HumanizeSettings":
        if not 0 <= amount <= 1:
            raise ValueError("amount must be between 0 and 1")

        return replace(
            self,
            amplitude_depth=self.amplitude_depth * amount,
            random_depth=self.random_depth * amount,
            wow_depth_ms=self.wow_depth_ms * amount,
            stereo_depth=self.stereo_depth * amount,
            saturation_drive=1 + (self.saturation_drive - 1) * amount,
        )


PRESETS = {
    "subtle": HumanizeSettings(
        amplitude_depth=0.0025,
        random_depth=0.0015,
        wow_depth_ms=0.08,
        wow_rate_hz=0.24,
        stereo_depth=0.002,
        saturation_drive=1.05,
    ),
    "balanced": HumanizeSettings(
        amplitude_depth=0.005,
        random_depth=0.003,
        wow_depth_ms=0.16,
        wow_rate_hz=0.31,
        stereo_depth=0.004,
        saturation_drive=1.12,
    ),
    "loose": HumanizeSettings(
        amplitude_depth=0.009,
        random_depth=0.006,
        wow_depth_ms=0.32,
        wow_rate_hz=0.38,
        stereo_depth=0.008,
        saturation_drive=1.22,
    ),
}


def get_settings(preset: str, amount: float, ceiling_db: float) -> HumanizeSettings:
    if preset not in PRESETS:
        choices = ", ".join(sorted(PRESETS))
        raise ValueError(f"unknown preset {preset!r}; choose from {choices}")
    if ceiling_db > 0:
        raise ValueError("ceiling_db must be 0 dB or lower")
    return replace(PRESETS[preset].scaled(amount), ceiling_db=ceiling_db)


def humanize_audio(
    audio: NDArray[np.floating],
    sample_rate: float,
    settings: HumanizeSettings,
    seed: int = 42,
) -> AudioArray:
    """Humanize channel-first floating-point audio without changing its length."""

    samples = np.asarray(audio, dtype=np.float32)
    if samples.ndim == 1:
        samples = samples[np.newaxis, :]
    if samples.ndim != 2:
        raise ValueError("audio must have shape (channels, samples) or (samples,)")
    if samples.shape[0] < 1 or samples.shape[1] < 1:
        raise ValueError("audio must contain at least one channel and one sample")
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    if not np.isfinite(samples).all():
        raise ValueError("audio contains NaN or infinite values")

    source_peak = float(np.max(np.abs(samples)))
    if source_peak == 0:
        return samples.copy()

    rng = np.random.default_rng(seed)
    frame_count = samples.shape[1]
    time = np.arange(frame_count, dtype=np.float64) / sample_rate

    processed = samples.astype(np.float64, copy=True)
    processed *= _dynamic_curve(time, sample_rate, settings, rng)
    processed = _apply_variable_delay(processed, time, sample_rate, settings)
    processed = _apply_stereo_drift(processed, time, settings)
    processed = _soft_saturate(processed, settings.saturation_drive)
    processed = _normalize_peak(processed, source_peak, settings.ceiling_db)

    return processed.astype(np.float32)


def _dynamic_curve(
    time: NDArray[np.float64],
    sample_rate: float,
    settings: HumanizeSettings,
    rng: np.random.Generator,
) -> NDArray[np.float64]:
    slow_lfo = np.sin(2 * np.pi * 0.11 * time + 0.7)
    faster_lfo = np.sin(2 * np.pi * 0.37 * time + 2.1)
    periodic = settings.amplitude_depth * (0.7 * slow_lfo + 0.3 * faster_lfo)

    anchor_spacing = max(2, int(round(sample_rate * 0.8)))
    anchor_positions = np.arange(0, time.size + anchor_spacing, anchor_spacing)
    anchor_values = rng.normal(0.0, 1.0, anchor_positions.size)
    random_curve = np.interp(np.arange(time.size), anchor_positions, anchor_values)
    random_curve *= settings.random_depth

    return 1.0 + periodic + random_curve


def _apply_variable_delay(
    audio: NDArray[np.float64],
    time: NDArray[np.float64],
    sample_rate: float,
    settings: HumanizeSettings,
) -> NDArray[np.float64]:
    if settings.wow_depth_ms == 0:
        return audio

    source_positions = np.arange(audio.shape[1], dtype=np.float64)
    result = np.empty_like(audio)
    depth_samples = settings.wow_depth_ms * sample_rate / 1000.0
    base_delay = depth_samples + 0.25

    for channel_index, channel in enumerate(audio):
        phase = channel_index * np.pi / 3
        modulation = np.sin(2 * np.pi * settings.wow_rate_hz * time + phase)
        modulation += 0.35 * np.sin(
            2 * np.pi * settings.wow_rate_hz * 0.41 * time + phase + 1.3
        )
        read_positions = source_positions - base_delay - depth_samples * modulation
        result[channel_index] = np.interp(
            read_positions,
            source_positions,
            channel,
            left=float(channel[0]),
            right=float(channel[-1]),
        )

    return result


def _apply_stereo_drift(
    audio: NDArray[np.float64],
    time: NDArray[np.float64],
    settings: HumanizeSettings,
) -> NDArray[np.float64]:
    if audio.shape[0] != 2 or settings.stereo_depth == 0:
        return audio

    movement = settings.stereo_depth * np.sin(2 * np.pi * 0.073 * time + 0.4)
    result = audio.copy()
    result[0] *= 1.0 + movement
    result[1] *= 1.0 - movement
    return result


def _soft_saturate(audio: NDArray[np.float64], drive: float) -> NDArray[np.float64]:
    if drive <= 0:
        raise ValueError("saturation drive must be positive")
    if drive == 1:
        return audio
    return np.tanh(audio * drive) / np.tanh(drive)


def _normalize_peak(
    audio: NDArray[np.float64], source_peak: float, ceiling_db: float
) -> NDArray[np.float64]:
    output_peak = float(np.max(np.abs(audio)))
    if output_peak == 0:
        return audio

    ceiling = 10 ** (ceiling_db / 20)
    target_peak = min(source_peak, ceiling)
    return audio * (target_peak / output_peak)
