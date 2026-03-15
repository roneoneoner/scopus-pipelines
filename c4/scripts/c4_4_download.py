"""
c4_4_download.py
================
從 Scopus API 批次下載論文資料（JSON）。

功能：
- 斷點續傳（跳過已存在 JSON）
- 自動輪換 API Key（遇到 429 時切換）
- 時間視窗保護（在禁止時段自動停止）
- 多執行緒平行下載（4 workers）
- 每筆下載完成後立即觸發解析（無需等全部完成）
"""

import os
import sys
import json
import time
import threading
import requests
import pandas as pd
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import pendulum

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_PENDING, DIR_DOWNLOAD,
    FILE_API_KEYS,
    API_REQUEST_DELAY, API_PAGE_SIZE, API_MAX_RETRY, API_RETRY_DELAY,
    DOWNLOAD_WORKERS, DOWNLOAD_START_HOUR, DOWNLOAD_END_HOUR, SAFE_STOP_MINUTES,
    SCOPUS_FIELDS, SCOPUS_BASE_URL,
)

# ── 全域 API Key 輪換器 ────────────────────────────────────────────────────────
class ApiKeyManager:
    def __init__(self, keys: list):
        self._keys = keys
        self._idx = 0
        self._lock = threading.Lock()

    def current(self):
        with self._lock:
            return self._keys[self._idx]

    def rotate(self):
        with self._lock:
            self._idx = (self._idx + 1) % len(self._keys)
            key = self._keys[self._idx]
        print(f"[KEY] 切換至 API Key index={self._idx}: {key[:8]}...")
        return key

    def __len__(self):
        return len(self._keys)


# ── 時間視窗檢查 (新邏輯) ───────────────────────────────────────────────────────
def is_in_download_window() -> bool:
    """
    檢查目前是否在允許下載的時間範圍內。
    根據設定，禁止時段為 22:00 至隔天 06:00。
    """
    now = pendulum.now("Asia/Taipei")
    current_hour = now.hour

    # 禁止時段跨越午夜
    if DOWNLOAD_START_HOUR > DOWNLOAD_END_HOUR:
        # 如果當前時間在 22:00 之後 或 06:00 之前，則在禁止時段內
        if current_hour >= DOWNLOAD_START_HOUR or current_hour < DOWNLOAD_END_HOUR:
            return False
    # 禁止時段在同一天內 (較少見的情況)
    else:
        # 如果當前時間在 22:00 和 06:00 之間，則在禁止時段內
        if DOWNLOAD_START_HOUR <= current_hour < DOWNLOAD_END_HOUR:
            return False
    
    # 若以上條件都不滿足，則在允許下載的時段內
    return True

def should_stop_gracefully() -> bool:
    """
    檢查是否應提前停止，以留出緩衝時間。
    會在禁止時段開始前的 SAFE_STOP_MINUTES 分鐘觸發。
    """
    now = pendulum.now("Asia/Taipei")
    
    # 禁止時段的開始時間 (今天的 22:00)
    stop_time = now.replace(hour=DOWNLOAD_START_HOUR, minute=0, second=0, microsecond=0)

    # 如果當前時間已經超過 22:00，則 stop_time 是明天的 22:00，不適用提前停止邏輯
    if now > stop_time:
        return False
        
    remaining = (stop_time - now).total_seconds() / 60
    if remaining <= SAFE_STOP_MINUTES:
        print(f"[TIME] 距離禁止時段 ({DOWNLOAD_START_HOUR}:00) 僅剩 {remaining:.1f} 分鐘，提前停止下載。")
        return True
        
    return False


