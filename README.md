# AudioLeadMaker

AudioLeadMaker is a Windows-friendly desktop application for creating layered audio leads. It keeps the original audio as the first layer, creates a pitch-shifted duplicate, and mixes both layers into a WAV file.

## Features

- pygame-ce dark-themed interface
- Pydub audio loading, mixing, and WAV export
- FFmpeg pitch shifting with duration compensation
- Adjustable detune from -100 to +100 cents
- Default detune: -4 cents
- Original sample rate and channel count retained where supported
- Automatic unique output filenames so existing exports are never overwritten
- Background processing to keep the interface responsive

## Requirements

- Python 3.10 or newer
- pygame-ce
- Pydub
- FFmpeg
- Windows 10 or newer

## Setup on Windows

1. Install Python from https://www.python.org/downloads/.
2. Install FFmpeg and add its bin directory to your Windows PATH.
3. Download or clone this repository.
4. Open Command Prompt in the project folder.
5. Install dependencies with `py -m pip install -r requirements.txt`.
6. Start the application with `py main.py`.

The pygame-ce package provides the `pygame` import namespace, so the application's GUI source continues to use `import pygame`.

If the standard pygame package is already installed in the same Python environment, remove it before installing this project's dependencies:

`py -m pip uninstall pygame`

## Usage

1. Click browse under main audio file and select an audio file.
2. Select a destination using browse under result folder.
3. Adjust detune if desired. The default is -4.0 cents.
4. Click generate lead.
5. Find the exported WAV in the selected result folder.

The output filename is based on the input filename, for example `synth_lead.wav`. If that name already exists, AudioLeadMaker adds a number rather than replacing the existing file.

## How pitch shifting works

The pitch ratio is calculated as `2 ** (cents / 1200)`. FFmpeg changes the duplicate's sample-rate interpretation to shift its pitch, resamples it to the original sample rate, and applies tempo compensation to restore the original duration. The original layer is never pitch-shifted.

Both layers are reduced by approximately 6.02 dB before mixing. This provides headroom and prevents clipping from a full-scale, perfectly correlated sum.

## Supported audio formats

Available formats depend on the FFmpeg build. Common formats include WAV, MP3, OGG, FLAC, M4A, AAC, WMA, and AIFF.

## Troubleshooting

- FFmpeg was not found: add the FFmpeg bin directory to PATH, then restart Command Prompt.
- An audio file cannot be opened: confirm FFmpeg supports its codec and that the file is not damaged.
- The application does not start: run `py -m pip install -r requirements.txt` again and check that Python is available on PATH.


## Python library

The `lib` branch also provides AudioLeadMaker as an importable Python library. It can be used without the Pygame interface.

Install the library dependencies with:

`py -m pip install pydub`

FFmpeg must also be installed and available on PATH.

Example:

```python
from audioleadmaker import create_lead

create_lead("input.wav", "output.wav", cents=-4)
```

You can also work directly with Pydub audio segments:

```python
from pydub import AudioSegment
from audioleadmaker import generate_lead

audio = AudioSegment.from_file("input.wav")
result = generate_lead(audio, cents=-4)
result.export("output.wav", format="wav")
```

The library exports `AudioProcessingError`, `create_lead`, `find_ffmpeg`, `generate_lead`, `mix_layers`, `pitch_shift`, `open_crashlog`, `show_crash_dialog`, and `write_crashlog`. Call `show_crash_dialog(parent, exception)` when you want the library's custom error dialog in your own application.


## Error dialogs and crashlogs

Unexpected application errors open a custom AudioLeadMaker dialog with the error details, an **open crashlog** button, and a **close application** button. Crash reports include the Python traceback.

AudioLeadMaker first attempts to save reports to:

\`C:\Windows\Logs\audioleadmaker_crashlogs\`

Windows may deny write access to this protected folder for standard user accounts. If that happens, the application saves the report under:

\`%LOCALAPPDATA%\AudioLeadMaker\crashlogs\`

The dialog shows the actual saved file location. The **open crashlog** button opens that report using the system's default text editor.
