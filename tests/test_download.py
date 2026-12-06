"""Download, resume, retry and verification against the local file server."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
import zlib
from collections import namedtuple

import pytest

from gradresearch2.data import download as D
from gradresearch2.data.sources import SourceFile

PAYLOAD = bytes(range(256)) * 4000  # about 1 MB
SHA = hashlib.sha256(PAYLOAD).hexdigest()
NO_WAIT = {"sleep": lambda s: None, "show_progress": False}


def _zip_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(3):
            z.writestr(f"images/{i}.dcm", f"dicom {i}".encode() * 100)
    return buf.getvalue()


def _source(base_url: str, name: str, data: bytes, sha: str | None = "auto") -> SourceFile:
    digest = hashlib.sha256(data).hexdigest() if sha == "auto" else sha
    return SourceFile(key=name, filename=name, size=len(data), sha256=digest, description="test", used_for="test",
                      base_url=base_url)


# ---------- download_file ----------

def test_fresh_download_verifies_size_and_hash(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    rec = D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, **NO_WAIT)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD
    assert rec["sha256"] == SHA and rec["size"] == len(PAYLOAD) and rec["etag"] == '"test"'
    assert rec["how"] == "downloaded"
    assert not (tmp_path / "f.bin.part").exists()


def test_resume_from_partial_file(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    (tmp_path / "f.bin.part").write_bytes(PAYLOAD[:300_000])
    D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, **NO_WAIT)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD
    assert handler.requests_seen == 1


def test_complete_part_file_is_accepted(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    (tmp_path / "f.bin.part").write_bytes(PAYLOAD)  # the server answers 416: nothing left
    D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, **NO_WAIT)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD


def test_server_ignoring_range_restarts_cleanly(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    handler.honour_range = False
    (tmp_path / "f.bin.part").write_bytes(b"garbage" * 1000)
    D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, **NO_WAIT)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD


def test_dropped_connections_are_retried_and_resumed(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    handler.drop_first_n = 2
    waits = []
    D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, sleep=waits.append, show_progress=False)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD
    assert waits == [2, 4]


def test_temporary_server_errors_are_retried(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    handler.fail_first_n = 2  # HTTP 503 twice
    waits = []
    D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), SHA, sleep=waits.append, show_progress=False)
    assert (tmp_path / "f.bin").read_bytes() == PAYLOAD
    assert waits == [2, 4]


def test_missing_file_is_not_retried(file_server, tmp_path):
    base, _ = file_server
    waits = []
    with pytest.raises(D.DownloadError, match="404"):
        D.download_file(f"{base}/nothing.bin", tmp_path / "x.bin", 10, None, sleep=waits.append, show_progress=False)
    assert waits == []


def test_hash_mismatch_is_an_error(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    with pytest.raises(D.DownloadError, match="SHA-256"):
        D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD), "0" * 64, **NO_WAIT)
    assert not (tmp_path / "f.bin").exists()


def test_size_mismatch_is_an_error(file_server, tmp_path):
    base, handler = file_server
    handler.files["/f.bin"] = PAYLOAD
    with pytest.raises(D.DownloadError):
        D.download_file(f"{base}/f.bin", tmp_path / "f.bin", len(PAYLOAD) + 10, None, backoff=(0,), **NO_WAIT)
    assert not (tmp_path / "f.bin").exists()


# ---------- disk space and ZIP checks ----------

def test_free_space_check(tmp_path):
    Usage = namedtuple("Usage", "total used free")
    D.check_free_space(tmp_path, 100, margin=10, disk_usage=lambda p: Usage(0, 0, 110))
    with pytest.raises(D.DownloadError, match="not enough free space"):
        D.check_free_space(tmp_path, 100, margin=10, disk_usage=lambda p: Usage(0, 0, 109))


def test_unreadable_free_space_only_warns(tmp_path, capsys):
    def broken(p):
        raise OSError("not supported")

    D.check_free_space(tmp_path, 100, disk_usage=broken)
    assert "could not read the free space" in capsys.readouterr().out


def test_fetch_can_skip_the_space_check(file_server, tmp_path, monkeypatch):
    base, handler = file_server
    handler.files["/a.json"] = PAYLOAD
    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(D.shutil, "disk_usage", lambda p: Usage(0, 0, 0))  # a drive that reports 0 bytes free
    with pytest.raises(D.DownloadError, match="not enough free space"):
        D.fetch(_source(base, "a.json", PAYLOAD), tmp_path, **NO_WAIT)
    assert D.fetch(_source(base, "a.json", PAYLOAD), tmp_path, check_space=False, **NO_WAIT)["status"] == "downloaded"


def test_zip_check_counts_files_and_detects_corruption(tmp_path):
    good = tmp_path / "good.zip"
    good.write_bytes(_zip_bytes())
    info = D.test_zip(good)
    assert info["zip_files"] == 3 and info["zip_uncompressed_bytes"] == 3 * 700
    data = bytearray(good.read_bytes())
    data[60] ^= 0xFF  # flip a byte inside the first member's compressed data
    bad = tmp_path / "bad.zip"
    bad.write_bytes(bytes(data))
    with pytest.raises((D.DownloadError, zipfile.BadZipFile, zlib.error)):
        D.test_zip(bad)


# ---------- fetch ----------

def test_fetch_downloads_then_skips_and_records(file_server, tmp_path):
    base, handler = file_server
    handler.files["/a.json"] = PAYLOAD
    src = _source(base, "a.json", PAYLOAD)
    rec = D.fetch(src, tmp_path, **NO_WAIT)
    assert rec["status"] == "downloaded"
    manifest = json.loads((tmp_path / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["a.json"]["sha256"] == SHA and manifest["a.json"]["url"] == f"{base}/a.json"
    rec2 = D.fetch(src, tmp_path, **NO_WAIT)
    assert rec2["status"] == "skipped" and handler.requests_seen == 1


def test_fetch_zip_records_file_count(file_server, tmp_path):
    base, handler = file_server
    data = _zip_bytes()
    handler.files["/img.zip"] = data
    rec = D.fetch(_source(base, "img.zip", data), tmp_path, **NO_WAIT)
    assert rec["zip_files"] == 3
    assert json.loads((tmp_path / "MANIFEST.json").read_text(encoding="utf-8"))["img.zip"]["zip_files"] == 3


def test_fetch_verifies_a_copied_file_without_downloading(file_server, tmp_path):
    base, handler = file_server
    (tmp_path / "a.json").write_bytes(PAYLOAD)  # e.g. copied from another computer
    rec = D.fetch(_source(base, "a.json", PAYLOAD), tmp_path, verify_existing=True, **NO_WAIT)
    assert rec["status"] == "verified" and handler.requests_seen == 0
    manifest = json.loads((tmp_path / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["a.json"]["how"] == "existing file verified" and manifest["a.json"]["sha256"] == SHA


def test_fetch_replaces_a_corrupted_file(file_server, tmp_path):
    base, handler = file_server
    handler.files["/a.json"] = PAYLOAD
    corrupted = bytearray(PAYLOAD)
    corrupted[0] ^= 0xFF
    (tmp_path / "a.json").write_bytes(bytes(corrupted))  # same size, different content
    rec = D.fetch(_source(base, "a.json", PAYLOAD), tmp_path, verify_existing=True, **NO_WAIT)
    assert rec["status"] == "downloaded" and (tmp_path / "a.json").read_bytes() == PAYLOAD


def test_fetch_replaces_a_truncated_file(file_server, tmp_path):
    base, handler = file_server
    handler.files["/a.json"] = PAYLOAD
    (tmp_path / "a.json").write_bytes(PAYLOAD[:1000])
    rec = D.fetch(_source(base, "a.json", PAYLOAD), tmp_path, **NO_WAIT)
    assert rec["status"] == "downloaded" and (tmp_path / "a.json").read_bytes() == PAYLOAD
