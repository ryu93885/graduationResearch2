"""mapping.py のテスト。実データと同じ形の小さな作り物のリストを使う。"""

from __future__ import annotations

import json

import pandas as pd
import pytest

from gradresearch2.data import mapping as M


def make_records() -> list[dict]:
    """3 枚の画像。S1 と S2 は同じ患者（00000001）。使わない項目も実データと同じく入れておく。"""
    extra = {"orig_labels": ["Nodule"], "subset_group": 0, "subset_init_label": 2, "SeriesInstanceUID": "x"}
    return [
        {"img_id": "00000001_000.png", "StudyInstanceUID": "S1", **extra},
        {"img_id": "00000001_001.png", "StudyInstanceUID": "S2", **extra},
        {"img_id": "00012773_000.png", "StudyInstanceUID": "S3", **extra},
    ]


def test_load_mapping_reads_a_list(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps(make_records()), encoding="utf-8")
    assert M.load_mapping(p) == make_records()
    assert M.load_mapping(str(p)) == make_records()


def test_load_mapping_rejects_a_non_list(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"img_id": "00000001_000.png"}), encoding="utf-8")
    with pytest.raises(ValueError, match="データの型が違う"):
        M.load_mapping(p)


def test_create_dataframe_keeps_patient_id_as_a_string():
    df = M.create_dataframe(make_records())
    assert list(df.columns) == ["study_uid", "patient_id", "nih_img_id"]
    assert df["patient_id"].tolist() == ["00000001", "00000001", "00012773"]  # 先頭の 0 が残る
    assert df["nih_img_id"].tolist()[2] == "00012773_000.png"
    assert df["patient_id"].nunique() == 2


def test_create_dataframe_of_an_empty_list_has_columns():
    df = M.create_dataframe([])
    assert df.empty and list(df.columns) == ["study_uid", "patient_id", "nih_img_id"]


def test_check_mapping_accepts_valid_data():
    M.check_mapping(M.create_dataframe(make_records()))


@pytest.mark.parametrize("change, message", [
    (lambda r: [], "データが空"),
    (lambda r: r + [dict(r[0])], "study_uidが1個重複している。"),
    (lambda r: [*r[:2], {**r[2], "img_id": "12773_000.png"}], "nih_img_idが崩れている。"),
])
def test_check_mapping_stops_on_broken_data(change, message):
    df = M.create_dataframe(change(make_records()))
    with pytest.raises(ValueError, match=message):
        M.check_mapping(df)


def test_check_mapping_counts_an_empty_img_id_as_broken():
    df = M.create_dataframe(make_records())
    df.loc[2, "nih_img_id"] = None
    with pytest.raises(ValueError, match="nih_img_idが崩れている。"):
        M.check_mapping(df)


def test_output_fits_tables_py():
    from gradresearch2.data import tables as T

    df = M.create_dataframe(make_records())
    labels = pd.DataFrame({"study_uid": ["S1"], "final_class": ["Normal"], "n_boxes": [0], "target": [0]})
    readers = pd.DataFrame({"study_uid": ["S1", "S2", "S3"], "n_readers": [1, 1, 1]})
    tags = pd.DataFrame({"study_uid": ["S1", "S2", "S3"], "view": ["PA"] * 3, "sex": ["F"] * 3, "age": ["40"] * 3})
    table = T.merge_and_mark_table(df, labels, readers, tags)
    assert len(table) == 3 and table["patient_id"].tolist() == ["00000001", "00000001", "00012773"]
