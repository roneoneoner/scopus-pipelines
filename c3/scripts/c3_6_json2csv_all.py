"""
scripts/c3_6_json2csv_all.py
==============================
將 3_5_split 中所有 JSON 平行解析，輸出 7 個 CSV：
  1. coredata.csv
  2. date-created.csv
  3. preferred-name.csv
  4. classificationgroup.csv
  5. publication-range.csv
  6. affiliation-current.csv
  7. affiliation-history.csv

設計原則：
- 每個 CSV 有獨立的 log 檔（記錄已解析的 JSON 檔名）
- 增量執行：只解析新增的 JSON（log 中已記錄的跳過）
- 使用 multiprocessing（所有 CPU 核心）加速
- 每個 CSV 解析後追加寫入（避免記憶體爆炸）
- 自動去重（追加後掃描重複行）
"""

import os
import sys
import json
import multiprocessing
import pandas as pd
from pathlib import Path
from tqdm import tqdm

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    DIR_SPLIT, DIR_CSV,
    FILE_CSV_COREDATA, FILE_CSV_DATE_CREATED, FILE_CSV_PREFERRED_NAME,
    FILE_CSV_CLASSIFICATION, FILE_CSV_PUB_RANGE,
    FILE_CSV_AFF_CURRENT, FILE_CSV_AFF_HISTORY,
)

# =============================================================================
# 欄位定義
# =============================================================================
SCHEMA = {
    "coredata": {
        "csv_path": FILE_CSV_COREDATA,
        "columns": ["author_id", "prism:url", "dc:identifier", "eid",
                    "document-count", "cited-by-count", "citation-count"],
    },
    "date_created": {
        "csv_path": FILE_CSV_DATE_CREATED,
        "columns": ["author_id", "@year", "@month", "@day"],
    },
    "preferred_name": {
        "csv_path": FILE_CSV_PREFERRED_NAME,
        "columns": ["author_id", "@source", "initials", "indexed-name", "surname", "given-name"],
    },
    "classificationgroup": {
        "csv_path": FILE_CSV_CLASSIFICATION,
        "columns": ["author_id", "@frequency", "$"],
    },
    "publication_range": {
        "csv_path": FILE_CSV_PUB_RANGE,
        "columns": ["author_id", "@start", "@end"],
    },
    "affiliation_current": {
        "csv_path": FILE_CSV_AFF_CURRENT,
        "columns": [
            "author_id", "@affiliation-id", "@parent", "@source",
            "ip-doc.@id", "ip-doc.@type", "ip-doc.@relationship",
            "ip-doc.afdispname", "ip-doc.preferred-name.@source", "ip-doc.preferred-name.$",
            "ip-doc.parent-preferred-name.@source", "ip-doc.parent-preferred-name.$",
            "ip-doc.sort-name", "ip-doc.address.@country", "ip-doc.address.address-part",
            "ip-doc.address.city", "ip-doc.address.state", "ip-doc.address.postal-code",
            "ip-doc.address.country", "ip-doc.org-domain", "ip-doc.org-URL",
        ],
    },
    "affiliation_history": {
        "csv_path": FILE_CSV_AFF_HISTORY,
        "columns": [
            "author_id", "@affiliation-id", "@parent", "@source",
            "ip-doc.@id", "ip-doc.@type", "ip-doc.@relationship",
            "ip-doc.afdispname", "ip-doc.preferred-name.@source", "ip-doc.preferred-name.$",
            "ip-doc.parent-preferred-name.@source", "ip-doc.parent-preferred-name.$",
            "ip-doc.sort-name", "ip-doc.address.@country", "ip-doc.address.address-part",
            "ip-doc.address.city", "ip-doc.address.state", "ip-doc.address.postal-code",
            "ip-doc.address.country", "ip-doc.org-domain", "ip-doc.org-URL",
        ],
    },
}


# =============================================================================
# 工具函式
# =============================================================================
def flatten_dict(d: dict, parent_key: str = "", sep: str = ".") -> dict:
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def get_log_path(csv_path: str) -> str:
    stem = Path(csv_path).stem
    return os.path.join(DIR_CSV, f"log_{stem}.csv")


