---
name: reels-clipper
description: >
  Cross-platform (macOS & Windows) skill that turns any YouTube video URL or
  local video file into one or more 9:16 vertical educational Reels (Facebook
  Reels / IG Reels / YouTube Shorts) using the speaker's 100% original voice,
  custom or built-in dark-UI backgrounds, Reels safe zones, and chunky
  Traditional Chinese heavy-bold subtitles (特黑粗黑體). Automatically calculates
  multi-part segments by information density (always including a ~30s Teaser
  highlight reel) and lets the user multi-select which segments to batch-export.
---

# Reels Clipper Skill v2（跨平台原音 Reels 自動分段剪輯工作流）

Turns any YouTube URL or local video file into one or more **9:16 vertical Reels (`1080×1920`)** preserving the speaker's **100% original voice**, with:
- **Information-Density Auto-Segmentation** (for short or long episodes) + **automatic ~30-second Highlight Teaser (`Part 0`)**
- **Multi-Select Batch Export** (pick any combination of segments to render in one go)
- **Custom Background Image Support** (user-designed brand backgrounds or built-in dark-UI templates)
- **Cross-Platform macOS & Windows Support** (auto-detects Chrome/Edge, `aac_at` vs. `aac`, `os.devnull`, and Heavy Bold fonts)

---

## Triggering & Execution Mode

- **Default (Two-Stage Confirmation with Multi-Select)**:
  1. Fetch transcript / inspect video and perform **Information-Density Analysis**.
  2. Present the **Segment Proposal Table**:
     - Always includes **`Part 0｜約 30 秒精彩預告（Teaser）`** — fast-cut montage of the 2–4 funniest, punchiest, or most counter-intuitive original-voice lines from the entire episode.
     - Always includes **`全集精華（不分段，單支涵蓋整集核心重點）`** — a single cohesive Reel (~90–120s) compressing all major Knowledge Units of the entire episode into one video.
     - Followed by **`Part 1 .. Part N`** calculated strictly by **effective information density** (see Segmentation Rules below).
  3. Use `ask_question` to let the user choose:
     - **Which segments to export** (`is_multi_select: true` — always listing `Part 0｜30 秒精彩預告`, `全集精華（不分段涵蓋整集）`, and `Part 1..N`, so the user can pick any combination, e.g., Teaser + Full-episode, or Part 1 + Part 3, or All)
     - **Pacing preset** (極短 45–60s / 爆款 60–90s / 完整 90–120s — all 100% original voice; `Part 0` stays ~25–35s)
     - **Visual preset** (精簡高張力 / 極速純圖卡 / 完整多媒體含 1.08x 微加速＋結尾總表收藏卡)
  4. Batch-render and verify every selected segment MP4.
- **Direct Output (`直接輸出` / `一鍵輸出`)**:
  - Skip confirmation and immediately render **Part 0 (30s Teaser) + the top-ranked main segment** (or all segments if the user says `全部直接輸出`) using defaults: `爆款版 60–90s` + `精簡高張力版` + `100% 原音` + `特黑粗黑體`.

---

## Information-Density Segmentation Rules

Do **NOT** slice long videos mechanically every N minutes. Instead:
1. Strip out small talk, off-topic banter, ads, and intros/outros.
2. Identify every standalone **Knowledge Unit** (a complete teaching method, counter-intuitive insight, or vivid case study).
3. Compute recommended segment count `N`:
   - Group **1–3 tightly related Knowledge Units** per standalone Reel (`60–90s` or `90–120s`).
   - Example: a dense 60-min workshop with 12 distinct methods → `Part 0 (30s Teaser)` + `Part 1–5`; a casual 30-min talk with 10 min of banter and 4 core tips → `Part 0 (30s Teaser)` + `Part 1–2` (or 1 complete 4-tip Reel).
4. Always build **`Part 0｜約 30 秒精彩預告（Teaser）`**:
   - Target length: **25–35 seconds** (3–5 rapid original-voice cuts of the most hilarious, surprising, or high-impact moments across the full episode + 2.5s closing hook card `完整版看主影片／點擊收聽`).

---

## Custom Background Specification (`1080 × 1920`)

Users may provide 1 to 3 custom background images (via file path in chat, or placed in `<SKILL_DIR>/assets/`):
- `bg_main` (general content background — dark or low-clutter texture recommended)
- `bg_cover` (optional — opening 3s Hook card background)
- `bg_outro` (optional — closing summary/CTA card background, may include QR code or channel tagline)

**Mandatory Safe Zones for User-Designed Backgrounds**:
- **Canvas**: `1080 × 1920 px` (`PNG` or high-quality `JPG`, `sRGB`)
- **Top Header Zone (`Y: 0–260 px`)**: Reserved for top-left watermark, colored pill badge, progress dots, and section title. Keep dark & clean.
- **Center Stage (`Y: 280–1380 px`, `X: 60–960 px`)**: Main keyword cards & diagrams overlay here. Avoid overly bright/busy patterns.
- **Right Reels Action Column (`X: 960–1080 px`)**: FB/IG like, comment, and share buttons overlap here. Never put logos or text in the bottom-right corner.
- **Bottom Subtitle & Caption Zone (`Y: 1400–1920 px`)**: Heavy-bold subtitle box occupies `Y: 1400–1660 px`; platform captions occupy `Y: 1660–1920 px`.

Pass custom backgrounds to `reels_cli.py render-frames` via `--bg-main`, `--bg-cover`, `--bg-outro` (or per-beat `bg_image` in `storyboard.json`).

