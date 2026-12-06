"""Resumable, verified downloads of the official RSNA files.

* Files are streamed to ``<name>.part`` and resumed with HTTP Range requests after an
  interruption (a dropped Wi-Fi connection or a Colab disconnect).
* Connection errors, time-outs and temporary server errors (HTTP 429 and 5xx) are
  retried with exponential backoff (2, 4, 8, 16, 32 s).
* Before downloading, the free disk space is checked.
* After the download, the size and SHA-256 are compared with the recorded values and,
  for ZIP files, the CRC of every member is tested. The result is written to
  ``raw/MANIFEST.json`` together with the date, URL and versions, for reproducibility.
* A file that is already present (for example, copied from another computer) is kept
  when its size matches; with ``verify_existing=True`` its SHA-256 is checked as well.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import platform
import shutil
import time
import zipfile
from pathlib import Path
from typing import Callable, Optional

import requests

from .sources import SourceFile

CHUNK = 8 * 1024 * 1024
BACKOFF = (2, 4, 8, 16, 32)
MARGIN = 200 * 1024 * 1024  # keep this much disk space free after a download
MANIFEST = "MANIFEST.json"


class DownloadError(RuntimeError):
    pass


class _RetryableHTTPError(DownloadError):
    pass


def sha256_of(path: Path, chunk: int = CHUNK) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def _progress(total: Optional[int], initial: int, desc: str):
    try:
        from tqdm.auto import tqdm
    except ImportError:  # pragma: no cover - tqdm is a dependency
        return None
    return tqdm(total=total, initial=initial, unit="B", unit_scale=True, unit_divisor=1024, desc=desc)


def check_free_space(directory: Path, needed: int, *, margin: int = MARGIN, disk_usage=None) -> None:
    """Raise DownloadError when ``directory`` has less than ``needed + margin`` bytes free.

    If the free space cannot be read (some network drives), only a warning is printed.
    """
    try:
        free = (disk_usage or shutil.disk_usage)(directory).free
    except OSError as e:
        print(f"[warn] could not read the free space of {directory} ({e}); continuing")
        return
    if free < needed + margin:
        raise DownloadError(
            f"not enough free space in {directory}: {needed / 1e9:.2f} GB needed "
            f"(plus {margin / 1e9:.1f} GB margin), {free / 1e9:.2f} GB free. Free some space, choose another "
            f"folder with --data-dir, or skip this check with --no-space-check if the number is wrong"
        )


def _stream_once(session: requests.Session, url: str, part: Path, timeout: float, show_progress: bool) -> dict:
    """Download (or continue downloading) ``url`` into ``part``. Returns the response headers."""
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    with session.get(url, headers=headers, stream=True, timeout=timeout) as r:
        if r.status_code == 416:  # nothing left to fetch: the part file is already complete
            return dict(r.headers)
        if r.status_code == 429 or r.status_code >= 500:
            raise _RetryableHTTPError(f"server answered HTTP {r.status_code}")
        r.raise_for_status()
        if have and r.status_code != 206:  # the server ignored the Range header: start over
            have = 0
        mode = "ab" if have else "wb"
        total = have + int(r.headers["Content-Length"]) if "Content-Length" in r.headers else None
        bar = _progress(total, have, part.name.removesuffix(".part")) if show_progress else None
        try:
            with open(part, mode) as f:
                for block in r.iter_content(chunk_size=CHUNK):
                    if block:
                        f.write(block)
                        if bar is not None:
                            bar.update(len(block))
        finally:
            if bar is not None:
                bar.close()
        return dict(r.headers)


def download_file(
    url: str,
    dest: Path,
    expected_size: Optional[int] = None,
    expected_sha256: Optional[str] = None,
    *,
    session: Optional[requests.Session] = None,
    timeout: float = 60.0,
    backoff: tuple[float, ...] = BACKOFF,
    sleep: Callable[[float], None] = time.sleep,
    show_progress: bool = True,
) -> dict:
    """Download ``url`` to ``dest`` with resume and verification. Returns a manifest record."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    session = session or requests.Session()

    headers: dict = {}
    for attempt in range(len(backoff) + 1):
        try:
            headers = _stream_once(session, url, part, timeout, show_progress)
            have = part.stat().st_size if part.exists() else 0
            if expected_size is not None and have < expected_size:
                raise DownloadError(f"connection ended early ({have:,} of {expected_size:,} bytes)")
            break
        except requests.HTTPError as e:  # e.g. 403 or 404: retrying will not help
            raise DownloadError(f"{url}: {e}. Check the URL and the network settings.") from e
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError, DownloadError) as e:
            if attempt == len(backoff):
                raise DownloadError(f"giving up on {url} after {attempt + 1} attempts: {e}") from e
            wait = backoff[attempt]
            print(f"[retry] {dest.name}: {e}; retrying in {wait}s (attempt {attempt + 2})")
            sleep(wait)

    size = part.stat().st_size
    if expected_size is not None and size != expected_size:
        raise DownloadError(
            f"{dest.name}: size {size:,} does not match the expected {expected_size:,}. "
            f"Delete {part} and download again; if it keeps happening, the file on the server may have changed."
        )
    digest = sha256_of(part)
    if expected_sha256 is not None and digest != expected_sha256:
        raise DownloadError(
            f"{dest.name}: SHA-256 {digest} does not match the recorded {expected_sha256}. "
            f"The file may be corrupted or may have been updated on the server. Delete {part} and try again."
        )
    part.replace(dest)
    return _record(url, dest.name, size, digest, headers, how="downloaded")


