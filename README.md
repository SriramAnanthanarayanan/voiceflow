# VoiceFlow Desktop

Offline-first voice dictation for Windows. Hold a hotkey, speak, release — text appears in whatever app you're using.

## How it works

1. Hold **Right Ctrl**
2. Speak
3. Release
4. Transcribed text is pasted into the focused application

Runs in the system tray. No cloud, no internet required.

## Requirements

- Windows 10/11
- Python 3.12+
- A whisper.cpp model file (see below)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Whisper binary + model

Two downloads are required (both offline after setup):

1. **whisper.cpp binary** — extract [whisper-bin-x64.zip](https://github.com/ggml-org/whisper.cpp/releases/latest) into `voiceflow/bin/whisper/` so that `voiceflow/bin/whisper/Release/whisper-cli.exe` exists.
2. **Model file** — download into `voiceflow/models/whisper/`:
   - [ggml-tiny.bin](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.bin) (~75 MB, fastest)
   - [ggml-base.bin](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin) (~142 MB, more accurate)

The app checks both at startup and shows a tray notification if anything is missing.

## Run

```powershell
python -m voiceflow.main
```

The app appears as a green dot in the system tray:

- **Green** — ready
- **Red** — recording
- **Gray** — disabled

Tray menu: Enable/Disable, Settings, **Start with Windows** (checkbox), Exit.

"Start with Windows" registers the app in the current user's registry Run key
(`HKCU\...\CurrentVersion\Run`) using `pythonw.exe` + `launcher.pyw`, so it
launches silently at login with no console window.

## Tests

```powershell
python -m pytest voiceflow/tests -v
```

## Architecture

```
voiceflow/
├── main.py               # Entry point (Qt event loop)
├── app/
│   ├── controller.py     # Orchestrates: hotkey → record → transcribe → paste
│   ├── audio/            # Microphone recording (sounddevice)
│   ├── speech/           # whisper.cpp transcription
│   ├── clipboard/        # Clipboard save/paste/restore
│   ├── hotkeys/          # Global hotkey listener (keyboard)
│   ├── config/           # Settings (SQLite)
│   ├── ui/               # Tray icon + recording overlay (PySide6)
│   └── utils/            # Logging, constants
├── models/               # Whisper model files
└── tests/                # Unit tests
```

State machine: `IDLE → LISTENING → PROCESSING → IDLE`. Recording and transcription run in background threads; UI updates cross threads via Qt signals.

## Settings

Stored in SQLite (`voiceflow/config/voiceflow.db`):

| Setting | Default | Description |
|---|---|---|
| `hotkey` | `right ctrl` | Push-to-talk key |
| `whisper_model` | `tiny` | Model size |
| `auto_paste` | `true` | Paste after transcription |
| `copy_only` | `false` | Copy to clipboard, don't paste |
| `language` | `auto` | Transcription language |
| `start_with_windows` | `false` | Launch at startup |

## Roadmap

- [x] Real whisper.cpp binary integration
- [x] Start-with-Windows (tray menu toggle)
- [ ] Settings dialog UI
- [ ] PyInstaller packaging
