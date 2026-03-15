"""
scripts/c6_0_prepare_source.py
================================
從兩個來源 CSV 做 inner join，產生 scopus_id_unique.csv 放入 6_0 資料夾。

來源：
  - input/authors_in_project.csv        （需含 author_id 欄位）
  - input/authorid_scopusid_mapping.csv （需含 author_id + scopus_id 欄位）

輸出：
  - data/6_0_scopusid_2_info/scopus_id_unique.csv

對應原始：c6_0_scopusid_2_info.py

注意：此 Step 0 為「一次性前處理」步驟，不在每日 DAG 中自動執行。
     若 scopus_id_unique.csv 已存在，則直接以 6_1 步驟讀取即可。
     DAG 從 Step 1（c6_1_build_list.py）開始每日執行。
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import DIR_INITIAL, FILE_INPUT_SCOPUS_ID, PROJECT_ROOT

# ── 輸入路徑（請依實際檔名調整）─────────────────────────────────────────────
INPUT_AUTHORS = os.path.join(PROJECT_ROOT, "input", "authors_in_project.csv")
INPUT_MAPPING = os.path.join(PROJECT_ROOT, "input", "authorid_scopusid_mapping.csv")
# 若 scopus_id 已整理在單一 CSV，也可直接讀取：
# INPUT_DIRECT = os.path.join(PROJECT_ROOT, "input", "scopus_id_unique.csv")


def main():
    os.makedirs(DIR_INITIAL, exist_ok=True)

    # ── 方式 A：兩個 CSV inner join ──────────────────────────────────────────
    if os.path.exists(INPUT_AUTHORS) and os.path.exists(INPUT_MAPPING):
        print(f"[INFO] 讀取 authors_in_project.csv 與 authorid_scopusid_mapping.csv...")
        df1 = pd.read_csv(INPUT_AUTHORS, dtype={"author_id": str, "scopus_id": str})
        df2 = pd.read_csv(INPUT_MAPPING, dtype={"author_id": str, "scopus_id": str})
        print(f"  df1 欄位：{df1.columns.tolist()}")
        print(f"  df2 欄位：{df2.columns.tolist()}")

        merged = pd.merge(df1, df2, on="author_id", how="inner")
        if merged["scopus_id"].isnull().any():
            print("[WARN] 部分 scopus_id 為空值，已自動排除。")

        result = merged[["scopus_id"]].dropna().drop_duplicates().reset_index(drop=True)

    # ── 方式 B：直接從單一 CSV 讀取 scopus_id ───────────────────────────────
    elif os.path.exists(os.path.join(PROJECT_ROOT, "input", "scopus_id_unique.csv")):
        src = os.path.join(PROJECT_ROOT, "input", "scopus_id_unique.csv")
        print(f"[INFO] 直接讀取 {src}...")
        df = pd.read_csv(src, dtype={"scopus_id": str})
        result = df[["scopus_id"]].dropna().drop_duplicates().reset_index(drop=True)

    else:
        print(f"[ERROR] 找不到任何來源檔案，請將以下任一組檔案放入 input/ 資料夾：")
        print(f"  A) authors_in_project.csv + authorid_scopusid_mapping.csv（用 author_id join）")
        print(f"  B) scopus_id_unique.csv（直接提供 scopus_id）")
        sys.exit(1)

    result.to_csv(FILE_INPUT_SCOPUS_ID, index=False, encoding="utf-8")
    print(f"[OK] 儲存 {len(result)} 筆唯一 scopus_id → {FILE_INPUT_SCOPUS_ID}")


if __name__ == "__main__":
    main()
