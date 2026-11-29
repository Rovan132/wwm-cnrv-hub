# 燕雲十六聲｜兌換碼自動聚合中心 (GitHub Codes Hub)

專為 **燕雲十六聲．江湖助手 (`WWM_CnRV`)** 打造的零成本、免伺服器兌換碼自動同步倉庫。  
使用純 Python 3 標準函式庫 + GitHub Actions，每 2 小時自動從多來源抓取、去重、自動過期並產出標準 `codes.json`，單一來源掛點也不會中斷流程。

---

## 三步驟快速部署

### 步驟 1：上傳到 GitHub
1. 前往 GitHub 建立一個新的 **Public** 倉庫（例如 `wwm-codes-hub`）。
2. 將本資料夾所有檔案推送上去：
   ```bash
   git init
   git add .
   git commit -m "init: WWM redeem codes hub"
   git branch -M main
   git remote add origin https://github.com/<你的帳號>/<你的倉庫名>.git
   git push -u origin main
   ```

### 步驟 2：啟用 GitHub Actions（與選配 Discord 通知）
1. 進入倉庫的 **Settings → Actions → General → Workflow permissions**，確認已勾選 **Read and write permissions** 並儲存。
2. 切換到 **Actions** 分頁，點選 **Sync WWM Redeem Codes → Run workflow** 立即測試一次（之後會每 2 小時自動執行）。
3. **（選配）新序號 Discord 通知**：  
   前往 **Settings → Secrets and variables → Actions → New repository secret**，新增：
   - Name：`DISCORD_WEBHOOK_URL`
   - Secret：貼上你的 Discord 頻道 Webhook 網址  
   只要偵測到新有效序號，就會自動發送金色 Embed 卡片通知。

### 步驟 3：貼上網址到「燕雲十六聲．江湖助手 WWM_CnRV」
將以下任一條 `codes.json` 網址貼進 **燕雲十六聲．江湖助手 WWM_CnRV** 的兌換碼來源設定即可：

- **GitHub Raw（即時更新）**：
  ```text
  https://raw.githubusercontent.com/<你的帳號>/<你的倉庫名>/main/codes.json
  ```
- **jsDelivr CDN（連線更穩、加速快取）**：
  ```text
  https://cdn.jsdelivr.net/gh/<你的帳號>/<你的倉庫名>@main/codes.json
  ```

---

## 進階自訂

- **手動新增／強制過期序號**：直接編輯 `manual_codes.json`，在 `active` 或 `expired` 陣列填入字串（如 `"NEWCODE2026"`）或物件（`{ "code": "NEWCODE2026", "expiresAt": "2026-12-31T23:59:59Z" }`）。手動設定優先權最高。
- **擴充備援來源**：編輯 `sources.json`，將內建的 `json_api` 或 `html_regex` 範例改為 `"enabled": true` 並填入網址，30 秒即可接入社群或 Wiki 備援。
