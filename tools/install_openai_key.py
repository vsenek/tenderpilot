"""Run as root on the private Linux host. The argument is the container UID."""
import getpass
import os
from pathlib import Path
import re
import sys
import tempfile
import warnings


def install(directory, uid):
    info = directory.lstat()
    if not directory.is_dir() or directory.is_symlink() or info.st_uid or info.st_mode & 0o077:
        raise SystemExit("Require a private root-owned directory (0700).")
    if not 0 < uid < 2**31 or not sys.stdin.isatty():
        raise SystemExit("Use an interactive terminal and a non-root container UID.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    key = getpass.getpass("OpenAI project key (hidden): ")
    if not re.fullmatch(r"[!-~]{20,1024}", key):
        raise SystemExit("Invalid key format.")
    fd, name = tempfile.mkstemp(dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(key.encode("ascii"))
            stream.flush()
            os.fsync(fd)
            os.fchown(fd, uid, -1)
            os.fchmod(fd, 0o400)
        os.replace(name, directory / "openai.key")
    finally:
        Path(name).unlink(missing_ok=True)
    print("Key saved. Recreate the pilot container to use it.")


if __name__ == "__main__":
    if os.geteuid() or len(sys.argv) != 2 or not sys.argv[1].isdigit():
        raise SystemExit("Run as root with the container UID only.")
    install(Path("/etc/tenderpilot"), int(sys.argv[1]))