---

## Presets & Layout Rules

### Pacing Presets (All 100% Original Voice)
1. **極短快節奏（45–60 秒）**：1 痛點 ＋ 1 案例 ＋ 1 金句（3–4 段原音）。
2. **高密度爆款（60–90 秒，預設）**：前 3 秒倒敘鉤子 ＋ 2–3 招核心原音 ＋ 結尾 3 秒總表收藏卡（6–8 段原音）。
3. **完整精華（90–120 秒）**：保留較完整原音脈絡 ＋ 頂部進度點 ＋ 結尾總表收藏卡（9–12 段原音）。
*(Note: `Part 0 精彩預告` always targets ~25–35 秒 fast montage regardless of preset.)*

### Visual & Motion Presets (All Enforce Reels Safe Zones)
1. **精簡高張力版（預設）**：Reels 安全區 ＋ 卡片只放 **4–8 字關鍵詞**不與粗黑體字幕重複 ＋ 頂部進度點 ＋ 柔和淡入淡出。
2. **極速純圖卡版**：Reels 安全區 ＋ 精簡關鍵詞卡片 ＋ 零額外動效，最快出片。
3. **完整多媒體版**：包含以上全部 ＋ 原音 **`1.08x` 微加速** ＋ 寫實 B-roll（可呼叫 `image-generator`）＋ 結尾 3 秒總表收藏卡。

### Heavy-Bold Subtitles (Cross-Platform 粗黑體)
- Font stack: `'Lantinghei TC Heavy'` (macOS), `'Noto Sans TC Black'`, `'Microsoft JhengHei Bold'` (Windows), `'PingFang TC Semibold'` + `-webkit-text-stroke: 1.4px`.
- Max 14–15 chars per line, max 2 lines, zero orphan-character wraps.
- Anti-duplication: never repeat full subtitle sentences inside the center card.

---

## Step-by-Step Execution Using `scripts/reels_cli.py`

> All script and asset paths below are **relative to this skill's directory** (where this `SKILL.md` resides). When invoking `scripts/reels_cli.py`, resolve it relative to this skill folder so the skill works identically whether installed globally or inside a project workspace on macOS, Windows, or Linux.

Store all intermediate scratch files in `<Artifact Directory Path>/scratch/reels_<id>/` and write final `.mp4` files to the user's active workspace with clear sequential names (e.g., `<Topic>_00_30秒精彩預告.mp4`, `<Topic>_01_<Subtopic>.mp4`).

### Step 1: Fetch Transcript & Metadata
```bash
python3 scripts/reels_cli.py fetch-transcript "<YOUTUBE_URL>" --out-dir "<SCRATCH_DIR>"
```
*(For local video files, read any companion `.srt`/`.vtt` or inspect duration via `ffprobe`.)*

### Step 2: Density Analysis, Segment Proposal & Multi-Select Confirmation
- Analyze `transcript_ms.txt`, calculate **`Part 0 (30s Teaser)`**, **`全集精華（不分段涵蓋整集）`**, and **`Part 1..N`**, and present the table.
- Ask the user with `ask_question` (`is_multi_select: true` for segments, always including `全集精華（不分段涵蓋整集）`) unless `直接輸出` was requested.

### Step 3: Batch Extract, Render & Mux Selected Segments
For each selected segment `<seg>` (with its own subfolder `<SCRATCH_DIR>/<seg>/`):
```bash
python3 scripts/reels_cli.py cut-clips \
  --source "<YOUTUBE_URL_OR_LOCAL_VIDEO>" \
  --clips-json "<SCRATCH_DIR>/<seg>/clips.json" \
  --out-dir "<SCRATCH_DIR>/<seg>" \
  --speed 1.0

python3 scripts/reels_cli.py render-frames \
  --storyboard-json "<SCRATCH_DIR>/<seg>/storyboard.json" \
  --out-dir "<SCRATCH_DIR>/<seg>" \
  [--bg-main "<PATH>"] [--bg-cover "<PATH>"] [--bg-outro "<PATH>"]

python3 scripts/reels_cli.py mux-video \
  --concat-txt "<SCRATCH_DIR>/<seg>/video_concat.txt" \
  --audio "<SCRATCH_DIR>/<seg>/orig_narration.wav" \
  --out "<WORKSPACE_DIR>/<OUTPUT_NAME>.mp4"
```

### Step 4: Mandatory Verification
- Visually inspect 2–3 rendered PNGs via `read_file` to verify safe zones, custom background fit, and zero orphan subtitle wraps.
- Verify `reels_cli.py mux-video` prints `start_time=0.000000` on both streams and audible `mean_volume` (`-18 dB` to `-12 dB`) on both macOS and Windows.
- When re-exporting after edits, always increment the filename suffix (`_v2.mp4`, `_v3.mp4`).

## Sharing & Cross-Platform Prerequisites (macOS & Windows)
- **Required tools**: `python3` (3.9+), `ffmpeg` & `ffprobe` on PATH, `yt-dlp` on PATH (for YouTube URLs), and Google Chrome or Microsoft Edge installed.
- **macOS**: Uses `aac_at` (Apple AudioToolbox) + `Lantinghei TC Heavy`.
- **Windows**: Automatically uses `aac` (`aac_low`, `192k`, `44.1 kHz`) + `os.devnull` (`NUL`) for `volumedetect` + auto-detected Chrome/Edge + `Noto Sans TC Black` / `Microsoft JhengHei Bold`.
