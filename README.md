# Hakka Commute 客語通

為忙碌上班族設計的客語微學習 Web App。使用 Flask、SQLite、原生 JavaScript 與 Tailwind CDN，支援手機優先版面、語音合成、錄音互動、通勤靜音拼圖、闖關與客友社群。

## 本地啟動

需要 Python 3.11。

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

瀏覽 http://127.0.0.1:5000。第一次啟動會自動建立 `hakka.db`、資料表與展示種子資料。可用 `DATABASE_PATH` 環境變數指定 SQLite 檔案位置。

## 部署至 Render

1. 將整個專案推送到 GitHub。
2. 在 Render 選擇 **New → Blueprint**，連接該 GitHub repository。
3. Render 會讀取 `render.yaml`，以 `pip install -r requirements.txt` 建置並以 `gunicorn app:app` 啟動。
4. 完成後即可由 Render 提供的網址開啟。

SQLite 資料庫放在服務檔案系統。每次建立新資料庫時會自動播入展示資料；Render 免費或無持久磁碟的服務在重啟／重新部署後可能重置使用者資料。正式長期保存請掛載 Render Persistent Disk 並將 `DATABASE_PATH` 設為磁碟掛載路徑下的檔案。

## 功能

- 每日情境卡，四縣腔／海陸腔切換與瀏覽器語音播放
- 靜音模式改用詞彙點選拼句
- 新詞闖關、Combo 回饋、經驗值寫入 SQLite
- 長輩來電情境、三種回答難度、按住錄音與鼓勵回饋
- 匿名客友貼文、按讚與即時新增
