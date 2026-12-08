"""annotations.py のテスト。実データと同じ形の小さな作り物の JSON を使う。"""

from __future__ import annotations

import json

import pytest

from gradresearch2.data import annotations as A


def make_project() -> dict:
    """4 枚の画像：S1 は Lung Opacity（BBox 2 個、3 人読影）、S2 は Normal、
    S3 は Not Normal、S4 は最終ラベルなし（読影者の注釈だけ）。"""
    label_groups = [
        {"name": "Team 1", "labels": [
            {"id": "T1M", "name": "Lung Opacity (Med Prob) "},  # 末尾の空白は実データと同じ
            {"id": "T1O", "name": "Normal"},
        ]},
        {"name": "Team 2", "labels": [{"id": "T2M", "name": "Lung Opacity (Med Prob)"}]},
        {"name": "Team 2a", "labels": [{"id": "T3N", "name": "No Lung Opacity / Not Normal"}]},
        {"name": "Adjudication", "labels": [{"id": "ADF", "name": "Flag"}]},
        {"name": "Calculated", "labels": [
            {"id": "CO", "name": "Normal"},
            {"id": "CN", "name": "No Lung Opacity / Not Normal"},
            {"id": "CL", "name": "Lung Opacity"},
        ]},
    ]
    box = lambda x, y, w, h: {"x": x, "y": y, "width": w, "height": h}  # noqa: E731
    ann = [
        ("S1", "CL", "calc", box(100.5, 200.0, 50.0, 80.0)),
        ("S1", "CL", "calc", box(600.0, 210.0, 40.0, 90.0)),
        ("S1", "T1M", "r1", box(98.0, 195.0, 55.0, 85.0)),
        ("S1", "T2M", "r2", box(101.0, 199.0, 49.0, 81.0)),
        ("S1", "T3N", "r3", None),
        ("S1", "ADF", "adj", None),
        ("S2", "CO", "calc", None),
        ("S2", "T1O", "r1", None),
        ("S3", "CN", "calc", None),
        ("S3", "T1O", "r4", None),
        ("S4", "T1O", "r1", None),
    ]
    return {
        "labelGroups": label_groups,
        "datasets": [{"annotations": [
            {"StudyInstanceUID": s, "labelId": l, "createdById": c, "data": d} for s, l, c, d in ann
        ]}],
    }


def test_load_project_reads_json(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps(make_project()), encoding="utf-8")
    assert A.load_project(p) == make_project()
    assert A.load_project(str(p)) == make_project()  # 文字列のパスでもよい


def test_label_names_strips_spaces():
    labels = A.label_names(make_project())
    assert labels["T1M"] == ("Team 1", "Lung Opacity (Med Prob)")
    assert labels["CL"] == ("Calculated", "Lung Opacity")


def test_final_labels_one_row_per_image_and_one_row_per_box():
    project = make_project()
    images, boxes = A.final_labels(project, A.label_names(project))
    assert list(images.columns) == ["study_uid", "final_class", "n_boxes", "target"]
    by = images.set_index("study_uid")
    assert sorted(by.index) == ["S1", "S2", "S3"]  # S4 は最終ラベルがないので入らない
    assert by.loc["S1", "final_class"] == "Lung Opacity" and by.loc["S1", "n_boxes"] == 2 and by.loc["S1", "target"] == 1
    assert by.loc["S2", "n_boxes"] == 0 and by.loc["S2", "target"] == 0
    assert by.loc["S3", "final_class"] == "No Lung Opacity / Not Normal" and by.loc["S3", "target"] == 0
    assert list(boxes.columns) == ["study_uid", "x", "y", "w", "h"]
    assert boxes.to_dict("records") == [  # 最終ラベルの BBox だけ（読影者の BBox は入らない）
        {"study_uid": "S1", "x": 100.5, "y": 200.0, "w": 50.0, "h": 80.0},
        {"study_uid": "S1", "x": 600.0, "y": 210.0, "w": 40.0, "h": 90.0},
    ]


def test_conflicting_final_labels_are_an_error():
    project = make_project()
    project["datasets"][0]["annotations"].append(
        {"StudyInstanceUID": "S2", "labelId": "CN", "createdById": "calc", "data": None})
    with pytest.raises(ValueError, match="複数の最終ラベル"):
        A.final_labels(project, A.label_names(project))


def test_no_final_labels_gives_empty_tables():
    project = make_project()
    project["datasets"][0]["annotations"] = [a for a in project["datasets"][0]["annotations"]
                                             if not a["labelId"].startswith("C")]
    images, boxes = A.final_labels(project, A.label_names(project))
    assert images.empty and boxes.empty
    assert list(images.columns) == ["study_uid", "final_class", "n_boxes", "target"]


def test_reader_counts_counts_distinct_readers():
    project = make_project()
    readers = A.reader_counts(project, A.label_names(project)).set_index("study_uid")["n_readers"].to_dict()
    assert readers == {"S1": 3, "S2": 1, "S3": 1, "S4": 1}  # Calculated と Adjudication は数えない
