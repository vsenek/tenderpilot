"""Run in a separate read-only container with --network none and only the socket mounted."""
import os
import socketserver
import stat
import sys
from pathlib import Path
from parser_rpc import MAX_REQUEST, TIMEOUT, frame, send, process


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(TIMEOUT)
        try:
            send(self.request, process(frame(self.request, MAX_REQUEST)))
        except (OSError, ValueError):
            return


def serve(path):
    endpoint = Path(path)
    if endpoint.is_symlink():
        raise RuntimeError("Parser socket must not be a symlink")
    # Stale sockets may remain after a forced container stop. Only remove a socket
    # belonging to this service in the dedicated, owner-only runtime directory.
    try:
        info = endpoint.stat()
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.geteuid():
            raise RuntimeError("Unexpected socket path")
        endpoint.unlink()
    except FileNotFoundError:
        pass
    os.umask(0o177)
    try:
        with socketserver.UnixStreamServer(path, Handler) as server:
            endpoint.chmod(0o600)
            server.serve_forever()
    finally:
        endpoint.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the dedicated Unix socket path")
    serve(sys.argv[1])
