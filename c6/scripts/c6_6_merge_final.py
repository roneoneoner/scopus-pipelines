"""
scripts/c6_6_merge_final.py
==============================
將 6_6/batches/batch_xx/*.csv 合併成 6_6/final/ 下 6 個最終大檔。

合併邏輯：
  - 逐 batch 串流讀取，不一次載入記憶體
  - 輸出：papers / authors / affiliations / keywords / subject_areas / index_terms
  - 冪等：每次執行都重新產生 final（確保資料最新）

對應原始：c6_6_scopus_to_tables.py 的 merge_batches() 部分
"""

import os
import sys
import csv
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    DIR_BATCHES, DIR_FINAL,
    TABLE_NAMES, ALL_FIELDS,
)


def main():
    os.makedirs(DIR_FINAL, exist_ok=True)

    batches_path = Path(DIR_BATCHES)
    if not batches_path.exists():
        print(f"[ERROR] Batches 資料夾不存在：{DIR_BATCHES}")
        sys.exit(1)

    batch_dirs = sorted(batches_path.glob("batch_*"))
    if not batch_dirs:
        print("[ERROR] 找不到任何 batch 輸出，請先執行 c6_6_parse_batches.py。")
        sys.exit(1)

    print(f"[INFO] 合併 {len(batch_dirs)} 個 batch → {DIR_FINAL}")

    for name, fields in zip(TABLE_NAMES, ALL_FIELDS):
        out_path = Path(DIR_FINAL) / f"{name}.csv"
        total = 0

        with open(out_path, "w", newline="", encoding="utf-8-sig") as fout:
            writer = csv.DictWriter(fout, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()

            for bd in batch_dirs:
                src = bd / f"{name}.csv"
                if not src.exists():
                    continue
                with open(src, "r", encoding="utf-8-sig") as fin:
                    reader = csv.DictReader(fin)
                    for row in reader:
                        writer.writerow(row)
                        total += 1

        print(f"  [OK] {name}.csv  →  {total:,} 筆")

    print(f"\n[DONE] 全部合併完成 → {DIR_FINAL}")


if __name__ == "__main__":
    main()
