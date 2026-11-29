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
