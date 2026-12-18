import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from pydub import AudioSegment

from .crash_handler import open_crashlog, show_crash_dialog, write_crashlog


class AudioProcessingError(Exception):
    pass


def find_ffmpeg():
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    raise AudioProcessingError("ffmpeg was not found. Install FFmpeg and add its bin folder to PATH.")


def pitch_shift(audio, cents=-4.0, ffmpeg_path=None):
    if not isinstance(audio, AudioSegment):
        raise TypeError("audio must be a pydub AudioSegment.")
    if not -1200 <= cents <= 1200:
        raise AudioProcessingError("detune must be between -1200 and 1200 cents.")
    if len(audio) == 0:
        raise AudioProcessingError("audio is empty.")

    ffmpeg_path = ffmpeg_path or find_ffmpeg()
    sample_rate = audio.frame_rate
    factor = math.pow(2.0, cents / 1200.0)
    tempo = 1.0 / factor
    audio_filter = f"asetrate={sample_rate}*{factor:.12f},aresample={sample_rate},atempo={tempo:.12f}"

    with tempfile.TemporaryDirectory(prefix="audioleadmaker_") as temporary_directory:
        source_path = Path(temporary_directory) / "source.wav"
        shifted_path = Path(temporary_directory) / "shifted.wav"
        audio.export(source_path, format="wav")
        command = [
            ffmpeg_path,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source_path),
            "-af",
            audio_filter,
            "-ar",
            str(sample_rate),
            "-ac",
            str(audio.channels),
            "-c:a",
            "pcm_s16le",
            str(shifted_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or not shifted_path.exists():
            message = result.stderr.strip() or "ffmpeg could not pitch-shift the audio."
            raise AudioProcessingError(message)
        shifted = AudioSegment.from_wav(shifted_path)

    shifted = shifted.set_frame_rate(sample_rate).set_channels(audio.channels).set_sample_width(audio.sample_width)
    if len(shifted) > len(audio):
        shifted = shifted[:len(audio)]
    elif len(shifted) < len(audio):
        silence = AudioSegment.silent(duration=len(audio) - len(shifted), frame_rate=sample_rate)
        shifted += silence.set_channels(audio.channels).set_sample_width(audio.sample_width)
    return shifted


def mix_layers(original, duplicate):
    if not isinstance(original, AudioSegment) or not isinstance(duplicate, AudioSegment):
        raise TypeError("both layers must be pydub AudioSegment objects.")
    if len(original) == 0:
        raise AudioProcessingError("the original audio is empty.")

    duplicate = duplicate.set_frame_rate(original.frame_rate)
    duplicate = duplicate.set_channels(original.channels)
    duplicate = duplicate.set_sample_width(original.sample_width)

    if len(duplicate) > len(original):
        duplicate = duplicate[:len(original)]
    elif len(duplicate) < len(original):
        silence = AudioSegment.silent(duration=len(original) - len(duplicate), frame_rate=original.frame_rate)
        duplicate += silence.set_channels(original.channels).set_sample_width(original.sample_width)

    original_layer = original.apply_gain(-6.020599913)
    duplicate_layer = duplicate.apply_gain(-6.020599913)
    return original_layer.overlay(duplicate_layer)


def generate_lead(audio, cents=-4.0, ffmpeg_path=None):
    duplicate = pitch_shift(audio, cents, ffmpeg_path)
    return mix_layers(audio, duplicate)


def create_lead(input_path, output_path, cents=-4.0, ffmpeg_path=None):
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_file():
        raise AudioProcessingError("the selected audio file does not exist.")

    try:
        original = AudioSegment.from_file(input_path)
    except Exception as error:
        raise AudioProcessingError(f"could not open the audio file: {error}") from error

    if len(original) == 0:
        raise AudioProcessingError("the selected audio file is empty.")

    merged = generate_lead(original, cents, ffmpeg_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.export(output_path, format="wav")
    return output_path


__all__ = [
    "AudioProcessingError",
    "create_lead",
    "find_ffmpeg",
    "generate_lead",
    "mix_layers",
    "pitch_shift",
]

__all__ += ["open_crashlog", "show_crash_dialog", "write_crashlog"]
