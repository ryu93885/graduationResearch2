#load_project()
import json
from pathlib import Path
#final_labels()
import pandas as pd

def load_project(path)->tuple[dict,dict]:
    """
    args
    path(str):jsonファイルのパス

    return
    jsonData(dict):jsonファイルの中身(load_projectの戻り値)

    """
    
    jsonData = json.loads(Path(path).read_text(encoding="utf-8"))

    return jsonData
    

def label_names(project:dict)->dict:
    """
    args
    project(dict):jsonファイルの中身(load_projectの戻り値)

    return
    label(dict):ラベルid、グループ名、ラベル名
    """

    labelGroups = project["labelGroups"]
    annotations = project["datasets"][0]["annotations"]
    return  {label["id"]:(group["name"],label["name"].strip()) for group in labelGroups for label in group["labels"]}
    

def final_labels(project:dict,labels:dict)->dict:
    """
    args
    project(dict):jsonファイルの中身(load_projectの戻り値)
    labels(dict):label(dict):ラベルid、グループ名、ラベル名
    return
    """
    info_image = project["datasets"][0]["annotations"]
    annotations = project["datasets"][0]["annotations"]
    rows = []
    for ann in annotations:
        group, name = labels[ann["labelId"]]
        if group != "Calculated":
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
    calc = pd.DataFrame(rows)

    images = (calc.groupby("study_uid").agg(final_class = ("final_class","first"),n_boxes = ("x","count")).reset_index())

    images["target"] = (images["final_class"] == "Lung Opacity").astype(int)
    boxes = calc.dropna(subset = ["x"])[["study_uid","x","y","w","h"]].reset_index(drop=True)

    return images,boxes
        #print(len(labels)) 52

def creage_table(calc:pd.DataFrame)->tuple[pd.DataFrame,pd.DataFrame]:
    per_image = calc.groupby("study_id").agg(final_class = ("final_class","first"),n_boxes = ("x","count"))
    boxes = calc.dropna(subset = ["x"])[["study_uid","x","y","w","h"]]
    return per_image,boxes



#テスト
if __name__ == "__main__":
    from gradresearch2 import paths
    from gradresearch2.data.sources import SOURCES

    project = load_project(paths.raw_dir() / SOURCES["annotations"].filename)

    labels = label_names(project)
    #print(len(labels))
    #print(len(project["datasets"][0]["annotations"]))
    images,boxes = final_labels(project,labels)
