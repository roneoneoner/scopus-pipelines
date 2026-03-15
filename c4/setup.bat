@echo off
REM =============================================================================
REM setup.bat — Windows 一鍵初始化腳本
REM 雙擊執行，或在 PowerShell/CMD 中執行
REM =============================================================================

echo ============================================================
echo   Scopus Airflow Pipeline — 初始化設定
echo ============================================================
echo.

REM ── 1. 建立必要資料夾 ─────────────────────────────────────────────────────
echo [1/5] 建立資料夾結構...
mkdir input 2>nul
mkdir logs 2>nul
mkdir plugins 2>nul
mkdir data\4_1_author_id_info_get_scopusId_list 2>nul
mkdir data\4_2_author_id_info_get_scopusId_done 2>nul
mkdir data\4_3_author_id_info_get_scopusId_pending 2>nul
mkdir data\4_4_author_id_info_get_scopusId_download 2>nul
mkdir data\4_5_author_id_info_get_scopusId_download_split 2>nul
mkdir data\4_6_author_id_info_get_scopusId_json2csv 2>nul
mkdir data\4_7_report 2>nul
echo    完成。
echo.

REM ── 2. 確認 Docker 是否執行中 ────────────────────────────────────────────
echo [2/5] 確認 Docker Desktop 是否執行...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo    [錯誤] Docker Desktop 未執行，請先啟動 Docker Desktop 再重新執行此腳本。
    pause
    exit /b 1
)
echo    Docker 已就緒。
echo.

REM ── 3. 確認 api_key.csv 存在 ─────────────────────────────────────────────
echo [3/5] 確認 API Key 設定...
if not exist "config\api_key.csv" (
    echo    [警告] config\api_key.csv 不存在，已建立範本，請填入真實 API Key。
    echo api_key> config\api_key.csv
    echo YOUR_ELSEVIER_API_KEY_1_HERE>> config\api_key.csv
    echo YOUR_ELSEVIER_API_KEY_2_HERE>> config\api_key.csv
) else (
    echo    api_key.csv 存在。
)
echo.

REM ── 4. 確認 publication-range.csv 存在 ───────────────────────────────────
echo [4/5] 確認輸入資料...
if not exist "input\publication-range.csv" (
    echo    [警告] input\publication-range.csv 不存在！
    echo    請將您的 author_id 清單放置於 input\publication-range.csv
    echo    格式：第一欄必須為 author_id
) else (
    echo    publication-range.csv 存在。
)
echo.

REM ── 5. 初始化並啟動 Airflow ────────────────────────────────────────────────
echo [5/5] 初始化 Airflow 資料庫...
docker-compose up airflow-init
if %errorlevel% neq 0 (
    echo    [錯誤] Airflow 初始化失敗，請查看上方錯誤訊息。
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   初始化完成！正在啟動所有服務...
echo ============================================================
docker-compose up -d

echo.
echo ── 啟動完成 ─────────────────────────────────────────────────
echo   Airflow UI：http://localhost:8080
echo   帳號：admin　密碼：admin
echo   （首次啟動約需 30~60 秒才能訪問）
echo ─────────────────────────────────────────────────────────────
echo.
pause
