"""
scripts/c3_1_build_list.py
===========================
從 3_0_author_id_info_Initial_data/ 資料夾讀取所有 CSV，
合併去重後產生統一的 author_id 待處理清單。

原始邏輯（c3_1_author_id_info_list.py）：
- 讀取所有 CSV → concat → 去重 → 排序 → 過濾長度 < 8 的 ID
- 輸出：3_1_author_id_info_list.csv

Airflow 版本改進：
- 增量合併（不覆蓋已有清單的 done 狀態）
- 支援多次執行（idempotent）
"""

import os
import sys
import glob
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_INITIAL, DIR_LIST, FILE_LIST, AUTHOR_ID_MIN_LEN


def main():
    os.makedirs(DIR_LIST, exist_ok=True)

    # 讀取所有初始 CSV
    csv_files = glob.glob(os.path.join(DIR_INITIAL, "*.csv"))
    if not csv_files:
        print(f"[WARN] {DIR_INITIAL} 中沒有找到任何 CSV 檔案，跳過。")
        return

    dfs = []
    for f in csv_files:
        try:
            df_tmp = pd.read_csv(f, dtype={"author_id": str})
            dfs.append(df_tmp)
            print(f"[INFO] 讀取 {os.path.basename(f)}，{len(df_tmp)} 筆")
        except Exception as e:
            print(f"[WARN] 無法讀取 {f}：{e}")

    df = pd.concat(dfs, ignore_index=True)
    df["author_id"] = df["author_id"].astype(str).str.strip()

    # 去重、排序、過濾短 ID
    df = df.drop_duplicates(subset="author_id", keep="first")
    df = df.sort_values("author_id").reset_index(drop=True)
    df = df[df["author_id"].str.len() >= AUTHOR_ID_MIN_LEN]
    print(f"[INFO] 清理後共 {len(df)} 筆有效 author_id")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_ids = set(df["author_id"])

    # 增量合併到既有清單
    if os.path.exists(FILE_LIST):
        df_existing = pd.read_csv(FILE_LIST, dtype={"author_id": str})
        existing_ids = set(df_existing["author_id"])
        add_ids = new_ids - existing_ids

        if add_ids:
            df_add = pd.DataFrame({
                "author_id": sorted(add_ids),
                "done": False,
                "建立時間": now_str,
                "修改時間": now_str,
            })
            df_final = pd.concat([df_existing, df_add], ignore_index=True)
            print(f"[INFO] 新增 {len(add_ids)} 筆，合計 {len(df_final)} 筆")
        else:
            df_final = df_existing
            print(f"[INFO] 無新增 author_id，清單維持 {len(df_final)} 筆")
    else:
        df_final = pd.DataFrame({
            "author_id": df["author_id"],
            "done": False,
            "建立時間": now_str,
            "修改時間": now_str,
        })
        print(f"[INFO] 首次建立清單，共 {len(df_final)} 筆")

    df_final.to_csv(FILE_LIST, index=False, encoding="utf-8")
    print(f"[OK] 清單已儲存：{FILE_LIST}")


if __name__ == "__main__":
    main()
