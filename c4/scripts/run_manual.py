"""
scripts/run_manual.py
=====================
手動執行腳本（不透過 Airflow，直接在本機或容器內執行）。
適用場景：
  - 測試單一步驟
  - 補跑特定 step
  - 在 Airflow 外直接執行完整流程

用法：
  python scripts/run_manual.py                  # 執行全部 step
  python scripts/run_manual.py --step 4         # 只執行 Step 4 下載
  python scripts/run_manual.py --step 1 2 3     # 執行 Step 1, 2, 3
  python scripts/run_manual.py --list           # 列出所有 step
"""

import argparse
import subprocess
import sys
import os
from datetime import datetime

# 確保 scripts 目錄下可找到 config
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "config"))

STEPS = {
    1: ("Step 1 — 建立 author_id 清單",   "c4_1_build_list.py"),
    2: ("Step 2 — 掃描已完成 JSON",        "c4_2_scan_done.py"),
    3: ("Step 3 — 計算待下載清單",         "c4_3_calc_pending.py"),
    4: ("Step 4 — 下載 JSON（核心）",      "c4_4_download.py"),
    5: ("Step 5 — 整理 JSON 到子資料夾",   "c4_5_split.py"),
    6: ("Step 6 — JSON 轉 CSV",            "c4_6_json2csv.py"),
    7: ("Step 7 — 每日進度報告",           "c4_7_report.py"),
}


def run_step(step_num: int) -> bool:
    name, script = STEPS[step_num]
    script_path = os.path.join(SCRIPTS_DIR, script)
    print(f"\n{'='*60}")
    print(f"  [{datetime.now().strftime('%H:%M:%S')}] 執行 {name}")
    print(f"{'='*60}")

    result = subprocess.run(
        [sys.executable, script_path],
        cwd=PROJECT_ROOT,
        env={**os.environ, "SCOPUS_PROJECT_ROOT": PROJECT_ROOT},
    )

    if result.returncode == 0:
        print(f"  ✅ Step {step_num} 完成")
        return True
    else:
        print(f"  ❌ Step {step_num} 失敗（exit code {result.returncode}）")
        return False


def main():
    parser = argparse.ArgumentParser(description="Scopus Pipeline 手動執行工具")
    parser.add_argument("--step", nargs="+", type=int, choices=STEPS.keys(),
                        help="指定要執行的 step（可多個）")
    parser.add_argument("--list", action="store_true", help="列出所有 step")
    args = parser.parse_args()

    if args.list:
        print("\n可用的 Step：")
        for num, (name, script) in STEPS.items():
            print(f"  {num}. {name}  ({script})")
        return

    steps_to_run = sorted(args.step) if args.step else list(STEPS.keys())
    print(f"\n將執行 Step：{steps_to_run}")

    start = datetime.now()
    failed = []

    for step_num in steps_to_run:
        ok = run_step(step_num)
        if not ok:
            failed.append(step_num)
            print(f"\n[ABORT] Step {step_num} 失敗，中止後續步驟。")
            break

    elapsed = (datetime.now() - start).seconds
    print(f"\n{'='*60}")
    print(f"  執行完成｜耗時 {elapsed} 秒")
    if failed:
        print(f"  失敗 Step：{failed}")
    else:
        print(f"  全部成功 ✅")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
