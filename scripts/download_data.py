"""Download the official RSNA Pneumonia Detection Challenge 2018 files needed for this study.

The files are saved, unchanged, in ``<data directory>/raw``. The program only acquires and
verifies them; it does not extract the ZIP file or build any tables.

Examples
--------
List the files::

    python scripts/download_data.py --list

Download everything (annotations, NIH mapping and the 30,000 images; about 4.05 GB)::

    python scripts/download_data.py

Only the two small JSON files (about 70 MB)::

    python scripts/download_data.py --keys annotations mapping

Check files that are already present (for example, copied from another computer)::

    python scripts/download_data.py --verify

An interrupted download resumes from where it stopped when the command is run again.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from gradresearch2 import paths
from gradresearch2.data.download import DownloadError, fetch
from gradresearch2.data.sources import SOURCES, total_size


def _size(n: int) -> str:
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{n / 1e6:.1f} MB"


def list_sources() -> None:
    for key, s in SOURCES.items():
        print(f"{key:12s} {_size(s.size):>9s}  {s.filename}")
        print(f"{'':12s} {'':9s}  {s.description}")
        print(f"{'':12s} {'':9s}  used for: {s.used_for}")
    print(f"total: {_size(total_size())}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--keys", nargs="+", choices=list(SOURCES), help="files to download (default: all)")
    p.add_argument("--data-dir", type=Path, help=f"data directory (default: {paths.ENV_DATA_DIR} or the environment default)")
    p.add_argument("--verify", action="store_true", help="also check the SHA-256 of files that are already present")
    p.add_argument("--no-zip-test", action="store_true", help="skip the CRC test of a newly downloaded ZIP file")
    p.add_argument("--no-space-check", action="store_true", help="skip the free-space check before downloading")
    p.add_argument("--list", action="store_true", help="list the files and exit")
    args = p.parse_args(argv)

    if args.list:
        list_sources()
        return 0

    if args.data_dir:
        os.environ[paths.ENV_DATA_DIR] = str(args.data_dir)
    raw = paths.raw_dir()
    print(paths.describe())
    keys = args.keys or list(SOURCES)

    results = {}
    for key in keys:
        try:
            results[key] = fetch(SOURCES[key], raw, verify_existing=args.verify, check_zip=not args.no_zip_test,
                                 check_space=not args.no_space_check)
        except DownloadError as e:
            print(f"[error] {key}: {e}", file=sys.stderr)
            results[key] = {"status": "failed"}

    print()
    print(f"summary ({raw}):")
    for key, rec in results.items():
        extra = f", {rec['zip_files']:,} files in the ZIP" if "zip_files" in rec else ""
        print(f"  {key:12s} {rec['status']:10s} {SOURCES[key].filename}{extra}")
    failed = [k for k, r in results.items() if r["status"] == "failed"]
    if failed:
        print(f"failed: {', '.join(failed)}. Run the same command again to resume.", file=sys.stderr)
        return 1
    print(f"done. The record is in {raw / 'MANIFEST.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
