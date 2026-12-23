"""ほかの部品が作った表を study_uid で結び付け、データセットの表（images.csv、boxes.csv）を作る。

入力（どれも DataFrame。JSON や DICOM はここでは読まない）：

* mapping_table：mapping.py の出力。1 行 1 画像（30,000 行）。列は study_uid と patient_id など
* labels_df：annotations.final_labels の 1 つ目。列は study_uid, final_class, n_boxes, target（29,684 行）
* readers_df：annotations.reader_counts の出力。列は study_uid, n_readers
* tags_df：images.py の出力。列は study_uid と DICOM タグ（view, sex, age など）
* boxes_df：annotations.final_labels の 2 つ目。列は study_uid, x, y, w, h（1024 px 基準）

出力：

* images.csv：1 行 1 画像（mapping_table と同じ 30,000 行）。最終ラベルのない画像は
  has_final_label = False として残す（削除しない）
* boxes.csv：1 行 1 BBox。1024 px 基準の x, y, w, h と、512 px 基準の x_512, y_512, w_512, h_512
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

KEY = "study_uid"
ORIGINAL_SIZE = 1024
IMAGE_SIZE = 512
SCALE = IMAGE_SIZE / ORIGINAL_SIZE
MAX_AGE = 120  # これを超える年齢は誤りとみなして空にする（Q-39。実データでは 148〜412 歳の 6 件）


def merge_and_mark_table(
    mapping_table: pd.DataFrame,
    labels_df: pd.DataFrame,
    readers_df: pd.DataFrame,
    tags_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    args
    mapping_table:mapping.py の出力（この表の行をすべて残す）
    labels_df:最終ラベルの表（annotations.final_labels の 1 つ目）
    readers_df:読影者の人数の表（annotations.reader_counts）
    tags_df:DICOM タグの表（images.py の出力）

    returns
    table:1 行 1 画像の表（mapping_table と同じ行数。study_uid の順）
    """
    table = mapping_table.copy()
    for other in (labels_df, readers_df, tags_df):
        # validate="one_to_one"：どちらかの表で study_uid が重複していたら止める
        table = table.merge(other, on=KEY, how="left", validate="one_to_one")
    table = mark_table(table)
    # 左結合で NaN が入ると整数の列が小数になるので、型を戻す
    table = organization_table(table)
    table = sort_table(table)
    check_rows_n(table, mapping_table)
    return table


def make_boxes_table(boxes_df: pd.DataFrame) -> pd.DataFrame:
    """
    args
    boxes_df:BBox の表（annotations.final_labels の 2 つ目。1024 px 基準）

    returns
    boxes:1024 px の列に 512 px の列（x_512 など）を加え、study_uid, x, y の順に並べた表
    """
    boxes = rescale_boxes(boxes_df)
    return sort_table(boxes, [KEY, "x", "y"])


def build_tables(
    mapping_table: pd.DataFrame,
    labels_df: pd.DataFrame,
    readers_df: pd.DataFrame,
    tags_df: pd.DataFrame,
    boxes_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    画像の表と BBox の表を作り、両者が食い違っていないかを確かめる。

    returns
    table:1 行 1 画像の表（images.csv）
    boxes:1 行 1 BBox の表（boxes.csv）
    """
    table = merge_and_mark_table(mapping_table, labels_df, readers_df, tags_df)
    boxes = make_boxes_table(boxes_df)
    check_boxes(boxes, table)
    return table, boxes


def save_as_csv(table: pd.DataFrame, out_dir: str | Path, name: str = "images.csv") -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / name
    table.to_csv(out, index=False)
    return out


def sort_table(table: pd.DataFrame, whichby: str | list = KEY) -> pd.DataFrame:
    return table.sort_values(whichby).reset_index(drop=True)


def organization_table(table: pd.DataFrame) -> pd.DataFrame:
    table_in_func = table.copy()
    table_in_func["n_boxes"] = table_in_func["n_boxes"].fillna(0).astype(int)
    table_in_func["n_readers"] = table_in_func["n_readers"].fillna(0).astype(int)
    # 最終ラベルのない画像は target が空（<NA>）のまま。0（陰性）とは区別する
    table_in_func["target"] = table_in_func["target"].astype("Int64")
    if "age" in table_in_func.columns:
        table_in_func["age"] = clean_age(table_in_func["age"])
    return table_in_func


def clean_age(age: pd.Series) -> pd.Series:
    """
    DICOM の年齢（文字列）を整数にする。数値にできない値と MAX_AGE を超える値は空（<NA>）にする。

    args
    age(Series):年齢の列

    return
    age(Series):空を許す整数（Int64）の列
    """
    age = pd.to_numeric(age, errors="coerce")
    return age.mask(age > MAX_AGE).astype("Int64")


def mark_table(table: pd.DataFrame) -> pd.DataFrame:
    table = table.copy()
    table["has_final_label"] = table["final_class"].notna()
    return table


def check_rows_n(table: pd.DataFrame, mapping_df: pd.DataFrame) -> None:
    if not table[KEY].is_unique:
        raise ValueError("画像の表で study_uid が重複している")
    if len(table) != len(mapping_df):
        raise ValueError(f"画像の表の行数 {len(table)} が対応表の行数 {len(mapping_df)} と違う")


def rescale_boxes(boxes_df: pd.DataFrame) -> pd.DataFrame:
    boxes = boxes_df.copy()
    for col in ("x", "y", "w", "h"):
        boxes[f"{col}_512"] = boxes[col] * SCALE
    return boxes


def check_boxes(boxes: pd.DataFrame, table: pd.DataFrame) -> None:
    if len(boxes) != table["n_boxes"].sum():
        raise ValueError(f"BBox の行数 {len(boxes)} が画像の表の n_boxes の合計 {table['n_boxes'].sum()} と違う")
    if not boxes[KEY].isin(table[KEY]).all():
        raise ValueError("BBox の表に、画像の表にない study_uid がある")
    counts = boxes.groupby(KEY).size()
    expected = table.set_index(KEY)["n_boxes"]
    if not counts.eq(expected.reindex(counts.index)).all():
        raise ValueError("画像ごとの BBox の数が、画像の表の n_boxes と一致しない")
