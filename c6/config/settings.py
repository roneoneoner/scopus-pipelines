# =============================================================================
# config/settings.py
# c6 Abstract Info Pipeline 設定檔
# API: Elsevier Abstract Retrieval API
# URL: https://api.elsevier.com/content/abstract/scopus_id/{scopus_id}
# =============================================================================

import os

# ── 專案根目錄 ────────────────────────────────────────────────────────────────
PROJECT_ROOT = os.environ.get("SCOPUS_ABSTRACT_PROJECT_ROOT", "/opt/airflow/project_abstract")

# ── 資料夾路徑 ────────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

DIR_INITIAL  = os.path.join(DATA_DIR, "6_0_scopusid_2_info")          # 來源 scopus_id 清單
DIR_LIST     = os.path.join(DATA_DIR, "6_1_scopusid_2_info_list")
DIR_DONE     = os.path.join(DATA_DIR, "6_2_scopusid_2_info_done")
DIR_PENDING  = os.path.join(DATA_DIR, "6_3_scopusid_2_info_pending")
DIR_DOWNLOAD = os.path.join(DATA_DIR, "6_4_scopusid_2_info_download")
DIR_SPLIT    = os.path.join(DATA_DIR, "6_5_scopusid_2_info_download_split")
DIR_CSV      = os.path.join(DATA_DIR, "6_6_scopusid_2_info_json2csv")
DIR_BATCHES  = os.path.join(DIR_CSV, "batches")   # 各 batch 的 CSV（中間產物）
DIR_FINAL    = os.path.join(DIR_CSV, "final")     # 合併後的最終 CSV
DIR_REPORT   = os.path.join(DATA_DIR, "6_7_report")

# ── 檔案路徑 ──────────────────────────────────────────────────────────────────
FILE_INPUT_SCOPUS_ID = os.path.join(DIR_INITIAL, "scopus_id_unique.csv")
FILE_LIST     = os.path.join(DIR_LIST,    "6_1_scopusid_2_info_list.csv")
FILE_DONE     = os.path.join(DIR_DONE,    "6_2_scopusid_2_info_done.csv")
FILE_PENDING  = os.path.join(DIR_PENDING, "6_3_scopusid_2_info_pending.csv")
FILE_API_KEYS = os.path.join(PROJECT_ROOT, "config", "api_key.csv")
FILE_ERROR_LOG = os.path.join(DIR_CSV, "errors.log")

# 最終合併輸出（6 張表）
FILE_FINAL_PAPERS       = os.path.join(DIR_FINAL, "papers.csv")
FILE_FINAL_AUTHORS      = os.path.join(DIR_FINAL, "authors.csv")
FILE_FINAL_AFFILIATIONS = os.path.join(DIR_FINAL, "affiliations.csv")
FILE_FINAL_KEYWORDS     = os.path.join(DIR_FINAL, "keywords.csv")
FILE_FINAL_SUBJECTS     = os.path.join(DIR_FINAL, "subject_areas.csv")
FILE_FINAL_INDEX        = os.path.join(DIR_FINAL, "index_terms.csv")

# ── 時間視窗（台灣時間）────────────────────────────────────────────────────────
DOWNLOAD_START_HOUR = 6
DOWNLOAD_END_HOUR   = 22
SAFE_STOP_MINUTES   = 10

# ── API 設定 ──────────────────────────────────────────────────────────────────
# Abstract Retrieval API
API_BASE_URL      = "https://api.elsevier.com/content/abstract/scopus_id"
API_REQUEST_DELAY = 0.1   # 每次請求間隔秒數（原始腳本為 0.1s）
API_MAX_RETRY     = 3
API_RETRY_DELAY   = 5

# ── 平行/分批設定 ──────────────────────────────────────────────────────────────
DOWNLOAD_WORKERS     = 4       # 下載執行緒數
MAX_FILES_PER_FOLDER = 800000  # 每個子資料夾最大檔案數（split 用）

# ── 6 張輸出表欄位定義 ─────────────────────────────────────────────────────────
PAPERS_FIELDS = [
    "scopus_id", "eid", "doi", "title", "abstract",
    "cover_date", "publication_name", "issn", "subtype_description",
    "aggregation_type", "source_id", "cited_by_count",
    "open_access", "open_access_flag", "copyright", "language",
]
AUTHORS_FIELDS = [
    "scopus_id", "seq", "auid", "surname", "given_name",
    "initials", "indexed_name", "affiliation_id",
]
AFFILIATIONS_FIELDS = [
    "scopus_id", "afid", "affilname", "city", "country",
]
KEYWORDS_FIELDS  = ["scopus_id", "keyword"]
SUBJECT_FIELDS   = ["scopus_id", "subject_area", "code", "abbrev"]
INDEX_FIELDS     = ["scopus_id", "term", "weight", "candidate"]

TABLE_NAMES = ["papers", "authors", "affiliations", "keywords", "subject_areas", "index_terms"]
ALL_FIELDS  = [PAPERS_FIELDS, AUTHORS_FIELDS, AFFILIATIONS_FIELDS,
               KEYWORDS_FIELDS, SUBJECT_FIELDS, INDEX_FIELDS]