def _record(url: str, filename: str, size: int, digest: Optional[str], headers: dict, *, how: str) -> dict:
    return {
        "filename": filename,
        "url": url,
        "size": size,
        "sha256": digest,
        "how": how,
        "etag": headers.get("ETag"),
        "last_modified": headers.get("Last-Modified"),
        "recorded_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "requests": requests.__version__,
    }


def test_zip(path: Path) -> dict:
    """Check every member's CRC and count the files. Takes about a minute for 4 GB."""
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        infos = z.infolist()
    if bad is not None:
        raise DownloadError(f"{Path(path).name}: corrupted member {bad}")
    files = [i for i in infos if not i.is_dir()]
    return {"zip_files": len(files), "zip_uncompressed_bytes": sum(i.file_size for i in files)}


test_zip.__test__ = False  # not a pytest test despite the name


def load_manifest(raw: Path) -> dict:
    p = Path(raw) / MANIFEST
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_manifest(raw: Path, manifest: dict) -> None:
    p = Path(raw) / MANIFEST
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def fetch(
    source: SourceFile,
    raw: Path,
    *,
    verify_existing: bool = False,
    check_zip: bool = True,
    check_space: bool = True,
    show_progress: bool = True,
    **download_kwargs,
) -> dict:
    """Make sure ``raw`` holds a verified copy of ``source``; download it when needed.

    Returns the manifest record of the file, with ``status`` set to ``skipped``
    (present, size matches), ``verified`` (present, SHA-256 matches) or ``downloaded``.
    """
    raw = Path(raw)
    dest = raw / source.filename
    manifest = load_manifest(raw)

    if dest.exists():
        if dest.stat().st_size == source.size:
            if not verify_existing:
                print(f"[skip] {dest.name} is already present ({source.size:,} bytes)")
                return {**manifest.get(dest.name, {"filename": dest.name, "size": source.size}), "status": "skipped"}
            print(f"[verify] computing the SHA-256 of {dest.name} ...")
            digest = sha256_of(dest)
            known = source.sha256 or manifest.get(dest.name, {}).get("sha256")
            if known is None or digest == known:
                print(f"[ok] {dest.name} matches the recorded SHA-256")
                record = manifest.get(dest.name)
                if record is None or record.get("sha256") != digest:
                    record = _record(source.url, dest.name, source.size, digest, {}, how="existing file verified")
                    manifest[dest.name] = record
                    save_manifest(raw, manifest)
                return {**record, "status": "verified"}
            print(f"[warn] {dest.name} has an unexpected SHA-256; downloading it again")
        else:
            print(f"[warn] {dest.name} has {dest.stat().st_size:,} bytes instead of {source.size:,}; downloading it again")
        dest.unlink()

    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    raw.mkdir(parents=True, exist_ok=True)
    if check_space:
        check_free_space(raw, max(source.size - have, 0))
    size_text = f"{source.size / 1e9:.2f} GB" if source.size > 1e9 else f"{source.size / 1e6:.1f} MB"
    resume_text = f", resuming at {have / 1e6:.1f} MB" if have else ""
    print(f"[download] {source.filename} ({size_text}{resume_text})")
    record = download_file(source.url, dest, source.size, source.sha256, show_progress=show_progress, **download_kwargs)
    if check_zip and dest.suffix == ".zip":
        print(f"[check] testing every file in {dest.name} ...")
        record.update(test_zip(dest))
    manifest[dest.name] = record
    save_manifest(raw, manifest)
    return {**record, "status": "downloaded"}
