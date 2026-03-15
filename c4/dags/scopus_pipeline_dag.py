"""
Scopus Author ID Pipeline DAG
=============================
每日自動執行 Scopus 論文資料下載與解析流程
運作時段: 06:00 ~ 22:00（避開斷網時段 22:00~隔天06:00）
每次執行會從上次中斷處繼續（斷點續傳）
"""

from airflow import DAG
from airflow.operators.python import ShortCircuitOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import pendulum

# 使用台灣時區
local_tz = pendulum.timezone("Asia/Taipei")

# ── 預設參數 ──────────────────────────────────────────────────────────────────
default_args = {
    "owner": "scopus_team",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1, # 每日任務，若失敗，隔天重跑即可
    "retry_delay": timedelta(minutes=30),
    # 執行總時長擴大到整個允許時段 (16 小時)
    "execution_timeout": timedelta(hours=15, minutes=50), # 06:10~22:00
}

# ── DAG 定義 ──────────────────────────────────────────────────────────────────
with DAG(
    dag_id="scopus_author_pipeline",
    default_args=default_args,
    description="每日下載 Scopus 作者論文資料並轉換為 CSV",
    # 每天 06:10 台灣時間啟動，正好是允許時段的開始
    schedule_interval="10 6 * * *",
    start_date=datetime(2024, 1, 1, tzinfo=local_tz),
    catchup=False,
    max_active_runs=1,
    tags=["scopus", "research", "daily"],
) as dag:

    # ── Step 0: 檢查是否在允許時段 ───────────────────────────────────────────
    def check_time_window(**context):
        """確認目前時間在允許下載的時段內（06:00~22:00 台灣時間）"""
        import pendulum
        now = pendulum.now("Asia/Taipei")
        hour = now.hour
        # 新的允許時段：早上 6 點到晚上 10 點前 (22:00)
        if 6 <= hour < 22:
            print(f"[OK] 目前時間 {now.strftime('%H:%M')}，在允許時段內，繼續執行。")
            return True
        else:
            print(f"[SKIP] 目前時間 {now.strftime('%H:%M')}，不在允許時段（06:00~22:00），跳過。")
            return False

    check_time = ShortCircuitOperator(
        task_id="check_time_window",
        python_callable=check_time_window,
    )

    # ── Step 1: 建立 Author ID 清單 ──────────────────────────────────────────
    step1_build_list = BashOperator(
        task_id="step1_build_author_id_list",
        bash_command="python /opt/airflow/project/scripts/c4_1_build_list.py",
    )

    # ── Step 2: 掃描已完成的 JSON ────────────────────────────────────────────
    step2_scan_done = BashOperator(
        task_id="step2_scan_done_json",
        bash_command="python /opt/airflow/project/scripts/c4_2_scan_done.py",
    )

    # ── Step 3: 計算待下載清單 ───────────────────────────────────────────────
    step3_calc_pending = BashOperator(
        task_id="step3_calc_pending",
        bash_command="python /opt/airflow/project/scripts/c4_3_calc_pending.py",
    )

    # ── Step 4: 下載 JSON（斷點續傳，自動換 API Key，時間到自動停止）────────
    step4_download = BashOperator(
        task_id="step4_download_json",
        bash_command="python /opt/airflow/project/scripts/c4_4_download.py",
        # 將下載任務的超時時間也大幅延長
        execution_timeout=timedelta(hours=15, minutes=40),
    )

    # ── Step 5: 整理 JSON 到子資料夾 ─────────────────────────────────────────
    step5_split = BashOperator(
        task_id="step5_split_into_subfolders",
        bash_command="python /opt/airflow/project/scripts/c4_5_split.py",
    )

    # ── Step 6: 轉換 JSON → CSV ───────────────────────────────────────────────
    step6_json2csv = BashOperator(
        task_id="step6_json_to_csv",
        bash_command="python /opt/airflow/project/scripts/c4_6_json2csv.py",
    )

    # ── Step 7: 進度報告 ──────────────────────────────────────────────────────
    step7_report = BashOperator(
        task_id="step7_progress_report",
        bash_command="python /opt/airflow/project/scripts/c4_7_report.py",
    )

    # ── 執行順序 ──────────────────────────────────────────────────────────────
    (
        check_time
        >> step1_build_list
        >> step2_scan_done
        >> step3_calc_pending
        >> step4_download
        >> step5_split
        >> step6_json2csv
        >> step7_report
    )