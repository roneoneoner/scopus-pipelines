"""
scripts/c6_7_report.py
=======================
每日進度報告：下載進度 + 6 張最終表筆數統計。
"""

import os
import sys
import pandas as pd
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_LIST, FILE_DONE, DIR_REPORT, DIR_BATCHES,
    FILE_FINAL_PAPERS, FILE_FINAL_AUTHORS, FILE_FINAL_AFFILIATIONS,
    FILE_FINAL_KEYWORDS, FILE_FINAL_SUBJECTS, FILE_FINAL_INDEX,
    TABLE_NAMES,
)


def count_rows(path: str) -> str:
    if not os.path.exists(path):
        return "（尚無）"
    try:
        n = 0
        with open(path, "r", encoding="utf-8-sig") as f:
            for _ in f:
                n += 1
        return f"{max(0, n - 1):,} 筆"  # 扣標頭
    except Exception:
        return "（讀取失敗）"


def count_done_batches() -> str:
    if not os.path.exists(DIR_BATCHES):
        return "0"
    done = sum(1 for d in Path(DIR_BATCHES).glob("batch_*") if (d / ".done").exists())
    total = sum(1 for d in Path(DIR_BATCHES).glob("batch_*"))
    return f"{done}/{total}"


def main():
    os.makedirs(DIR_REPORT, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")

    total, done_cnt, pct = 0, 0, 0.0
    if os.path.exists(FILE_LIST):
        total = sum(1 for _ in open(FILE_LIST, encoding="utf-8")) - 1
    if os.path.exists(FILE_DONE):
        try:
            df_done = pd.read_csv(FILE_DONE, dtype={"scopus_id": str})
            done_cnt = len(df_done)
        except Exception:
            done_cnt = 0
    pct = (done_cnt / total * 100) if total > 0 else 0.0

    final_files = {
        "papers":       FILE_FINAL_PAPERS,
        "authors":      FILE_FINAL_AUTHORS,
        "affiliations": FILE_FINAL_AFFILIATIONS,
        "keywords":     FILE_FINAL_KEYWORDS,
        "subject_areas":FILE_FINAL_SUBJECTS,
        "index_terms":  FILE_FINAL_INDEX,
    }

    lines = [
        "=" * 65,
        f"  Abstract Info Pipeline 每日進度報告 — {now}",
        "=" * 65,
        f"  全部 scopus_id 總量   : {total:,}",
        f"  已下載 JSON           : {done_cnt:,}",
        f"  待下載                : {max(0, total - done_cnt):,}",
        f"  完成率                : {pct:.2f}%",
        f"  已完成 batch 解析     : {count_done_batches()}",
        "",
        "  ── 6_6/final 最終輸出表 ─────────────────────────────────",
    ]
    for name, path in final_files.items():
        lines.append(f"  {name:<20}: {count_rows(path)}")
    lines.append("=" * 65)

    text = "\n".join(lines)
    print(text)

    report_file = os.path.join(DIR_REPORT, f"report_{today}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    summary_csv = os.path.join(DIR_REPORT, "daily_summary.csv")
    row = {"date": today, "timestamp": now, "total": total,
           "done": done_cnt, "pending": max(0, total - done_cnt), "pct": round(pct, 4)}
    df_row = pd.DataFrame([row])
    if os.path.exists(summary_csv):
        df_row.to_csv(summary_csv, mode="a", header=False, index=False)
    else:
        df_row.to_csv(summary_csv, index=False)

    print(f"[OK] 報告已儲存：{report_file}")


if __name__ == "__main__":
    main()
