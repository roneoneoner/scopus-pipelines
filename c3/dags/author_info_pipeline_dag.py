"""
dags/author_info_pipeline_dag.py
==================================
c3 Author Info Pipeline — Airflow DAG
每日 06:10 自動下載 Scopus Author Retrieval API 資料並解析為多個 CSV。

API: https://api.elsevier.com/content/author/author_id/{author_id}
     回傳單一作者完整資料（coredata / preferred-name / affiliation / classification 等）

流程：
  Step 0  確認時間視窗（06:00~22:00）
  Step 1  建立 author_id 清單（從 3_0 Initial data 合併）
  Step 2  掃描已完成 JSON
  Step 3  計算待下載清單
  Step 4  下載 JSON（斷點續傳、API Key 輪換、時間視窗保護）
  Step 5  整理 JSON 到子資料夾（依前兩碼分層）
  Step 6  JSON → 7 個 CSV（平行解析，增量）
  Step 7  Filter & Rename CSV（欄位精簡與重命名）
  Step 7b Affiliation Current 深度解析
  Step 8  每日進度報告
"""

from airflow import DAG
from airflow.operators.python import ShortCircuitOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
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
    dag_id="author_info_pipeline",
    default_args=default_args,
    description="每日下載 Scopus Author Retrieval API 資料並解析為多個 CSV",
    schedule_interval="10 6 * * *",
    start_date=datetime(2024, 1, 1, tzinfo=local_tz),
    catchup=False,
    max_active_runs=1,
    tags=["scopus", "author", "daily"],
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

    # ── Step 1: 建立清單 ──────────────────────────────────────────────────────
    step1 = BashOperator(
        task_id="step1_build_author_id_list",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_1_build_list.py",
    )

    # ── Step 2: 掃描已完成 ────────────────────────────────────────────────────
    step2 = BashOperator(
        task_id="step2_scan_done_json",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_2_scan_done.py",
    )

    # ── Step 3: 計算待下載 ────────────────────────────────────────────────────
    step3 = BashOperator(
        task_id="step3_calc_pending",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_3_calc_pending.py",
    )

    # ── Step 4: 下載 JSON ─────────────────────────────────────────────────────
    step4 = BashOperator(
        task_id="step4_download_json",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_4_download.py",
        execution_timeout=timedelta(hours=15, minutes=40),  # 06:10~21:50，留 10 分鐘緩衝
    )

    # ── Step 5: 整理到子資料夾 ────────────────────────────────────────────────
    step5 = BashOperator(
        task_id="step5_split_into_subfolders",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_5_split.py",
    )

    # ── Step 6: JSON → 7 個 CSV（平行） ──────────────────────────────────────
    step6 = BashOperator(
        task_id="step6_json_to_csv",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_6_json2csv_all.py",
    )

    # ── Step 7: Filter & Rename ───────────────────────────────────────────────
    step7 = BashOperator(
        task_id="step7_filter_rename",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_7_1_filter_rename.py",
    )

    # ── Step 7b: Affiliation Current 深度解析 ────────────────────────────────
    step7b = BashOperator(
        task_id="step7b_affiliation_current",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_7_2_affiliation_current.py",
    )

    # ── Step 8: 進度報告 ──────────────────────────────────────────────────────
    step8 = BashOperator(
        task_id="step8_progress_report",
        bash_command="cd /opt/airflow/project_author && python scripts/c3_8_report.py",
    )

    # ── 執行順序 ──────────────────────────────────────────────────────────────
    (
        check_time
        >> step1
        >> step2
        >> step3
        >> step4
        >> step5
        >> step6
        >> step7
        >> step7b
        >> step8
    )
