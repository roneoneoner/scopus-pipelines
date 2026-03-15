"""
scripts/c6_5_split.py
======================
將 6_4_download 中的 JSON 依照 scopus_id 整理到子資料夾：
  6_5_split/
  └── batch_{位數}/
      └── {前三碼}/
          └── part_{n}/
              └── {scopus_id}.json

每個 part 資料夾最多 MAX_FILES_PER_FOLDER 個檔案（預設 800,000）。
.notfound 標記檔不移動（保留在 6_4 供參考）。

增量執行：只移動新的 JSON，已在目標的不重複搬移。
"""

import os
import sys
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_DOWNLOAD, DIR_SPLIT, MAX_FILES_PER_FOLDER


def get_dest_path(scopus_id: str, folder_counts: dict) -> str:
    """依照 scopus_id 計算目標路徑，自動分 part"""
    length = len(scopus_id)
    prefix = scopus_id[:3]
    batch_folder = f"batch_{length}"
    count_key = (batch_folder, prefix)

    folder_counts.setdefault(count_key, 0)
    part_idx = folder_counts[count_key] // MAX_FILES_PER_FOLDER

    return os.path.join(DIR_SPLIT, batch_folder, prefix, f"part_{part_idx}")


def main():
    os.makedirs(DIR_SPLIT, exist_ok=True)

    if not os.path.exists(DIR_DOWNLOAD):
        print(f"[INFO] 下載資料夾不存在：{DIR_DOWNLOAD}，略過。")
        return

    json_files = [f for f in os.listdir(DIR_DOWNLOAD) if f.endswith(".json")]
    print(f"[INFO] 待整理 JSON：{len(json_files)} 個")

    # 統計各 part 現有檔案數（確保繼承之前的計數）
    folder_counts: dict = {}
    if os.path.exists(DIR_SPLIT):
        for root, dirs, files in os.walk(DIR_SPLIT):
            json_count = sum(1 for f in files if f.endswith(".json"))
            if json_count == 0:
                continue
            # 解析路徑取出 batch 和 prefix
            rel = os.path.relpath(root, DIR_SPLIT)
            parts = rel.replace("\\", "/").split("/")
            if len(parts) >= 3:  # batch_xx/prefix/part_n
                key = (parts[0], parts[1])
                folder_counts[key] = folder_counts.get(key, 0) + json_count

    moved = 0
    skipped = 0
    for filename in json_files:
        scopus_id = filename[:-5]
        if not scopus_id.isdigit():
            continue

        dest_dir = get_dest_path(scopus_id, folder_counts)
        os.makedirs(dest_dir, exist_ok=True)

        src = os.path.join(DIR_DOWNLOAD, filename)
        dst = os.path.join(dest_dir, filename)

        if os.path.exists(dst):
            os.remove(src)
            skipped += 1
        else:
            shutil.move(src, dst)
            length = len(scopus_id)
            prefix = scopus_id[:3]
            folder_counts[(f"batch_{length}", prefix)] = \
                folder_counts.get((f"batch_{length}", prefix), 0) + 1
            moved += 1

    print(f"[OK] 移動：{moved} 個，已存在略過：{skipped} 個")


if __name__ == "__main__":
    main()
