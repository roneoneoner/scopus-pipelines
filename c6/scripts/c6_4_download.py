"""
scripts/c6_4_download.py
=========================
使用 Elsevier Abstract Retrieval API 下載每篇論文的完整摘要資料。

API 端點：
  GET https://api.elsevier.com/content/abstract/scopus_id/{scopus_id}
  回傳：單一 JSON（含 coredata / authors / affiliations / keywords 等）

功能：
- 斷點續傳（跳過已存在 JSON）
- API Key 輪換（遇 429 自動切換，循環而非放棄）
- 時間視窗保護（06:00~22:00，距停止 10 分鐘主動結束）
- 多執行緒平行下載
- 原子寫入（.tmp → rename）
- 404 不重試（資源不存在，寫入空標記檔 .notfound）
"""

import os
import sys
import json
import time
import threading
import requests
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import pendulum

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "config"))
from settings import (
    FILE_PENDING, DIR_DOWNLOAD, FILE_API_KEYS,
    API_BASE_URL, API_REQUEST_DELAY, API_MAX_RETRY, API_RETRY_DELAY,
    DOWNLOAD_WORKERS, DOWNLOAD_END_HOUR, SAFE_STOP_MINUTES,
)


# ── API Key 輪換管理（循環，不耗盡）──────────────────────────────────────────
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
        print(f"[TIME] 距停止時間僅剩 {remaining_min:.1f} 分鐘，主動停止。")
        return True
    return False


# ── 單筆下載 ───────────────────────────────────────────────────────────────────
def download_abstract(scopus_id: str, key_mgr: ApiKeyManager) -> bool:
    """
    下載單篇論文摘要 JSON。
    - 404：寫 .notfound 標記（不重試，但計為已處理）
    - 其他錯誤：重試最多 API_MAX_RETRY 次
    """
    output_path   = os.path.join(DIR_DOWNLOAD, f"{scopus_id}.json")
    notfound_path = os.path.join(DIR_DOWNLOAD, f"{scopus_id}.notfound")

    # 已存在則跳過
    if os.path.exists(output_path) or os.path.exists(notfound_path):
        return True

    url = (
        f"{API_BASE_URL}/{scopus_id}/"
        f"?apiKey={key_mgr.current()}&httpAccept=application/json"
    )

    for attempt in range(API_MAX_RETRY):
        try:
            time.sleep(API_REQUEST_DELAY)
            resp = requests.get(url, timeout=30)

            if resp.status_code == 200:
                json_data = resp.json()
                tmp_path = output_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=4)
                os.replace(tmp_path, output_path)
                print(f"[OK] scopus_id={scopus_id} 已儲存")
                return True

            elif resp.status_code == 429:
                print(f"[429] scopus_id={scopus_id}，切換 API Key...")
                key_mgr.rotate()
                time.sleep(API_RETRY_DELAY)
                # 更新 URL 中的 API Key
                url = (
                    f"{API_BASE_URL}/{scopus_id}/"
                    f"?apiKey={key_mgr.current()}&httpAccept=application/json"
                )
                continue

            elif resp.status_code == 404:
                # 資源不存在，標記後跳過
                open(notfound_path, "w").close()
                print(f"[404] scopus_id={scopus_id} 不存在，標記 .notfound")
                return True  # 視為已處理

            else:
                print(f"[ERR] scopus_id={scopus_id} HTTP {resp.status_code}")
                if attempt < API_MAX_RETRY - 1:
                    time.sleep(API_RETRY_DELAY)

        except Exception as e:
            print(f"[EXC] scopus_id={scopus_id} attempt={attempt+1}：{e}")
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
    df = pd.read_csv(FILE_PENDING, dtype={"scopus_id": str})
    all_ids = df["scopus_id"].str.strip().tolist()

    # 過濾已存在的
    pending = [
        sid for sid in all_ids
        if not os.path.exists(os.path.join(DIR_DOWNLOAD, f"{sid}.json"))
        and not os.path.exists(os.path.join(DIR_DOWNLOAD, f"{sid}.notfound"))
    ]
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

    def _download(sid):
        if stop_flag.is_set():
            return sid, False
        if should_stop():
            stop_flag.set()
            return sid, False
        ok = download_abstract(sid, key_mgr)
        return sid, ok

    with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as executor:
        futures = {executor.submit(_download, sid): sid for sid in pending}
        for future in as_completed(futures):
            _, ok = future.result()
            if ok:
                success += 1
            else:
                failed += 1

    print(f"\n[DONE] 成功：{success}，失敗/跳過：{failed}")


if __name__ == "__main__":
    main()
