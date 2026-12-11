# Meta Muse 手機實作（社區大學 AI 應用課）

講師：林文彬老師。靜態教學網頁（22 頁），無需 build，GitHub Pages 直接發佈；全部使用相對路徑。

- 一頁一張：上一頁／下一頁、頁碼（N / 22）、目錄跳頁；手機左右滑動、鍵盤 ← →；網址 `#14` 直接開第 14 頁
- 第 14、15、18 頁的提示詞各有「一鍵複製」，只複製純提示詞文字；`navigator.clipboard`，不支援時改用 textarea + `execCommand('copy')`（iOS Safari、LINE 內建瀏覽器）
- 響應式：手機直式／平板／電腦皆無橫向捲動；字型微軟正黑體優先（不使用標楷體）
- 內容、備忘稿與圖片取自《Meta Muse 手機實作》投影片 v4；照片皆為 AI 生成示意照片；「※」標記代表介面名稱或功能尚未確認

`tools/build.py` 直接從 pptx 抽出文字與提示詞並產生 `index.html`（會檢查提示詞與備忘稿一致、※ 數量與投影片一致）：`python3 tools/build.py <deck.pptx>`（需要 python-pptx）。
