# YY Toolkit

**English**

**YY Toolkit** is a Windows 10/11 maintenance utility by YYPC (佑岳科技). It brings Windows Update, Defender, OneDrive, network sharing, local accounts, and system repair into one interface — without digging through Settings, Services, or the registry. The UI supports **17 languages**; switch from the top-right corner.

Full user guide and download: [English (default)](https://yypcapp.com/products/yy-toolkit/) · [繁體中文](https://yypcapp.com/zh-TW/products/yy-toolkit/)

**繁體中文**

**YY Toolkit** 是佑岳科技推出的 Windows 10／11 一鍵維護工具，把更新、防毒、OneDrive、網路共用、本機帳號與系統修復收在同一個介面，不用在設定、服務與登錄編輯器之間來回切換。介面支援 **17 種語言**，右上角即可切換。

完整圖文說明與下載：[繁體中文](https://yypcapp.com/zh-TW/products/yy-toolkit/) · [English（預設）](https://yypcapp.com/products/yy-toolkit/)

---

## Official website · 官網連結（17 languages / 17 種語言）

**English**

The in-app **Visit official website** button and each tab’s **Online guide** link open the product page in the **current UI language**, including the matching section anchor on [yypcapp.com](https://yypcapp.com/).

**繁體中文**

程式內「前往官方網站」與各分頁「線上完整說明」會依**目前介面語言**開啟對應產品頁（含功能區錨點），引流至[佑岳科技官網](https://yypcapp.com/)。

**Product pages / 產品頁：** [English (default)](https://yypcapp.com/products/yy-toolkit/) · [繁體中文](https://yypcapp.com/zh-TW/products/yy-toolkit/) · [简体中文](https://yypcapp.com/zh-CN/products/yy-toolkit/) · [日本語](https://yypcapp.com/ja/products/yy-toolkit/) · [한국어](https://yypcapp.com/ko/products/yy-toolkit/) · [Deutsch](https://yypcapp.com/de/products/yy-toolkit/) · [Español](https://yypcapp.com/es/products/yy-toolkit/) · [Français](https://yypcapp.com/fr/products/yy-toolkit/) · [Italiano](https://yypcapp.com/it/products/yy-toolkit/) · [Português (Brasil)](https://yypcapp.com/pt-BR/products/yy-toolkit/) · [Nederlands](https://yypcapp.com/nl/products/yy-toolkit/) · [Polski](https://yypcapp.com/pl/products/yy-toolkit/) · [Čeština](https://yypcapp.com/cs/products/yy-toolkit/) · [Română](https://yypcapp.com/ro/products/yy-toolkit/) · [Русский](https://yypcapp.com/ru/products/yy-toolkit/) · [Svenska](https://yypcapp.com/sv/products/yy-toolkit/) · [Suomi](https://yypcapp.com/fi/products/yy-toolkit/)

**English (maintainers):** URLs and section anchors live in `branding/website_urls.json` (injected at runtime). After changes, run `python scripts/check_locales.py`.

**繁體中文（維護者）：** 網址與錨點集中於 `branding/website_urls.json`（執行期注入）；變更後執行 `python scripts/check_locales.py`。

---

## About this project · 關於這個專案

**English**

Hi — I'm the author. I'm not a professional programmer, and I honestly can't read the source code myself. What I *do* know is how annoying Windows can be: forced updates, LAN sharing errors, and the long click paths to fix them.

So I asked: *what if AI could be my engineer and help build a one-click tool?*

**Every line of code in this project was written by AI, through back-and-forth discussions with me.** I open-sourced it for full transparency so anyone can review what it does. If something is buggy or poorly written, please open an Issue or send a Pull Request — contributions are welcome!

**How it works under the hood:** For security and auditability, the tool relies on built-in Windows mechanisms (CMD, PowerShell, `sc`, `reg`, and other official admin tools) rather than opaque third-party binaries. That's also why **disabling antivirus is not truly "one click"** — you still need to follow the in-app guide and turn off Tamper Protection in Windows Security before the rest can proceed.

**繁體中文**

哈囉！我是這個專案的作者。老實說，我並不是專業的程式設計師，甚至完全看不懂程式碼——但我被 Windows 的各種惱人問題（自動更新、區域網路錯誤等）折磨了很久。

於是我冒出一個念頭：「能不能靠 AI 當工程師，幫我做一個一鍵解決工具？」

**這個專案 100% 的程式碼，都是我和 AI 討論後由 AI 撰寫的。** 我公開原始碼，是為了保持完全透明，也讓大家能自行檢視安全性。若你發現程式寫得不好、有 Bug，非常歡迎開 Issue 或發 Pull Request 協助改善！

**技術取向：** 為了安全與可審查性，本工具盡可能使用 Windows 內建機制（CMD、PowerShell、`sc`、`reg` 等官方管理方式），避免引入不明來源的外掛或私有二進位。也因此，**關閉防毒無法真正做到「完全一鍵」**——仍須依程式引導，先在 Windows 安全性中手動關閉「防竄改保護」等項目，才能完成後續步驟。

---

## What it does · 功能概覽

**English**

Tab names link to the matching section on the official guide (English examples below; the app switches by language).

| Tab | Purpose |
|-----|---------|
| [**Windows Update**](https://yypcapp.com/products/yy-toolkit/#windows-update) | Stop or restore automatic updates (services, registry, tasks — not just “pause for a few days”) |
| [**Antivirus**](https://yypcapp.com/products/yy-toolkit/#antivirus) | Guided flow to fully disable Defender after turning off Tamper Protection; restore when done (**not recommended long term**) |
| [**Cloud & network**](https://yypcapp.com/products/yy-toolkit/#network-cloud) | Toggle OneDrive; repair LAN file sharing |
| [**Users**](https://yypcapp.com/products/yy-toolkit/#users) | Add/delete local accounts; disable password expiry |
| [**Repair**](https://yypcapp.com/products/yy-toolkit/#repair-tools) | Fix shared-folder error 0x80070035; run `sfc /scannow` |

On launch, the [status bar](https://yypcapp.com/products/yy-toolkit/#overview) shows update, antivirus, OneDrive, sharing, and password state — then open the matching tab to act.

**繁體中文**

各分頁名稱連至官網對應說明區（繁中範例；程式內會依語言自動切換）。

| 分頁 | 用途 |
|------|------|
| [**Windows 更新**](https://yypcapp.com/zh-TW/products/yy-toolkit/#windows-update) | 停止或恢復自動更新（含服務、登錄、排程；非「暫停幾天」） |
| [**防毒**](https://yypcapp.com/zh-TW/products/yy-toolkit/#antivirus) | 依引導關閉竄改防護後，完整停用 Defender；完成後可恢復（**不建議長期關閉**） |
| [**網路與雲端**](https://yypcapp.com/zh-TW/products/yy-toolkit/#network-cloud) | 開關 OneDrive；修復區域網路共用連線 |
| [**使用者**](https://yypcapp.com/zh-TW/products/yy-toolkit/#users) | 新增／刪除本機帳號、取消密碼過期 |
| [**修復工具**](https://yypcapp.com/zh-TW/products/yy-toolkit/#repair-tools) | 修復共用資料夾錯誤 0x80070035；執行 `sfc /scannow` 掃描系統檔 |

程式一開啟，[頂部狀態列](https://yypcapp.com/zh-TW/products/yy-toolkit/#overview)會顯示更新、防毒、OneDrive、網路共用、密碼等目前狀態，再切到對應分頁操作即可。

---

## End-user install · 使用者安裝

**English**

1. Download from the [official page](https://yypcapp.com/products/yy-toolkit/) and extract
2. Run `YY-Toolkit.exe`
3. Allow UAC when prompted (administrator rights required for some actions)

**繁體中文**

1. 從[官方頁面](https://yypcapp.com/zh-TW/products/yy-toolkit/)下載並解壓縮
2. 執行 `YY-Toolkit.exe`
3. 若 Windows 詢問是否允許，請按「是」（需系統管理員權限）

---

## Requirements · 系統需求

**English**

- Windows 10 or 11 (64-bit)
- [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) (usually pre-installed on Windows 11)
- Administrator privileges for some features

**繁體中文**

- Windows 10 或 Windows 11（64 位元）
- [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)（Windows 11 通常已預裝）
- 部分功能需以系統管理員身分執行

---

## Developers · 開發者

### Quick start · 快速開始

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python main.py
```

### Debug in Cursor / VS Code · Cursor 偵錯

**English:** Press `F5` or open **Run and Debug** (`Ctrl+Shift+D`) and choose **Debug: YY Toolkit (main.py)**. This sets `SYSTEM_TOOL_DEBUG=1` (verbose logs, skips UAC relaunch so the debugger stays attached). For full system actions, run Cursor as administrator or use the second launch profile.

**繁體中文：** 按 `F5` 或開啟 **執行與偵錯**（`Ctrl+Shift+D`），選 **Debug: YY Toolkit (main.py)**。會設定 `SYSTEM_TOOL_DEBUG=1`（詳細 log、略過 UAC 重新啟動以免偵錯中斷）。若要測試完整系統操作，請以系統管理員身分執行 Cursor，或改用第二個偵錯設定。

### Build executable · 打包執行檔

**English:** Place branding assets in `LOGO/` (see `assets/README.txt`), then run the commands below. Output: `dist/YY-Toolkit.exe`

**繁體中文：** 將品牌素材放入 `LOGO/`（詳見 `assets/README.txt`），然後執行下列指令。輸出：`dist/YY-Toolkit.exe`

```powershell
build.bat
# or / 或
python scripts/build_release.py
```

### Project structure · 專案結構

```
main.py              Entry point / 程式進入點
webview_app.py       pywebview shell + JS API bridge / pywebview 殼層與 JS API 橋接
backend/             Windows system operations / Windows 系統操作
web/                 HTML/CSS/JS frontend / 前端
locales/             i18n JSON (17 languages) / 多語系 JSON（17 種語言）
branding/            Brand names, exe filename, website URLs / 品牌、exe 檔名、官網 URL
scripts/             Build and locale check tools / 打包與語系檢查工具
```

### Branding · 品牌設定

Edit `branding/default.json` / 編輯 `branding/default.json`：

```json
{
  "names": {
    "zh-TW": "佑岳科技",
    "default": "YYPC"
  },
  "exe_name": "YY-Toolkit",
  "version": "1.0"
}
```

**English:** Optional logo — run `python scripts/sync_logo_assets.py` after adding PNG files to `LOGO/`.

**繁體中文：** 選用 LOGO — 在 `LOGO/` 放入 PNG 後執行 `python scripts/sync_logo_assets.py`。

### Localization · 多語系

- Reference locale / 參考語系：`locales/zh-TW.json`
- Verify keys / 檢查鍵值：`python scripts/check_locales.py`

### Tests · 測試

```powershell
python -m pytest tests/ -q
```

---

## Disclaimer · 免責聲明

**English:** **Please read carefully before use.** By using this tool, you agree to the following.

**繁體中文：** **請在使用前仔細閱讀。** 使用本工具即表示您已理解並同意下列條款。

### Purpose and lawful use · 使用目的與合法性

**English**

This tool is **for personal PC optimization and lawful technical testing only**. The author is **not responsible** if any person or organization uses this project's source code for illegal purposes, malicious tampering, bypassing security controls, unauthorized access to others' systems, or any resulting system damage, data loss, privacy violations, or legal disputes.

**繁體中文**

本工具**僅供個人電腦優化與合法技術測試使用**。任何組織或個人將本開源專案之程式碼用於非法用途、惡意竄改、繞過安全機制、未授權存取他人系統，或造成任何系統損害、資料遺失、隱私侵害或法律糾紛，**本作者概不負責**。

### System changes and security risks · 系統變更與安全風險

**English**

This tool modifies critical Windows settings, including but not limited to: Windows Update, Windows Defender/antivirus, system services, registry keys, local user accounts, and network sharing policies. Misuse may cause:

- Reduced security (e.g. leaving antivirus or updates disabled)
- System instability, boot failures, or broken features
- Data loss with no recovery
- Violation of your organization's security policy or software license terms

**Leaving antivirus disabled long term is strongly discouraged.** If you disable it for installation or testing, re-enable protection as soon as you are done.

**繁體中文**

本工具會修改 Windows 重要設定，包含但不限於：Windows Update、Windows Defender／防毒、系統服務、登錄機碼、本機使用者帳號與網路共用原則。操作不當可能導致：

- 系統安全性降低（例如長期關閉防毒或更新）
- 系統不穩定、無法開機或部分功能異常
- 資料遺失或無法復原
- 違反您所屬組織的資安政策或軟體授權條款

**長期關閉防毒強烈不建議。** 若因安裝或測試需要而暫時停用，請在完成後儘快恢復防毒與更新。

### No warranty · 無保證聲明

**English**

This software is provided **"AS IS"** without warranty of any kind, express or implied, including merchantability, fitness for a particular purpose, non-infringement, error-free operation, or suitability for your environment. The author does not guarantee correct behavior on every Windows version, language, or hardware configuration.

**繁體中文**

本軟體依「**現狀**」（AS IS）提供，不提供任何明示或默示之保證，包括但不限於：適銷性、特定用途適用性、不侵權、無錯誤、不中斷運作或完全符合您的需求。作者不保證本工具在所有 Windows 版本、語系或硬體環境下均能正常運作。

### Limitation of liability · 責任限制

**English**

To the maximum extent permitted by law, the author and contributors shall **not be liable** for any direct, indirect, incidental, special, punitive, or consequential damages arising from use or inability to use this tool (including data loss, business interruption, hardware damage, or third-party claims), even if advised of the possibility of such damages.

**繁體中文**

在法律允許的最大範圍內，作者及貢獻者對因使用或無法使用本工具而產生的任何直接、間接、附帶、特殊、懲罰性或衍生性損害（含資料遺失、業務中斷、設備損壞、第三方索賠等）**均不承擔任何責任**，即使已被告知該等損害有可能發生。

### Your responsibilities · 您的責任

**English**

- Back up important data before use; confirm you are allowed to change the PC
- Use only in environments you control and can restore; get admin approval on shared or corporate machines
- Ensure your use complies with local law and company policy
- This tool is not affiliated with or endorsed by Microsoft

**繁體中文**

- 使用前請自行備份重要資料，並確認您有權修改該電腦
- 僅在可控制、可還原的環境中操作；企業或共用電腦請先取得管理員同意
- 自行判斷操作是否符合當地法律與公司政策
- 本工具與 Microsoft 無關，亦未獲 Microsoft 背書

### Open source and third parties · 開源與第三方

**English**

Source code is public for review but **not** certified by any security audit. If you build, modify, or redistribute this software, you must comply with the [GNU GPL v3.0](LICENSE) and accept related risks yourself.

**繁體中文**

本專案原始碼公開供審查，但不代表已通過任何安全認證。您自行編譯、修改或再發布時，須遵守 [GNU GPL v3.0](LICENSE) 授權條款，並自行承擔相關風險。

---

## License · 開源授權

**English**

This project is licensed under the **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** (not MIT; not AGPL).

- You may use, study, modify, and redistribute this program
- If you **distribute** a modified version (including compiled binaries), you must release the complete corresponding source under **GPL-3.0**
- This is a local desktop utility, so GPL-3.0 applies rather than AGPL; evaluate AGPL yourself if you offer a modified version as a network service with source-distribution obligations

Full text: [LICENSE](LICENSE) or the [official GPL v3 page](https://www.gnu.org/licenses/gpl-3.0.html).

**繁體中文**

本專案採 **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** 授權（非 MIT、非 AGPL）。

- 您可自由使用、研究、修改與再發布本程式
- 若您修改並**發布**本程式（含提供編譯後的二進位檔），須以 **GPL-3.0** 公開修改後的完整原始碼
- 本專案為本機桌面工具，故採 GPL-3.0 而非 AGPL；若您將修改版以網路服務形式提供且需源碼義務，請自行評估是否適用 AGPL

完整條文見 [LICENSE](LICENSE) 或 [GNU GPL v3 官方說明](https://www.gnu.org/licenses/gpl-3.0.html)。
