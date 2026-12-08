---
name: reels-clipper
description: >
  Cross-platform (macOS & Windows) skill that turns any YouTube video URL or
  local video file into one or more 9:16 vertical educational Reels (Facebook
  Reels / IG Reels / YouTube Shorts) using the speaker's 100% original voice.
  Supports no-caption Whisper fallback, mandatory transcript cleaning,
  information-density auto-segmentation (including a ~30s Teaser and single
  Full-Episode option) with multi-select export, keyframe storyboard approval,
  and two clean visual paths: (A) Built-in Dark-UI Card Mode, or (B) Complete
  9:16 Illustrated Poster Mode (generates 5 tailored infographic poster prompts
  with safe-zone margins for the user to generate in ChatGPT/Midjourney and drop
  in, with optional bottom heavy-bold subtitles).
---

# Reels Clipper Skill v3.0（跨平台原音 Reels 收斂版工作流）

Turns any YouTube URL or local video file into one or more **9:16 vertical Reels (`1080×1920`)** preserving **100% original voice**, with a clean, zero-friction, cross-platform workflow for macOS and Windows.

---

## Converged End-to-End Pipeline

### Step 1: Fetch Subtitles & Metadata (with 3-Tier No-Caption Fallback)
1. **YouTube URL**: Run `python3 scripts/reels_cli.py fetch-transcript "<YOUTUBE_URL>" --out-dir "<SCRATCH_DIR>"` (fetches manual zh-TW/zh captions first, then auto-generated ASR captions).
2. **Local Video File**: Check for companion `.srt` / `.vtt` in the same folder.
3. **If No Captions Exist**:
   - Check if `mlx-whisper`, `faster-whisper`, or `openai-whisper` is installed locally; if present, run `python3 scripts/reels_cli.py transcribe "<SOURCE>" --out-dir "<SCRATCH_DIR>"` to generate millisecond-accurate `transcript_ms.txt`.
   - If none is installed, ask the user whether to **(A) auto-install `faster-whisper` / `openai-whisper` and transcribe**, or **(B) let the user paste a transcript / `.srt` file**.

### Step 2: Mandatory Auto-Cleaning (自動清稿)
Before planning segments or subtitles:
- Fix ASR homophone typos (e.g., place names, proper nouns, domain terms).
- Strip verbal filler words (`那個`、`就是`、`然後`、`嗯`) from **display subtitles** while keeping the exact millisecond timestamps of the original spoken audio intact.

### Step 3: Information-Density Segmentation & Multi-Select Confirmation
Do **NOT** slice long videos mechanically every N minutes. Strip small talk/ads, identify standalone Knowledge Units, and present a **Segment Proposal Table** always containing:
- **`Part 0｜約 30 秒精彩預告（Teaser）`** (~25–35s rapid montage of the 3–5 punchiest original-voice lines).
- **`全集精華（不分段，單支涵蓋整集核心重點）`** (~90–120s single cohesive Reel).
- **`Part 1 .. Part N`** (independent topic segments sized by effective information density).

Unless the user said **`直接輸出`** (which skips confirmation and renders defaults), use `ask_question` (`is_multi_select: true`) to let the user pick which segments to batch-export (and pacing speed `1.0x` vs. `1.08x`).

### Step 4: Keyframe Storyboard Approval (關鍵影格分鏡表確認)
For the selected segment(s), present a concise **Keyframe Storyboard Table** (beat timeline, original-voice timestamps, cleaned heavy-bold subtitles, and visual focus) so the user can review/adjust lines **before** any visual rendering or image prompting happens.

### Step 5: Visual Mode Selection (二選一分流)
Ask the user to pick one of two clean visual paths:

#### Path A: 系統預設字卡樣式（Built-in Dark-UI Cards — Fast 10s Render）
- Uses built-in dark navy technical grid / golden radar CSS (or optional user backgrounds in `assets/bg_cover|main|outro.png`) + cream keyword cards (4–8 chars, never duplicating full subtitles) + top pill & progress dots + bottom **Heavy Bold (`特黑粗黑體`)** subtitles.
- Dense visual pacing: switches cards every ~3–5 seconds.

