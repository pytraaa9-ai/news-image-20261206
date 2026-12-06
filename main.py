"""Publish the entry image for the Make.fun news-image-20261206 bounty.

Reads entry.png from the same directory as this script, verifies it is a
real PNG file, and writes an exact copy into the output directory named by
the MAKEFUN_OUTPUT_DIR environment variable (default /output). The copy is
verified byte-for-byte (length and SHA-256) before the program reports
success, so the published image is guaranteed identical to the source.
The program is fully deterministic: the same input always produces the
same output bytes, with no network access and no randomness anywhere.
"""

import hashlib
import os
import sys

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    """Print an error to stderr and exit with a non-zero status."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(script_dir, "entry.png")

    try:
        with open(source_path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        fail(f"cannot read {source_path}: {exc}")

    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        fail(f"{source_path} does not start with the PNG signature")

    digest = hashlib.sha256(data).hexdigest()

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(output_dir, exist_ok=True)
    except OSError as exc:
        fail(f"cannot create output directory {output_dir}: {exc}")

    dest_path = os.path.join(output_dir, "entry.png")
    try:
        with open(dest_path, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        fail(f"cannot write {dest_path}: {exc}")

    try:
        with open(dest_path, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        fail(f"cannot re-read {dest_path} for verification: {exc}")

    if len(written) != len(data):
        fail(
            f"verification failed: {dest_path} has {len(written)} bytes, "
            f"expected {len(data)}"
        )
    if hashlib.sha256(written).hexdigest() != digest:
        fail(f"verification failed: SHA-256 mismatch for {dest_path}")

    print(f"published {dest_path} ({len(data)} bytes, sha256 {digest})")


if __name__ == "__main__":
    main()
