"""Run the existing BioVerse app behind a single public port."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def main() -> int:
    if not os.environ.get("BIOVERSE_ACCESS_CODE", "").strip():
        raise SystemExit("Set BIOVERSE_ACCESS_CODE before hosting BioVerse.")

    root = Path(__file__).resolve().parent
    port = os.environ.get("PORT", "10000")
    processes = []

    def stop(*_args):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    try:
        processes.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=root / "backend",
        ))
        processes.append(subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0",
             f"--server.port={port}", "--server.enableCORS=true", "--server.enableXsrfProtection=true"],
            cwd=root / "frontend",
        ))
        while all(process.poll() is None for process in processes):
            time.sleep(0.25)
        return 1
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    sys.exit(main())
