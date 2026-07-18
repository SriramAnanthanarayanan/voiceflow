"""Application-wide constants."""

from enum import Enum
from pathlib import Path

# Paths
APP_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = APP_ROOT / "models"
CONFIG_DIR = APP_ROOT / "config"
LOGS_DIR = APP_ROOT / "logs"

# Hotkey
DEFAULT_HOTKEY = "right ctrl"
HOTKEY_TIMEOUT_MS = 100  # Check for release every 100ms

# Audio
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION_MS = 100
CHUNK_SAMPLES = int(SAMPLE_RATE * CHUNK_DURATION_MS / 1000)

# Whisper
DEFAULT_MODEL = "tiny"  # tiny, base, small, medium, large
MODEL_CACHE_DIR = MODELS_DIR / "whisper"
WHISPER_BIN = APP_ROOT / "bin" / "whisper" / "Release" / "whisper-cli.exe"

# UI
OVERLAY_WIDTH = 300
OVERLAY_HEIGHT = 100
OVERLAY_OPACITY = 0.95

# Timeouts
TRANSCRIPTION_TIMEOUT_S = 300  # 5 minutes max
OVERLAY_DISPLAY_MS = 2000  # Show result for 2 seconds

# Database
DB_PATH = CONFIG_DIR / "voiceflow.db"

# Clipboard
PASTE_DELAY_MS = 50  # Delay before pasting (ms)


class AppState(Enum):
    """Application state machine."""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    ERROR = "error"
