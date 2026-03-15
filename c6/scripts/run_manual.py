"""
scripts/run_manual.py
======================
手動執行工具（不透過 Airflow）。

用法：
  python scripts/run_manual.py              # 全部 step
  python scripts/run_manual.py --step 4    # 只執行 Step 4
  python scripts/run_manual.py --step 6a 6b # Step 6a 和 6b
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
    "0":  ("Step 0  — 準備來源 scopus_id（一次性）",         "c6_0_prepare_source.py"),
    "1":  ("Step 1  — 建立 scopus_id 清單",                  "c6_1_build_list.py"),
    "2":  ("Step 2  — 掃描已完成 JSON",                      "c6_2_scan_done.py"),
    "3":  ("Step 3  — 計算待下載清單",                       "c6_3_calc_pending.py"),
    "4":  ("Step 4  — 下載 JSON（Abstract API）",            "c6_4_download.py"),
    "5":  ("Step 5  — 整理 JSON 到子資料夾",                 "c6_5_split.py"),
    "6a": ("Step 6a — 解析 JSON → batch CSV",               "c6_6_parse_batches.py"),
    "6b": ("Step 6b — 合併 batch CSV → 6 個最終大檔",       "c6_6_merge_final.py"),
    "7":  ("Step 7  — 每日進度報告",                         "c6_7_report.py"),
}

# 每日自動執行的 step 順序（不含 Step 0）
DAILY_STEPS = ["1", "2", "3", "4", "5", "6a", "6b", "7"]


def run_step(key: str) -> bool:
    name, script = STEPS[key]
    script_path = os.path.join(SCRIPTS_DIR, script)
    print(f"\n{'='*60}")
    print(f"  [{datetime.now().strftime('%H:%M:%S')}] {name}")
    print(f"{'='*60}")
    result = subprocess.run(
        [sys.executable, script_path],
        cwd=PROJECT_ROOT,
        env={**os.environ, "SCOPUS_ABSTRACT_PROJECT_ROOT": PROJECT_ROOT},
    )
    ok = result.returncode == 0
    print(f"  {'✅' if ok else '❌'} Step {key} {'完成' if ok else '失敗'}")
    return ok


def main():
    parser = argparse.ArgumentParser(description="Abstract Info Pipeline 手動執行工具")
    parser.add_argument("--step", nargs="+", choices=STEPS.keys(),
                        help="指定 step，例如 --step 4 5 6a 6b")
    parser.add_argument("--list", action="store_true", help="列出所有 step")
    args = parser.parse_args()

    if args.list:
        print("\n可用 Step：")
        for key, (name, _) in STEPS.items():
            tag = "（每日）" if key in DAILY_STEPS else "（一次性）"
            print(f"  {key:>3}. {name} {tag}")
        return

    steps_to_run = args.step if args.step else DAILY_STEPS
    print(f"執行 Step：{steps_to_run}")

    start = datetime.now()
    for key in steps_to_run:
        if not run_step(key):
            print(f"\n[ABORT] Step {key} 失敗，中止。")
            break

    elapsed = (datetime.now() - start).seconds
    print(f"\n總耗時：{elapsed} 秒")


if __name__ == "__main__":
    main()
