"""
scripts/c3_8_report.py
=======================
每日進度報告：下載進度 + 各 CSV 筆數統計。
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_LIST, FILE_DONE, DIR_REPORT,
    FILE_CSV_COREDATA, FILE_CSV_PREFERRED_NAME, FILE_CSV_AFF_CURRENT,
    FILE_CSV_AFF_HISTORY, FILE_CSV_CLASSIFICATION, FILE_CSV_PUB_RANGE,
    FILE_FILTER_COREDATA, FILE_AFF_EXTRACTED,
    FILE_FILTER_CLASS_TOP25,
)


def count_rows(path: str) -> str:
    if not os.path.exists(path):
        return "（尚無）"
    try:
        df = pd.read_csv(path, nrows=0)
        with open(path, "r", encoding="utf-8-sig") as f:
            n = sum(1 for _ in f) - 1  # 扣標頭
        return f"{n:,} 筆"
    except Exception:
        return "（讀取失敗）"


def main():
    os.makedirs(DIR_REPORT, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")

    total, done, pending, pct = 0, 0, 0, 0.0
    if os.path.exists(FILE_LIST):
        total = len(pd.read_csv(FILE_LIST))
    if os.path.exists(FILE_DONE):
        done = len(pd.read_csv(FILE_DONE))
    pending = total - done
    pct = (done / total * 100) if total > 0 else 0.0

    lines = [
        "=" * 65,
        f"  Author Info Pipeline 每日進度報告 — {now}",
        "=" * 65,
        f"  全部 author_id 總量  : {total:,}",
        f"  已下載 JSON          : {done:,}",
        f"  待下載               : {pending:,}",
        f"  完成率               : {pct:.2f}%",
        "",
        "  ── 3_6 JSON→CSV 輸出 ────────────────────────────────────",
        f"  coredata             : {count_rows(FILE_CSV_COREDATA)}",
        f"  preferred-name       : {count_rows(FILE_CSV_PREFERRED_NAME)}",
        f"  affiliation-current  : {count_rows(FILE_CSV_AFF_CURRENT)}",
        f"  affiliation-history  : {count_rows(FILE_CSV_AFF_HISTORY)}",
        f"  classificationgroup  : {count_rows(FILE_CSV_CLASSIFICATION)}",
        f"  publication-range    : {count_rows(FILE_CSV_PUB_RANGE)}",
        "",
        "  ── 3_7 Filter & Rename 輸出 ─────────────────────────────",
        f"  coredata（精簡）      : {count_rows(FILE_FILTER_COREDATA)}",
        f"  classif. top25       : {count_rows(FILE_FILTER_CLASS_TOP25)}",
        f"  affil. extracted     : {count_rows(FILE_AFF_EXTRACTED)}",
        "=" * 65,
    ]

    text = "\n".join(lines)
    print(text)

    # 儲存文字報告
    report_file = os.path.join(DIR_REPORT, f"report_{today}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    # 追加彙總 CSV
    summary_csv = os.path.join(DIR_REPORT, "daily_summary.csv")
    row = {"date": today, "timestamp": now, "total": total,
           "done": done, "pending": pending, "pct": round(pct, 4)}
    df_row = pd.DataFrame([row])
    if os.path.exists(summary_csv):
        df_row.to_csv(summary_csv, mode="a", header=False, index=False)
    else:
        df_row.to_csv(summary_csv, index=False)

    print(f"[OK] 報告已儲存：{report_file}")


if __name__ == "__main__":
    main()
