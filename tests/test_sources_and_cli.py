"""The list of official files, the data-directory rules and the command-line program."""

from __future__ import annotations

import hashlib
import importlib.util
import re
from pathlib import Path

import pytest

from gradresearch2 import paths
from gradresearch2.data.sources import BASE_URL, SOURCES, SourceFile, total_size

ROOT = Path(__file__).resolve().parents[1]


def _load_script():
    spec = importlib.util.spec_from_file_location("download_data", ROOT / "scripts" / "download_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_only_the_three_needed_files_are_listed():
    assert list(SOURCES) == ["annotations", "mapping", "images"]
    for s in SOURCES.values():
        assert s.url == f"{BASE_URL}/{s.filename}" and s.url.startswith("https://")
        assert re.fullmatch(r"[0-9a-f]{64}", s.sha256)
        assert s.size > 0 and s.used_for
    assert total_size() == 52_003_071 + 17_587_143 + 3_978_753_654


def test_data_dir_follows_the_environment_variable(monkeypatch, tmp_path):
    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "d"))
    assert paths.raw_dir() == tmp_path / "d" / "raw"
    monkeypatch.delenv(paths.ENV_DATA_DIR)
    monkeypatch.delenv("COLAB_RELEASE_TAG", raising=False)
    if not paths.is_colab():
        assert paths.data_dir() == paths.REPO_ROOT / "data"


def test_list_option(capsys):
    script = _load_script()
    assert script.main(["--list"]) == 0
    out = capsys.readouterr().out
    for key in SOURCES:
        assert key in out
    assert "total: 4.05 GB" in out


def _fake_sources(base_url: str, files: dict[str, bytes]) -> dict[str, SourceFile]:
    return {
        name: SourceFile(key=name, filename=name, size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                         description="test", used_for="test", base_url=base_url)
        for name, data in files.items()
    }


def test_main_downloads_and_summarizes(file_server, tmp_path, monkeypatch, capsys):
    base, handler = file_server
    handler.files.update({"/a.json": b"a" * 5000, "/b.json": b"b" * 7000})
    script = _load_script()
    monkeypatch.setattr(script, "SOURCES", _fake_sources(base, {"a.json": b"a" * 5000, "b.json": b"b" * 7000}))
    monkeypatch.delenv(paths.ENV_DATA_DIR, raising=False)
    assert script.main(["--data-dir", str(tmp_path)]) == 0
    assert (tmp_path / "raw" / "a.json").exists() and (tmp_path / "raw" / "MANIFEST.json").exists()
    out = capsys.readouterr().out
    assert re.search(r"a\.json\s+downloaded", out)
    assert script.main(["--data-dir", str(tmp_path), "--verify"]) == 0
    assert re.search(r"b\.json\s+verified", capsys.readouterr().out)


def test_main_reports_a_failure(file_server, tmp_path, monkeypatch, capsys):
    base, handler = file_server  # the server has no files: every request gets HTTP 404
    script = _load_script()
    monkeypatch.setattr(script, "SOURCES", _fake_sources(base, {"a.json": b"a" * 10}))
    monkeypatch.setattr(script, "fetch", _failing_fetch)
    assert script.main(["--data-dir", str(tmp_path)]) == 1
    assert "failed" in capsys.readouterr().err


def _failing_fetch(*args, **kwargs):
    from gradresearch2.data.download import DownloadError

    raise DownloadError("simulated failure")


@pytest.mark.parametrize("bad", [["--keys", "unknown"]])
def test_unknown_key_is_rejected(bad):
    script = _load_script()
    with pytest.raises(SystemExit):
        script.main(bad)
