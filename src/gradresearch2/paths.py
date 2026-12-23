"""Where the data lives, for both Google Colab and a local GPU PC.

Resolution order for the data directory:

1. the ``GR2_DATA_DIR`` environment variable, if set;
2. on Colab, ``/content/drive/MyDrive/graduationResearch2/data`` when Google Drive is
   mounted (so the downloads survive the session), otherwise ``/content/data``;
3. on a local PC, ``<repository>/data`` (ignored by git).

The official files are saved in ``<data directory>/raw`` together with ``MANIFEST.json``.
The dataset (512 px PNG images and tables) goes to ``<data directory>/processed``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
COLAB_DRIVE_ROOT = Path("/content/drive/MyDrive")
ENV_DATA_DIR = "GR2_DATA_DIR"


def is_colab() -> bool:
    """True when running inside Google Colab."""
    return "google.colab" in sys.modules or "COLAB_RELEASE_TAG" in os.environ


def data_dir() -> Path:
    env = os.environ.get(ENV_DATA_DIR)
    if env:
        return Path(env).expanduser()
    if is_colab():
        if COLAB_DRIVE_ROOT.is_dir():
            return COLAB_DRIVE_ROOT / "graduationResearch2" / "data"
        return Path("/content/data")
    return REPO_ROOT / "data"


def raw_dir() -> Path:
    return data_dir() / "raw"


def processed_dir() -> Path:
    """データセット（512 px の PNG と表）の置き場所。"""
    return data_dir() / "processed"


def describe() -> str:
    """One-line summary of the resolved paths, for logs and notebooks."""
    env = "Colab" if is_colab() else "local"
    return f"environment={env} data_dir={data_dir()} raw_dir={raw_dir()}"
