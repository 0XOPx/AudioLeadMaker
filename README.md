<div align="center"><img src="icon.png"></div>
<h1 align="center">AudioLeadMaker</h1>

AudioLeadMaker is a Windows-friendly desktop application for creating layered audio leads. It keeps the original audio as the first layer, creates a pitch-shifted duplicate, and mixes both layers into a WAV file. Optional MIDI note numbers can also be exported as individual lead-based WAV files.

## Features

- pygame-ce dark-themed interface
- Pydub audio loading, mixing, and WAV export
- FFmpeg pitch shifting with duration compensation for the detuned layer
- Adjustable detune from -100 to +100 cents
- Default detune: -4 cents
- Optional MIDI note export as separate sample-rate-transposed WAV files made from the rendered lead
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
3. Optionally enter comma-separated MIDI note numbers, such as `48,60,72`. Leave the field empty to skip note exports.
4. Adjust detune if desired. The default is -4.0 cents.
5. Click generate lead.
6. Find the exported lead WAV and, when notes were entered, the separate note WAV files in the selected result folder.

The lead output filename is based on the input filename, for example `synth_lead.wav`. If that name already exists, AudioLeadMaker adds a number rather than replacing it.

When MIDI notes are supplied, AudioLeadMaker creates a separate folder beside the lead export, for example `synth_lead_notes`. Each note file is generated from the completed lead output, including its original and detuned layers. MIDI note 60 keeps the lead at its original sample rate. Other notes change the sample-rate interpretation by the corresponding semitone ratio and then resample back to the original sample rate. For example, at 44,100 Hz, MIDI 61 first interprets the lead at approximately 46,722 Hz and then resamples it to 44,100 Hz. This changes both pitch and playback duration; no tempo compensation is applied to the MIDI note exports. If a notes folder already exists, a numbered folder name is selected to avoid overwriting it.

## How pitch shifting works

The detuned duplicate uses the pitch ratio `2 ** (cents / 1200)`. FFmpeg changes the duplicate's sample-rate interpretation, resamples it to the original sample rate, and applies tempo compensation to restore the original duration. The original layer is not pitch-shifted.

Both layers are reduced by approximately 6.02 dB before mixing. This provides headroom and prevents clipping from a full-scale, perfectly correlated sum.

## Supported audio formats

Available formats depend on the FFmpeg build. Common formats include WAV, MP3, OGG, FLAC, M4A, AAC, WMA, and AIFF.

## Troubleshooting

- FFmpeg was not found: add the FFmpeg bin directory to PATH, then restart Command Prompt.
- An audio file cannot be opened: confirm FFmpeg supports its codec and that the file is not damaged.
- The application does not start: run `py -m pip install -r requirements.txt` again and check that Python is available on PATH.

## Error dialogs and crashlogs

Unexpected application errors open a custom AudioLeadMaker dialog with the error details, an **open crashlog** button, and a **close application** button. Crash reports include the Python traceback.

AudioLeadMaker first attempts to save reports to:

C:\Windows\Logs\audioleadmaker_crashlogs\

Windows may deny write access to this protected folder for standard user accounts. If that happens, the application saves the report under:

%LOCALAPPDATA%\AudioLeadMaker\crashlogs\

The dialog shows the actual saved file location. The **open crashlog** button opens that report using the system's default text editor.
