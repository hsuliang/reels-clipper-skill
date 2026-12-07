# Reels Clipper Skill (`reels-clipper`)

跨平台（macOS / Windows / Linux）Antigravity Agent Skill：只要丟一個 **YouTube 連結** 或 **本地影片檔**，就能自動保留**100% 原始聲音**，依**資訊密度**自動分段（固定附贈 **30 秒精彩預告** 與 **不分段全集精華** 選項），套用自訂或內建深色 UI 底圖與**特黑粗黑體**字幕，批次輸出 9:16 直式 Reels 短影音。

## 功能特色
- **100% 原始聲音剪輯**：直接擷取原片精華句，支援 `1.0x` 原速或 `1.08x` 微加速，內建防爆音微淡入淡出與響度標準化。
- **資訊密度自動分段 ＋ 30 秒精彩預告（Part 0）**：自動排除寒暄與離題段落，提供 `Part 0 30秒預告`、`全集精華（不分段）`、`Part 1..N` 讓使用者**複選批次輸出**。
- **自訂 9:16 品牌底圖**：支援 `--bg-cover`（開場）、`--bg-main`（內文）、`--bg-outro`（結尾收藏卡），或直接將 `bg_cover.png` / `bg_main.png` / `bg_outro.png` 放入 `assets/` 資料夾自動套用。
- **嚴守 Reels 安全區 ＋ 特黑粗黑體**：避開 FB/IG 右側互動鈕與底部文案列，卡片精簡關鍵詞不與粗黑體字幕重複。
- **macOS ＋ Windows 跨平台相容**：自動偵測 Chrome / Edge、macOS `aac_at` 與 Windows `aac` 兩階段封裝、跨平台 `ffprobe`＋`volumedetect` 音訊驗證。

## 環境需求
- Python 3.9+
- `ffmpeg` 與 `ffprobe`（已加入系統 PATH）
- `yt-dlp`（處理 YouTube 連結用，已加入系統 PATH）
- Google Chrome 或 Microsoft Edge

## 安裝方式
將整個資料夾複製到 Antigravity 的全域 Skills 目錄即可跨專案使用：
- **macOS / Linux**：`~/.gemini/antigravity/skills/reels-clipper/`
- **Windows**：`%USERPROFILE%\.gemini\antigravity\skills\reels-clipper\`

## 使用方式
在 Antigravity 對話框中直接輸入：
- **兩段式確認（預設，可複選分段與風格）**：
  `幫我把這支影片剪成 Reels：<YouTube 連結或本地影片路徑>`
- **一鍵直接輸出**：
  `幫我把這支影片直接輸出 Reels：<YouTube 連結或本地影片路徑>`
- **搭配自訂底圖**：
  `幫我把這支影片剪成 Reels：<YouTube 連結>，底圖在工作資料夾中`
