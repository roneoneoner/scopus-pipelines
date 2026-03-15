"""
c4_5_split.py
=============
將 4_4_download 資料夾中的 JSON 檔案依照
  {位數}/{前三碼}/
結構移動到 4_5_split 資料夾，便於大量檔案管理。

只處理尚未移動的檔案（增量執行）。
"""

import os
import sys
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_DOWNLOAD, DIR_SPLIT


def get_dest_path(scopus_id: str) -> str:
    num_digits = len(scopus_id)
    first_three = scopus_id[:3]
    return os.path.join(DIR_SPLIT, str(num_digits), first_three)


def main():
    os.makedirs(DIR_SPLIT, exist_ok=True)

    if not os.path.exists(DIR_DOWNLOAD):
        print(f"[INFO] 下載資料夾不存在：{DIR_DOWNLOAD}，略過。")
        return

    json_files = [f for f in os.listdir(DIR_DOWNLOAD) if f.endswith(".json")]
    print(f"[INFO] 待整理 JSON：{len(json_files)} 個")

    moved = 0
    for filename in json_files:
        scopus_id = os.path.splitext(filename)[0]
        dest_dir = get_dest_path(scopus_id)
        os.makedirs(dest_dir, exist_ok=True)

        src = os.path.join(DIR_DOWNLOAD, filename)
        dst = os.path.join(dest_dir, filename)

        if os.path.exists(dst):
            # 目的地已存在，刪除來源
            os.remove(src)
        else:
            shutil.move(src, dst)
            moved += 1

    print(f"[OK] 移動完成：{moved} 個，已存在略過：{len(json_files) - moved} 個")


if __name__ == "__main__":
    main()
