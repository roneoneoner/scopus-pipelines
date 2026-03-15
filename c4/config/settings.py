# =============================================================================
# config/settings.py
# 專案設定檔 — 所有路徑、API、時間參數集中管理
# =============================================================================

import os

# ── 專案根目錄（自動偵測，兼容 Docker 和本地執行）───────────────────────────
# 1. 優先使用環境變數 SCOPUS_PROJECT_ROOT（主要用於 Docker 環境）。
# 2. 若環境變數不存在，則以本檔案 (settings.py) 所在的 config 資料夾的上一層目錄
#    作為專案根目錄（主要用於本地直接執行）。
PROJECT_ROOT = os.environ.get(
    "SCOPUS_PROJECT_ROOT",
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)


# ── 資料夾路徑 ────────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

DIR_LIST    = os.path.join(DATA_DIR, "4_1_author_id_info_get_scopusId_list")
DIR_DONE    = os.path.join(DATA_DIR, "4_2_author_id_info_get_scopusId_done")
DIR_PENDING = os.path.join(DATA_DIR, "4_3_author_id_info_get_scopusId_pending")
DIR_DOWNLOAD= os.path.join(DATA_DIR, "4_4_author_id_info_get_scopusId_download")
DIR_SPLIT   = os.path.join(DATA_DIR, "4_5_author_id_info_get_scopusId_download_split")
DIR_CSV     = os.path.join(DATA_DIR, "4_6_author_id_info_get_scopusId_json2csv")
DIR_REPORT  = os.path.join(DATA_DIR, "4_7_report")

# ── 檔案路徑 ──────────────────────────────────────────────────────────────────
FILE_INPUT_LIST   = os.path.join(PROJECT_ROOT, "input", "publication-range.csv")
FILE_LIST         = os.path.join(DIR_LIST,    "4_1_author_id_info_get_scopusId_list.csv")
FILE_DONE         = os.path.join(DIR_DONE,    "4_2_author_id_info_get_scopusId_done.csv")
FILE_PENDING      = os.path.join(DIR_PENDING, "4_3_author_id_info_get_scopusId_pending.csv")
FILE_API_KEYS     = os.path.join(PROJECT_ROOT, "config", "api_key.csv")

# 輸出 CSV
FILE_CSV_FULL       = os.path.join(DIR_CSV, "scopus_id_citedby_h_index.csv")
FILE_CSV_SCOPUS_ID  = os.path.join(DIR_CSV, "scopus_id.csv")
FILE_CSV_AUID_SID   = os.path.join(DIR_CSV, "Authorid_Scopusid.csv")
FILE_CSV_HINDEX     = os.path.join(DIR_CSV, "Authorid_Hindex.csv")

# ── 時間視窗（台灣時間）────────────────────────────────────────────────────────
DOWNLOAD_START_HOUR = 22   # 22:00 開始
DOWNLOAD_END_HOUR   = 6    # 06:00 停止（斷網）
SAFE_STOP_MINUTES   = 10   # 提前 10 分鐘停止，留緩衝

# ── API 設定 ──────────────────────────────────────────────────────────────────
API_REQUEST_DELAY   = 1.0  # 每次請求間隔秒數
API_PAGE_SIZE       = 200  # 每頁筆數（Scopus 最大 200）
API_MAX_RETRY       = 3    # 單筆失敗最多重試次數
API_RETRY_DELAY     = 5    # 重試等待秒數

# ── 平行下載設定 ──────────────────────────────────────────────────────────────
# i7-12700 有 12 核心，建議 4~6 個 worker（避免 API Rate Limit）
DOWNLOAD_WORKERS    = 4

# ── Scopus API 欄位 ───────────────────────────────────────────────────────────
SCOPUS_FIELDS = "dc:identifier,citedby-count,document-count"
SCOPUS_BASE_URL = "https://api.elsevier.com/content/search/scopus"