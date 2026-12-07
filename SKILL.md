---
name: reels-clipper
description: >
  Cross-platform (macOS & Windows) skill that turns any YouTube video URL or
  local video file into one or more 9:16 vertical educational Reels (Facebook
  Reels / IG Reels / YouTube Shorts) using the speaker's 100% original voice,
  plug-and-play custom or built-in backgrounds, optional character-referenced
  9:16 illustrations, Reels safe zones, and chunky Traditional Chinese
  heavy-bold subtitles (特黑粗黑體). Automatically calculates multi-part segments
  by information density (always including a ~30s Teaser and a single Full-Episode
  option) and lets the user multi-select which segments to batch-export.
---

# Reels Clipper Skill v2.1（跨平台原音 Reels 自動分段與插畫剪輯工作流）

Turns any YouTube URL or local video file into one or more **9:16 vertical Reels (`1080×1920`)** preserving the speaker's **100% original voice**, with:
- **Information-Density Auto-Segmentation** + **~30s Highlight Teaser (`Part 0`)** + **Single Full-Episode Option (`全集精華`)**
- **Multi-Select Batch Export** (pick any combination of segments in one turn)
- **Plug-and-Play Brand Assets (`assets/`)** — works out-of-the-box with zero assets (built-in dark-UI templates), or automatically adopts the user's own `character_ref.png`, `bg_cover/main/outro`, and `assets/scenes/`
- **Style Lock, Aspect-Ratio Guard & 503 Graceful Fallback Chain** — never mixes clashing styles, never crops landscape images into 9:16, and handles image-generation 503 capacity limits transparently
- **Cross-Platform macOS & Windows Support** (auto-detects Chrome/Edge, `aac_at` vs. `aac`, `os.devnull`, and Heavy Bold fonts)

---

## Triggering & Execution Mode

- **Default (Two-Stage Confirmation with Multi-Select)**:
  1. Fetch transcript / inspect video and perform **Information-Density Analysis**.
  2. Present the **Segment Proposal Table**:
     - Always includes **`Part 0｜約 30 秒精彩預告（Teaser）`** (~25–35s rapid montage of the 2–4 punchiest original-voice lines).
     - Always includes **`全集精華（不分段，單支涵蓋整集核心重點）`** (~90–120s single cohesive Reel).
     - Followed by **`Part 1 .. Part N`** calculated strictly by **effective information density**.
  3. Use `ask_question` to let the user choose:
     - **Which segments to export** (`is_multi_select: true`)
     - **Pacing preset** (`極短 45–60s` / `爆款 60–90s` / `完整 90–120s` — all 100% original voice; `Part 0` stays ~25–35s)
     - **Visual preset** (4 options below)
  4. Batch-render and verify every selected segment MP4.
- **Direct Output (`直接輸出` / `一鍵輸出`)**:
  - Skip confirmation and immediately render **Part 0 (30s Teaser) + top main segment** (or all segments if `全部直接輸出`) using defaults: `爆款版 60–90s` + `精簡高張力版` + `100% 原音` + `特黑粗黑體`.

---

## Information-Density Segmentation Rules

Do **NOT** slice long videos mechanically every N minutes:
1. Strip out small talk, off-topic banter, ads, and intros/outros.
2. Identify every standalone **Knowledge Unit** (a complete method, counter-intuitive insight, or vivid case study).
3. Group **1–3 tightly related Knowledge Units** per standalone Reel (`60–90s` or `90–120s`).
4. Always build **`Part 0｜約 30 秒精彩預告（Teaser）`**: 25–35 seconds (3–5 rapid original-voice cuts + 2.5s closing CTA card).

---

## Plug-and-Play Brand Assets (`assets/` — Completely Decoupled)

This skill works with **zero custom images** out of the box (using built-in dark navy grid/radar CSS). Users who want their own brand identity or mascot simply drop files into `assets/` (ignored by `.gitignore` so personal IP is never pushed to GitHub) or pass them in chat:
- `assets/character_ref.png` — Optional clean character/mascot reference (white/transparent background, single character) used when generating consistent character-led illustrations.
- `assets/bg_cover.png` / `bg_main.png` / `bg_outro.png` — Optional `1080×1920` brand backgrounds.
- `assets/scenes/*.png` (or `.jpg`) — Optional reusable library of `9:16` vertical no-text illustrations (e.g., thinking, lightbulb, classroom, magnifying glass, thumbs-up) for instant, zero-503 reuse.

**Mandatory Safe Zones for 9:16 Backgrounds & Generated Scenes**:
- **Top `0%–24%` (`Y: 0–460 px`)**: Reserved for watermark, pill badge, progress dots, and section title.
- **Center `24%–66%` (`Y: 460–1260 px`, left/right `12–15%` margin)**: Primary subject / character / card stage; clear of the right-edge FB/IG action column (`X: 960–1080 px`).
- **Bottom `66%–100%` (`Y: 1260–1920 px`)**: Reserved for heavy-bold subtitle box (`Y: 1400–1660 px`) and platform captions (`Y: 1660–1920 px`).

