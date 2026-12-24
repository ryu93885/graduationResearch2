from pathlib import Path
import json
import pandas as pd



def load_mapping(path:str|Path)->list:
    jsonfile = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(jsonfile,list):
        raise ValueError(f"データの型が違う:{type(jsonfile)}\n想定:list")
    return jsonfile

def create_dataframe(datalist:list)->pd.DataFrame:
    
    rows = []
    for value in datalist:
        
        
        dictionary = {
            "study_uid":value["StudyInstanceUID"],
            "patient_id":value["img_id"][:8],
            "nih_img_id":value["img_id"]
        }
        rows.append(dictionary)
        

    dataframe = pd.DataFrame(rows,columns = ["study_uid","patient_id","nih_img_id"])
    return dataframe

def check_mapping(table:pd.DataFrame)->None:
    
    if len(table) <= 0:
        raise ValueError("データが空")
    n_dup = table["study_uid"].duplicated().sum()
    if n_dup > 0:
        raise ValueError(f"study_uidが{n_dup}個重複している。")
    if not table["nih_img_id"].str.fullmatch(r"\d{8}_\d{3}\.png").all():
        raise ValueError(f"nih_img_idが崩れている。")


if __name__ == "__main__":
    from gradresearch2 import paths
    from gradresearch2.data.sources import SOURCES

    data = load_mapping(paths.raw_dir()/SOURCES["mapping"].filename)
    df = create_dataframe(data)
    check_mapping(df)
    print("------------------------describe-------------------------")
    print(f"行数:{len(df)}")
    print(f"患者の数:{df["patient_id"].nunique()}")
    print(f"1人の患者の画像の最大枚数:{max(df["patient_id"].value_counts())}")
    print("---------------------------------------------------------")