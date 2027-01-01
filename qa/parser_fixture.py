"""Start real IPC service for local tests, not a production sandbox assertion."""
import contextlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]

@contextlib.contextmanager
def parser():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"parser.sock"
        child=subprocess.Popen([sys.executable,str(ROOT/"parser_service.py"),str(path)],
                               env={},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if path.is_socket():break
                if child.poll() is not None:raise RuntimeError("Parser fixture stopped")
                time.sleep(.025)
            else:raise RuntimeError("Parser fixture not ready")
            yield str(path)
        finally:
            child.terminate()
            child.wait(timeout=5)
