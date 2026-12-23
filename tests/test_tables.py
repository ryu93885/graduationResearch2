"""tables.py のテスト。小さな DataFrame を渡して確かめる。"""

from __future__ import annotations

import pandas as pd
import pytest

from gradresearch2.data import tables as T


def inputs():
    """4 枚の画像：A は Lung Opacity（BBox 2 個）、B は Normal、C は Not Normal、D は最終ラベルなし。"""
    mapping = pd.DataFrame({"study_uid": ["D", "C", "B", "A"], "patient_id": ["p3", "p2", "p1", "p1"]})
    labels = pd.DataFrame({
        "study_uid": ["A", "B", "C"],
        "final_class": ["Lung Opacity", "Normal", "No Lung Opacity / Not Normal"],
        "n_boxes": [2, 0, 0],
        "target": [1, 0, 0],
    })
    readers = pd.DataFrame({"study_uid": ["A", "B", "C", "D"], "n_readers": [3, 1, 1, 1]})
    tags = pd.DataFrame({"study_uid": ["A", "B", "C", "D"], "view": ["AP", "PA", "PA", "AP"],
                         "sex": ["F", "M", "F", "M"], "age": ["46", "58", "abc", "30"]})
    boxes = pd.DataFrame({"study_uid": ["A", "A"], "x": [600.0, 100.0], "y": [210.0, 200.0],
                          "w": [40.0, 50.0], "h": [90.0, 80.0]})
    return mapping, labels, readers, tags, boxes


def test_table_keeps_every_mapping_row_and_marks_missing_labels():
    mapping, labels, readers, tags, _ = inputs()
    t = T.merge_and_mark_table(mapping, labels, readers, tags)
    assert list(t["study_uid"]) == ["A", "B", "C", "D"]  # study_uid の順
    by = t.set_index("study_uid")
    assert by.loc["D", "has_final_label"] == False  # noqa: E712  削除せずに目印を付ける
    assert by.loc["A", "has_final_label"] == True  # noqa: E712
    assert pd.isna(by.loc["D", "target"])  # 最終ラベルのない画像の target は 0 ではなく空


def test_types_are_restored_after_the_left_join():
    mapping, labels, readers, tags, _ = inputs()
    t = T.merge_and_mark_table(mapping, labels, readers, tags)
    assert t["n_boxes"].dtype == "int64" and t["n_readers"].dtype == "int64"
    assert str(t["target"].dtype) == "Int64"
    assert t.set_index("study_uid").loc["D", "n_boxes"] == 0
    assert t.set_index("study_uid").loc["A", "age"] == 46
    assert pd.isna(t.set_index("study_uid").loc["C", "age"])  # 数値にできない年齢は空
    assert str(t["age"].dtype) == "Int64"


def test_clean_age_empties_impossible_ages():
    age = T.clean_age(pd.Series(["46", "120", "121", "412", "abc", None]))
    assert age.tolist()[:2] == [46, 120]  # 120 歳までは残す
    assert age.iloc[2:].isna().all()       # 120 歳を超える値と、数値にできない値は空
    assert str(age.dtype) == "Int64"


def test_duplicated_study_uid_is_an_error():
    mapping, labels, readers, tags, _ = inputs()
    tags = pd.concat([tags, tags.iloc[[0]]])  # A が 2 行
    with pytest.raises(pd.errors.MergeError):
        T.merge_and_mark_table(mapping, labels, readers, tags)


def test_boxes_are_rescaled_and_sorted():
    *_, boxes = inputs()
    b = T.make_boxes_table(boxes)
    assert list(b["x"]) == [100.0, 600.0]  # study_uid, x の順
    assert b.loc[0, ["x_512", "y_512", "w_512", "h_512"]].tolist() == [50.0, 100.0, 25.0, 40.0]
    assert list(boxes["x"]) == [600.0, 100.0]  # 元の表は変えない


def test_build_tables_returns_both_tables():
    table, boxes = T.build_tables(*inputs())
    assert len(table) == 4 and len(boxes) == 2


@pytest.mark.parametrize("boxes_uids, message", [
    (["A"], "n_boxes の合計"),          # 1 個足りない
    (["A", "Z"], "画像の表にない"),      # Z は画像の表にない
    (["A", "B"], "一致しない"),          # 合計は 2 で同じだが、A は 2 個のはず
])
def test_check_boxes_finds_inconsistencies(boxes_uids, message):
    mapping, labels, readers, tags, _ = inputs()
    table = T.merge_and_mark_table(mapping, labels, readers, tags)
    with pytest.raises(ValueError, match=message):
        T.check_boxes(pd.DataFrame({"study_uid": boxes_uids}), table)


def test_save_as_csv(tmp_path):
    table, _ = T.build_tables(*inputs())
    out = T.save_as_csv(table, tmp_path / "processed")
    assert out == tmp_path / "processed" / "images.csv"
    assert len(pd.read_csv(out)) == 4
