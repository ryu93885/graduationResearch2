"""対応表（JSON）から、画像ごとの NIH 患者 ID を取り出す。

対象のファイル：``pneumonia-challenge-dataset-mappings_2018.json``

JSON の構造（2026-12-23 に実データで確認）：30,000 件のリスト。1 件は 1 画像で、
``StudyInstanceUID``（画像の ID。アノテーション・ZIP と共通のキー）と ``img_id``
（NIH ChestX-ray14 のファイル名。例 ``00012773_000.png``。先頭 8 桁が患者 ID）を使う。
そのほかの項目（``orig_labels`` など）は使わない。

患者 ID は文字列のまま扱う（数値にすると先頭の 0 が消える）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

COLUMNS = ["study_uid", "patient_id", "nih_img_id"]
IMG_ID_PATTERN = r"\d{8}_\d{3}\.png"


def load_mapping(path: str | Path) -> list[dict]:
    """
    args
    path(str | Path):json ファイルのパス

    return
    jsonfile(list):json ファイルの中身（1 件 1 画像の辞書のリスト）
    """
    jsonfile = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(jsonfile, list):
        raise ValueError(f"データの型が違う:{type(jsonfile)}\n想定:list")
    return jsonfile


def create_dataframe(datalist: list[dict]) -> pd.DataFrame:
    """
    args
    datalist(list):load_mapping の戻り値

    return
    dataframe(DataFrame):1 行 1 画像。列は study_uid, patient_id（img_id の先頭 8 桁）, nih_img_id
    """
    rows = []
    for value in datalist:
        rows.append({
            "study_uid": value["StudyInstanceUID"],
            "patient_id": value["img_id"][:8],
            "nih_img_id": value["img_id"],
        })
    return pd.DataFrame(rows, columns=COLUMNS)


def check_mapping(table: pd.DataFrame) -> None:
    """
    対応表の前提が崩れていたら ValueError で止める（0 件、study_uid の重複、img_id の形の崩れ）。

    args
    table(DataFrame):create_dataframe の戻り値
    """
    if len(table) <= 0:
        raise ValueError("データが空")
    n_dup = table["study_uid"].duplicated().sum()
    if n_dup > 0:
        raise ValueError(f"study_uidが{n_dup}個重複している。")
    # 空の img_id は判定できない（NA）ので、崩れているものとして数える
    ok = table["nih_img_id"].str.fullmatch(IMG_ID_PATTERN).fillna(False).astype(bool)
    if not ok.all():
        example = table.loc[~ok, "nih_img_id"].iloc[0]
        raise ValueError(f"nih_img_idが崩れている。（{(~ok).sum()}件。例：{example!r}）")


# 確認用：python -m gradresearch2.data.mapping
if __name__ == "__main__":
    from gradresearch2 import paths
    from gradresearch2.data.sources import SOURCES

    data = load_mapping(paths.raw_dir() / SOURCES["mapping"].filename)
    df = create_dataframe(data)
    check_mapping(df)
    # f-string の {} の中では ' を使う（" を使えるのは Python 3.12 以降だけ）
    print("------------------------describe-------------------------")
    print(f"行数:{len(df)}")
    print(f"患者の数:{df['patient_id'].nunique()}")
    print(f"1人の患者の画像の最大枚数:{df['patient_id'].value_counts().max()}")
    print("---------------------------------------------------------")
