"""
c4_6_json2csv.py
================
將 4_5_split 中所有 JSON 轉換並彙整為 CSV。

增量模式：
- 讀取已存在的 CSV（若有），取得已解析的 author_id 集合
- 只解析新增的 JSON 檔案
- 追加到既有 CSV（不重複計算 H-index）

輸出：
- scopus_id_citedby_h_index.csv  （完整資料含 H-index）
- scopus_id.csv                  （唯一 Scopus ID）
- Authorid_Scopusid.csv          （author_id <-> scopus_id 對應）
- Authorid_Hindex.csv            （author_id <-> h_index）
"""

import os
import sys
import json
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    DIR_SPLIT, DIR_CSV,
    FILE_CSV_FULL, FILE_CSV_SCOPUS_ID, FILE_CSV_AUID_SID, FILE_CSV_HINDEX,
)


# ── H-index 計算 ───────────────────────────────────────────────────────────────
def calculate_h_index(citations: list) -> int:
    sorted_c = sorted(citations, reverse=True)
    return sum(c >= (i + 1) for i, c in enumerate(sorted_c))


# ── 解析單個 JSON ──────────────────────────────────────────────────────────────
def parse_json(json_path: str, author_id: str) -> list:
    rows = []
    with open(json_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"[WARN] 無法解析 {json_path}: {e}")
            return rows

    for record in data:
        identifier = record.get("dc:identifier", "").replace("SCOPUS_ID:", "")
        cited = record.get("citedby-count", 0)
        try:
            cited = int(cited)
        except (ValueError, TypeError):
            cited = 0
        rows.append({
            "author_id": author_id,
            "scopus_id": identifier,
            "citedby-count": cited,
        })
    return rows


# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(DIR_CSV, exist_ok=True)

    # 載入既有完整 CSV（取得已解析的 author_id）
    already_parsed = set()
    df_existing = pd.DataFrame()

    if os.path.exists(FILE_CSV_FULL):
        df_existing = pd.read_csv(FILE_CSV_FULL, dtype={"author_id": str, "scopus_id": str})
        already_parsed = set(df_existing["author_id"].unique())
        print(f"[INFO] 已有解析資料：{len(already_parsed)} 位作者")

    # 掃描 split 資料夾，找出新的 JSON
    new_rows = []
    new_count = 0

    for root, dirs, files in os.walk(DIR_SPLIT):
        for filename in sorted(files):
            if not filename.endswith(".json"):
                continue
            author_id = os.path.splitext(filename)[0]
            if author_id in already_parsed:
                continue  # 已解析，跳過

            json_path = os.path.join(root, filename)
            rows = parse_json(json_path, author_id)
            new_rows.extend(rows)
            new_count += 1

    print(f"[INFO] 本次新解析：{new_count} 位作者，{len(new_rows)} 筆記錄")

    if not new_rows and df_existing.empty:
        print("[INFO] 無任何資料，結束。")
        return

    # 合併新舊資料
    df_new = pd.DataFrame(new_rows)
    df_all = pd.concat([df_existing, df_new], ignore_index=True) if not df_existing.empty else df_new

    # 型態確保
    df_all["citedby-count"] = pd.to_numeric(df_all["citedby-count"], errors="coerce").fillna(0).astype(int)

    # 排序
    df_all = df_all.sort_values(["author_id", "citedby-count"], ascending=[True, False])

    # 加入 author_index（每位作者內的排序）
    df_all["author_index"] = df_all.groupby("author_id").cumcount() + 1

    # 計算 H-index（全部重算確保正確）
    h_index_map = (
        df_all.groupby("author_id")["citedby-count"]
        .apply(lambda s: calculate_h_index(s.tolist()))
        .to_dict()
    )
    df_all["h_index"] = df_all["author_id"].map(h_index_map)

    # ── 輸出 1：完整資料 ──────────────────────────────────────────────────────
    df_all.to_csv(FILE_CSV_FULL, index=False, encoding="utf-8-sig")
    print(f"[OK] 完整資料：{FILE_CSV_FULL}（{len(df_all)} 筆）")

    # ── 輸出 2：唯一 scopus_id ────────────────────────────────────────────────
    df_sid = df_all[["scopus_id"]].drop_duplicates().sort_values("scopus_id")
    df_sid.to_csv(FILE_CSV_SCOPUS_ID, index=False, encoding="utf-8-sig")
    print(f"[OK] scopus_id 清單：{FILE_CSV_SCOPUS_ID}（{len(df_sid)} 筆）")

    # ── 輸出 3：author_id <-> scopus_id ──────────────────────────────────────
    df_auid = df_all[["author_id", "scopus_id"]].drop_duplicates()
    df_auid.to_csv(FILE_CSV_AUID_SID, index=False, encoding="utf-8-sig")
    print(f"[OK] Author-Scopus 對應：{FILE_CSV_AUID_SID}（{len(df_auid)} 筆）")

    # ── 輸出 4：author_id <-> h_index ────────────────────────────────────────
    df_h = (
        df_all[["author_id", "h_index"]]
        .drop_duplicates()
        .query("h_index >= 1")
        .sort_values("h_index", ascending=False)
    )
    df_h.to_csv(FILE_CSV_HINDEX, index=False, encoding="utf-8-sig")
    print(f"[OK] H-index 清單：{FILE_CSV_HINDEX}（{len(df_h)} 位作者）")


if __name__ == "__main__":
    main()
