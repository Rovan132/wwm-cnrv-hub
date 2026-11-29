# 5 分鐘設定 Google 雲端同步（OAuth 2.0 + Google Sheets）

本指南將帶您在 5 分鐘內免費啟用 **燕雲十六聲．江湖助手 WWM_CnRV** 的「☁ Google 雲端同步」功能。  
所有資料僅在您的電腦與您個人的 Google Drive 之間直接同步，**零伺服器成本、零第三方資料收集**。

---

## 步驟 1：免費啟用 GitHub Pages 託管隱私權政策 (`docs/privacy.html`)

本資料夾已內建符合 Google OAuth 審核規範的中英雙語隱私權政策網頁 [`docs/privacy.html`](./docs/privacy.html)（您可先將最下方的 `[your-contact-email@example.com]` 替換為您的聯絡信箱或 GitHub Issues 網址）。

1. 將 `github-codes-hub`（含 `docs/privacy.html`）推送至您的公開 GitHub 倉庫。
2. 開啟 GitHub 倉庫頁面，前往 **Settings → Pages**。
3. 在 **Build and deployment → Source** 選擇 **Deploy from a branch**。
4. Branch 選擇 **`main`**，資料夾選擇 **`/docs`**，點擊 **Save**。
5. 等待約 1～2 分鐘，即可透過以下網址開啟您的隱私權政策網頁（請先複製此網址，步驟 3 會用到）：
   ```text
   https://<你的GitHub帳號>.github.io/<你的倉庫名>/privacy.html
   ```

---

## 步驟 2：在 Google Cloud Console 啟用 Drive API 與 Sheets API

1. 前往 [Google Cloud Console](https://console.cloud.google.com/) 並登入您的 Google 帳號。
2. 點擊左上角專案選單 → **新增專案（New Project）**，輸入專案名稱（例如 `WWM-CnRV-Sync`）並建立。
3. 切換至剛建立的專案後，前往左側選單 **API 和服務（APIs & Services）→ 程式庫（Library）**。
4. 分別搜尋並點擊 **啟用（Enable）** 以下兩個 API：
   - **Google Drive API**
   - **Google Sheets API**

---

## 步驟 3：設定 OAuth 同意畫面（OAuth Consent Screen）

1. 在左側選單前往 **API 和服務 → OAuth 同意畫面（OAuth consent screen）**（或新版介面 **Google Auth Platform → Branding / Audience**）。
2. **使用者類型（User Type）** 選擇 **外部（External）** → 建立。
3. 填寫基本資訊：
   - **應用程式名稱**：`燕雲十六聲．江湖助手 WWM_CnRV`
   - **使用者支援電子郵件**：選擇您的 Gmail
   - **應用程式隱私權政策連結（Privacy policy link）**：貼上步驟 1 產生的網址  
     `https://<你的GitHub帳號>.github.io/<你的倉庫名>/privacy.html`
   - **開發人員聯絡資訊**：填寫您的 Gmail
4. 前往 **資料存取權 / 範圍（Scopes / Data Access）** → 點擊 **新增或移除範圍（Add or remove scopes）**，勾選並儲存以下 4 個最小權限：
   - `openid`
   - `.../auth/userinfo.email`（`email`）
   - `.../auth/userinfo.profile`（`profile`）
   - `https://www.googleapis.com/auth/drive.file`（僅限本程式建立／開啟的單一檔案，**非敏感限制級權限**）
5. **（個人自用免審核技巧）** 在 **對象 / 測試使用者（Test users）** 中點擊 **Add users**，加入您自己的 Gmail（以及同遊親友的 Gmail，最多 100 位）。
   > 若未來希望公開給所有玩家使用，只要已填寫上述 `privacy.html` 連結，點擊 **發布應用程式（Publish App）** 即可；`drive.file` 屬於非受限範圍，審核流程非常快速。

---

## 步驟 4：建立桌面應用程式 OAuth 用戶端並貼入 WWM_CnRV

1. 前往左側選單 **API 和服務 → 憑證（Credentials）**（或 **Google Auth Platform → Clients**）。
2. 點擊上方 **+ 建立憑證（Create Credentials）→ OAuth 用戶端 ID（OAuth client ID）**。
3. **應用程式類型（Application type）** 務必選擇：**桌面應用程式（Desktop app）**。
4. 名稱可填 `WWM_CnRV Desktop`，點擊 **建立（Create）**。
5. 畫面會顯示您的 **用戶端 ID（Client ID）** 與 **用戶端密鑰（Client Secret）**，請複製保存。
6. 開啟 **燕雲十六聲．江湖助手 WWM_CnRV**：
   - 切換至 **「🎁 兌換碼」** 分頁。
   - 展開上方的 **「☁ Google 雲端同步」** 面板 → 點擊 **「⚙ OAuth 憑證設定」**。
   - 貼上剛才複製的 **Client ID** 與 **Client Secret** → 點擊 **「儲存憑證」**。
   - 點擊 **「登入 Google」**，系統將自動開啟預設瀏覽器完成 OAuth 2.0 PKCE 授權！
7. 授權完成返回主程式後，點擊 **「✨ 自動建立雲端表單」**（或貼上既有 Google 試算表網址點擊 **「綁定既有表單」**），即可享受多角色兌換碼自動雙向同步！

---

## 常見問題

- **Q：登入時瀏覽器顯示「Google 尚未驗證這個應用程式」？**  
  A：當 OAuth 同意畫面處於「測試（Testing）」狀態時屬於正常現象。只要您在步驟 3 已將自己的 Gmail 加入「測試使用者」，點擊畫面左下角的 **進階（Advanced）→ 前往「燕雲十六聲．江湖助手 WWM_CnRV」（不安全）** 即可完成個人授權。
- **Q：權杖安全嗎？會不會被其他人看到？**  
  A：本程式使用 Windows 內建 **DPAPI（`DataProtectionScope.CurrentUser`）** 將授權權杖加密存放於本機 `config/google_token.dat`，僅限當前 Windows 帳號解密，絕不以明文儲存，也不會傳送至任何第三方伺服器。
- **Q：如何隨時解除綁定或撤銷權限？**  
  A：可隨時在程式內點擊 **「解除綁定 / 登出」**，或前往 [Google 帳號權限管理頁面](https://myaccount.google.com/permissions) 移除存取權限。
