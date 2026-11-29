# Global Risk Intelligence Monitor

全球新興風險情報與市場監控系統，供證券商風管每日檢視。作者 **RMSecfb**。

```sh
python -m pip install -r requirements.txt
python -m monitor init
python -m unittest discover -s tests
```

[架構](ARCHITECTURE.md) · [路線圖](ROADMAP.md) · [版本紀錄](CHANGELOG.md) · [部署](DEPLOYMENT.md)

```sh
python -m monitor market --start 2000-01-01 --end 2026-11-29
```

市場回溯保存至本機 `data/risk.duckdb` 和 `data/risk.parquet`。FRED 系列有各自起訖；第三方授權及尚未接通的指標列在設定檔。此處下載的是現行版本。

預覽網站前先產生 JSON，再啟動本機伺服器。請自行確認要發布的序列授權。

```sh
python -m monitor publish --allow-series SOFR IORB SOFR-IORB
python -m http.server 8000 --directory site
```

`python -m monitor archive` 可匯入已查核的首批歷史研究及來源證據。

- `python -m monitor november` 重跑 [2026 年 11 月案例](NOVEMBER_2026.md)。
- 設定 `OPENAI_API_KEY`、`OPENAI_MODEL` 後，可用 `python -m monitor extract --article-url URL --excerpt TEXT_FILE` 分析經授權的本機摘錄。輸出供人工覆核，僅將建議指標存入待驗證區。
`python -m monitor feeds --start 2026-06-01 --end 2026-11-29` 讀取 BIS 官方 RSS，回報實際涵蓋日期。這些條目只有來源中繼資料，尚無覆核證據時不列為已確認風險。

本次實測取得 137,653 筆市場觀察值，涵蓋 33 項序列。官方研究人工審閱 5 份、9 則證據，另取得 23 筆 BIS RSS 中繼資料，RSS 實際覆蓋 2026-10-19 至 2026-11-27。

已有授權資料與發布時點時，可用 `python -m monitor import-vintages --csv PATH` 匯入。CSV 欄位為 `id,observed_on,released_at,value,source_url`。指標 ID 必須已登錄，發布時間須含時區且經來源確認。請把 CSV 放在已忽略的本機 `data/`。使用 `python -m monitor replay --as-of 2026-11-18T06:37:00+08:00` 依當時已發布的版本重播。
