#!/usr/bin/env python3
"""Launcher for Accident Detection System - starts backend and optionally opens frontend."""
import subprocess
import sys
import webbrowser
import time
from pathlib import Path

BASE = Path(__file__).parent
FRONTEND = BASE / "frontend" / "index.html"

def main():
    print("=" * 50)
    print("  Real-Time Accident Detection System")
    print("=" * 50)
    print("\nStarting Flask backend at http://127.0.0.1:5050")
    print("Opening web app in browser...\n")
    try:
        proc = subprocess.Popen(
            [sys.executable, "app.py"],
            cwd=str(BASE / "backend"),
            stdout=sys.stdout,
            stderr=sys.stderr,
        )
        time.sleep(2)
        webbrowser.open("http://127.0.0.1:5050")
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()

if __name__ == "__main__":
    main()
