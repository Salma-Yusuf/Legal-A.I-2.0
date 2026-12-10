import os
import soundfile as sf
import numpy as np
from app.config import settings


class AudioPreprocessor:
    """Validates, resamples, trims silence, and optionally denoises audio."""

    def process(self, input_path: str, output_path: str | None = None) -> dict:
        if not os.path.exists(input_path):
            raise FileNotFoundError(input_path)

        audio, sr = sf.read(input_path, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        duration = len(audio) / sr
        if duration <= 0:
            raise ValueError("Audio file is empty")
        if duration > settings.max_audio_seconds:
            raise ValueError(f"Audio exceeds {settings.max_audio_seconds} seconds")

        peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
        warnings = []
        if peak >= 0.99:
            warnings.append("possible_clipping")
        if duration < 0.3:
            warnings.append("very_short_audio")

        processed = self._resample(audio, sr, settings.target_sample_rate)
        processed = self._trim_silence(processed, settings.target_sample_rate)
        if settings.enable_denoising:
            processed = self._simple_denoise(processed)

        if output_path:
            sf.write(
                output_path, processed, settings.target_sample_rate, subtype="PCM_16"
            )

        return {
            "input_path": input_path,
            "output_path": output_path,
            "original_sample_rate": sr,
            "sample_rate": settings.target_sample_rate,
            "duration_seconds": round(duration, 3),
            "processed_duration_seconds": round(
                len(processed) / settings.target_sample_rate, 3
            ),
            "peak_amplitude": peak,
            "warnings": warnings,
        }

    def _resample(
        self, audio: np.ndarray, original_sr: int, target_sr: int
    ) -> np.ndarray:
        if original_sr == target_sr:
            return audio
        import librosa

        return librosa.resample(audio, orig_sr=original_sr, target_sr=target_sr)

    def _trim_silence(
        self, audio: np.ndarray, sr: int, threshold: float = 0.01
    ) -> np.ndarray:
        frame = int(sr * 0.02)
        if len(audio) <= frame:
            return audio
        energy = np.convolve(np.abs(audio), np.ones(frame) / frame, mode="same")
        active = np.where(energy > threshold)[0]
        if len(active) == 0:
            return audio
        start, end = max(0, active[0] - frame), min(len(audio), active[-1] + frame)
        return audio[start:end]

    def _simple_denoise(self, audio: np.ndarray) -> np.ndarray:
        # Conservative spectral-gate-style baseline; retain originals for evaluation.
        noise_floor = np.percentile(np.abs(audio), 10)
        return np.where(np.abs(audio) < noise_floor * 1.5, audio * 0.35, audio)
