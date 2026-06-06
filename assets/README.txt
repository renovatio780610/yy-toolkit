================================================================================
English
================================================================================

Place source files in the LOGO folder at the project root:

  系統小工具-LOGO.png  — Header banner logo
  系統小工具-圖標.png  — App / taskbar icon (converted to app.ico)

Sync into this folder (left rounded corners are masked automatically):

  py scripts/sync_logo_assets.py

Corner masking only:

  py scripts/mask_logo_corners.py

Output:

  logo.png     — Shown at the top of the UI (replaces the brand title)
  app-icon.png — Intermediate icon with rounded corners
  app.ico      — PyInstaller icon and runtime taskbar icon

If logo.png is missing, the app falls back to the brand name.

PyInstaller bundles everything in this folder when building the exe.

================================================================================
繁體中文
================================================================================

原始檔請放在專案根目錄的 LOGO 資料夾：

  系統小工具-LOGO.png  — 頂部卡片橫幅 LOGO
  系統小工具-圖標.png  — 執行檔與工作列圖示（會轉成 app.ico）

同步到本資料夾（會自動把左側圓角外多餘方角變透明）：

  py scripts/sync_logo_assets.py

僅處理左圓角：

  py scripts/mask_logo_corners.py

產出：

  logo.png     — 介面頂部顯示（取代品牌大字標題）
  app-icon.png — 圖標去四角後的中間檔
  app.ico      — PyInstaller 打包圖示與執行時工作列圖示（四角圓弧外自動透明）

若未放置 logo.png，程式會改顯示品牌名稱。

打包 exe 時，PyInstaller 會一併包含此資料夾內的檔案。
