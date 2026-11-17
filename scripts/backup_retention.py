"""Remove expired and excess backup archives after a successful backup."""

import os
import re
import stat
import time
from pathlib import Path

BACKUP_NAME = re.compile(r"(?:anki_backup|pre_restore)_[0-9]{8}_[0-9]{6}(?:_[0-9]{9})?\.tar\.gz")


def prune_backups(directory, retention_days, maximum):
    if not 1 <= retention_days <= 36500 or not 0 <= maximum <= 36500:
        raise ValueError("Invalid backup retention settings.")
    cutoff = time.time() - retention_days * 86400
    entries = []
    for path in Path(directory).iterdir():
        if not BACKUP_NAME.fullmatch(path.name):
            continue
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISREG(info.st_mode):
            entries.append((info.st_mtime_ns, path))

    # Use the name to make ordering deterministic for equal modification times.
    entries.sort(key=lambda entry: (entry[0], entry[1].name), reverse=True)
    kept = deleted = 0
    for modified, path in entries:
        if modified / 1_000_000_000 < cutoff or (maximum and kept >= maximum):
            try:
                path.unlink()
            except FileNotFoundError:
                continue  # A dashboard deletion may have removed it already.
            deleted += 1
        else:
            kept += 1
    return deleted


if __name__ == "__main__":
    deleted = prune_backups(
        os.environ.get("BACKUP_DIR", "/backups"),
        int(os.environ.get("BACKUP_RETENTION_DAYS", "7")),
        int(os.environ.get("BACKUP_MAX_COUNT", "0")),
    )
    print(f"Deleted {deleted} expired or excess local backup(s)")
