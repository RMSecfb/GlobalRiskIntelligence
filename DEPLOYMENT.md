# 部署與驗收

## GitHub Actions 與 Cloudflare Pages

1. 建立 Cloudflare Pages Direct Upload 專案，production branch 使用 `main`。
2. 在此 repository 的 Actions Secrets 設定 `CLOUDFLARE_API_TOKEN`（Pages Edit）與 `CLOUDFLARE_ACCOUNT_ID`。
3. 在 Actions Variables 設定 `CLOUDFLARE_PAGES_PROJECT`。確認來源條款後，將核准的指標 ID 以空格分隔設定為 `APPROVED_SERIES`。含空格的 ID 目前僅能經本機 CLI 逐項加引號傳入，且僅在已取得資料時有效。
4. 先手動執行 `Update risk monitor`。檢查品質日誌、Pages 最新成功時間及資料日期，再開啟 Worker。若未設定 Pages 專案，流程只跑資料更新與 JSON 產生。
5. 遇到來源錯誤或超過目前 14 日新鮮度檢查，整批重試一次。持續失敗時保留上次成功發布的網站，並在 Actions 判定失敗。更新執行時限 43 分鐘。43 分鐘只計 job 執行時間，排隊延遲另計。

該流程的 DuckDB／Parquet 只在執行環境暫存。若要累積可重播的歷史版本，需另接經核准的私人持久儲存與歷史發布時間來源。網站預設公開，資料庫、原始文件、金鑰和未覆核模型輸出不發布。

## Cloudflare Workers Cron

在 `cloudflare` 目錄設定 Worker Secret `GITHUB_ACTIONS_TOKEN`。以 RMSecfb 建立只適用於 GlobalRiskIntelligence、具 Actions Write 權限的 fine-grained token。

```sh
cd cloudflare
npx wrangler@4 secret put GITHUB_ACTIONS_TOKEN
npx wrangler@4 deploy
```

`37 22 * * *` 是 UTC 排程，對應台北次日 06:37。Worker 重送暫時性網路錯誤、HTTP 429 或 5xx。Worker 的成功代表 GitHub 接收 dispatch，更新及部署結果在 Actions 查核。完成一次實際排程後，確認台北 07:30 前完成。

參考 [Cloudflare Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/) 與 [GitHub workflow dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)。
