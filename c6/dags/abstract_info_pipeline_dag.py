"""
dags/abstract_info_pipeline_dag.py
=====================================
c6 Abstract Info Pipeline — Airflow DAG
每日 06:10 自動下載 Scopus Abstract Retrieval API 資料，
解析為 6 張關聯表（papers / authors / affiliations / keywords /
subject_areas / index_terms）。

API: https://api.elsevier.com/content/abstract/scopus_id/{scopus_id}

流程：
  Step 0  確認時間視窗（06:00~22:00）
  Step 1  建立 scopus_id 清單（從 6_0 來源合併）
  Step 2  掃描已完成 JSON
  Step 3  計算待下載清單
  Step 4  下載 JSON（斷點續傳、API Key 輪換、時間視窗保護）
  Step 5  整理 JSON 到子資料夾（batch_xx / 前三碼 / part_x）
  Step 6a 解析 JSON → batch CSV（每 batch 獨立，支援中斷續跑）
  Step 6b 合併所有 batch CSV → 6 個最終大檔
  Step 7  每日進度報告
"""

from airflow import DAG
from airflow.operators.python import ShortCircuitOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import pendulum

local_tz = pendulum.timezone("Asia/Taipei")

default_args = {
    "owner": "scopus_team",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="abstract_info_pipeline",
    default_args=default_args,
    description="每日下載 Scopus Abstract API 資料並解析為 6 張關聯表",
    schedule_interval="10 6 * * *",
    start_date=datetime(2024, 1, 1, tzinfo=local_tz),
    catchup=False,
    max_active_runs=1,
    tags=["scopus", "abstract", "daily"],
) as dag:

    # ── Step 0: 時間視窗確認 ──────────────────────────────────────────────────
    def check_time_window(**context):
        import pendulum
        now = pendulum.now("Asia/Taipei")
        if 6 <= now.hour < 22:
            print(f"[OK] {now.strftime('%H:%M')} 在允許時段，繼續執行。")
            return True
        print(f"[SKIP] {now.strftime('%H:%M')} 不在允許時段（06:00~22:00），跳過。")
        return False

    check_time = ShortCircuitOperator(
        task_id="check_time_window",
        python_callable=check_time_window,
        provide_context=True,
    )

    step1 = BashOperator(
        task_id="step1_build_scopus_id_list",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_1_build_list.py",
    )

    step2 = BashOperator(
        task_id="step2_scan_done_json",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_2_scan_done.py",
    )

    step3 = BashOperator(
        task_id="step3_calc_pending",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_3_calc_pending.py",
    )

    step4 = BashOperator(
        task_id="step4_download_json",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_4_download.py",
        execution_timeout=timedelta(hours=15, minutes=40),
    )

    step5 = BashOperator(
        task_id="step5_split_into_subfolders",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_5_split.py",
    )

    step6a = BashOperator(
        task_id="step6a_parse_json_to_batch_csv",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_6_parse_batches.py",
    )

    step6b = BashOperator(
        task_id="step6b_merge_batch_csv",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_6_merge_final.py",
    )

    step7 = BashOperator(
        task_id="step7_progress_report",
        bash_command="cd /opt/airflow/project_abstract && python scripts/c6_7_report.py",
    )

    (
        check_time
        >> step1
        >> step2
        >> step3
        >> step4
        >> step5
        >> step6a
        >> step6b
        >> step7
    )
