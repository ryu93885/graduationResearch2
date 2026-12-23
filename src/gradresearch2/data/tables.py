import pandas as pd
from pathlib import Path
from gradresearch2 import paths


KEY = "study_uid"
ORIGINAL_SIZE = 1024
IMAGE_SIZE = 512
SCALE = IMAGE_SIZE / ORIGINAL_SIZE


def merge_and_mark_table(mapping_table:pd.DataFrame,labels_df:pd.DataFrame,readers_df:pd.DataFrame,tags_df:pd.DataFrame)->pd.DataFrame:
    """
    args
    mapping_table:mapping.py output
    labels_df:df of final label
    readers_df:about reader
    tags_df:images.py output

    returns
    table:combined mapping_table,labels_df,readers_df and tags_df
    """
    #merge
    table = mapping_table.copy()
    #labels_df = labels_df.copy()
    #readers_df = readers_df.copy()
    #tags_df = tags_df.copy()

    for other in (labels_df, readers_df, tags_df):
        table = table.merge(other, on=KEY, how="left", validate="one_to_one")
    #mark
    table = mark_table(table)
    
    #organization:Merging two pd.dataframe when mapping_table include NaN,interger -> deci in table
    table = organization_table(table)
    #sort
    table = sort_table(table)
    #check
    check_rows_n(table, mapping_table)

    #boxes_table
    boxes_table = make_boxes_table(table)

    #check 
    
    return table

def save_as_csv(table:pd.DataFrame,out_dir :str|Path,name:str = "images.csv") -> Path:
    out_dir = Path(out_dir)

    out_dir.mkdir(parents = True,exist_ok = True)
    out = out_dir/name
    table.to_csv(out,index = False)
    return out

def sort_table(table:pd.DataFrame,whichby:str | list = KEY)->pd.DataFrame:
    table = table.sort_values(whichby).reset_index(drop = True)
    
    return table

def organization_table(table:pd.DataFrame)->pd.DataFrame:
    table_in_func = table.copy()
    table_in_func["n_boxes"] = table_in_func["n_boxes"].fillna(0).astype(int)
    table_in_func["n_readers"] = table_in_func["n_readers"].fillna(0).astype(int)
    table_in_func["target"] = table_in_func["target"].astype("Int64")
    table_in_func["age"] = pd.to_numeric(table_in_func["age"],errors = "coerce")
    
    return table_in_func

def mark_table(table:pd.DataFrame)->pd.DataFrame:
    table = table.copy()
    table["has_final_label"] = table["final_class"].notna().copy()
    
    return table

def process_exception(table:pd.DataFrame)->pd.DataFrame:
    pass

def check_rows_n(table:pd.DataFrame,mapping_df:pd.DataFrame):
    assert table[KEY].is_unique
    assert len(table) == len(mapping_df)


def rescale_boxes(table:pd.DataFrame)->pd.DataFrame:
    boxes = table.copy()
    boxes["x_512"] = boxes["x"] * SCALE
    boxes["y_512"] = boxes["y"] * SCALE
    boxes["w_512"] = boxes["w"] * SCALE
    boxes["h_512"] = boxes["h"] * SCALE

    return boxes

def make_boxes_table(boxes:pd.DataFrame)->pd.DataFrame:
    boxes = boxes.copy()
    boxes = rescale_boxes(boxes)
    boxes = sort_table(boxes,[KEY,"x","y"])
    return boxes

def check_boxes(boxes:pd.DataFrame,table:pd.DataFrame):
    boxes = boxes.copy()
    table = table.copy()

    assert len(boxes) == table["n_boxes"].sum(),"boxes' n_boxes and table's n_Boxes is different"
    assert boxes["study_uid"].isin(table["study_uid"]).all(),"boxes'study_uid is included wrong id"


    

if __name__ == "__main__":
    table = pd.DataFrame({"study_uid": ["A", "B", "C"], "n_boxes": [2, 0, 0]})

    check_boxes(pd.DataFrame({"study_uid": ["A", "A"]}), table)   # 何も起きない（正しい）
    check_boxes(pd.DataFrame({"study_uid": ["A"]}), table)        # 1 で止まる（1 個足りない）
    check_boxes(pd.DataFrame({"study_uid": ["A", "Z"]}), table)   # 2 で止まる（Z は images にない）
