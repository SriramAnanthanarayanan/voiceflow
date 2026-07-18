"""Windowless launcher for VoiceFlow (used by Windows startup).

The .pyw extension makes Windows run this with pythonw.exe (no console).
Adds the project root to sys.path so `voiceflow` imports work regardless
of the working directory Windows starts us in.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from voiceflow.main import main

if __name__ == "__main__":
    sys.exit(main())
