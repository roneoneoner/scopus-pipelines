"""
c4_3_calc_pending.py
====================
計算尚未下載的 author_id（待下載清單）。
= 全部清單 - 已完成清單
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import FILE_LIST, FILE_DONE, FILE_PENDING, DIR_PENDING


def main():
    os.makedirs(DIR_PENDING, exist_ok=True)

    # 讀取全部清單
    if not os.path.exists(FILE_LIST):
        print(f"[ERROR] 找不到全部清單：{FILE_LIST}")
        sys.exit(1)

    df_all = pd.read_csv(FILE_LIST, dtype={"author_id": str})
    all_ids = set(df_all["author_id"].str.strip())
    print(f"[INFO] 全部 author_id：{len(all_ids)} 筆")

    # 讀取已完成清單
    done_ids = set()
    if os.path.exists(FILE_DONE):
        try:
            # 增加錯誤處理，防止檔案存在但為空
            df_done = pd.read_csv(FILE_DONE, dtype={"author_id": str})
            # 確保 df_done 不是空的 DataFrame
            if not df_done.empty and "author_id" in df_done.columns:
                done_ids = set(df_done["author_id"].str.strip())
        except pd.errors.EmptyDataError:
            print(f"[WARN] 已完成清單 {FILE_DONE} 為空，視為 0 筆完成。")
            pass  # done_ids 保持為空集合

    print(f"[INFO] 已完成：{len(done_ids)} 筆")

    # 計算待下載
    pending_ids = all_ids - done_ids
    print(f"[INFO] 待下載：{len(pending_ids)} 筆")

    # 從全部清單取出待下載的完整資料
    df_pending = df_all[df_all["author_id"].isin(pending_ids)].copy()
    df_pending = df_pending.reset_index(drop=True)

    df_pending.to_csv(FILE_PENDING, index=False, encoding="utf-8")
    print(f"[OK] 待下載清單已儲存至：{FILE_PENDING}")

    # 印出進度
    total = len(all_ids)
    done = len(done_ids)
    pct = (done / total * 100) if total > 0 else 0
    print(f"[PROGRESS] {done}/{total} ({pct:.2f}%) 完成")


if __name__ == "__main__":
    main()