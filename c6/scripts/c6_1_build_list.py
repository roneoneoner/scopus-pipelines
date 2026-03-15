"""
scripts/c6_1_build_list.py
===========================
從 6_0_scopusid_2_info/scopus_id_unique.csv 讀取 scopus_id，
產生帶有 done/時間戳的待處理清單（增量合併）。

對應原始：c6_1_scopusid_2_info_list.py
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import FILE_INPUT_SCOPUS_ID, FILE_LIST, DIR_LIST


def main():
    os.makedirs(DIR_LIST, exist_ok=True)

    if not os.path.exists(FILE_INPUT_SCOPUS_ID):
        print(f"[ERROR] 找不到來源檔案：{FILE_INPUT_SCOPUS_ID}")
        sys.exit(1)

    df_input = pd.read_csv(FILE_INPUT_SCOPUS_ID, dtype={"scopus_id": str})
    df_input["scopus_id"] = df_input["scopus_id"].astype(str).str.strip()
    df_input = df_input.drop_duplicates(subset="scopus_id").reset_index(drop=True)
    print(f"[INFO] 來源共 {len(df_input)} 筆唯一 scopus_id")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_ids = set(df_input["scopus_id"])

    if os.path.exists(FILE_LIST):
        df_existing = pd.read_csv(FILE_LIST, dtype={"scopus_id": str})
        existing_ids = set(df_existing["scopus_id"])
        add_ids = new_ids - existing_ids
        if add_ids:
            df_add = pd.DataFrame({
                "scopus_id": sorted(add_ids),
                "done": False,
                "建立時間": now_str,
                "修改時間": now_str,
            })
            df_final = pd.concat([df_existing, df_add], ignore_index=True)
            print(f"[INFO] 新增 {len(add_ids)} 筆，合計 {len(df_final)} 筆")
        else:
            df_final = df_existing
            print(f"[INFO] 無新增，清單維持 {len(df_final)} 筆")
    else:
        df_final = pd.DataFrame({
            "scopus_id": df_input["scopus_id"],
            "done": False,
            "建立時間": now_str,
            "修改時間": now_str,
        })
        print(f"[INFO] 首次建立清單，共 {len(df_final)} 筆")

    df_final.to_csv(FILE_LIST, index=False, encoding="utf-8")
    print(f"[OK] 清單已儲存：{FILE_LIST}")


if __name__ == "__main__":
    main()
