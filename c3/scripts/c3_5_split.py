"""
scripts/c3_5_split.py
======================
將 3_4_download 中的 JSON 依照 author_id 前兩碼分層到 3_5_split 子資料夾。
對應原始腳本：c3_5_author_id_info_download_split.py

子資料夾結構：
  3_5_split/
  └── {前兩碼}/
      └── {author_id}.json

增量執行：只移動尚未移動的 JSON。
"""

import os
import sys
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_DOWNLOAD, DIR_SPLIT


def main():
    os.makedirs(DIR_SPLIT, exist_ok=True)

    if not os.path.exists(DIR_DOWNLOAD):
        print(f"[INFO] 下載資料夾不存在：{DIR_DOWNLOAD}，略過。")
        return

    json_files = [f for f in os.listdir(DIR_DOWNLOAD) if f.endswith(".json")]
    print(f"[INFO] 待整理 JSON：{len(json_files)} 個")

    moved = 0
    skipped = 0
    for filename in json_files:
        author_id = os.path.splitext(filename)[0]
        subfolder_name = author_id[:2]   # 前兩碼，與原始腳本相同
        dest_dir = os.path.join(DIR_SPLIT, subfolder_name)
        os.makedirs(dest_dir, exist_ok=True)

        src = os.path.join(DIR_DOWNLOAD, filename)
        dst = os.path.join(dest_dir, filename)

        if os.path.exists(dst):
            os.remove(src)  # 目標已存在，刪除來源避免重複
            skipped += 1
        else:
            shutil.move(src, dst)
            moved += 1

    print(f"[OK] 移動：{moved} 個，已存在略過：{skipped} 個")


if __name__ == "__main__":
    main()
