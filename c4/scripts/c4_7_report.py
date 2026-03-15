"""
c4_7_report.py
==============
產生每日進度報告，輸出至 console 及 CSV。
Airflow 可透過 log 查看進度。
"""

import os
import sys
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_LIST, FILE_DONE, FILE_CSV_FULL, FILE_CSV_HINDEX,
    DIR_REPORT,
)


def main():
    os.makedirs(DIR_REPORT, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.now().strftime("%Y-%m-%d")

    lines = []
    lines.append("=" * 60)
    lines.append(f"  Scopus Pipeline 每日進度報告 — {now}")
    lines.append("=" * 60)

    # 總量
    total = 0
    if os.path.exists(FILE_LIST):
        try:
            df_list = pd.read_csv(FILE_LIST, dtype={"author_id": str})
            total = len(df_list)
        except pd.errors.EmptyDataError:
            # 如果主列表也為空，總數為 0
            total = 0
    lines.append(f"  全部 author_id 總量 : {total:,}")

    # 已完成
    done = 0
    if os.path.exists(FILE_DONE):
        try:
            # 增加錯誤處理，防止檔案存在但為空
            df_done = pd.read_csv(FILE_DONE, dtype={"author_id": str})
            if not df_done.empty:
                done = len(df_done)
        except pd.errors.EmptyDataError:
            # 檔案為空，已完成數量視為 0
            pass

    pending = total - done
    pct = (done / total * 100) if total > 0 else 0

    lines.append(f"  已下載              : {done:,}")
    lines.append(f"  待下載              : {pending:,}")
    lines.append(f"  完成率              : {pct:.2f}%")

    # CSV 統計 (同樣增加對空檔案的處理)
    if os.path.exists(FILE_CSV_FULL):
        try:
            df_full = pd.read_csv(FILE_CSV_FULL, dtype={"author_id": str})
            unique_authors = df_full["author_id"].nunique()
            total_papers = len(df_full)
            lines.append(f"  已解析作者數        : {unique_authors:,}")
            lines.append(f"  論文總筆數          : {total_papers:,}")
        except pd.errors.EmptyDataError:
            pass # 檔案為空則不顯示

    if os.path.exists(FILE_CSV_HINDEX):
        try:
            df_h = pd.read_csv(FILE_CSV_HINDEX, dtype={"author_id": str})
            if not df_h.empty:
                lines.append(f"  H-index >= 1 作者數 : {len(df_h):,}")
                lines.append(f"  最高 H-index        : {df_h['h_index'].max()}")
        except pd.errors.EmptyDataError:
            pass # 檔案為空則不顯示

    lines.append("=" * 60)

    report_text = "\n".join(lines)
    print(report_text)

    # 儲存報告
    report_file = os.path.join(DIR_REPORT, f"report_{today}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_text + "\n")

    # 追加到彙總 CSV
    summary_csv = os.path.join(DIR_REPORT, "daily_summary.csv")
    row = {
        "date": today,
        "timestamp": now,
        "total": total,
        "done": done,
        "pending": pending,
        "pct": round(pct, 4),
    }
    df_row = pd.DataFrame([row])
    if os.path.exists(summary_csv):
        df_row.to_csv(summary_csv, mode="a", header=False, index=False, encoding="utf-8")
    else:
        df_row.to_csv(summary_csv, index=False, encoding="utf-8")

    print(f"[OK] 報告已儲存至：{report_file}")


if __name__ == "__main__":
    main()