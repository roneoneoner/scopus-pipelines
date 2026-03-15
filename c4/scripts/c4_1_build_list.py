"""
c4_1_build_list.py
==================
從上游 publication-range.csv 建立 author_id 待處理清單。
若清單已存在，只新增不重複的 author_id（增量更新）。
"""

import os
import sys
import pandas as pd
from datetime import datetime

# 修正路徑引用，使其更穩定
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'config')))
from settings import FILE_INPUT_LIST, FILE_LIST, DIR_LIST


def main():
    os.makedirs(DIR_LIST, exist_ok=True)

    # 讀取上游清單
    if not os.path.exists(FILE_INPUT_LIST):
        print(f"[ERROR] 找不到輸入檔案：{FILE_INPUT_LIST}")
        sys.exit(1)

    df_input = pd.read_csv(FILE_INPUT_LIST, dtype={"author_id": str})
    df_input["author_id"] = df_input["author_id"].str.strip()
    print(f"[INFO] 上游清單共 {len(df_input)} 筆 author_id")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    df_existing = None
    # 檢查檔案是否存在，並嘗試讀取
    if os.path.exists(FILE_LIST):
        try:
            # 嘗試讀取，如果檔案為空會觸發 EmptyDataError
            df_existing = pd.read_csv(FILE_LIST, dtype={"author_id": str})
        except pd.errors.EmptyDataError:
            print(f"[WARN] 清單檔案 {FILE_LIST} 存在但為空，將重新建立。")
            # df_existing 保持為 None，讓程式走首次建立的邏輯

    # 若成功讀取到現有清單，做增量合併
    if df_existing is not None:
        existing_ids = set(df_existing["author_id"])
        new_rows = df_input[~df_input["author_id"].isin(existing_ids)].copy()

        if new_rows.empty:
            print("[INFO] 無新增 author_id，清單已是最新。")
            df_final = df_existing
        else:
            print(f"[INFO] 新增 {len(new_rows)} 筆 author_id")
            new_rows["done"] = False
            new_rows["建立時間"] = now_str
            new_rows["修改時間"] = now_str
            df_final = pd.concat([df_existing, new_rows[["author_id", "done", "建立時間", "修改時間"]]], ignore_index=True)
    else:
        # 首次建立 (或檔案為空時)
        df_final = pd.DataFrame({
            "author_id": df_input["author_id"],
            "done": False,
            "建立時間": now_str,
            "修改時間": now_str,
        })
        print(f"[INFO] 建立新清單，共 {len(df_final)} 筆")

    df_final.to_csv(FILE_LIST, index=False, encoding="utf-8")
    print(f"[OK] 清單已儲存至：{FILE_LIST}，共 {len(df_final)} 筆")


if __name__ == "__main__":
    main()