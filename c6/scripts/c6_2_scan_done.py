"""
scripts/c6_2_scan_done.py
==========================
掃描 6_5_split（已整理）與 6_4_download（暫存）中的 JSON，
產生已完成清單。

注意：6_5_split 的目錄層級為：
  batch_{length} / {前三碼} / part_{n} / {scopus_id}.json
掃描時需遞迴走訪，對應原始腳本 c6_2 的 depth >= 3 邏輯。

已完成清單與 6_1_list 做 inner join，確保只記錄清單內的 ID。
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_SPLIT, DIR_DOWNLOAD, DIR_DONE, FILE_DONE, FILE_LIST

COLUMNS = ["scopus_id", "done", "建立時間", "修改時間"]


def scan_split_folder() -> list:
    """掃描 6_5_split，深度 >= 3 層才讀取（batch/prefix/part/file）"""
    rows = []
    if not os.path.exists(DIR_SPLIT):
        return rows
    base_depth = DIR_SPLIT.rstrip(os.sep).count(os.sep)
    for root, dirs, files in os.walk(DIR_SPLIT):
        current_depth = root.count(os.sep) - base_depth
        if current_depth < 3:
            continue
        for filename in files:
            if not filename.endswith(".json"):
                continue
            scopus_id = filename[:-5]
            file_path = os.path.join(root, filename)
            st = os.stat(file_path)
            rows.append({
                "scopus_id": str(scopus_id),
                "done": "done",
                "建立時間": datetime.fromtimestamp(st.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
                "修改時間": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return rows


def scan_download_folder(existing_ids: set) -> list:
    """掃描 6_4_download（尚未 split 的暫存）"""
    rows = []
    if not os.path.exists(DIR_DOWNLOAD):
        return rows
    for filename in os.listdir(DIR_DOWNLOAD):
        if not filename.endswith(".json"):
            continue
        scopus_id = filename[:-5]
        if scopus_id in existing_ids:
            continue
        file_path = os.path.join(DIR_DOWNLOAD, filename)
        st = os.stat(file_path)
        rows.append({
            "scopus_id": str(scopus_id),
            "done": "done",
            "建立時間": datetime.fromtimestamp(st.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
            "修改時間": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return rows


def main():
    os.makedirs(DIR_DONE, exist_ok=True)

    data = scan_split_folder()
    split_ids = {r["scopus_id"] for r in data}
    data += scan_download_folder(split_ids)

    if data:
        df = pd.DataFrame(data, columns=COLUMNS)
        # inner join 清單，確保只保留清單內的 ID
        if os.path.exists(FILE_LIST):
            try:
                df_list = pd.read_csv(FILE_LIST, dtype={"scopus_id": str})
                valid_ids = set(df_list["scopus_id"])
                df = df[df["scopus_id"].isin(valid_ids)]
            except Exception:
                pass
    else:
        df = pd.DataFrame(columns=COLUMNS)

    df.to_csv(FILE_DONE, index=False, encoding="utf-8")
    print(f"[OK] 已完成清單：{len(df)} 筆，儲存至 {FILE_DONE}")


if __name__ == "__main__":
    main()
