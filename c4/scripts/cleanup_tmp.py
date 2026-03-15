"""
scripts/cleanup_tmp.py
======================
清理殘留的 .tmp 暫存檔（斷網或強制中止後可能殘留）。
安全：只刪除 .tmp 結尾的檔案，不影響任何 .json 或 .csv。

用法：
  python scripts/cleanup_tmp.py           # 列出並詢問是否刪除
  python scripts/cleanup_tmp.py --force   # 直接刪除，不詢問
"""

import os
import sys
import argparse

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "config"))

from settings import DIR_DOWNLOAD, DIR_SPLIT


def find_tmp_files():
    tmp_files = []
    for search_dir in [DIR_DOWNLOAD, DIR_SPLIT]:
        if not os.path.exists(search_dir):
            continue
        for root, dirs, files in os.walk(search_dir):
            for f in files:
                if f.endswith(".tmp"):
                    tmp_files.append(os.path.join(root, f))
    return tmp_files


def main():
    parser = argparse.ArgumentParser(description="清理殘留 .tmp 暫存檔")
    parser.add_argument("--force", action="store_true", help="不詢問直接刪除")
    args = parser.parse_args()

    print("掃描殘留 .tmp 檔案...")
    tmp_files = find_tmp_files()

    if not tmp_files:
        print("✅ 沒有找到任何 .tmp 檔案，環境乾淨。")
        return

    print(f"\n找到 {len(tmp_files)} 個 .tmp 檔案：")
    for f in tmp_files:
        size = os.path.getsize(f)
        print(f"  {f}  ({size:,} bytes)")

    if not args.force:
        ans = input(f"\n確定要刪除這 {len(tmp_files)} 個檔案嗎？(y/N) ").strip().lower()
        if ans != "y":
            print("取消。")
            return

    deleted = 0
    for f in tmp_files:
        try:
            os.remove(f)
            deleted += 1
        except Exception as e:
            print(f"  無法刪除 {f}：{e}")

    print(f"\n✅ 已刪除 {deleted} 個 .tmp 檔案。")


if __name__ == "__main__":
    main()
