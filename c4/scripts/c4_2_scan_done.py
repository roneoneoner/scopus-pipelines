"""
c4_2_scan_done.py
=================
掃描 4_5_split 資料夾中所有已下載的 JSON 檔案，
產生已完成清單 CSV（斷點續傳的依據）。
每次執行都重新掃描，確保資料正確。
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_SPLIT, DIR_DONE, FILE_DONE


def main():
    os.makedirs(DIR_DONE, exist_ok=True)

    data = []

    # 掃描 split 資料夾（已整理的 JSON）
    if os.path.exists(DIR_SPLIT):
        for root, dirs, files in os.walk(DIR_SPLIT):
            for filename in files:
                if filename.endswith(".json"):
                    file_path = os.path.join(root, filename)
                    file_stats = os.stat(file_path)
                    author_id = filename.replace(".json", "")
                    data.append({
                        "author_id": author_id,
                        "done": "done",
                        "建立時間": datetime.fromtimestamp(file_stats.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
                        "修改時間": datetime.fromtimestamp(file_stats.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    })

    # 也掃描尚未 split 的暫存下載資料夾
    from settings import DIR_DOWNLOAD
    if os.path.exists(DIR_DOWNLOAD):
        existing_ids = {d["author_id"] for d in data}
        for filename in os.listdir(DIR_DOWNLOAD):
            if filename.endswith(".json"):
                author_id = filename.replace(".json", "")
                if author_id not in existing_ids:
                    file_path = os.path.join(DIR_DOWNLOAD, filename)
                    file_stats = os.stat(file_path)
                    data.append({
                        "author_id": author_id,
                        "done": "done",
                        "建立時間": datetime.fromtimestamp(file_stats.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
                        "修改時間": datetime.fromtimestamp(file_stats.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    })

    df = pd.DataFrame(data)
    df.to_csv(FILE_DONE, index=False, encoding="utf-8")
    print(f"[OK] 已完成清單：{len(df)} 筆，儲存至 {FILE_DONE}")


if __name__ == "__main__":
    main()