def read_processed(log_path: str) -> set:
    if not os.path.exists(log_path):
        return set()
    with open(log_path, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def append_log(log_path: str, filenames: list):
    with open(log_path, "a", encoding="utf-8") as f:
        for name in filenames:
            f.write(f"{name}\n")


def dedup_csv(csv_path: str):
    """追加寫入後去重"""
    try:
        df = pd.read_csv(csv_path, low_memory=False)
        before = len(df)
        df.drop_duplicates(inplace=True)
        after = len(df)
        if before > after:
            df.to_csv(csv_path, index=False)
            print(f"  [DEDUP] {os.path.basename(csv_path)}：移除 {before - after} 重複行")
    except Exception as e:
        print(f"  [WARN] 去重失敗 {csv_path}：{e}")


# =============================================================================
# Worker 函式（multiprocessing 需 top-level）
# =============================================================================
def _parse_json(json_file_path: str):
    """
    解析單一 JSON 檔案，回傳所有類型的資料列表。
    格式：(filename, {key: [rows]})
    """
    json_file = Path(json_file_path)
    author_id = json_file.stem
    result = {k: [] for k in SCHEMA}

    try:
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        author_responses = data.get("author-retrieval-response", [])
        if isinstance(author_responses, dict):
            author_responses = [author_responses]

        for author_data in author_responses:
            if not isinstance(author_data, dict):
                continue

            ap = author_data.get("author-profile", {})

            # ── 1. coredata ───────────────────────────────────────────────────
            cd = author_data.get("coredata", {})
            cd["author_id"] = author_id
            result["coredata"].append({k: cd.get(k) for k in SCHEMA["coredata"]["columns"]})

            # ── 2. date-created ───────────────────────────────────────────────
            dc = ap.get("date-created", {})
            dc["author_id"] = author_id
            result["date_created"].append({k: dc.get(k) for k in SCHEMA["date_created"]["columns"]})

            # ── 3. preferred-name（含 name-variant）──────────────────────────
            preferred = ap.get("preferred-name", {})
            variants = ap.get("name-variant", [])
            if isinstance(variants, dict):
                variants = [variants]
            name_list = []
            if isinstance(preferred, dict) and preferred:
                name_list.append(preferred)
            name_list.extend(variants)
            for item in name_list:
                item["author_id"] = author_id
                result["preferred_name"].append({k: item.get(k) for k in SCHEMA["preferred_name"]["columns"]})

            # ── 4. classificationgroup ────────────────────────────────────────
            classifications = (
                ap.get("classificationgroup", {})
                .get("classifications", {})
                .get("classification", [])
            )
            if isinstance(classifications, dict):
                classifications = [classifications]
            for item in classifications:
                if isinstance(item, dict):
                    item["author_id"] = author_id
                    result["classificationgroup"].append({k: item.get(k) for k in SCHEMA["classificationgroup"]["columns"]})

            # ── 5. publication-range ──────────────────────────────────────────
            pr = ap.get("publication-range", {})
            pr["author_id"] = author_id
            result["publication_range"].append({k: pr.get(k) for k in SCHEMA["publication_range"]["columns"]})

            # ── 6. affiliation-current ────────────────────────────────────────
            aff_cur = ap.get("affiliation-current", {}).get("affiliation", [])
            if isinstance(aff_cur, dict):
                aff_cur = [aff_cur]
            for aff in aff_cur:
                if isinstance(aff, dict):
                    flat = flatten_dict(aff)
                    flat["author_id"] = author_id
                    result["affiliation_current"].append({k: flat.get(k) for k in SCHEMA["affiliation_current"]["columns"]})

            # ── 7. affiliation-history ────────────────────────────────────────
            aff_hist = ap.get("affiliation-history", {}).get("affiliation", [])
            if isinstance(aff_hist, dict):
                aff_hist = [aff_hist]
            for aff in aff_hist:
                if isinstance(aff, dict):
                    flat = flatten_dict(aff)
                    flat["author_id"] = author_id
                    result["affiliation_history"].append({k: flat.get(k) for k in SCHEMA["affiliation_history"]["columns"]})

    except Exception as e:
        return json_file.name, None, str(e)

    return json_file.name, result, None


# =============================================================================
# 主流程
# =============================================================================
def process_one_csv(key: str, files_to_process: list):
    """處理單一 CSV 類型的增量解析與寫入"""
    info = SCHEMA[key]
    csv_path = info["csv_path"]
    log_path = get_log_path(csv_path)
    processed = read_processed(log_path)

    pending = [f for f in files_to_process if Path(f).name not in processed]
    if not pending:
        print(f"[SKIP] {os.path.basename(csv_path)}：無新增 JSON")
        return

    print(f"[INFO] {os.path.basename(csv_path)}：解析 {len(pending)} 個 JSON...")
    # （此函式由 main 的 pool 結果再分發，避免多層 pool）
    return pending


def main():
    os.makedirs(DIR_CSV, exist_ok=True)

    # 收集所有 JSON
    all_json = list(Path(DIR_SPLIT).rglob("*.json"))
    print(f"[INFO] 掃描到 {len(all_json)} 個 JSON")
    if not all_json:
        print("[INFO] 無 JSON，結束。")
        return

    # 計算各 CSV 的待處理清單（取聯集，一次掃描）
    processed_per_key = {k: read_processed(get_log_path(SCHEMA[k]["csv_path"])) for k in SCHEMA}
    all_pending = set()
    for k, processed in processed_per_key.items():
        for f in all_json:
            if f.name not in processed:
                all_pending.add(str(f))

    if not all_pending:
        print("[INFO] 所有 CSV 均已是最新，無需解析。")
        return

    print(f"[INFO] 需解析的 JSON（至少一個 CSV 需要）：{len(all_pending)} 個")

    # 平行解析
    n_workers = multiprocessing.cpu_count()
    print(f"[INFO] 使用 {n_workers} 個 CPU 核心平行解析...")

    pending_list = sorted(all_pending)
    with multiprocessing.Pool(processes=n_workers) as pool:
        results = list(tqdm(
            pool.imap_unordered(_parse_json, pending_list),
            total=len(pending_list),
            desc="解析 JSON"
        ))

    # 分配結果到各 CSV
    buffers = {k: [] for k in SCHEMA}
    newly_done = {k: [] for k in SCHEMA}
    failed = []

    for filename, result, error in results:
        if error:
            failed.append((filename, error))
            continue
        for k in SCHEMA:
            if filename not in processed_per_key[k]:
                buffers[k].extend(result[k])
                newly_done[k].append(filename)

    # 寫入各 CSV
    for k, rows in buffers.items():
        csv_path = SCHEMA[k]["csv_path"]
        log_path = get_log_path(csv_path)

        if rows:
            df = pd.DataFrame(rows)
            file_exists = os.path.exists(csv_path)
            df.to_csv(csv_path, mode="a", index=False, header=not file_exists, encoding="utf-8-sig")
            print(f"[OK] {os.path.basename(csv_path)}：追加 {len(df)} 行")
            dedup_csv(csv_path)

        if newly_done[k]:
            append_log(log_path, newly_done[k])

    if failed:
        print(f"\n[WARN] 解析失敗 {len(failed)} 個：")
        for fname, err in failed:
            print(f"  - {fname}：{err}")

    print(f"\n[DONE] 解析完成。")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
