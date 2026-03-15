"""
scripts/c3_7_1_filter_rename.py
================================
對 3_6 輸出的 CSV 進行欄位篩選與重命名，輸出至 3_7_1。

處理的 CSV：
  affiliation-current.csv   → 選 5 欄，重命名
  affiliation-history.csv   → 選 5 欄，重命名
  classificationgroup.csv   → 重命名 @frequency/$，並產生 top25 版本
  coredata.csv              → 選 4 欄，重命名
  preferred-name.csv        → 選 3 欄，重命名
  publication-range.csv     → 選 3 欄，重命名，整數化

對應原始腳本：c3_7_1_author_id_info_json2csv_filter_rename.py
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    DIR_CSV, DIR_FILTER,
    FILE_CSV_AFF_CURRENT, FILE_CSV_AFF_HISTORY,
    FILE_CSV_CLASSIFICATION, FILE_CSV_COREDATA,
    FILE_CSV_PREFERRED_NAME, FILE_CSV_PUB_RANGE,
    FILE_FILTER_AFF_CURRENT, FILE_FILTER_AFF_HISTORY,
    FILE_FILTER_CLASSIFICATION, FILE_FILTER_COREDATA,
    FILE_FILTER_PREFERRED_NAME, FILE_FILTER_PUB_RANGE,
    FILE_FILTER_CLASS_TOP25,
)


def read_if_exists(path: str, **kwargs) -> pd.DataFrame:
    if not os.path.exists(path):
        print(f"[SKIP] 來源不存在：{path}")
        return pd.DataFrame()
    return pd.read_csv(path, **kwargs)


# ── 1. affiliation-current ────────────────────────────────────────────────────
def process_affiliation_current():
    df = read_if_exists(FILE_CSV_AFF_CURRENT)
    if df.empty:
        return
    cols = ["author_id", "@affiliation-id", "ip-doc.afdispname",
            "ip-doc.address.city", "ip-doc.address.country"]
    rename = {
        "@affiliation-id":       "affiliation_id",
        "ip-doc.afdispname":     "ip_doc_afdispname",
        "ip-doc.address.city":   "ip_doc_address_city",
        "ip-doc.address.country":"ip_doc_address_country",
    }
    avail = [c for c in cols if c in df.columns]
    out = df[avail].rename(columns=rename)
    out.to_csv(FILE_FILTER_AFF_CURRENT, index=False, encoding="utf-8-sig")
    print(f"[OK] affiliation-current filter → {out.shape}")


# ── 2. affiliation-history ────────────────────────────────────────────────────
def process_affiliation_history():
    df = read_if_exists(FILE_CSV_AFF_HISTORY)
    if df.empty:
        return
    cols = ["author_id", "@affiliation-id", "ip-doc.afdispname",
            "ip-doc.address.city", "ip-doc.address.country"]
    rename = {
        "@affiliation-id":       "affiliation_id",
        "ip-doc.afdispname":     "ip_doc_afdispname",
        "ip-doc.address.city":   "ip_doc_address_city",
        "ip-doc.address.country":"ip_doc_address_country",
    }
    avail = [c for c in cols if c in df.columns]
    out = df[avail].rename(columns=rename)
    out.to_csv(FILE_FILTER_AFF_HISTORY, index=False, encoding="utf-8-sig")
    print(f"[OK] affiliation-history filter → {out.shape}")


# ── 3. classificationgroup + top25 ───────────────────────────────────────────
def process_classificationgroup():
    df = read_if_exists(FILE_CSV_CLASSIFICATION)
    if df.empty:
        return
    df = df.rename(columns={"@frequency": "frequency", "$": "ASJC_Code"})
    df.to_csv(FILE_FILTER_CLASSIFICATION, index=False, encoding="utf-8-sig")
    print(f"[OK] classificationgroup filter → {df.shape}")

    # top 25%（每位作者，按 frequency 降序，取前 25%，至少 1 筆）
    def get_top25(group):
        n = max(1, int(len(group) * 0.25))
        return group.sort_values("frequency", ascending=False).head(n)

    result = (
        df.groupby("author_id", group_keys=False)
        .apply(get_top25)
        .sort_values(["author_id", "frequency"], ascending=[True, False])
        .reset_index(drop=True)
    )
    result.to_csv(FILE_FILTER_CLASS_TOP25, index=False, encoding="utf-8-sig")
    print(f"[OK] classificationgroup_top25 → {result.shape}")


# ── 4. coredata ───────────────────────────────────────────────────────────────
def process_coredata():
    df = read_if_exists(FILE_CSV_COREDATA)
    if df.empty:
        return
    cols = ["author_id", "document-count", "cited-by-count", "citation-count"]
    avail = [c for c in cols if c in df.columns]
    out = df[avail].rename(columns={
        "document-count": "document_count",
        "cited-by-count": "cited_by_count",
        "citation-count": "citation_count",
    })
    out.to_csv(FILE_FILTER_COREDATA, index=False, encoding="utf-8-sig")
    print(f"[OK] coredata filter → {out.shape}")


# ── 5. preferred-name ─────────────────────────────────────────────────────────
def process_preferred_name():
    df = read_if_exists(FILE_CSV_PREFERRED_NAME)
    if df.empty:
        return
    cols = ["author_id", "surname", "given-name"]
    avail = [c for c in cols if c in df.columns]
    out = df[avail].rename(columns={"given-name": "given_name"})
    out.to_csv(FILE_FILTER_PREFERRED_NAME, index=False, encoding="utf-8-sig")
    print(f"[OK] preferred-name filter → {out.shape}")


# ── 6. publication-range ──────────────────────────────────────────────────────
def process_publication_range():
    df = read_if_exists(FILE_CSV_PUB_RANGE, usecols=lambda c: c in ["author_id", "@start", "@end"])
    if df.empty:
        return
    df = df.rename(columns={"@start": "start", "@end": "end"})
    for col in ["start", "end"]:
        if col in df.columns:
            df[col] = (
                pd.to_numeric(df[col], errors="coerce")
                .replace([np.inf, -np.inf], np.nan)
                .fillna(0)
                .astype(int)
            )
    df.to_csv(FILE_FILTER_PUB_RANGE, index=False, encoding="utf-8-sig")
    print(f"[OK] publication-range filter → {df.shape}")


# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(DIR_FILTER, exist_ok=True)
    print("[INFO] 開始 Filter & Rename 處理...")

    process_affiliation_current()
    process_affiliation_history()
    process_classificationgroup()
    process_coredata()
    process_preferred_name()
    process_publication_range()

    print("[DONE] Filter & Rename 完成。")


if __name__ == "__main__":
    main()