---

## Visual Presets, Style Lock & 503 Fallback Protocol

### 4 Visual Presets (All Enforce Reels Safe Zones & Heavy Bold Subtitles)
1. **精簡高張力版（預設）**：Reels 安全區 ＋ 4–8 字精簡關鍵詞卡片（不與粗黑體字幕重複）＋ 頂部進度點 ＋ 柔和淡入淡出。
2. **極速純圖卡版**：Reels 安全區 ＋ 精簡關鍵詞卡片 ＋ 零額外動效，最快出片。
3. **插畫字卡混血版**：在核心亮點卡片上半部嵌入 **16:9 無字情境插畫**（有 `character_ref.png` 則鎖定角色畫風），下半部疊加精準繁體大字 ＋ `1.08x` 微加速 ＋ 結尾 3 秒總表收藏卡。
4. **滿版 9:16 插畫壓字版（免底圖）**：直接以 **9:16 直式無字情境插畫** 鋪滿全螢幕（中央淨空給主角演戲，不壓漂浮白卡），上下加上柔和深色漸層遮罩壓頂部大標與底部粗黑體字幕（有 `character_ref.png` 時自動鎖定單一主角，並固定 `1 招共用 1 張圖` 控管生圖量）。

### Style Lock & Aspect-Ratio Guard (Mandatory)
- **Strict Style Lock**: Never mix photorealistic photos into an illustrated mode (or vice versa).
- **Aspect-Ratio Guard**: `scripts/reels_cli.py` automatically inspects every image's pixel dimensions. Landscape images (`width > height`) are **never** stretched/cropped to full-bleed 9:16 (`background-size: cover`); they are automatically framed inside a safe 16:9 card box so faces/subjects are never sliced off.
- **Zero Text in AI Images**: Every image-generation prompt MUST specify `STRICTLY NO text, NO letters, NO numbers, NO watermarks` and `ONLY ONE mascot character` when using `character_ref.png`.

### 503 Capacity Error Protocol & 4-Tier Graceful Fallback Chain
If the image-generation service returns `503 UNAVAILABLE`:
1. **Never substitute a clashing photorealistic image silently.**
2. Inform the user which frame(s) hit `503` and offer:
   - **(A) Wait 20–30s and retry** (or provide the exact prompt so the user can generate it externally), OR
   - **(B) Immediately proceed with the 4-Tier Graceful Fallback Chain**:
     1. Newly generated `9:16` scene illustration (with `character_ref.png` if present)
     2. Matching reusable `9:16` scene from `assets/scenes/`
     3. User's custom `assets/bg_main.png` + crisp keyword card / custom SVG vector diagram
     4. Built-in dark navy technical grid / golden radar CSS background + cream keyword card / custom SVG vector diagram (zero-asset default)

---

## Step-by-Step Execution Using `scripts/reels_cli.py`

> All script and asset paths below are **relative to this skill's directory** (where this `SKILL.md` resides). Resolve `scripts/reels_cli.py` relative to this skill folder so the skill works identically on macOS, Windows, and Linux.

Store intermediate scratch files in `<Artifact Directory Path>/scratch/reels_<id>/` and write final `.mp4` files to the user's active workspace.

### Step 1: Fetch Transcript & Metadata
```bash
python3 scripts/reels_cli.py fetch-transcript "<YOUTUBE_URL>" --out-dir "<SCRATCH_DIR>"
```

### Step 2: Density Analysis, Segment Proposal & Multi-Select Confirmation
- Calculate **`Part 0 (30s Teaser)`**, **`全集精華（不分段涵蓋整集）`**, and **`Part 1..N`**.
- Ask the user via `ask_question` (`is_multi_select: true` for segments) unless `直接輸出` was requested.

### Step 3: Batch Extract, Render & Mux Selected Segments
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
- Visually inspect 2–3 rendered PNGs via `read_file` to verify safe zones, character framing, zero landscape cropping, and zero orphan subtitle wraps.
- Verify `reels_cli.py mux-video` prints `start_time=0.000000` on both streams and audible `mean_volume` (`-18 dB` to `-12 dB`) on both macOS and Windows.
- Always increment the filename suffix (`_v2.mp4`, `_v3.mp4`) when re-exporting after edits.

## Cross-Platform Prerequisites (macOS & Windows)
- `python3` (3.9+), `ffmpeg` & `ffprobe` on PATH, `yt-dlp` on PATH, Google Chrome or Microsoft Edge.
- **macOS**: Uses `aac_at` (Apple AudioToolbox) + `Lantinghei TC Heavy`.
- **Windows**: Automatically uses `aac` (`aac_low`, `192k`, `44.1 kHz`) + `os.devnull` (`NUL`) + auto-detected Chrome/Edge + `Noto Sans TC Black` / `Microsoft JhengHei Bold`.
