import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from pydub import AudioSegment


class AudioProcessingError(Exception):
    pass


def find_ffmpeg():
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    raise AudioProcessingError("ffmpeg was not found. Install FFmpeg and add its bin folder to PATH.")


def pitch_shift(segment, cents, ffmpeg_path=None):
    if not -1200 <= cents <= 1200:
        raise AudioProcessingError("detune must be between -1200 and 1200 cents.")

    if cents == 0:
        return segment

    ffmpeg_path = ffmpeg_path or find_ffmpeg()
    sample_rate = segment.frame_rate
    factor = math.pow(2.0, cents / 1200.0)
    tempo = 1.0 / factor
    audio_filter = f"asetrate={sample_rate}*{factor:.12f},aresample={sample_rate},atempo={tempo:.12f}"

    with tempfile.TemporaryDirectory(prefix="audioleadmaker_") as temporary_directory:
        source_path = Path(temporary_directory) / "source.wav"
        shifted_path = Path(temporary_directory) / "shifted.wav"
        segment.export(source_path, format="wav")

        command = [
            ffmpeg_path, "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(source_path), "-af", audio_filter,
            "-ar", str(sample_rate), "-ac", str(segment.channels),
            "-c:a", "pcm_s16le", str(shifted_path)
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or not shifted_path.exists():
            message = result.stderr.strip() or "ffmpeg could not pitch-shift the audio."
            raise AudioProcessingError(message)

        shifted = AudioSegment.from_wav(shifted_path)

    shifted = shifted.set_frame_rate(sample_rate).set_channels(segment.channels).set_sample_width(segment.sample_width)
    if len(shifted) > len(segment):
        shifted = shifted[:len(segment)]
    elif len(shifted) < len(segment):
        silence = AudioSegment.silent(duration=len(segment) - len(shifted), frame_rate=sample_rate)
        shifted += silence.set_channels(segment.channels).set_sample_width(segment.sample_width)
    return shifted


def transpose_by_sample_rate(segment, semitones, ffmpeg_path=None):
    if not -60 <= semitones <= 67:
        raise AudioProcessingError("MIDI note transposition is outside the supported range.")

    if semitones == 0:
        return segment

    ffmpeg_path = ffmpeg_path or find_ffmpeg()
    sample_rate = segment.frame_rate
    shifted_rate = round(sample_rate * math.pow(2.0, semitones / 12.0))

    with tempfile.TemporaryDirectory(prefix="audioleadmaker_note_") as temporary_directory:
        source_path = Path(temporary_directory) / "lead.wav"
        output_path = Path(temporary_directory) / "note.wav"
        segment.export(source_path, format="wav")

        command = [
            ffmpeg_path, "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(source_path),
            "-af", f"asetrate={shifted_rate},aresample={sample_rate}",
            "-ar", str(sample_rate),
            "-ac", str(segment.channels),
            "-c:a", "pcm_s16le",
            str(output_path)
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or not output_path.exists():
            message = result.stderr.strip() or "ffmpeg could not transpose the lead audio."
            raise AudioProcessingError(message)

        shifted = AudioSegment.from_wav(output_path)

    return shifted.set_frame_rate(sample_rate).set_channels(segment.channels).set_sample_width(segment.sample_width)


def parse_midi_notes(notes):
    if notes is None or not str(notes).strip():
        return []
    try:
        values = [int(value.strip()) for value in str(notes).split(",") if value.strip()]
    except ValueError as error:
        raise AudioProcessingError("MIDI notes must be comma-separated integers, such as 48,60,72.") from error
    if not values:
        return []
    if any(note < 0 or note > 127 for note in values):
        raise AudioProcessingError("MIDI note numbers must be between 0 and 127.")
    return values


def export_midi_notes(notes, lead, output_folder):
    if not notes:
        return None

    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=False)

    for note in notes:
        shifted = transpose_by_sample_rate(lead, note - 60)

        filename = f"note_{note}.wav"
        duplicate_number = 2
        while (output_folder / filename).exists():
            filename = f"note_{note}_{duplicate_number}.wav"
            duplicate_number += 1

        shifted.export(output_folder / filename, format="wav")

    return output_folder


def create_lead(input_path, output_path, cents=-4.0, notes=None):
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

    midi_notes = parse_midi_notes(notes)
    detuned = pitch_shift(original, cents)
    original_layer = original.apply_gain(-6.020599913)
    detuned_layer = detuned.apply_gain(-6.020599913)
    merged = original_layer.overlay(detuned_layer)

    if len(merged) > len(original):
        merged = merged[:len(original)]
    elif len(merged) < len(original):
        silence = AudioSegment.silent(duration=len(original) - len(merged), frame_rate=original.frame_rate)
        merged += silence.set_channels(original.channels).set_sample_width(original.sample_width)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.export(output_path, format="wav")

    if midi_notes:
        notes_folder = output_path.with_name(f"{output_path.stem}_notes")
        suffix = 1
        while notes_folder.exists():
            notes_folder = output_path.with_name(f"{output_path.stem}_notes_{suffix}")
            suffix += 1
        export_midi_notes(midi_notes, merged, notes_folder)

    return output_path
