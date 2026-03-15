"""
scripts/run_manual.py
======================
手動執行工具（不透過 Airflow）。

用法：
  python scripts/run_manual.py              # 全部 step
  python scripts/run_manual.py --step 4    # 只執行 Step 4
  python scripts/run_manual.py --step 6 7  # Step 6 和 7
  python scripts/run_manual.py --list      # 列出所有 step
"""

import argparse
import subprocess
import sys
import os
from datetime import datetime

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)

STEPS = {
    1:  ("Step 1  — 建立 author_id 清單",         "c3_1_build_list.py"),
    2:  ("Step 2  — 掃描已完成 JSON",             "c3_2_scan_done.py"),
    3:  ("Step 3  — 計算待下載清單",              "c3_3_calc_pending.py"),
    4:  ("Step 4  — 下載 JSON（Author API）",     "c3_4_download.py"),
    5:  ("Step 5  — 整理 JSON 到子資料夾",        "c3_5_split.py"),
    6:  ("Step 6  — JSON → 7 個 CSV（平行）",     "c3_6_json2csv_all.py"),
    7:  ("Step 7  — Filter & Rename CSV",         "c3_7_1_filter_rename.py"),
    71: ("Step 7b — Affiliation Current 深度解析", "c3_7_2_affiliation_current.py"),
    8:  ("Step 8  — 每日進度報告",                "c3_8_report.py"),
}


def run_step(step_num: int) -> bool:
    name, script = STEPS[step_num]
    script_path = os.path.join(SCRIPTS_DIR, script)
    print(f"\n{'='*60}")
    print(f"  [{datetime.now().strftime('%H:%M:%S')}] {name}")
    print(f"{'='*60}")
    result = subprocess.run(
        [sys.executable, script_path],
        cwd=PROJECT_ROOT,
        env={**os.environ, "SCOPUS_AUTHOR_PROJECT_ROOT": PROJECT_ROOT},
    )
    ok = result.returncode == 0
    print(f"  {'✅' if ok else '❌'} Step {step_num} {'完成' if ok else '失敗'}")
    return ok


def main():
    parser = argparse.ArgumentParser(description="Author Info Pipeline 手動執行工具")
    parser.add_argument("--step", nargs="+", type=int, choices=STEPS.keys(),
                        help="指定 step（可多個），例如 --step 4 5 6")
    parser.add_argument("--list", action="store_true", help="列出所有 step")
    args = parser.parse_args()

    if args.list:
        print("\n可用 Step：")
        for num, (name, _) in STEPS.items():
            print(f"  {num:2d}. {name}")
        return

    steps_to_run = sorted(args.step) if args.step else sorted(STEPS.keys())
    print(f"執行 Step：{steps_to_run}")

    start = datetime.now()
    for step_num in steps_to_run:
        if not run_step(step_num):
            print(f"\n[ABORT] Step {step_num} 失敗，中止。")
            break

    elapsed = (datetime.now() - start).seconds
    print(f"\n總耗時：{elapsed} 秒")


if __name__ == "__main__":
    main()
