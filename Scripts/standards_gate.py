#!/usr/bin/env python3
"""Runs the shared house writing standards on Replace with Space.

The rules (no em or en dashes, no contractions, no blocked words, American
spelling) live in house-standards/, which every app carries as the same
synced copy. standards.config.json at the project root names the files
checked here. A hit prints its file and line, and any hit fails the run.

    python3 Scripts/standards_gate.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "house-standards" / "standards.py"
sys.exit(subprocess.call([sys.executable, str(RUNNER), "--root", str(ROOT)]))
