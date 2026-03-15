@echo off
REM =============================================================================
REM setup.bat — c6 Abstract Info Pipeline Windows 一鍵初始化
REM =============================================================================

echo ============================================================
echo   Scopus Abstract Info Pipeline — 初始化設定
echo ============================================================
echo.

echo [1/5] 建立資料夾結構...
mkdir input 2>nul
mkdir logs 2>nul
mkdir plugins 2>nul
mkdir data\6_0_scopusid_2_info 2>nul
mkdir data\6_1_scopusid_2_info_list 2>nul
mkdir data\6_2_scopusid_2_info_done 2>nul
mkdir data\6_3_scopusid_2_info_pending 2>nul
mkdir data\6_4_scopusid_2_info_download 2>nul
mkdir data\6_5_scopusid_2_info_download_split 2>nul
mkdir data\6_6_scopusid_2_info_json2csv\batches 2>nul
mkdir data\6_6_scopusid_2_info_json2csv\final 2>nul
mkdir data\6_7_report 2>nul
echo    完成。
echo.

echo [2/5] 確認 Docker Desktop...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo    [錯誤] Docker Desktop 未執行，請先啟動後再執行此腳本。
    pause
    exit /b 1
)
echo    Docker 已就緒。
echo.

echo [3/5] 確認 API Key 設定...
if not exist "config\api_key.csv" (
    echo api_key> config\api_key.csv
    echo YOUR_ELSEVIER_API_KEY_1_HERE>> config\api_key.csv
    echo    [提示] 請填入真實 API Key 至 config\api_key.csv
) else (
    echo    api_key.csv 存在。
)
echo.

echo [4/5] 確認來源資料...
echo    請將以下任一組檔案放入 input\ 資料夾後再執行 Step 0：
echo      A) authors_in_project.csv + authorid_scopusid_mapping.csv
echo      B) scopus_id_unique.csv（直接放 scopus_id 清單）
echo    Step 0 執行方式：python scripts\c6_0_prepare_source.py
echo.

echo [5/5] 初始化 Airflow（port 8082）...
docker-compose up airflow-init
if %errorlevel% neq 0 (
    echo    [錯誤] 初始化失敗。
    pause
    exit /b 1
)

echo.
docker-compose up -d
echo.
echo ── 完成 ─────────────────────────────────────────────────────
echo   Airflow UI：http://localhost:8082
echo   帳號：admin　密碼：admin
echo   三個專案 UI Port 對照：
echo     c4 Scopus Search   → http://localhost:8080
echo     c3 Author Info     → http://localhost:8081
echo     c6 Abstract Info   → http://localhost:8082
echo ─────────────────────────────────────────────────────────────
echo.
pause
