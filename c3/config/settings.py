# =============================================================================
# config/settings.py
# c3 Author Info Pipeline 設定檔
# API: Elsevier Author Retrieval API
# URL: https://api.elsevier.com/content/author/author_id/{author_id}
# =============================================================================

import os

# ── 專案根目錄 ────────────────────────────────────────────────────────────────
PROJECT_ROOT = os.environ.get("SCOPUS_AUTHOR_PROJECT_ROOT", "/opt/airflow/project_author")

# ── 資料夾路徑 ────────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

DIR_INITIAL  = os.path.join(DATA_DIR, "3_0_author_id_info_Initial_data")
DIR_LIST     = os.path.join(DATA_DIR, "3_1_author_id_info_list")
DIR_DONE     = os.path.join(DATA_DIR, "3_2_author_id_info_done")
DIR_PENDING  = os.path.join(DATA_DIR, "3_3_author_id_info_pending")
DIR_DOWNLOAD = os.path.join(DATA_DIR, "3_4_author_id_info_download")
DIR_SPLIT    = os.path.join(DATA_DIR, "3_5_author_id_info_download_split")
DIR_CSV      = os.path.join(DATA_DIR, "3_6_author_id_info_json2csv")
DIR_FILTER   = os.path.join(DATA_DIR, "3_7_1_author_id_info_json2csv_filter_rename")
DIR_AFF_CUR  = os.path.join(DATA_DIR, "3_7_2_author_id_info_affiliation_current")
DIR_REPORT   = os.path.join(DATA_DIR, "3_8_report")

# ── 檔案路徑 ──────────────────────────────────────────────────────────────────
FILE_LIST     = os.path.join(DIR_LIST,    "3_1_author_id_info_list.csv")
FILE_DONE     = os.path.join(DIR_DONE,    "3_2_author_id_info_done.csv")
FILE_PENDING  = os.path.join(DIR_PENDING, "3_3_author_id_info_pending.csv")
FILE_API_KEYS = os.path.join(PROJECT_ROOT, "config", "api_key.csv")

# 3_6 JSON → CSV 輸出（7 個 CSV）
FILE_CSV_COREDATA          = os.path.join(DIR_CSV, "coredata.csv")
FILE_CSV_DATE_CREATED      = os.path.join(DIR_CSV, "date-created.csv")
FILE_CSV_PREFERRED_NAME    = os.path.join(DIR_CSV, "preferred-name.csv")
FILE_CSV_CLASSIFICATION    = os.path.join(DIR_CSV, "classificationgroup.csv")
FILE_CSV_PUB_RANGE         = os.path.join(DIR_CSV, "publication-range.csv")
FILE_CSV_AFF_CURRENT       = os.path.join(DIR_CSV, "affiliation-current.csv")
FILE_CSV_AFF_HISTORY       = os.path.join(DIR_CSV, "affiliation-history.csv")

# 3_7_1 filter & rename 輸出
FILE_FILTER_AFF_CURRENT    = os.path.join(DIR_FILTER, "affiliation-current.csv")
FILE_FILTER_AFF_HISTORY    = os.path.join(DIR_FILTER, "affiliation-history.csv")
FILE_FILTER_CLASSIFICATION = os.path.join(DIR_FILTER, "classificationgroup.csv")
FILE_FILTER_COREDATA       = os.path.join(DIR_FILTER, "coredata.csv")
FILE_FILTER_PREFERRED_NAME = os.path.join(DIR_FILTER, "preferred-name.csv")
FILE_FILTER_PUB_RANGE      = os.path.join(DIR_FILTER, "publication-range.csv")
FILE_FILTER_CLASS_TOP25    = os.path.join(DIR_FILTER, "classificationgroup_top25.csv")

# 3_7_2 affiliation current 輸出
FILE_AFF_EXTRACTED         = os.path.join(DIR_AFF_CUR, "extracted_affiliation_info.csv")

# ── 時間視窗（台灣時間）────────────────────────────────────────────────────────
DOWNLOAD_START_HOUR = 6
DOWNLOAD_END_HOUR   = 22
SAFE_STOP_MINUTES   = 10

# ── API 設定 ──────────────────────────────────────────────────────────────────
# Author Retrieval API — 單筆查詢，無分頁
API_BASE_URL      = "https://api.elsevier.com/content/author/author_id"
API_REQUEST_DELAY = 0.5   # 每次請求間隔秒數（原始腳本為 0.5s）
API_MAX_RETRY     = 3
API_RETRY_DELAY   = 5

# ── 平行設定 ──────────────────────────────────────────────────────────────────
DOWNLOAD_WORKERS  = 4     # 下載執行緒數
PARSE_WORKERS     = 0     # 0 = 使用所有 CPU 核心（multiprocessing）

# ── Author ID 過濾條件 ────────────────────────────────────────────────────────
AUTHOR_ID_MIN_LEN = 8     # author_id 最短位數（過短視為無效）
