# Scopus Author Pipeline — Airflow 專案

> 自動化每日下載 Scopus 論文資料，支援斷點續傳、API Key 輪換、時間視窗保護。
> 適用環境：i7-12700 / 80GB RAM / 300GB SSD / 本機 Windows + Docker

---

## 目錄

1. [專案概覽](#1-專案概覽)
2. [檔案結構](#2-檔案結構)
3. [流程說明](#3-流程說明)
4. [時間規劃](#4-時間規劃)
5. [安裝與啟動](#5-安裝與啟動)
6. [設定說明](#6-設定說明)
7. [常見問題](#7-常見問題)
8. [容量與效能估算](#8-容量與效能估算)

---

## 1. 專案概覽

| 項目 | 說明 |
|------|------|
| Author ID 總量 | 約 10,000,000 筆 |
| 每日可用時段 | 06:00 ~ 10:00（約 4 小時） |
| 斷網時段 | 10:00 ~ 06:00（隔天）|
| 預計完成時間 | 視 API Key 數量而定（見第 8 節） |
| 斷點續傳 | ✅ 每次從上次中斷處繼續 |
| 重開機容忍 | ✅ 每週三/六重開機後 Airflow 自動恢復 |

---

## 2. 檔案結構

```
scopus_airflow/
│
├── docker-compose.yml              # Airflow + PostgreSQL 容器設定
├── requirements.txt                # Python 套件清單
│
├── dags/
│   └── scopus_pipeline_dag.py      # ★ Airflow DAG（排程定義）
│
├── scripts/                        # 各步驟 Python 腳本
│   ├── c4_1_build_list.py          # Step 1：建立 author_id 清單
│   ├── c4_2_scan_done.py           # Step 2：掃描已完成 JSON
│   ├── c4_3_calc_pending.py        # Step 3：計算待下載清單
│   ├── c4_4_download.py            # Step 4：下載 JSON（核心）
│   ├── c4_5_split.py               # Step 5：整理 JSON 到子資料夾
│   ├── c4_6_json2csv.py            # Step 6：JSON 轉 CSV
│   └── c4_7_report.py              # Step 7：每日進度報告
│
├── config/
│   ├── settings.py                 # ★ 所有路徑與參數設定
│   └── api_key.csv                 # API Key 清單（自行填入）
│
├── input/
│   └── publication-range.csv       # 上游輸入：含 author_id 欄位
│
├── data/                           # 所有中間與輸出資料
│   ├── 4_1_author_id_info_get_scopusId_list/
│   │   └── 4_1_author_id_info_get_scopusId_list.csv
│   │
│   ├── 4_2_author_id_info_get_scopusId_done/
│   │   └── 4_2_author_id_info_get_scopusId_done.csv
│   │
│   ├── 4_3_author_id_info_get_scopusId_pending/
│   │   └── 4_3_author_id_info_get_scopusId_pending.csv
│   │
│   ├── 4_4_author_id_info_get_scopusId_download/
│   │   └── <author_id>.json        # 暫存下載（split 後移走）
│   │
│   ├── 4_5_author_id_info_get_scopusId_download_split/
│   │   └── {位數}/{前三碼}/{author_id}.json   # 長期保存
│   │
│   ├── 4_6_author_id_info_get_scopusId_json2csv/
│   │   ├── scopus_id_citedby_h_index.csv      # 完整資料
│   │   ├── scopus_id.csv                      # 唯一 Scopus ID
│   │   ├── Authorid_Scopusid.csv              # 對應表
│   │   └── Authorid_Hindex.csv                # H-index 表
│   │
│   └── 4_7_report/
│       ├── report_YYYY-MM-DD.txt              # 每日文字報告
│       └── daily_summary.csv                  # 歷史進度彙整
│
└── logs/                           # Airflow 執行日誌
```

### 子資料夾結構說明（4_5_split）

大量 JSON 檔案若全放同一資料夾，Windows 檔案總管與部分工具會變慢。
因此依照 author_id 的**位數**與**前三碼**分層：

```
4_5_split/
└── 10/              ← author_id 為 10 位數
    └── 123/         ← 前三碼為 123
        ├── 1234567890.json
        └── 1234567891.json
```

---

## 3. 流程說明

```
每日 06:10 Airflow 自動觸發
         │
         ▼
[Step 0] 確認時間在 06:00~10:00 → 否則跳過
         │
         ▼
[Step 1] c4_1_build_list.py
  讀取 input/publication-range.csv
  → 增量合併到 4_1_list.csv（不覆蓋既有紀錄）
         │
         ▼
[Step 2] c4_2_scan_done.py
  掃描 4_5_split 與 4_4_download 中的 .json 檔案
  → 產生 4_2_done.csv（已完成清單）
         │
         ▼
[Step 3] c4_3_calc_pending.py
  全部清單 - 已完成 = 待下載
  → 產生 4_3_pending.csv
         │
         ▼
[Step 4] c4_4_download.py  ← 最耗時，佔用大部分時間
  讀取 4_3_pending.csv
  4 執行緒平行下載
  • 每筆間隔 1 秒（避免 API Rate Limit）
  • 遇 HTTP 429 自動切換 API Key
  • 距 10:00 剩 10 分鐘主動停止
  • 原子寫入（先寫 .tmp 再 rename，斷電不損壞）
  → 儲存至 4_4_download/{author_id}.json
         │
         ▼
[Step 5] c4_5_split.py
  將 4_4_download 的 JSON 移動到 4_5_split 子資料夾
  → 增量執行（只移動新檔案）
         │
         ▼
[Step 6] c4_6_json2csv.py
  只解析新增的 JSON（已解析的 author_id 跳過）
  → 追加並重算 H-index
  → 更新四份 CSV
         │
         ▼
[Step 7] c4_7_report.py
  印出進度統計，儲存每日報告
```

---

## 4. 時間規劃

### 每日排程

| 時間 | 事件 |
|------|------|
| 06:10 | Airflow DAG 啟動 |
| 06:10~06:15 | Step 1~3 清單整理 |
| 06:15~09:50 | Step 4 下載（約 3.5 小時） |
| 09:50~10:00 | Step 5~7 整理與轉換 |
| 10:00 | 斷網，自動停止 |

### 每週重開機（週三/週六）

Airflow 以 Docker 容器運行，加上 `restart: always` 設定，電腦重開後 Docker Desktop 自動啟動，Airflow 自動恢復。

重開機後若錯過當天的 06:10 排程：
- `catchup=False`：**不補跑**，等待下一天正常執行
- 若需要補跑，在 Airflow UI 手動 Trigger DAG 即可

---

## 5. 安裝與啟動

### 前置需求

- Windows 11 + [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Docker Desktop 設定：開機自動啟動 ✅

### 步驟

```bash
# 1. 進入專案資料夾
cd scopus_airflow

# 2. 建立必要資料夾
mkdir -p input logs plugins

# 3. 初始化 Airflow（只需執行一次）
docker-compose up airflow-init

# 4. 啟動所有服務
docker-compose up -d

# 5. 確認狀態
docker-compose ps
```

### 確認啟動成功

瀏覽器開啟 http://localhost:8080

- 帳號：`admin`
- 密碼：`admin`

### 關閉

```bash
docker-compose down
```

---

## 6. 設定說明

### config/api_key.csv

```csv
api_key
YOUR_ELSEVIER_API_KEY_1
YOUR_ELSEVIER_API_KEY_2
YOUR_ELSEVIER_API_KEY_3
```

每行一個 Key，系統遇到 HTTP 429 時自動輪換。
建議至少準備 **3 個以上** API Key，以支援 4 執行緒平行下載。

### config/settings.py 重要參數

```python
DOWNLOAD_WORKERS = 4        # 平行執行緒數（建議 4，視 API 配額調整）
API_REQUEST_DELAY = 1.0     # 每次請求間隔秒數
DOWNLOAD_END_HOUR = 10      # 停止下載的小時（台灣時間）
SAFE_STOP_MINUTES = 10      # 提前停止緩衝分鐘數
```

### input/publication-range.csv

格式要求：必須包含 `author_id` 欄位

```csv
author_id,其他欄位...
1234567890,xxx
2345678901,xxx
```

---

## 7. 常見問題

### Q: 電腦重開後 Airflow 會自動跑嗎？
A: 是的。Docker Desktop 設定開機自動啟動後，`restart: always` 會確保容器自動恢復。

### Q: 下載到一半斷網，資料會損壞嗎？
A: 不會。下載採用「原子寫入」：先寫 `.tmp` 臨時檔，完成後才 rename 為正式 JSON。斷網時不完整的 `.tmp` 不影響已完成的 JSON。下次執行時會從未完成的 author_id 繼續。

### Q: 某個 author_id 下載失敗，會重試嗎？
A: 每筆最多重試 3 次（`API_MAX_RETRY=3`），失敗後記錄於 log，下次 DAG 執行時會再嘗試（因為不會出現在 done 清單中）。

### Q: 重複解析同一個 JSON 會怎樣？
A: Step 6 使用增量模式，已存在於 CSV 的 `author_id` 不會重複解析，效能安全。

### Q: 如何查看每天的下載進度？
A: 兩種方式：
1. Airflow UI → DAG → step7_progress_report → Logs
2. 查看 `data/4_7_report/daily_summary.csv`

### Q: 4 執行緒會不會打爆 API 配額？
A: Scopus API 每個 Key 每秒約 9 次請求。4 執行緒 + 1 秒間隔 = 約 4 req/s，低於限制。若仍遇到 429，可將 `DOWNLOAD_WORKERS` 調低為 2。

---

## 8. 容量與效能估算

### 儲存空間

| 項目 | 估算 |
|------|------|
| 每個 JSON 平均大小 | ~5 KB（含論文清單） |
| 10M 作者 JSON 總量 | ~50 GB |
| CSV 輸出 | ~5~10 GB |
| **合計** | **約 60 GB** |

300 GB SSD 空間充足。

### 完成時間估算

| API Key 數 | 有效 req/s | 每日可下載筆數 | 10M 完成天數 |
|------------|-----------|---------------|-------------|
| 1 個 | ~1 | ~12,600 | ~794 天（2.2 年）|
| 3 個 | ~3 | ~37,800 | ~265 天（8.8 月）|
| 10 個 | ~4（受限 4 workers）| ~50,400 | ~199 天（6.6 月）|

> 建議申請盡量多的 Elsevier API Key，並考慮使用 Institutional Key（無配額限制）。

### CPU / RAM 使用

- CPU：4 執行緒下載 + Airflow scheduler，平均使用 2~4 核心
- RAM：Airflow + PostgreSQL 約 2~4 GB，遠低於 80 GB 上限
- 下載期間可正常使用電腦進行其他工作
