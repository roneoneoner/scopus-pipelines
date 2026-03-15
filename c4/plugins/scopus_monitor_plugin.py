"""
plugins/scopus_monitor_plugin.py
=================================
Airflow 自訂插件：在 Web UI 加入 Scopus 進度監控頁面。
瀏覽 http://localhost:8080/scopus_monitor 查看即時進度。
"""

from airflow.plugins_manager import AirflowPlugin
from airflow.www.auth import has_access
from flask import Blueprint
from flask_appbuilder import expose, BaseView as AppBuilderBaseView
import os
import pandas as pd

# ── Blueprint ─────────────────────────────────────────────────────────────────
bp = Blueprint(
    "scopus_monitor",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static/scopus_monitor",
)

PROJECT_ROOT = os.environ.get("SCOPUS_PROJECT_ROOT", "/opt/airflow/project")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")


def _read_csv_safe(path, **kwargs):
    """安全讀取 CSV，若不存在回傳空 DataFrame"""
    if os.path.exists(path):
        try:
            return pd.read_csv(path, **kwargs)
        except Exception:
            pass
    return pd.DataFrame()


# ── View ──────────────────────────────────────────────────────────────────────
class ScopusMonitorView(AppBuilderBaseView):
    default_view = "index"

    @expose("/")
    @has_access
    def index(self):
        # 讀取統計資料
        file_list = os.path.join(DATA_DIR, "4_1_author_id_info_get_scopusId_list",
                                 "4_1_author_id_info_get_scopusId_list.csv")
        file_done = os.path.join(DATA_DIR, "4_2_author_id_info_get_scopusId_done",
                                 "4_2_author_id_info_get_scopusId_done.csv")
        file_pending = os.path.join(DATA_DIR, "4_3_author_id_info_get_scopusId_pending",
                                    "4_3_author_id_info_get_scopusId_pending.csv")
        file_summary = os.path.join(DATA_DIR, "4_7_report", "daily_summary.csv")
        file_hindex = os.path.join(DATA_DIR, "4_6_author_id_info_get_scopusId_json2csv",
                                   "Authorid_Hindex.csv")

        df_list    = _read_csv_safe(file_list, dtype={"author_id": str})
        df_done    = _read_csv_safe(file_done, dtype={"author_id": str})
        df_pending = _read_csv_safe(file_pending, dtype={"author_id": str})
        df_summary = _read_csv_safe(file_summary)
        df_hindex  = _read_csv_safe(file_hindex, dtype={"author_id": str})

        total   = len(df_list)
        done    = len(df_done)
        pending = len(df_pending)
        pct     = round(done / total * 100, 2) if total > 0 else 0.0

        # 最近 7 天進度
        recent_rows = []
        if not df_summary.empty:
            df_summary = df_summary.tail(7)
            recent_rows = df_summary[["date", "done", "pending", "pct"]].to_dict("records")

        # H-index 分布（前 10）
        top_h = []
        if not df_hindex.empty:
            top_h = df_hindex.sort_values("h_index", ascending=False).head(10).to_dict("records")

        html = _render_page(total, done, pending, pct, recent_rows, top_h)
        return html


def _render_page(total, done, pending, pct, recent_rows, top_h):
    """產生監控頁面 HTML（純 Python，不依賴 Jinja template）"""
    bar_width = min(int(pct), 100)

    recent_table = ""
    for row in recent_rows:
        recent_table += (
            f"<tr><td>{row.get('date','')}</td>"
            f"<td>{int(row.get('done',0)):,}</td>"
            f"<td>{int(row.get('pending',0)):,}</td>"
            f"<td>{float(row.get('pct',0)):.2f}%</td></tr>"
        )

    top_h_table = ""
    for row in top_h:
        top_h_table += (
            f"<tr><td>{row.get('author_id','')}</td>"
            f"<td>{int(row.get('h_index',0))}</td></tr>"
        )

    return f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <title>Scopus Pipeline 監控</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 30px; background: #f5f5f5; }}
    h1 {{ color: #2c3e50; }}
    .card {{ background: white; border-radius: 8px; padding: 20px; margin: 16px 0;
             box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
    .stat-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }}
    .stat {{ text-align: center; }}
    .stat-val {{ font-size: 2em; font-weight: bold; color: #2980b9; }}
    .stat-label {{ color: #7f8c8d; font-size: 0.9em; }}
    .progress-bar-bg {{ background: #ecf0f1; border-radius: 10px; height: 24px; overflow: hidden; }}
    .progress-bar {{ background: linear-gradient(90deg, #27ae60, #2ecc71);
                     height: 100%; width: {bar_width}%; border-radius: 10px;
                     transition: width 0.5s; display: flex; align-items: center;
                     justify-content: center; color: white; font-weight: bold; font-size: 0.85em; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
    th {{ background: #2c3e50; color: white; }}
    tr:nth-child(even) {{ background: #f9f9f9; }}
  </style>
</head>
<body>
  <h1>📊 Scopus Pipeline 即時監控</h1>

  <div class="card">
    <h2>整體進度</h2>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{total:,}</div><div class="stat-label">總量</div></div>
      <div class="stat"><div class="stat-val" style="color:#27ae60">{done:,}</div><div class="stat-label">已完成</div></div>
      <div class="stat"><div class="stat-val" style="color:#e67e22">{pending:,}</div><div class="stat-label">待下載</div></div>
      <div class="stat"><div class="stat-val" style="color:#8e44ad">{pct:.2f}%</div><div class="stat-label">完成率</div></div>
    </div>
    <br>
    <div class="progress-bar-bg">
      <div class="progress-bar">{pct:.1f}%</div>
    </div>
  </div>

  <div class="card">
    <h2>最近 7 天進度</h2>
    <table>
      <tr><th>日期</th><th>已完成</th><th>待下載</th><th>完成率</th></tr>
      {recent_table if recent_table else '<tr><td colspan="4">尚無資料</td></tr>'}
    </table>
  </div>

  <div class="card">
    <h2>H-index 前 10 名</h2>
    <table>
      <tr><th>Author ID</th><th>H-index</th></tr>
      {top_h_table if top_h_table else '<tr><td colspan="2">尚無資料</td></tr>'}
    </table>
  </div>

  <p style="color:#aaa; font-size:0.8em;">頁面不會自動更新，請手動重新整理（F5）</p>
</body>
</html>
"""


# ── Plugin 註冊 ───────────────────────────────────────────────────────────────
v_appbuilder_view = ScopusMonitorView()
v_appbuilder_package = {
    "name": "Scopus Monitor",
    "category": "Scopus",
    "view": v_appbuilder_view,
}


class ScopusMonitorPlugin(AirflowPlugin):
    name = "scopus_monitor_plugin"
    flask_blueprints = [bp]
    appbuilder_views = [v_appbuilder_package]
