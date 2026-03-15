@echo off
REM =============================================================================
REM setup.bat — c3 Author Info Pipeline Windows 一鍵初始化
REM =============================================================================

echo ============================================================
echo   Scopus Author Info Pipeline — 初始化設定
echo ============================================================
echo.

echo [1/5] 建立資料夾結構...
mkdir input 2>nul
mkdir logs 2>nul
mkdir plugins 2>nul
mkdir data\3_0_author_id_info_Initial_data 2>nul
mkdir data\3_1_author_id_info_list 2>nul
mkdir data\3_2_author_id_info_done 2>nul
mkdir data\3_3_author_id_info_pending 2>nul
mkdir data\3_4_author_id_info_download 2>nul
mkdir data\3_5_author_id_info_download_split 2>nul
mkdir data\3_6_author_id_info_json2csv 2>nul
mkdir data\3_7_1_author_id_info_json2csv_filter_rename 2>nul
mkdir data\3_7_2_author_id_info_affiliation_current 2>nul
mkdir data\3_8_report 2>nul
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
    echo    建立範本 config\api_key.csv，請填入真實 API Key。
    echo api_key> config\api_key.csv
    echo YOUR_ELSEVIER_API_KEY_1_HERE>> config\api_key.csv
) else (
    echo    api_key.csv 存在。
)
echo.

echo [4/5] 確認初始資料...
if not exist "data\3_0_author_id_info_Initial_data\" (
    echo    [提示] 請將含有 author_id 欄位的 CSV 放入：
    echo          data\3_0_author_id_info_Initial_data\
) else (
    echo    Initial_data 資料夾存在。
)
echo.

echo [5/5] 初始化 Airflow（port 8081）...
docker-compose up airflow-init
if %errorlevel% neq 0 (
    echo    [錯誤] 初始化失敗，請查看上方訊息。
    pause
    exit /b 1
)

echo.
docker-compose up -d
echo.
echo ── 完成 ─────────────────────────────────────────────────────
echo   Airflow UI：http://localhost:8081
echo   帳號：admin　密碼：admin
echo ─────────────────────────────────────────────────────────────
echo.
pause
