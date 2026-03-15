# Scopus Author Info Pipeline — Airflow 專案（c3）

> 自動化每日下載 Scopus **Author Retrieval API** 資料，解析為 7 個 CSV 並進行欄位清理。
> 適用環境：i7-12700 / 80GB RAM / 300GB SSD / 本機 Windows + Docker

---

## 與 c4 專案的差異

| 項目 | c3（本專案）| c4（scopus_airflow）|
|------|------------|-------------------|
| API | Author Retrieval API | Scopus Search API |
| API URL | `.../content/author/author_id/{id}` | `.../content/search/scopus?query=au-id(...)` |
| 回傳內容 | 單一作者完整資料（profile/affiliation/...）| 作者的論文清單 |
| 分頁 | 無（一次回傳完整 JSON）| 有（每頁 200 筆）|
| 輸出 CSV | 7 個（coredata/name/affiliation 等）| 4 個（scopus_id/H-index 等）|
| Airflow UI Port | **8081** | 8080 |
| 兩者可同時運行 | ✅ 不衝突 | ✅ 不衝突 |

---

## 檔案結構

```
scopus_author_airflow/
│
├── docker-compose.yml
├── requirements.txt
├── setup.bat                              # Windows 一鍵初始化
├── .env
│
├── dags/
│   └── author_info_pipeline_dag.py        # Airflow DAG
│
├── scripts/
│   ├── c3_1_build_list.py                 # Step 1：從 3_0 建立清單
│   ├── c3_2_scan_done.py                  # Step 2：掃描已完成 JSON
│   ├── c3_3_calc_pending.py               # Step 3：計算待下載
│   ├── c3_4_download.py                   # Step 4：下載 JSON（Author API）
│   ├── c3_5_split.py                      # Step 5：整理 JSON 到子資料夾
│   ├── c3_6_json2csv_all.py               # Step 6：JSON → 7 個 CSV
│   ├── c3_7_1_filter_rename.py            # Step 7：欄位篩選與重命名
│   ├── c3_7_2_affiliation_current.py      # Step 7b：Affiliation 深度解析
│   ├── c3_8_report.py                     # Step 8：每日進度報告
│   └── run_manual.py                      # 手動執行工具
│
├── config/
│   ├── settings.py                        # 所有路徑與參數
│   └── api_key.csv                        # API Key 清單
│
├── data/
│   ├── 3_0_author_id_info_Initial_data/   # ★ 輸入：放入原始 CSV
│   │   └── *.csv                          #   需含 author_id 欄位
│   │
│   ├── 3_1_author_id_info_list/
│   │   └── 3_1_author_id_info_list.csv
│   │
│   ├── 3_2_author_id_info_done/
│   │   └── 3_2_author_id_info_done.csv
│   │
│   ├── 3_3_author_id_info_pending/
│   │   └── 3_3_author_id_info_pending.csv
│   │
│   ├── 3_4_author_id_info_download/
│   │   └── <author_id>.json               # 暫存下載（split 後移走）
│   │
│   ├── 3_5_author_id_info_download_split/
│   │   └── {前兩碼}/{author_id}.json      # 長期保存
│   │
│   ├── 3_6_author_id_info_json2csv/
│   │   ├── coredata.csv
│   │   ├── date-created.csv
│   │   ├── preferred-name.csv
│   │   ├── classificationgroup.csv
│   │   ├── publication-range.csv
│   │   ├── affiliation-current.csv
│   │   ├── affiliation-history.csv
│   │   └── log_*.csv                      # 各 CSV 的解析紀錄（斷點續傳）
│   │
│   ├── 3_7_1_author_id_info_json2csv_filter_rename/
│   │   ├── affiliation-current.csv        # 精簡版（5 欄）
│   │   ├── affiliation-history.csv
│   │   ├── classificationgroup.csv        # 重命名版
│   │   ├── classificationgroup_top25.csv  # 每位作者前 25% ASJC
│   │   ├── coredata.csv                   # 4 欄精簡
│   │   ├── preferred-name.csv             # 3 欄精簡
│   │   └── publication-range.csv          # 整數化年份
│   │
│   ├── 3_7_2_author_id_info_affiliation_current/
│   │   └── extracted_affiliation_info.csv # Affiliation 深度解析
│   │
│   └── 3_8_report/
│       ├── report_YYYY-MM-DD.txt
│       └── daily_summary.csv
│
└── logs/
```

