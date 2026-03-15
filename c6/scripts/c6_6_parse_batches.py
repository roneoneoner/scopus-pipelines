"""
scripts/c6_6_parse_batches.py
==============================
遞迴解析 6_5_split 下所有 JSON，輸出 6 張關聯表的 batch CSV。

目錄結構：
  6_5_split/batch_{n}/{prefix}/part_{i}/{scopus_id}.json
  → 6_6/batches/batch_{n}/papers.csv  (及其他 5 個)

已完成的 batch 用 .done 標記跳過（支援中斷續跑）。
串流寫入，不累積記憶體。

對應原始：c6_6_scopus_to_tables.py 的解析部分
"""

import os
import sys
import json
import csv
import time
import traceback
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    DIR_SPLIT, DIR_BATCHES, FILE_ERROR_LOG,
    TABLE_NAMES, ALL_FIELDS,
    PAPERS_FIELDS, AUTHORS_FIELDS, AFFILIATIONS_FIELDS,
    KEYWORDS_FIELDS, SUBJECT_FIELDS, INDEX_FIELDS,
)


# ── 防禦工具 ───────────────────────────────────────────────────────────────────
def sg(obj, *keys, default=""):
    for k in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(k)
        if obj is None:
            return default
    return obj if obj is not None else default


def ensure_list(val):
    if val is None:         return []
    if isinstance(val, list): return val
    if isinstance(val, dict): return [val]
    return [val]


# ── 解析單一 JSON 檔 ───────────────────────────────────────────────────────────
def parse_file(fpath: Path):
    with open(fpath, "r", encoding="utf-8") as f:
        data = json.load(f)

    root = data.get("abstracts-retrieval-response") or {}
    cd   = root.get("coredata") or {}
    sid  = sg(cd, "dc:identifier").replace("SCOPUS_ID:", "")
    base = {"scopus_id": sid}

    # ── papers ────────────────────────────────────────────────────────────────
    papers_row = {
        **base,
        "eid":                sg(cd, "eid"),
        "doi":                sg(cd, "prism:doi"),
        "title":              sg(cd, "dc:title"),
        "abstract":           sg(cd, "dc:description"),
        "cover_date":         sg(cd, "prism:coverDate"),
        "publication_name":   sg(cd, "prism:publicationName"),
        "issn":               sg(cd, "prism:issn"),
        "subtype_description": sg(cd, "subtypeDescription"),
        "aggregation_type":   sg(cd, "prism:aggregationType"),
        "source_id":          sg(cd, "source-id"),
        "cited_by_count":     sg(cd, "citedby-count"),
        "open_access":        sg(cd, "openaccess"),
        "open_access_flag":   sg(cd, "openaccessFlag"),
        "copyright":          sg(cd, "publishercopyright"),
        "language":           sg(root.get("language") or {}, "@xml:lang"),
    }

    # ── authors ───────────────────────────────────────────────────────────────
    authors_rows = []
    raw_authors = root.get("authors") or {}
    for a in ensure_list(raw_authors.get("author") if isinstance(raw_authors, dict) else raw_authors):
        if not isinstance(a, dict):
            continue
        aff_raw = a.get("affiliation")
        if isinstance(aff_raw, list):
            aff_id = ";".join(str(x.get("@id", "")) for x in aff_raw if isinstance(x, dict))
        elif isinstance(aff_raw, dict):
            aff_id = aff_raw.get("@id", "")
        else:
            aff_id = ""
        pname = a.get("preferred-name") or {}
        authors_rows.append({**base,
            "seq":           a.get("@seq", ""),
            "auid":          a.get("@auid", ""),
            "surname":       a.get("ce:surname", ""),
            "given_name":    sg(pname, "ce:given-name"),
            "initials":      a.get("ce:initials", ""),
            "indexed_name":  a.get("ce:indexed-name", ""),
            "affiliation_id": aff_id,
        })

    # ── affiliations ──────────────────────────────────────────────────────────
    affiliations_rows = []
    for af in ensure_list(root.get("affiliation")):
        if not isinstance(af, dict):
            continue
        affiliations_rows.append({**base,
            "afid":      af.get("@id", ""),
            "affilname": af.get("affilname", ""),
            "city":      af.get("affiliation-city", ""),
            "country":   af.get("affiliation-country", ""),
        })

    # ── keywords ──────────────────────────────────────────────────────────────
    keywords_rows = []
    raw_kw = root.get("authkeywords") or {}
    for kw in ensure_list(raw_kw.get("author-keyword") if isinstance(raw_kw, dict) else raw_kw):
        keywords_rows.append({**base,
            "keyword": kw.get("$", "") if isinstance(kw, dict) else str(kw),
        })

    # ── subject_areas ─────────────────────────────────────────────────────────
    subject_rows = []
    raw_sa = root.get("subject-areas") or {}
    for sa in ensure_list(raw_sa.get("subject-area") if isinstance(raw_sa, dict) else raw_sa):
        subject_rows.append({**base,
            "subject_area": sa.get("$", "")     if isinstance(sa, dict) else str(sa),
            "code":         sa.get("@code", "") if isinstance(sa, dict) else "",
            "abbrev":       sa.get("@abbrev", "") if isinstance(sa, dict) else "",
        })

    # ── index_terms ───────────────────────────────────────────────────────────
    index_rows = []
    raw_idx = root.get("idxterms") or {}
    for t in ensure_list(raw_idx.get("mainterm") if isinstance(raw_idx, dict) else raw_idx):
        index_rows.append({**base,
            "term":      t.get("$", "")          if isinstance(t, dict) else str(t),
            "weight":    t.get("@weight", "")    if isinstance(t, dict) else "",
            "candidate": t.get("@candidate", "") if isinstance(t, dict) else "",
        })

    return papers_row, authors_rows, affiliations_rows, keywords_rows, subject_rows, index_rows


