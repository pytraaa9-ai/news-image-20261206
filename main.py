#!/usr/bin/env python3
"""Publish this entry's finished artwork to the kit's output directory.

The front page is the pre-rendered ``entry.png`` committed next to this
file. When the make.fun kit runs this program it copies that exact
image into the directory named by ``MAKEFUN_OUTPUT_DIR``.

Nothing is drawn or re-rendered here on purpose: the image was
verified before the commit (1024x1024, under 1 MiB, rendered twice
with a byte-identical sha256), so the file the kit collects is the
same file that was checked, pixel for pixel.
"""

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_WIDTH = 1024
MAX_HEIGHT = 1024
MAX_BYTES = 1 << 20  # 1 MiB


def sha256_of(path: Path) -> str:
    """Return the hex sha256 of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_artwork(artwork: Path) -> int:
    """Validate entry.png before publishing; fail loudly on any bad check.

    Checks: PNG magic bytes, file size at most 1 MiB, and a valid IHDR
    header declaring dimensions of at most 1024x1024 pixels. Returns 0
    when every check passes, 1 otherwise.
    """
    size = artwork.stat().st_size
    if size > MAX_BYTES:
        print(f"error: {artwork} is {size} bytes, over the 1 MiB limit "
              f"({MAX_BYTES})", file=sys.stderr)
        return 1

    with artwork.open("rb") as fh:
        data = fh.read(8 + 4 + 4 + 13 + 4)  # magic + IHDR chunk
    if data[:8] != PNG_MAGIC:
        print(f"error: {artwork} is not a PNG image "
              f"(bad magic header: {data[:8]!r})", file=sys.stderr)
        return 1
    if len(data) < 33 or data[12:16] != b"IHDR":
        print(f"error: {artwork} has no valid PNG IHDR chunk",
              file=sys.stderr)
        return 1
    width, height = struct.unpack(">II", data[16:24])
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        print(f"error: {artwork} is {width}x{height}, over the "
              f"{MAX_WIDTH}x{MAX_HEIGHT} limit", file=sys.stderr)
        return 1

    print(f"validated {artwork.name}: PNG {width}x{height}, "
          f"{size} bytes (<=1 MiB)")
    return 0


def publish() -> int:
    here = Path(__file__).resolve().parent
    artwork = here / "entry.png"

    if not artwork.is_file():
        print(f"error: no entry image next to this script: {artwork}",
              file=sys.stderr)
        return 1

    if validate_artwork(artwork) != 0:
        return 1

    target = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not target:
        print("error: MAKEFUN_OUTPUT_DIR is not set; run as "
              "MAKEFUN_OUTPUT_DIR=<dir> python3 main.py", file=sys.stderr)
        return 1

    out_dir = Path(target)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / artwork.name
    shutil.copyfile(artwork, out_path)

    if out_path.stat().st_size == 0:
        print(f"error: copied image is empty: {out_path}", file=sys.stderr)
        return 1

    source_hash = sha256_of(artwork)
    copied_hash = sha256_of(out_path)
    if copied_hash != source_hash:
        print(f"error: copied image hash mismatch: source {source_hash} "
              f"!= copy {copied_hash}", file=sys.stderr)
        return 1

    print(f"{out_path} ({out_path.stat().st_size} bytes, "
          f"sha256 {copied_hash})")
    return 0


if __name__ == "__main__":
    raise SystemExit(publish())
