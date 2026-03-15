"""
scripts/c3_4_download.py
=========================
使用 Elsevier Author Retrieval API 下載每位作者的完整資料。

API 端點：
  GET https://api.elsevier.com/content/author/author_id/{author_id}
  回傳：單一 JSON（含 coredata / author-profile / affiliation 等完整資料）
  無分頁（一次回傳完整資料，與 c4 Scopus Search 不同）

功能：
- 斷點續傳（跳過已存在 JSON）
- API Key 輪換（遇 429 自動切換）
- 時間視窗保護（距 10:00 剩 10 分鐘主動停止）
- 多執行緒平行下載
- 原子寫入（.tmp → rename，避免斷電損壞）
"""

import os
import sys
import json
import time
import threading
import requests
import pandas as pd
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import pendulum

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_PENDING, DIR_DOWNLOAD, FILE_API_KEYS,
    API_BASE_URL, API_REQUEST_DELAY, API_MAX_RETRY, API_RETRY_DELAY,
    DOWNLOAD_WORKERS, DOWNLOAD_END_HOUR, SAFE_STOP_MINUTES,
)


# ── API Key 輪換管理 ───────────────────────────────────────────────────────────
class ApiKeyManager:
    def __init__(self, keys: list):
        self._keys = keys
        self._idx = 0
        self._lock = threading.Lock()

    def current(self) -> str:
        with self._lock:
            return self._keys[self._idx]

    def rotate(self) -> str:
        with self._lock:
            self._idx = (self._idx + 1) % len(self._keys)
            key = self._keys[self._idx]
        print(f"[KEY] 切換至 index={self._idx}：{key[:8]}...")
        return key

    def __len__(self):
        return len(self._keys)


# ── 時間視窗 ───────────────────────────────────────────────────────────────────
def should_stop() -> bool:
    now = pendulum.now("Asia/Taipei")
    stop_time = now.replace(hour=DOWNLOAD_END_HOUR, minute=0, second=0, microsecond=0)
    remaining_min = (stop_time - now).total_seconds() / 60
    if remaining_min <= SAFE_STOP_MINUTES:
        print(f"[TIME] 距離停止時間僅剩 {remaining_min:.1f} 分鐘，主動停止。")
        return True
    return False


# ── 單筆下載 ───────────────────────────────────────────────────────────────────
def download_author(author_id: str, key_mgr: ApiKeyManager) -> bool:
    """
    呼叫 Author Retrieval API 下載單一作者完整資料。
    與 c4 不同：無需分頁，一次回傳完整 JSON。
    """
    output_path = os.path.join(DIR_DOWNLOAD, f"{author_id}.json")
    if os.path.exists(output_path):
        return True

    url = f"{API_BASE_URL}/{author_id}?apiKey={key_mgr.current()}&httpAccept=application/json"

    for attempt in range(API_MAX_RETRY):
        try:
            time.sleep(API_REQUEST_DELAY)
            resp = requests.get(url, timeout=30)

            if resp.status_code == 200:
                json_data = resp.json()
                # 原子寫入
                tmp_path = output_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=4)
                os.replace(tmp_path, output_path)
                print(f"[OK] author_id={author_id} 已儲存")
                return True

            elif resp.status_code == 429:
                print(f"[429] author_id={author_id}，切換 API Key...")
                key_mgr.rotate()
                time.sleep(API_RETRY_DELAY)
                continue

            else:
                print(f"[ERR] author_id={author_id} HTTP {resp.status_code}：{resp.text[:100]}")
                # 非 429 的錯誤不重試（資料本身問題）
                return False

        except Exception as e:
            print(f"[EXC] author_id={author_id} attempt={attempt+1}：{e}")
            if attempt < API_MAX_RETRY - 1:
                time.sleep(API_RETRY_DELAY)

    return False


# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(DIR_DOWNLOAD, exist_ok=True)

    # 載入 API Keys
    if not os.path.exists(FILE_API_KEYS):
        print(f"[ERROR] 找不到 API Key 檔案：{FILE_API_KEYS}")
        sys.exit(1)
    keys = pd.read_csv(FILE_API_KEYS)["api_key"].dropna().tolist()
    keys = [k for k in keys if "YOUR_" not in str(k)]
    if not keys:
        print("[ERROR] 沒有有效的 API Key")
        sys.exit(1)
    key_mgr = ApiKeyManager(keys)
    print(f"[INFO] 載入 {len(key_mgr)} 個 API Key")

    # 讀取待下載清單
    if not os.path.exists(FILE_PENDING):
        print(f"[ERROR] 找不到待下載清單：{FILE_PENDING}")
        sys.exit(1)
    df = pd.read_csv(FILE_PENDING, dtype={"author_id": str})
    all_ids = df["author_id"].str.strip().tolist()

    # 過濾已存在
    pending = [aid for aid in all_ids
               if not os.path.exists(os.path.join(DIR_DOWNLOAD, f"{aid}.json"))]
    print(f"[INFO] 待下載（排除已存在）：{len(pending)} 筆")

    if not pending:
        print("[INFO] 無待下載項目，結束。")
        return

    if should_stop():
        print("[STOP] 已超出下載時段。")
        return

    # 多執行緒下載
    success, failed = 0, 0
    stop_flag = threading.Event()

    def _download(aid):
        if stop_flag.is_set():
            return aid, False
        if should_stop():
            stop_flag.set()
            return aid, False
        ok = download_author(aid, key_mgr)
        return aid, ok

    with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as executor:
        futures = {executor.submit(_download, aid): aid for aid in pending}
        for future in as_completed(futures):
            aid, ok = future.result()
            if ok:
                success += 1
            else:
                failed += 1

    print(f"\n[DONE] 成功：{success}，失敗/跳過：{failed}")


if __name__ == "__main__":
    main()
