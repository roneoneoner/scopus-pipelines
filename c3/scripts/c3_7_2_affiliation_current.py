"""
scripts/c3_7_2_affiliation_current.py
=======================================
對 affiliation-current.csv 進行深度解析：
- parent 為空時以 affiliation_id 填補
- ip_doc_parent_preferred_name 為空時以 ip_doc_sort_name 填補
- 產生清理後的 extracted_affiliation_info.csv

對應原始腳本：c3_7_2_author_id_info_affiliation-current.py
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_CSV_AFF_CURRENT,
    DIR_AFF_CUR, FILE_AFF_EXTRACTED,
)

RENAME_MAP = {
    "@affiliation-id":                "affiliation_id",
    "@parent":                        "parent",
    "ip-doc.parent-preferred-name.$": "ip_doc_parent_preferred_name",
    "ip-doc.sort-name":               "ip_doc_sort_name",
    "ip-doc.afdispname":              "ip_doc_afdispname",
    "ip-doc.address.city":            "ip_doc_address_city",
    "ip-doc.address.country":         "ip_doc_address_country",
}

COLUMNS_TO_EXTRACT = [
    "author_id",
    "@parent",
    "@affiliation-id",
    "ip-doc.parent-preferred-name.$",
    "ip-doc.sort-name",
    "ip-doc.afdispname",
    "ip-doc.address.city",
    "ip-doc.address.country",
]


def main():
    os.makedirs(DIR_AFF_CUR, exist_ok=True)

    if not os.path.exists(FILE_CSV_AFF_CURRENT):
        print(f"[SKIP] 來源不存在：{FILE_CSV_AFF_CURRENT}")
        return

    df = pd.read_csv(FILE_CSV_AFF_CURRENT, low_memory=False)
    print(f"[INFO] 讀取 affiliation-current.csv：{len(df)} 筆")

    # 清理為整數（parent 和 affiliation_id）
    for col in ["@parent", "@affiliation-id"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # parent 為空時填 affiliation_id
    if "@parent" in df.columns and "@affiliation-id" in df.columns:
        df["@parent"] = df["@parent"].fillna(df["@affiliation-id"])

    # 選取欄位
    avail = [c for c in COLUMNS_TO_EXTRACT if c in df.columns]
    extracted = df[avail].rename(columns=RENAME_MAP).copy()

    # 確保整數型別
    for col in ["parent", "affiliation_id"]:
        if col in extracted.columns:
            extracted[col] = extracted[col].astype("Int64")

    # ip_doc_parent_preferred_name 為空時複製 ip_doc_sort_name
    if "ip_doc_parent_preferred_name" in extracted.columns and "ip_doc_sort_name" in extracted.columns:
        extracted["ip_doc_parent_preferred_name"] = extracted["ip_doc_parent_preferred_name"].fillna(
            extracted["ip_doc_sort_name"]
        )

    extracted.to_csv(FILE_AFF_EXTRACTED, index=False, encoding="utf-8-sig")
    print(f"[OK] extracted_affiliation_info.csv → {extracted.shape}，儲存至 {FILE_AFF_EXTRACTED}")


if __name__ == "__main__":
    main()
