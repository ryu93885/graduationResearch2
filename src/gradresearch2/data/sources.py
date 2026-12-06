"""The official RSNA files this study needs, and what each one is used for.

Distribution page:
https://www.rsna.org/education/ai-resources-and-training/ai-image-challenge/RSNA-Pneumonia-Detection-Challenge-2018

Sizes were read from the server (Content-Length) and match on 2026-11-12 and 2026-12-06.
The SHA-256 values were computed from files downloaded on 2026-11-12 and checked again on
2026-12-06, so a matching hash means the file is identical to the one that was inspected.

Only the three files below are needed. The page also offers the Kaggle stage 1 files
(``*-original_2018``); their images are a subset of ``images`` and their labels are binary
only, so they are not downloaded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

BASE_URL = "https://s3.amazonaws.com/east1.public.rsna.org/AI/2018"


@dataclass(frozen=True)
class SourceFile:
    key: str
    filename: str
    size: int
    sha256: Optional[str]
    description: str
    used_for: str
    base_url: str = BASE_URL

    @property
    def url(self) -> str:
        return f"{self.base_url}/{self.filename}"


SOURCES: dict[str, SourceFile] = {
    s.key: s
    for s in [
        SourceFile(
            key="annotations",
            filename="pneumonia-challenge-annotations-adjudicated-kaggle_2018.json",
            size=52_003_071,
            sha256="f8f5c54bae158fc0e2f019af979471803151a5922463ff3a378d7734e01b18fb",
            description="Annotations of the 30,000 images (MD.ai export, JSON)",
            used_for=(
                "final labels (three classes) and physician Bounding Boxes; every reader's "
                "labels, used to tell single-reader images from three-reader images"
            ),
        ),
        SourceFile(
            key="mapping",
            filename="pneumonia-challenge-dataset-mappings_2018.json",
            size=17_587_143,
            sha256="803ce79e3bc9c66d3631738e91e62e1175730e98ad1415e8dc4d6292ba10bf27",
            description="Mapping from the RSNA images to the NIH ChestX-ray14 images (JSON)",
            used_for="NIH patient ID of each image, needed for the patient-level data split",
        ),
        SourceFile(
            key="images",
            filename="pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip",
            size=3_978_753_654,
            sha256="96b97d81eb042c6513196e01079a060a980d5e62502c3266527dd9c0b2a63b50",
            description="The 30,000 chest radiographs (DICOM, ZIP, about 4.0 GB)",
            used_for="images; DICOM tags such as view position (AP/PA), sex and age",
        ),
    ]
}


def total_size(keys: list[str] | None = None) -> int:
    keys = list(SOURCES) if keys is None else keys
    return sum(SOURCES[k].size for k in keys)
