"""Offline recovery and scheduled retention for the pilot database."""
import argparse
import os
import sqlite3
from pathlib import Path
from contextlib import closing, contextmanager


def retention():
    days = int(os.getenv("PILOT_RETENTION_DAYS", "30"))
    if not 1 <= days <= 365:
        raise ValueError("PILOT_RETENTION_DAYS must be between 1 and 365")
    return days


@contextmanager
def database(path):
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    except FileExistsError:
        pass
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, result TEXT NOT NULL,
            useful INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        db.execute("CREATE INDEX IF NOT EXISTS by_owner ON reviews(owner,created)")
        db.execute("CREATE INDEX IF NOT EXISTS by_created ON reviews(created)")
        yield db


def purge(db):
    return db.execute("DELETE FROM reviews WHERE created <= datetime('now', ?)",
                      (f"-{retention()} days",)).rowcount


def copy_database(source, destination):
    """SQLite online snapshot. Never overwrite another database."""
    target = Path(destination)
    if any(Path(str(target) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise FileExistsError("Destination has SQLite sidecars")
    with closing(sqlite3.connect(Path(source).resolve().as_uri() + "?mode=ro", uri=True)) as src:
        src.execute("SELECT id,owner,result,useful,created FROM reviews LIMIT 0")
        os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        try:
            with closing(sqlite3.connect(target)) as dst, dst:
                src.backup(dst)
                dst.execute("PRAGMA secure_delete=ON")
                purge(dst)
                if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Snapshot integrity check failed")
        except BaseException:
            target.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "restore", "purge"])
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()
    path = os.getenv("PILOT_DB", str(Path(__file__).with_name("pilot.sqlite3")))
    if args.action == "purge":
        if args.file or not Path(path).is_file():
            parser.error("purge takes no file and requires an existing PILOT_DB")
        with database(path) as db:
            print("Deleted reviews:", purge(db))
    elif not args.file:
        parser.error("Provide a backup file path")
    elif args.action == "backup":
        copy_database(path, args.file)
    else:
        copy_database(args.file, path)
