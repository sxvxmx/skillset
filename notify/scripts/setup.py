#!/usr/bin/env python3
"""Configure the notification client without putting secrets in shell history."""
import getpass
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notify import DEFAULT_ENV, config


def main():
    path = DEFAULT_ENV
    if path.exists():
        answer = input(f"Configuration already exists at {path}. Replace it? [y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            return
    url = input("Worker URL (including /messages): ").strip()
    key = getpass.getpass("Worker API key: ").strip()
    if not url or not key or any(c in url + key for c in "\r\n"):
        raise ValueError("A URL and single-line API key are required")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = path.with_name(".notifications.env.tmp")
    try:
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as stream:
            stream.write(f"NOTIFY_URL={url}\nNOTIFY_API_KEY={key}\n")
        config(temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Configuration saved to {path}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, KeyboardInterrupt) as error:
        print(f"Setup failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
