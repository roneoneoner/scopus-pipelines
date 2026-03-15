"""
scripts/c6_3_calc_pending.py
=============================
計算待下載清單 = 全部清單 - 已完成清單
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import FILE_LIST, FILE_DONE, FILE_PENDING, DIR_PENDING


def main():
    os.makedirs(DIR_PENDING, exist_ok=True)

    if not os.path.exists(FILE_LIST):
        print(f"[ERROR] 找不到全部清單：{FILE_LIST}")
        sys.exit(1)

    df_all = pd.read_csv(FILE_LIST, dtype={"scopus_id": str})
    all_ids = set(df_all["scopus_id"].str.strip())
    print(f"[INFO] 全部 scopus_id：{len(all_ids)} 筆")

    done_ids = set()
    if os.path.exists(FILE_DONE):
        try:
            df_done = pd.read_csv(FILE_DONE, dtype={"scopus_id": str})
            if not df_done.empty and "scopus_id" in df_done.columns:
                done_ids = set(df_done["scopus_id"].str.strip())
        except pd.errors.EmptyDataError:
            print(f"[INFO] {FILE_DONE} 為空，視為 0 筆已完成。")
    print(f"[INFO] 已完成：{len(done_ids)} 筆")

    pending_ids = all_ids - done_ids
    df_pending = df_all[df_all["scopus_id"].isin(pending_ids)].copy().reset_index(drop=True)
    df_pending.to_csv(FILE_PENDING, index=False, encoding="utf-8")

    total = len(all_ids)
    done  = len(done_ids)
    pct   = (done / total * 100) if total > 0 else 0
    print(f"[INFO] 待下載：{len(pending_ids)} 筆")
    print(f"[PROGRESS] {done}/{total} ({pct:.2f}%) 完成")
    print(f"[OK] 待下載清單：{FILE_PENDING}")


if __name__ == "__main__":
    main()
