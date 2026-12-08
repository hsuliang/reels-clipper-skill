# Reels Clipper Skill (`reels-clipper` v3.1)

跨平台（macOS / Windows / Linux）Antigravity Agent Skill：只要丟一個 **YouTube 連結** 或 **本地影片檔**，就能自動抓取（或轉錄）字幕、**自動清稿**、依**資訊密度**自動分段，並支援 **預設字卡模式** 與 **完整圖文插畫海報模式（原生自動生圖＋503 自動降級／外部生圖提示詞）**，保留 **100% 原始聲音**批次輸出 9:16 直式 Reels 短影音！

## 功能特色（v3.1 互動優化版）
- **三層字幕備援＋自動清稿**：優先抓 YouTube 內建字幕／本地 `.srt`，無字幕則自動支援 Whisper 轉錄；自動修正辨識錯字與去除字幕贅字。
- **先定方向、再看完整分鏡表（零盲盒確認）**：
  1. 先印出**分段企劃表**（固定包含 `Part 0｜30 秒精彩預告`、`全集精華（不分段）`、`Part 1..N`），一次選完輸出段落、視覺模式與語速。
  2. 直接在對話中印出**對應該模式的完整關鍵影格分鏡表**（不跳遮擋畫面的彈窗），讓使用者舒服看完再確認。
- **兩大視覺模式自由切換**：
  - **A｜系統預設字卡模式**：內建深海軍藍科技 UI ＋ 暖米白字卡 ＋ 頂部進度點 ＋ 底部**特黑粗黑體**字幕，10 秒極速出片。
  - **B1 / B2｜完整圖文插畫海報模式**：
    - 支援 **B1（海報＋底部粗黑體同步字幕，預留底部 28%）** 與 **B2（純海報無動態字幕，預留底部 18%）**。
    - 支援 **① 原生模型逐張自動生圖**（單張排隊＋指數退避重試，大幅降低 503；若仍遇 503 則保留已生圖片，並一次提供**完整 5 張風格鎖定提示詞**讓使用者無縫轉外部工具生成，避免前後畫風割裂）或 **② 直接取得 5 張風格統一的外部生圖提示詞**（適合在 ChatGPT / Midjourney 帶入自己的角色 IP）。
- **100% 原始聲音＋跨平台驗證**：支援 `1.0x` 原速或 `1.08x` 微加速，自動偵測 Chrome / Edge、macOS `aac_at` 與 Windows `aac` 兩階段封裝、橫圖比例防呆，並強制執行 `ffprobe`＋`volumedetect` 確保每支影片都有聲清晰。

## 環境需求
- Python 3.9+
- `ffmpeg` 與 `ffprobe`（已加入系統 PATH）
- `yt-dlp`（處理 YouTube 連結用，已加入系統 PATH）
- Google Chrome 或 Microsoft Edge
- *(選配，處理無字幕影片用)* `faster-whisper` 或 `openai-whisper`

## 安裝方式

### 方法一：直接請 Antigravity 一鍵安裝（推薦）
複製以下提示詞貼到 Antigravity 對話框，它會自動幫你下載安裝並補齊缺少的系統套件（同時支援 macOS 與 Windows）：

```text
請幫我安裝並設定這個 GitHub 上的 Antigravity Skill：https://github.com/hsuliang/reels-clipper-skill
1. 請依我目前的作業系統，將它 clone 或下載安裝到全域 Skills 目錄（macOS/Linux 為 ~/.gemini/config/skills/reels-clipper/；Windows 為 %USERPROFILE%\.gemini\config\skills\reels-clipper\）。
2. 幫我檢查本機是否已安裝 python3、ffmpeg、ffprobe、yt-dlp 與 Chrome/Edge；如果缺少任何套件，請直接幫我用系統套件管理工具安裝完成（macOS 用 Homebrew，Windows 用 winget），安裝後驗證所有指令都能正常執行，並告訴我已經可以開始使用了。
```

### 方法二：手動複製安裝
將整個資料夾下載／複製到 Antigravity 的全域 Skills 目錄即可跨專案使用：
- **macOS / Linux**：`~/.gemini/config/skills/reels-clipper/`
- **Windows**：`%USERPROFILE%\.gemini\config\skills\reels-clipper\`

## 使用方式
在 Antigravity 對話框中直接輸入：
- **標準互動模式（先定方向與模式 → 看完整分鏡表確認 → 預設字卡或 5 張插畫海報）**：
  `幫我把這支影片剪成 Reels：<YouTube 連結或本地影片路徑>`
- **一鍵直接輸出（跳過確認，用預設字卡直出）**：
  `幫我把這支影片直接輸出 Reels：<YouTube 連結或本地影片路徑>`