# ── 單筆下載 ───────────────────────────────────────────────────────────────────
def download_author(author_id: str, key_mgr: ApiKeyManager) -> bool:
    """
    下載單個 author_id 的所有論文資料。
    回傳 True 表示成功，False 表示失敗。
    """
    output_path = os.path.join(DIR_DOWNLOAD, f"{author_id}.json")

    # 已存在則跳過
    if os.path.exists(output_path):
        return True

    query = f'au-id("{author_id}")'
    first_url = (
        f"{SCOPUS_BASE_URL}?start=0&count=1"
        f"&query={query}"
        f"&apiKey={key_mgr.current()}"
        f"&httpAccept=application/json"
        f"&fields={SCOPUS_FIELDS}"
    )

    total = 0 # 初始化 total
    for attempt in range(API_MAX_RETRY):
        try:
            time.sleep(API_REQUEST_DELAY)
            resp = requests.get(first_url, timeout=30)

            if resp.status_code == 200:
                data = resp.json()
                total = int(data.get("search-results", {}).get("opensearch:totalResults", 0))
                break
            elif resp.status_code == 429:
                print(f"[429] author_id={author_id}，切換 API Key...")
                key_mgr.rotate()
                first_url = first_url.replace(f"apiKey={self._keys[(self._idx - 1) % len(self._keys)]}", f"apiKey={key_mgr.current()}")
                time.sleep(API_RETRY_DELAY)
                continue
            else:
                print(f"[ERR] author_id={author_id} 首次請求失敗 HTTP {resp.status_code}")
                if attempt == API_MAX_RETRY - 1:
                    return False
                time.sleep(API_RETRY_DELAY)
        except Exception as e:
            print(f"[EXC] author_id={author_id} 例外：{e}")
            if attempt == API_MAX_RETRY - 1:
                return False
            time.sleep(API_RETRY_DELAY)
    else: # 如果 for 迴圈正常結束 (沒有 break)
        print(f"[FAIL] author_id={author_id} 首次請求在 {API_MAX_RETRY} 次重試後仍然失敗。")
        return False

    # 如果沒有論文，直接視為成功並返回
    if total == 0:
        print(f"[OK] author_id={author_id}，沒有論文記錄，視為完成。")
        # 建立一個空的 JSON 檔案以標記完成
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump([], f)
        return True
        
    # 分頁下載
    all_results = []
    for start in range(0, total, API_PAGE_SIZE):
        if not is_in_download_window() or should_stop_gracefully():
            print(f"[STOP] 時間視窗結束，中止 author_id={author_id} 的下載。")
            return False  # 不寫入不完整的檔案

        page_url = (
            f"{SCOPUS_BASE_URL}?start={start}&count={API_PAGE_SIZE}"
            f"&query={query}"
            f"&apiKey={key_mgr.current()}"
            f"&httpAccept=application/json"
            f"&fields=dc:identifier,citedby-count"
        )

        for page_attempt in range(API_MAX_RETRY):
            try:
                time.sleep(API_REQUEST_DELAY)
                resp = requests.get(page_url, timeout=30)
                if resp.status_code == 200:
                    entries = resp.json().get("search-results", {}).get("entry", [])
                    all_results.extend(entries)
                    break
                elif resp.status_code == 429:
                    key_mgr.rotate()
                    page_url = page_url.replace(f"apiKey={self._keys[(self._idx - 1) % len(self._keys)]}", f"apiKey={key_mgr.current()}")
                    time.sleep(API_RETRY_DELAY)
                else:
                    print(f"[ERR] author_id={author_id} 分頁 start={start} HTTP {resp.status_code}")
                    if page_attempt == API_MAX_RETRY - 1:
                        print(f"[FAIL] author_id={author_id} 分頁 start={start} 放棄。")
                        return False # 分頁失敗，則整個 author 失敗
                    time.sleep(API_RETRY_DELAY)
            except Exception as e:
                print(f"[EXC] author_id={author_id} 分頁 start={start} 例外：{e}")
                if page_attempt == API_MAX_RETRY - 1:
                     print(f"[FAIL] author_id={author_id} 分頁 start={start} 因例外放棄。")
                     return False
                time.sleep(API_RETRY_DELAY)
        else: # 如果分頁的 for 迴圈也失敗了
            return False

    # 寫入 JSON（原子寫入：先寫暫存，再 rename）
    tmp_path = output_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)
    os.replace(tmp_path, output_path)

    print(f"[OK] author_id={author_id}，共 {len(all_results)} 筆，已儲存。")
    return True


# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(DIR_DOWNLOAD, exist_ok=True)

    # 讀取 API Keys
    if not os.path.exists(FILE_API_KEYS):
        print(f"[ERROR] 找不到 API Key 檔案：{FILE_API_KEYS}")
        sys.exit(1)
    keys = pd.read_csv(FILE_API_KEYS)["api_key"].dropna().tolist()
    if not keys:
        print("[ERROR] api_key.csv 中沒有有效的 API Key")
        sys.exit(1)
    key_mgr = ApiKeyManager(keys)
    print(f"[INFO] 載入 {len(key_mgr)} 個 API Key")

    # 讀取待下載清單
    if not os.path.exists(FILE_PENDING):
        print(f"[ERROR] 找不到待下載清單：{FILE_PENDING}")
        sys.exit(1)
    df = pd.read_csv(FILE_PENDING, dtype={"author_id": str})
    author_ids = df["author_id"].str.strip().tolist()
    print(f"[INFO] 待下載：{len(author_ids)} 筆")

    if not author_ids:
        print("[INFO] 無待下載項目，結束。")
        return

    # 過濾已存在的
    pending = [aid for aid in author_ids
               if not os.path.exists(os.path.join(DIR_DOWNLOAD, f"{aid}.json"))]
    print(f"[INFO] 實際需下載（排除已存在）：{len(pending)} 筆")

    # 時間視窗檢查 (新邏輯)
    if not is_in_download_window():
        now_str = pendulum.now("Asia/Taipei").to_time_string()
        print(f"[STOP] 目前時間 {now_str} 屬於不可下載時段 ({DOWNLOAD_START_HOUR}:00 - {DOWNLOAD_END_HOUR}:00)，不執行下載。")
        return
    if should_stop_gracefully():
        print("[STOP] 即將進入禁止時段，不執行下載。")
        return
        
    # 多執行緒下載
    success, failed = 0, 0
    stop_flag = threading.Event()

    def _download(aid):
        if stop_flag.is_set():
            return aid, False
        if not is_in_download_window() or should_stop_gracefully():
            stop_flag.set()
            return aid, False
        result = download_author(aid, key_mgr)
        return aid, result

    with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as executor:
        futures = {executor.submit(_download, aid): aid for aid in pending}
        for future in as_completed(futures):
            aid, ok = future.result()
            if ok:
                success += 1
            else:
                failed += 1

    print(f"\n[DONE] 本次下載完成：成功 {success}，失敗/中止 {failed}")


if __name__ == "__main__":
    main()