"""Bounded local IPC for a disposable document parser, without database access."""
import json
import socket
import struct
import subprocess
import sys
from pathlib import Path

MAX_REQUEST = 6_000_000
MAX_RESPONSE = 320_000
TIMEOUT = 15
ROOT = Path(__file__).resolve().parent


def read_exact(sock, size):
    parts = bytearray()
    while len(parts) < size:
        chunk = sock.recv(min(65536, size-len(parts)))
        if not chunk:
            raise OSError("Truncated parser message")
        parts.extend(chunk)
    return bytes(parts)


def frame(sock, limit):
    length = struct.unpack("!I", read_exact(sock, 4))[0]
    if not 0 < length <= limit:
        raise ValueError("Invalid parser frame")
    return read_exact(sock, length)


def send(sock, data):
    sock.sendall(struct.pack("!I", len(data)) + data)


def extract_remote(path, payload):
    if not path:
        raise ValueError("Isolated document parser unavailable. Paste readable text or choose TXT.")
    raw = json.dumps(payload).encode()
    if len(raw) > MAX_REQUEST:
        raise ValueError("Document request too large.")
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(TIMEOUT)
            sock.connect(path)
            send(sock, raw)
            response = frame(sock, MAX_RESPONSE + 1)
    except (OSError, ValueError):
        raise ValueError("Isolated document parser unavailable. Paste readable text or choose TXT.") from None
    if response[:1] != b"1":
        raise ValueError("Check file format, size, encryption and readable text on every PDF page.")
    return response[1:].decode("utf-8")


def process(raw):
    """The child lives in the parser container; no app env or mounted secrets."""
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict) or set(payload) != {"filename", "base64"}:
            return b"0"
        if not isinstance(payload["filename"], str) or Path(payload["filename"]).suffix.lower() not in {".pdf", ".docx"}:
            return b"0"
        proc = subprocess.run([sys.executable, str(ROOT / "server.py"), "--extract"],
                              input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env={}, timeout=12)
        if proc.returncode or not 0 < len(proc.stdout) <= MAX_RESPONSE:
            return b"0"
        return b"1" + proc.stdout
    except (ValueError, OSError, subprocess.SubprocessError):
        return b"0"
