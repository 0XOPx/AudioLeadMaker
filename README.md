# AudioLeadMaker Library

AudioLeadMaker is a Python library for creating layered audio leads. It keeps the original audio as one layer, creates a pitch-shifted duplicate, and mixes both layers into a single audio result.

## Features

- Load and export audio through Pydub and FFmpeg
- Pitch-shift a duplicate by a configurable number of cents
- Mix the original and detuned layers
- Keep the original duration, sample rate, and channel count where supported
- Export WAV files
- Optional custom crash dialogs and crashlog writing

## Requirements

- Python 3.10 or newer
- Pydub
- FFmpeg available on PATH

## Install

Clone the `lib` branch and install it:

```powershell
git clone -b lib https://github.com/0XOPx/AudioLeadMaker.git
cd AudioLeadMaker
py -m pip install .
```

## Quick start

```python
from audioleadmaker import create_lead

create_lead("input.wav", "output.wav", cents=-4)
```

## Work with Pydub audio

```python
from pydub import AudioSegment
from audioleadmaker import generate_lead

audio = AudioSegment.from_file("input.wav")
result = generate_lead(audio, cents=-4)
result.export("output.wav", format="wav")
```

## API

- `create_lead(input_path, output_path, cents=-4.0, ffmpeg_path=None)` loads an audio file, generates the lead, and writes a WAV file.
- `generate_lead(audio, cents=-4.0, ffmpeg_path=None)` returns a processed Pydub AudioSegment.
- `pitch_shift(audio, cents=-4.0, ffmpeg_path=None)` returns a pitch-shifted duplicate with duration compensation.
- `mix_layers(original, duplicate)` mixes two audio segments.
- `find_ffmpeg()` locates FFmpeg.
- `AudioProcessingError` is raised for audio-processing failures.

## Crash handling

The library also provides optional crash-dialog utilities:

- `write_crashlog(exception, traceback_text=None)`
- `open_crashlog(path)`
- `show_crash_dialog(parent, exception, traceback_text=None, close_callback=None, title="audioleadmaker error")`

Crashlogs are written to `C:\\Windows\\Logs\\audioleadmaker_crashlogs\\` when possible. If Windows denies access, they are saved under `%LOCALAPPDATA%\\AudioLeadMaker\\crashlogs\\`.

## Pitch shifting

The pitch ratio is calculated as `2 ** (cents / 1200)`. FFmpeg changes the duplicate's sample-rate interpretation to shift its pitch, resamples it to the original sample rate, and applies tempo compensation to restore the original duration. The original layer is not pitch-shifted.

Both layers are reduced by approximately 6.02 dB before mixing to provide headroom.
