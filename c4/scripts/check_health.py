"""
scripts/check_health.py
========================
環境診斷腳本：執行前先跑這個確認一切就緒。
檢查項目：
  - 資料夾結構
  - api_key.csv 是否有真實 Key
  - publication-range.csv 是否存在且格式正確
  - 磁碟空間是否足夠
  - API Key 連線測試

用法：
  python scripts/check_health.py
"""

import os
import sys
import shutil
import pandas as pd
import requests

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "config"))

from settings import (
    FILE_INPUT_LIST, FILE_API_KEYS,
    DIR_LIST, DIR_DONE, DIR_PENDING, DIR_DOWNLOAD, DIR_SPLIT, DIR_CSV, DIR_REPORT,
    SCOPUS_BASE_URL,
)

PASS = "✅"
WARN = "⚠️ "
FAIL = "❌"


def check_folders():
    print("\n[1] 資料夾結構")
    required = [DIR_LIST, DIR_DONE, DIR_PENDING, DIR_DOWNLOAD, DIR_SPLIT, DIR_CSV, DIR_REPORT]
    all_ok = True
    for d in required:
        if os.path.exists(d):
            print(f"  {PASS} {d}")
        else:
            print(f"  {WARN} 不存在（將自動建立）：{d}")
            os.makedirs(d, exist_ok=True)
            all_ok = False
    return all_ok


def check_input_csv():
    print("\n[2] 輸入檔案 publication-range.csv")
    if not os.path.exists(FILE_INPUT_LIST):
        print(f"  {FAIL} 找不到：{FILE_INPUT_LIST}")
        return False

    df = pd.read_csv(FILE_INPUT_LIST, dtype={"author_id": str})
    if "author_id" not in df.columns:
        print(f"  {FAIL} 缺少 author_id 欄位，現有欄位：{list(df.columns)}")
        return False

    dupes = df["author_id"].duplicated().sum()
    print(f"  {PASS} 存在，共 {len(df):,} 筆 author_id")
    if dupes:
        print(f"  {WARN} 有 {dupes} 筆重複 author_id（系統會自動去重）")
    return True


def check_api_keys():
    print("\n[3] API Key 設定")
    if not os.path.exists(FILE_API_KEYS):
        print(f"  {FAIL} 找不到：{FILE_API_KEYS}")
        return False, []

    df = pd.read_csv(FILE_API_KEYS)
    if "api_key" not in df.columns:
        print(f"  {FAIL} api_key.csv 缺少 api_key 欄位")
        return False, []

    keys = df["api_key"].dropna().tolist()
    placeholder = [k for k in keys if "YOUR_" in str(k) or "HERE" in str(k)]
    valid_keys = [k for k in keys if k not in placeholder]

    print(f"  共 {len(keys)} 個 Key，有效 {len(valid_keys)} 個，範本佔位 {len(placeholder)} 個")

    if not valid_keys:
        print(f"  {FAIL} 沒有有效的 API Key！請編輯 config/api_key.csv")
        return False, []

    print(f"  {PASS} 有效 Key 數量：{len(valid_keys)}")
    return True, valid_keys


def check_api_connectivity(keys):
    print("\n[4] API 連線測試（測試第一個 Key）")
    if not keys:
        print(f"  {FAIL} 無可用 Key，跳過測試")
        return False

    test_url = (
        f"{SCOPUS_BASE_URL}?start=0&count=1"
        f'&query=au-id("7401949137")'
        f"&apiKey={keys[0]}"
        f"&httpAccept=application/json"
    )
    try:
        resp = requests.get(test_url, timeout=15)
        if resp.status_code == 200:
            total = resp.json().get("search-results", {}).get("opensearch:totalResults", "?")
            print(f"  {PASS} 連線成功（HTTP 200），測試作者論文數：{total}")
            return True
        elif resp.status_code == 401:
            print(f"  {FAIL} API Key 無效（HTTP 401）")
        elif resp.status_code == 429:
            print(f"  {WARN} API 配額已達上限（HTTP 429），Key 本身有效")
            return True
        else:
            print(f"  {WARN} HTTP {resp.status_code}：{resp.text[:200]}")
    except Exception as e:
        print(f"  {FAIL} 連線失敗：{e}")
    return False


def check_disk_space():
    print("\n[5] 磁碟空間")
    total, used, free = shutil.disk_usage(PROJECT_ROOT)
    free_gb = free / (1024 ** 3)
    total_gb = total / (1024 ** 3)
    used_gb = used / (1024 ** 3)
    print(f"  總計：{total_gb:.1f} GB｜已用：{used_gb:.1f} GB｜剩餘：{free_gb:.1f} GB")

    if free_gb < 10:
        print(f"  {FAIL} 剩餘空間不足 10 GB，請清理磁碟！")
        return False
    elif free_gb < 30:
        print(f"  {WARN} 剩餘空間 < 30 GB，建議清理（10M 作者 JSON 約需 50 GB）")
    else:
        print(f"  {PASS} 空間充足")
    return True


def main():
    print("=" * 60)
    print("  Scopus Pipeline 環境診斷")
    print("=" * 60)

    results = {}
    results["folders"]      = check_folders()
    results["input_csv"]    = check_input_csv()
    ok_keys, valid_keys     = check_api_keys()
    results["api_keys"]     = ok_keys
    results["api_connect"]  = check_api_connectivity(valid_keys) if ok_keys else False
    results["disk"]         = check_disk_space()

    print("\n" + "=" * 60)
    print("  診斷摘要")
    print("=" * 60)
    all_pass = True
    for name, ok in results.items():
        status = PASS if ok else FAIL
        print(f"  {status} {name}")
        if not ok:
            all_pass = False

    if all_pass:
        print(f"\n  {PASS} 所有檢查通過，可以執行 Pipeline！")
    else:
        print(f"\n  {FAIL} 有項目未通過，請依照上方提示修正後再執行。")

    print()


if __name__ == "__main__":
    main()