---

## 流程說明

```
每日 06:10 自動觸發
    │
    ▼
[Step 0] 確認時間在 06:00~10:00
    │
    ▼
[Step 1] c3_1_build_list.py
  讀取 3_0 資料夾中的所有 CSV（可放多個）
  → 合併去重，過濾 author_id < 8 碼
  → 增量合併到 3_1_list.csv
    │
    ▼
[Step 2] c3_2_scan_done.py
  掃描 3_5_split 與 3_4_download 中的 JSON
  → 產生已完成清單（含建立/修改時間）
    │
    ▼
[Step 3] c3_3_calc_pending.py
  = 全部清單 - 已完成 → 待下載清單
    │
    ▼
[Step 4] c3_4_download.py
  呼叫 Author Retrieval API：
    GET .../author/author_id/{id}?apiKey=...
  4 執行緒平行，原子寫入，距 10:00 剩 10 分鐘停止
    │
    ▼
[Step 5] c3_5_split.py
  JSON 依前兩碼分層移到 3_5_split
    │
    ▼
[Step 6] c3_6_json2csv_all.py
  多 CPU 平行解析（rich+tqdm 進度條）
  各 CSV 有獨立 log，增量解析
  → 同時輸出 7 個 CSV
    │
    ▼
[Step 7] c3_7_1_filter_rename.py
  對 7 個 CSV 各自篩選欄位、重命名
  → classificationgroup 額外產生 top25 版本
    │
    ▼
[Step 7b] c3_7_2_affiliation_current.py
  清理 affiliation-current：
  - parent 空值填 affiliation_id
  - parent_preferred_name 空值填 sort_name
    │
    ▼
[Step 8] c3_8_report.py
  印出下載進度 + 各 CSV 筆數
```

---

## 輸出 CSV 說明

### 3_6 原始解析（7 個）

| 檔案 | 主要欄位 |
|------|---------|
| coredata.csv | document-count, cited-by-count, citation-count |
| date-created.csv | @year, @month, @day |
| preferred-name.csv | surname, given-name, initials, name-variant |
| classificationgroup.csv | @frequency, ASJC 代碼 |
| publication-range.csv | @start, @end（發表年份範圍）|
| affiliation-current.csv | 現職機構完整資訊 |
| affiliation-history.csv | 歷史機構完整資訊 |

### 3_7_1 精簡版（7 個）

| 檔案 | 欄位 |
|------|------|
| coredata.csv | author_id, document_count, cited_by_count, citation_count |
| preferred-name.csv | author_id, surname, given_name |
| publication-range.csv | author_id, start（整數）, end（整數）|
| affiliation-current/history.csv | author_id, affiliation_id, ip_doc_afdispname, city, country |
| classificationgroup.csv | author_id, frequency, ASJC_Code |
| classificationgroup_top25.csv | 同上，只保留每位作者前 25% 頻率的 ASJC |

---

## 安裝與啟動

```bash
# 雙擊 setup.bat，或手動執行：
cd scopus_author_airflow
docker-compose up airflow-init
docker-compose up -d

# Airflow UI：http://localhost:8081（與 c4 的 8080 不衝突）
# 帳密：admin / admin
```

### 與 c4 同時運行

c3 使用 port **8081**，c4 使用 **8080**；資料庫也分開（`airflow_author` vs `airflow`），可在同一台電腦同時運行。

---

## 輸入資料格式

將含有 `author_id` 欄位的 CSV 放入 `data/3_0_author_id_info_Initial_data/`，可以放多個檔案：

```csv
author_id,name,...
7401949137,Wang Wei,...
35798059000,Chen Li,...
```

- 支援多個 CSV 檔案（自動合併）
- author_id 長度 < 8 碼的自動過濾

---

## 容量估算

| 項目 | 估算 |
|------|------|
| 每個 JSON 大小 | ~15~30 KB（比 c4 大，包含完整 profile）|
| 10M 作者 JSON 總量 | ~150~300 GB |
| 7 個 CSV 合計 | ~20~40 GB |

> ⚠️ 10M 作者的 JSON 可能超過 300GB SSD 容量，建議先確認實際 author_id 數量，或考慮處理後刪除部分較小的 CSV（date-created 等）。
