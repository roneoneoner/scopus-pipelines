"""
scripts/c3_2_scan_done.py
==========================
掃描 3_5_split（已整理）與 3_4_download（暫存）中的 JSON，
產生已完成清單，按建立時間降序排列（對應原始腳本邏輯）。
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_SPLIT, DIR_DOWNLOAD, DIR_DONE, FILE_DONE


def scan_jsons(folder: str, existing_ids: set) -> list:
    rows = []
    if not os.path.exists(folder):
        return rows
    for root, dirs, files in os.walk(folder):
        for filename in files:
            if not filename.endswith(".json"):
                continue
            author_id = filename.replace(".json", "")
            if author_id in existing_ids:
                continue
            file_path = os.path.join(root, filename)
            st = os.stat(file_path)
            rows.append({
                "author_id": author_id,
                "done": "done",
                "建立時間": datetime.fromtimestamp(st.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
                "修改時間": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return rows


def main():
    os.makedirs(DIR_DONE, exist_ok=True)

    data = scan_jsons(DIR_SPLIT, set())
    # 也掃描尚未 split 的暫存下載
    split_ids = {r["author_id"] for r in data}
    data += scan_jsons(DIR_DOWNLOAD, split_ids)

    COLUMNS = ["author_id", "done", "建立時間", "修改時間"]

    if data:
        df = pd.DataFrame(data, columns=COLUMNS)
        df = df.sort_values("建立時間", ascending=False).reset_index(drop=True)
    else:
        # 0 筆時仍寫出含標頭的空 CSV，避免下游讀取時 EmptyDataError
        df = pd.DataFrame(columns=COLUMNS)

    df.to_csv(FILE_DONE, index=False, encoding="utf-8")
    print(f"[OK] 已完成清單：{len(df)} 筆，儲存至 {FILE_DONE}")


if __name__ == "__main__":
    main()
