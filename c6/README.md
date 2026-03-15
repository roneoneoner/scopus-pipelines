# Scopus Abstract Info Pipeline — Airflow 專案（c6）

> 自動化每日下載 Scopus **Abstract Retrieval API** 資料，解析為 6 張關聯表。
> 每個 JSON 包含單篇論文的摘要、作者、機構、關鍵字、主題分類等完整資訊。

---

## 三個 Scopus 專案對照

| 項目 | c4 | c3 | c6（本專案）|
|------|----|----|------------|
| API | Scopus Search | Author Retrieval | **Abstract Retrieval** |
| 查詢對象 | author_id → 論文清單 | author_id → 作者資料 | **scopus_id → 論文詳細** |
| API URL | `.../search/scopus` | `.../author/author_id/{id}` | **`.../abstract/scopus_id/{id}`** |
| 輸出 | 4 個 CSV | 7 個 CSV | **6 張關聯表** |
| Airflow Port | 8080 | 8081 | **8082** |

---

## 檔案結構

```
scopus_abstract_airflow/
│
├── docker-compose.yml
├── requirements.txt
├── setup.bat
├── .env
│
├── dags/
│   └── abstract_info_pipeline_dag.py
│
├── scripts/
│   ├── c6_0_prepare_source.py      ★ 一次性前處理（不在每日 DAG 中）
│   ├── c6_1_build_list.py          Step 1：建立 scopus_id 清單
│   ├── c6_2_scan_done.py           Step 2：掃描已完成 JSON
│   ├── c6_3_calc_pending.py        Step 3：計算待下載
│   ├── c6_4_download.py            Step 4：下載（Abstract API）
│   ├── c6_5_split.py               Step 5：整理 JSON 到子資料夾
│   ├── c6_6_parse_batches.py       Step 6a：JSON → batch CSV
│   ├── c6_6_merge_final.py         Step 6b：batch CSV → 6 個最終大檔
│   ├── c6_7_report.py              Step 7：每日進度報告
│   └── run_manual.py               手動執行工具
│
├── config/
│   ├── settings.py
│   └── api_key.csv
│
├── input/
│   ├── authors_in_project.csv          ← 方式A：含 author_id 欄位
│   ├── authorid_scopusid_mapping.csv   ← 方式A：含 author_id + scopus_id
│   └── scopus_id_unique.csv            ← 方式B：直接提供 scopus_id 清單
│
└── data/
    ├── 6_0_scopusid_2_info/
    │   └── scopus_id_unique.csv        ← c6_0 產出，c6_1 讀取
    ├── 6_1_scopusid_2_info_list/
    ├── 6_2_scopusid_2_info_done/
    ├── 6_3_scopusid_2_info_pending/
    ├── 6_4_scopusid_2_info_download/   ← 暫存下載（split 後移走）
    ├── 6_5_scopusid_2_info_download_split/
    │   └── batch_{位數}/{前三碼}/part_{n}/{scopus_id}.json
    ├── 6_6_scopusid_2_info_json2csv/
    │   ├── batches/
    │   │   └── batch_{n}/
    │   │       ├── papers.csv          ← 各 batch 獨立 CSV
    │   │       ├── authors.csv
    │   │       ├── ...
    │   │       └── .done               ← 完成標記（支援中斷續跑）
    │   └── final/
    │       ├── papers.csv              ← ★ 最終合併大檔
    │       ├── authors.csv
    │       ├── affiliations.csv
    │       ├── keywords.csv
    │       ├── subject_areas.csv
    │       └── index_terms.csv
    └── 6_7_report/
```

---

## 6 張輸出表說明

| 表名 | 主要欄位 |
|------|---------|
| **papers** | scopus_id, eid, doi, title, abstract, cover_date, publication_name, issn, cited_by_count, language, … |
| **authors** | scopus_id, seq, auid, surname, given_name, initials, indexed_name, affiliation_id |
| **affiliations** | scopus_id, afid, affilname, city, country |
| **keywords** | scopus_id, keyword |
| **subject_areas** | scopus_id, subject_area, code, abbrev |
| **index_terms** | scopus_id, term, weight, candidate |

---

## 流程說明

```
★ 一次性前處理（手動執行一次）
    python scripts/c6_0_prepare_source.py
    → 從 input/ 產生 6_0/scopus_id_unique.csv

每日 06:10 自動觸發
    │
    ▼
[Step 1] c6_1_build_list.py
  讀取 6_0/scopus_id_unique.csv → 增量合併到 6_1_list.csv
    │
    ▼
[Step 2] c6_2_scan_done.py
  遞迴掃描 6_5_split（深度≥3）→ 產生已完成清單
  （inner join 6_1 清單，確保只記錄清單內的 ID）
    │
    ▼
[Step 3] c6_3_calc_pending.py
  全部清單 - 已完成 → 待下載清單
    │
    ▼
[Step 4] c6_4_download.py
  Abstract Retrieval API：
    GET .../abstract/scopus_id/{id}?apiKey=...
  4 執行緒，原子寫入，404→.notfound 標記，時間視窗 06:00~22:00
    │
    ▼
[Step 5] c6_5_split.py
  batch_{位數} / {前三碼} / part_{n} / {id}.json
  每 part 最多 800,000 個檔案
    │
    ▼
[Step 6a] c6_6_parse_batches.py
  逐 batch 串流解析，.done 標記（支援中斷續跑）
  → 6_6/batches/batch_xx/*.csv
    │
    ▼
[Step 6b] c6_6_merge_final.py
  逐 batch 串流讀取，合併成 6_6/final/*.csv
    │
    ▼
[Step 7] c6_7_report.py
  印出下載進度 + 6 張表筆數
```

---

## 快速啟動

```bash
# 1. 雙擊 setup.bat

# 2. 準備來源資料（一次性）
python scripts/c6_0_prepare_source.py

# 3. 測試前幾步
python scripts/run_manual.py --step 1 2 3

# 4. 之後 Airflow 每天 06:10 自動執行
#    Airflow UI：http://localhost:8082
```

### 手動執行特定步驟

```bash
python scripts/run_manual.py --list              # 列出所有 step
python scripts/run_manual.py --step 4            # 只跑下載
python scripts/run_manual.py --step 6a 6b        # 只跑解析+合併
```

---

## 重要設計：batch 解析的中斷續跑

`c6_6_parse_batches.py` 使用 `.done` 標記檔：
- 每個 `batch_xx` 完成後寫入 `.done`
- 下次執行時自動跳過已完成的 batch
- 中途中斷後重啟，從未完成的 batch 繼續

若需重新解析某個 batch：
```bash
# 刪除對應的 .done 標記
del data\6_6_scopusid_2_info_json2csv\batches\batch_10\.done
python scripts/c6_6_parse_batches.py
```