#### Path B: 完整圖文插畫海報模式（Complete 9:16 Illustrated Poster Mode）
- **Shared 5-Image Rule (Scheme A)**: Even when the user multi-selected multiple segments (e.g., `Part 0` + `全集精華`), generate **one shared set of 5 tailored `9:16` illustrated infographic poster prompts** covering the 5 core visual beats of the episode.
- First ask the user which **Poster Subtitle Variant** they want (because the generated prompts differ in bottom margin!):
  - **B1｜插畫海報 ＋ 底部粗黑體同步字幕（推薦）**：Prompts explicitly include all hand-drawn titles, illustrations, and numbered takeaways inside **`Y: 6%–72%`** (right edge `10%` clear) and reserve **`Y: 72%–100%`（底部 28%）** as clean solid/gradient space for synced Heavy Bold subtitles + FB/IG caption bar.
  - **B2｜純插畫海報（無動態字幕，純配原音）**：Prompts place all titles, illustrations, and takeaways inside **`Y: 6%–82%`** (right edge `10%` clear) and reserve **`Y: 82%–100%`（底部 18%）** clear of the FB/IG caption bar (giving +10% more canvas for artwork).
- Give the user the **5 copy-paste-ready prompts** (with the confirmed keyframe titles & bullet text embedded directly into each prompt) and specify the exact drop folder & filenames: `<WORKSPACE_DIR>/posters/01.png` through `05.png` (or `<SKILL_DIR>/assets/posters/`).
- **Pause and wait** until the user generates the 5 images in their preferred tool (ChatGPT / Midjourney / etc., with their own character IP if desired) and replies ready.
- Upon resuming: visually inspect the uploaded posters via `read_file`, then render with **`poster_mode: true`** in `storyboard.json` — **zero dark scrim, zero top header bar, zero center white card** (100% pure poster art, adding ONLY the bottom heavy-bold subtitle box for B1, or zero overlays for B2!). Hold each poster steadily across 1–3 consecutive spoken sentences (~6–15s) so viewers can comfortably read the poster.

### Step 6: Original Voice Extraction (`cut-clips`)
Both Path A and Path B share the exact same audio extraction engine, with rhythm tuned by segment type:
- **快剪預告（`Part 0`）**：Short punchy montage cuts (3–6s each), tight `0.12s` breath pads, `1.08x` speedup.
- **完整敘事（`全集精華` / `Part 1..N`）**：Coherent context sentences (8–18s each), natural `0.16–0.20s` breath pads, `1.0x` or `1.08x`.

```bash
python3 scripts/reels_cli.py cut-clips \
  --source "<YOUTUBE_URL_OR_LOCAL_VIDEO>" \
  --clips-json "<SCRATCH_DIR>/<seg>/clips.json" \
  --out-dir "<SCRATCH_DIR>/<seg>" \
  --speed 1.08
```

### Step 7: Render Frames, Visual QA, Two-Stage Mux & Audio Verification
> All script paths below are **relative to this skill's directory** (where this `SKILL.md` resides).

```bash
python3 scripts/reels_cli.py render-frames \
  --storyboard-json "<SCRATCH_DIR>/<seg>/storyboard.json" \
  --out-dir "<SCRATCH_DIR>/<seg>" \
  [--bg-main "<PATH>"] [--bg-cover "<PATH>"] [--bg-outro "<PATH>"]

python3 scripts/reels_cli.py mux-video \
  --concat-txt "<SCRATCH_DIR>/<seg>/video_concat.txt" \
  --audio "<SCRATCH_DIR>/<seg>/orig_narration.wav" \
  --out "<WORKSPACE_DIR>/<OUTPUT_NAME>.mp4"
```

**Mandatory Verification**:
1. Visually inspect 2–3 rendered PNGs via `read_file` (verify safe zones, zero text collision, zero orphan wraps; `reels_cli.py` also enforces Aspect-Ratio Guard so landscape images are never cropped into 9:16).
2. Confirm `mux-video` prints `start_time=0.000000` on both streams and audible `mean_volume` (`-18 dB` to `-12 dB`).
3. Always increment filename suffix (`_v2.mp4`, `_v3.mp4`) when re-exporting.

---

## Cross-Platform Prerequisites (macOS & Windows)
- `python3` (3.9+), `ffmpeg` & `ffprobe` on PATH, `yt-dlp` on PATH, Google Chrome or Microsoft Edge.
- Optional for captionless videos: `mlx-whisper` (macOS) or `faster-whisper` / `openai-whisper`.
- **macOS**: Uses `aac_at` (Apple AudioToolbox) + `Lantinghei TC Heavy`.
- **Windows**: Automatically uses `aac` (`aac_low`, `192k`, `44.1 kHz`) + `os.devnull` (`NUL`) + auto-detected Chrome/Edge + `Noto Sans TC Black` / `Microsoft JhengHei Bold`.