# ── CSV 串流寫入器 ─────────────────────────────────────────────────────────────
class CsvAppender:
    def __init__(self, path: Path, fieldnames: list):
        is_new = not path.exists()
        self.f = open(path, "a", newline="", encoding="utf-8-sig")
        self.writer = csv.DictWriter(self.f, fieldnames=fieldnames, extrasaction="ignore")
        if is_new:
            self.writer.writeheader()

    def write_one(self, row):
        self.writer.writerow(row)

    def write(self, rows):
        self.writer.writerows(rows)

    def close(self):
        self.f.close()


# ── 處理單一 batch ─────────────────────────────────────────────────────────────
def process_batch(batch_dir: Path, csv_dir: Path, log_file) -> tuple:
    json_files = sorted(batch_dir.rglob("*.json"))
    if not json_files:
        return 0, 0

    appenders = {
        name: CsvAppender(csv_dir / f"{name}.csv", fields)
        for name, fields in zip(TABLE_NAMES, ALL_FIELDS)
    }

    ok = err = 0
    total = len(json_files)

    for i, fpath in enumerate(json_files, 1):
        if i % 10000 == 0 or i == total:
            print(f"  [{i}/{total}] 解析中...", end="\r", flush=True)
        try:
            p, a, af, kw, sa, idx = parse_file(fpath)
            appenders["papers"].write_one(p)
            appenders["authors"].write(a)
            appenders["affiliations"].write(af)
            appenders["keywords"].write(kw)
            appenders["subject_areas"].write(sa)
            appenders["index_terms"].write(idx)
            ok += 1
        except Exception as e:
            err += 1
            tb = traceback.format_exc()
            log_file.write(f"FILE: {fpath}\nERROR: {type(e).__name__}: {e}\n{tb}\n{'-'*60}\n\n")
            log_file.flush()

    for ap in appenders.values():
        ap.close()

    print()  # 換行
    return ok, err


# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(DIR_BATCHES, exist_ok=True)

    input_path = Path(DIR_SPLIT)
    if not input_path.exists():
        print(f"[INFO] Split 資料夾不存在：{DIR_SPLIT}，略過。")
        return

    batch_dirs = sorted([d for d in input_path.iterdir()
                         if d.is_dir() and d.name.startswith("batch_")])
    if not batch_dirs:
        print("[INFO] 找不到任何 batch 資料夾，略過。")
        return

    print(f"[INFO] 找到 {len(batch_dirs)} 個 batch")
    done_marker = lambda b: Path(DIR_BATCHES) / b.name / ".done"

    total_ok = total_err = 0
    grand_start = time.time()

    with open(FILE_ERROR_LOG, "a", encoding="utf-8") as log_file:
        log_file.write(f"\n{'='*60}\n開始時間：{datetime.now()}\n{'='*60}\n\n")

        for batch_dir in batch_dirs:
            marker = done_marker(batch_dir)
            if marker.exists():
                print(f"  [SKIP] {batch_dir.name}（已完成）")
                continue

            csv_dir = Path(DIR_BATCHES) / batch_dir.name
            csv_dir.mkdir(exist_ok=True)

            print(f"  [RUN]  {batch_dir.name}...")
            t0 = time.time()
            ok, err = process_batch(batch_dir, csv_dir, log_file)
            elapsed = time.time() - t0

            total_ok  += ok
            total_err += err

            # 寫完成標記
            marker.write_text(f"ok={ok} err={err} time={elapsed:.1f}s")
            status = "OK" if err == 0 else "WARN"
            print(f"  [{status}] {batch_dir.name}：{ok:,} 筆，失敗 {err}，{elapsed:.1f}s")

    grand_elapsed = time.time() - grand_start
    print(f"\n[DONE] 全部解析完成：{total_ok:,} 筆成功，{total_err:,} 筆失敗，總耗時 {grand_elapsed:.1f}s")
    if total_err:
        print(f"[WARN] 錯誤詳情：{FILE_ERROR_LOG}")


if __name__ == "__main__":
    main()
