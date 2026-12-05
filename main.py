#!/usr/bin/env python3
"""Copy the 5 December 2026 news front page into the grader output folder."""

from __future__ import annotations

import os
import shutil
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024
MAX_EDGE = 1024


def make_writable(path: Path) -> None:
    """Best-effort permission repair for stale output we own."""
    try:
        mode = path.stat().st_mode
        path.chmod(mode | 0o700 if path.is_dir() else mode | 0o600)
    except OSError:
        pass


def remove_entry(path: Path) -> None:
    """Remove one stale entry without ever touching the output root itself."""
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError:
        make_writable(path)
        if path.is_dir() and not path.is_symlink():
            for child in sorted(path.rglob("*"), reverse=True):
                make_writable(child)
            shutil.rmtree(path, ignore_errors=True)
        else:
            try:
                path.unlink()
            except OSError:
                pass


def clear_output(output_dir: Path) -> None:
    """Clear only the contents of output_dir; never remove or chmod the root."""
    for entry in list(output_dir.iterdir()):
        remove_entry(entry)


def validate_png(data: bytes) -> tuple[int, int]:
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with a PNG signature")
    width, height = struct.unpack(">II", data[16:24])
    if width > MAX_EDGE or height > MAX_EDGE:
        raise ValueError(f"entry.png is {width}x{height}, over the 1024px limit")
    return width, height


def prepare_output_dir() -> Path:
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR")
    output_dir = Path(configured) if configured else Path("/output")
    if not output_dir.exists():
        output_dir.mkdir(parents=True, exist_ok=True)
        output_dir.chmod(0o755)
    if not output_dir.is_dir():
        raise NotADirectoryError(f"output path is not a directory: {output_dir}")
    return output_dir


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    data = source.read_bytes()
    width, height = validate_png(data)

    output_dir = prepare_output_dir()
    clear_output(output_dir)

    destination = output_dir / "entry.png"
    destination.write_bytes(data)
    destination.chmod(0o644)
    if destination.read_bytes() != data:
        raise IOError("written entry.png does not match the repository image")

    print(f"wrote {destination} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
