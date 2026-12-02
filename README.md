# 隨機配對抽籤網站

10 個姓名隨機抽取，抽出後即剔除，同一瀏覽器只能抽一次。

## 姓名名單
Alex, 603, Lily, Ernest, Mac, ToTo, Carmen, Ann, Kenny, Cindy

## 本地測試

```bash
pip install -r requirements.txt
python app.py
```

打開瀏覽器訪問 http://localhost:5000

## 部署到免費主機（推薦 Render）

1. 把整個資料夾上傳到 GitHub 倉庫
2. 到 [render.com](https://render.com) 註冊並登入
3. New → Web Service → 連接你的 GitHub 倉庫
4. 設定：
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
5. 環境變數（可選）：
   - `SECRET_KEY`：任意長字串
   - `ADMIN_PASSWORD`：重設名單用的密碼（預設 reset123）
6. 部署完成後會得到一個網址，把網址給 10 個人即可使用

## 重設名單（抽完後想重來）

發送 POST 請求到 `/reset`，JSON body：

```json
{ "password": "reset123" }
```

可用 curl：

```bash
curl -X POST https://你的網址/reset \
  -H "Content-Type: application/json" \
  -d '{"password":"reset123"}'
```

## 注意事項

- 防止重複是用瀏覽器 Cookie / Session，清除 Cookie 或換瀏覽器仍可再抽（適合熟人小範圍使用）。
- 10 人同時使用完全沒問題。
- 名單存在 `names.txt`，重設會恢復原始 10 人。
