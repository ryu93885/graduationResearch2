"""アノテーション（JSON）から、最終ラベル・BBox・読影者の数を取り出す。

対象のファイル：``pneumonia-challenge-annotations-adjudicated-kaggle_2018.json``（MD.ai の書き出し）

JSON の構造（2026-12-07 に実データで確認）：

* ``project["labelGroups"]``：ラベルの定義。グループ名とラベル名を持つ。
  ラベル名の末尾に空白があるもの（``"Lung Opacity (Med Prob) "``）があるので ``strip()`` する。
* ``project["datasets"][0]["annotations"]``：注釈のリスト（83,809 件）。
  ``StudyInstanceUID``（画像の ID）、``labelId``、``createdById``（付けた人）、
  ``data``（BBox なら ``{"x", "y", "width", "height"}``、それ以外は ``None``）を持つ。
* 最終ラベルは ``Calculated`` グループ（29,684 画像）。Lung Opacity の画像は BBox の数だけ
  注釈を持ち、それ以外の画像は BBox を持たない。
* BBox の ``x, y`` は左上の角、``width, height`` は幅と高さ。単位は 1024 px 基準のピクセル（小数）。
* 読影者の注釈は ``Team 1``（1 人目）、``Team 2`` と ``Team 2a``（追加の読影者）にある。

座標は 1024 px のまま返す。512 px への縮小は、画像と一緒に縮小する側で行う。
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

FINAL_GROUP = "Calculated"
READER_GROUPS = ("Team 1", "Team 2", "Team 2a")
POSITIVE_CLASS = "Lung Opacity"
BOX_COLUMNS = ["study_uid", "x", "y", "w", "h"]


def load_project(path: str | Path) -> dict:
    """
    args
    path(str | Path):json ファイルのパス

    return
    project(dict):json ファイルの中身
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _annotations(project: dict) -> list[dict]:
    return project["datasets"][0]["annotations"]


def label_names(project: dict) -> dict[str, tuple[str, str]]:
    """
    args
    project(dict):json ファイルの中身（load_project の戻り値）

    return
    labels(dict):ラベル ID → (グループ名, ラベル名)
    """
    return {
        label["id"]: (group["name"], label["name"].strip())
        for group in project["labelGroups"]
        for label in group["labels"]
    }


def final_labels(project: dict, labels: dict[str, tuple[str, str]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    args
    project(dict):json ファイルの中身（load_project の戻り値）
    labels(dict):ラベル ID → (グループ名, ラベル名)（label_names の戻り値）

    return
    images(DataFrame):1 行 1 画像。列は study_uid, final_class, n_boxes, target（Lung Opacity なら 1）
    boxes(DataFrame):1 行 1 BBox。列は study_uid, x, y, w, h（1024 px 基準。x, y は左上の角）
    """
    rows = []
    for ann in _annotations(project):
        group, name = labels[ann["labelId"]]
        if group != FINAL_GROUP:
            continue
        d = ann["data"]
        rows.append({
            "study_uid": ann["StudyInstanceUID"],
            "final_class": name,
            "x": None if d is None else d["x"],
            "y": None if d is None else d["y"],
            "w": None if d is None else d["width"],
            "h": None if d is None else d["height"],
        })
    calc = pd.DataFrame(rows, columns=["study_uid", "final_class", "x", "y", "w", "h"])

    # 1 枚の画像に 2 種類の最終ラベルが付いていたら、データの前提が崩れているので止める
    n_classes = calc.groupby("study_uid")["final_class"].nunique()
    if (n_classes > 1).any():
        bad = n_classes[n_classes > 1].index[:3].tolist()
        raise ValueError(f"画像に複数の最終ラベルがある: {bad}")

    images = (
        calc.groupby("study_uid")
        .agg(final_class=("final_class", "first"), n_boxes=("x", "count"))
        .reset_index()
    )
    images["target"] = (images["final_class"] == POSITIVE_CLASS).astype(int)
    boxes = calc.dropna(subset=["x"])[BOX_COLUMNS].reset_index(drop=True)
    return images, boxes


def reader_counts(project: dict, labels: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """
    1 人読影か複数人読影かを区別するため、画像ごとに読影者の人数を数える（R-33、R-34 の層別に使う）。

    args
    project(dict):json ファイルの中身（load_project の戻り値）
    labels(dict):ラベル ID → (グループ名, ラベル名)（label_names の戻り値）

    return
    readers(DataFrame):1 行 1 画像。列は study_uid, n_readers（Team 1 / 2 / 2a の注釈を付けた人の数）
    """
    readers: dict[str, set] = defaultdict(set)
    for ann in _annotations(project):
        group, _ = labels[ann["labelId"]]
        if group in READER_GROUPS:
            readers[ann["StudyInstanceUID"]].add(ann["createdById"])
    return pd.DataFrame(
        {"study_uid": list(readers), "n_readers": [len(s) for s in readers.values()]},
        columns=["study_uid", "n_readers"],
    )


# 確認用：python -m gradresearch2.data.annotations
if __name__ == "__main__":
    from gradresearch2 import paths
    from gradresearch2.data.sources import SOURCES

    project = load_project(paths.raw_dir() / SOURCES["annotations"].filename)
    labels = label_names(project)
    images, boxes = final_labels(project, labels)
    readers = reader_counts(project, labels)

    print(f"注釈の件数: {len(_annotations(project)):,}")
    print(f"最終ラベルのある画像: {len(images):,}")
    print(images["final_class"].value_counts().to_string())
    print(f"BBox: {len(boxes):,}")
    print("1 枚あたりの BBox の数:", images["n_boxes"].value_counts().sort_index().to_dict())
    n = images.merge(readers, on="study_uid", how="left")["n_readers"].fillna(0).astype(int)
    print("読影者の人数:", n.value_counts().sort_index().to_dict())
