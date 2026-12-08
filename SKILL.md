---
name: reels-clipper
description: >
  Cross-platform (macOS & Windows) skill that turns any YouTube video URL or
  local video file into one or more 9:16 vertical educational Reels (Facebook
  Reels / IG Reels / YouTube Shorts) using the speaker's 100% original voice.
  Supports no-caption Whisper fallback, mandatory transcript cleaning,
  information-density auto-segmentation (including ~30s Teaser & Full-Episode),
  mode-first selection, plain-text keyframe storyboard approval (no blind
  popups), and two clean visual paths: (A) Built-in Dark-UI Card Mode, or
  (B1/B2) Complete 9:16 Illustrated Poster Mode with native sequential
  generation (anti-503 backoff + full 5-prompt external fallback) or direct
  external prompt export.
---

# Reels Clipper Skill v3.1（跨平台原音 Reels 互動優化版）

Turns any YouTube URL or local video file into one or more **9:16 vertical Reels (`1080×1920`)** preserving **100% original voice**, with a clean, zero-friction, cross-platform workflow for macOS and Windows.

---

## Converged End-to-End Pipeline

### Step 1: Fetch Subtitles & Metadata (with 3-Tier No-Caption Fallback)
1. **YouTube URL**: Run `python3 scripts/reels_cli.py fetch-transcript "<YOUTUBE_URL>" --out-dir "<SCRATCH_DIR>"` (fetches manual zh-TW/zh captions first, then auto-generated ASR captions).
2. **Local Video File**: Check for companion `.srt` / `.vtt` in the same folder.
3. **If No Captions Exist**:
   - Check if `mlx-whisper`, `faster-whisper`, or `openai-whisper` is installed locally; if present, run `python3 scripts/reels_cli.py transcribe "<SOURCE>" --out-dir "<SCRATCH_DIR>"` to generate millisecond-accurate `transcript_ms.txt`.
   - If none is installed, ask the user whether to **(A) auto-install `faster-whisper` / `openai-whisper` and transcribe**, or **(B) let the user paste a transcript / `.srt` file**.

### Step 2: Mandatory Auto-Cleaning (自動清稿) & Density Analysis
Run silently in the background before Interaction 1:
- Fix ASR homophone typos (place names, proper nouns, domain terms).
- Strip verbal filler words (`那個`、`就是`、`然後`、`嗯`) from **display subtitles** while keeping the exact millisecond timestamps of the original spoken audio intact.
- Do **NOT** slice long videos mechanically every N minutes. Strip small talk/ads and group into standalone Knowledge Units.

### Step 3: Interaction 1 — Direction, Mode & Pacing Selection
> **CRITICAL UX RULE**: Print the complete **Segment Proposal Table** in visible chat text **FIRST** (always including `Part 0｜約 30 秒精彩預告`, `全集精華（不分段）`, and `Part 1..N` with estimated duration & core highlights), and **ONLY THEN** call `ask_question` **once** combining 3 questions:
1. **Segments to export** (`is_multi_select: true`): `Part 0｜約 30 秒精彩預告（Teaser）`, `全集精華（不分段，約 90–120 秒）`, `Part 1..N`.
2. **Visual Mode** (single select):
   - **`A｜系統預設字卡樣式`**（內建深海軍藍科技 UI ＋ 暖米白字卡 ＋ 底部特黑粗黑體字幕，極速 10 秒出片）
   - **`B1｜完整圖文插畫海報 ＋ 底部粗黑體同步字幕（推薦）`**（5 張 9:16 滿版資訊插畫海報，預留底部 28% 放粗黑體同步字幕）
   - **`B2｜純圖文插畫海報（無動態字幕，純配原音）`**（5 張 9:16 滿版資訊插畫海報，預留底部 18% 避開社群欄）
3. **Voice Pacing** (single select): `1.08x 微加速（推薦）` vs. `1.0x 原速`.

*(If the user explicitly wrote **`直接輸出`**, skip Step 3 & Step 4 and export Path A defaults directly.)*

### Step 4: Interaction 2 — Mode-Specific Keyframe Storyboard Approval
> **CRITICAL UX RULE — NO BLIND POPUPS**: **NEVER** call `ask_question` to confirm a storyboard! Output the complete, mode-specific **Keyframe Storyboard Table** directly in the chat reply so the user can freely scroll and inspect every line, then end your turn with a plain-text prompt right below the table:
- **If Path A was chosen**: Show each beat's original-voice timestamp, short card headline (4–8 chars, never duplicating full subtitles), and cleaned heavy-bold subtitle. End with:
  > 以上分鏡表請過目，確認沒問題請回覆「OK」，或直接告訴我要修改哪一句。
- **If Path B1 or B2 was chosen**: Show the **5 Posters (`01.png`–`05.png`)** mapping — for each poster, list its spoken segment timestamps, cleaned subtitles (for B1), poster headline, and numbered takeaways. End with:
  > 以上 5 張海報分鏡請過目，確認沒問題請回覆「OK」（或告知修改處），並順便告訴我生圖方式：**① 原生模型自動生圖（最省事，遇 503 自動切備援）** 或 **② 給我 5 組提示詞，我自己用外部工具（ChatGPT / Midjourney）生**。

### Step 5: Visual Asset Preparation
#### Path A: 系統預設字卡樣式（Fast 10s Render）
- Uses built-in dark navy technical grid / golden radar CSS (or optional user backgrounds in `assets/bg_cover|main|outro.png`) + cream keyword cards (4–8 chars) + top pill & progress dots + bottom **Heavy Bold (`特黑粗黑體`)** subtitles, switching cards every ~3–5s.

#### Path B1 / B2: 完整圖文插畫海報模式（Shared 5-Poster Rule）
- **Shared 5-Image Rule (Scheme A)**: Even when multiple segments were selected (e.g., `Part 0` + `全集精華`), use **one shared set of 5 `9:16` illustrated infographic posters** (`<WORKSPACE_DIR>/posters/01.png`–`05.png`) with a unified **Style Anchor** (consistent art style, color palette, typography, and safe-zone layout):
  - **B1 Safe Zone**: All hand-drawn titles, illustrations, and numbered takeaways inside **`Y: 6%–72%`** (right edge `10%` clear); reserve **`Y: 72%–100%`（底部 28%）** clean solid/gradient space for synced Heavy Bold subtitles + FB/IG caption bar.
  - **B2 Safe Zone**: All titles, illustrations, and takeaways inside **`Y: 6%–82%`** (right edge `10%` clear); reserve **`Y: 82%–100%`（底部 18%）** clear of FB/IG caption bar.
- **If User Chose ① Native Image Generation (`image-generator`)**:
  - **Anti-503 Sequential Protocol**: Generate strictly **1 image at a time (Concurrency = 1)** — never launch multiple `image-generator` subagents in parallel. Wait **3–5 seconds** after saving one image before starting the next.
  - **Smart Error Handling (`503` vs. `429`)**:
    - On **HTTP `503` (server overload)**: Retry up to **2 times** per image (wait `10s`, then `25s`).
    - On **HTTP `429` (`RESOURCE_EXHAUSTED` / image quota reached)**: **Skip retries immediately** (do not waste time retrying) and go straight to the Graceful Fallback below.
  - **Checkpointing**: Save every succeeded image immediately to `<WORKSPACE_DIR>/posters/01.png`–`05.png`.
  - **Graceful `503` / `429` Fallback**: Keep all already-saved images and present 3 options:
    - **（甲）改用外部模型生圖**：Immediately output **ALL 5 complete copy-paste prompts** (never only the failed subset, to guarantee 100% consistent art style across all 5 posters!) with the unified Style Anchor, while noting which filenames already exist in `posters/` in case the user prefers overwriting all 5 or only filling missing ones.
    - **（乙）稍後再重試失敗的張數**
    - **（丙）改用 A 系統預設字卡直接出片**
- **If User Chose ② External Image Generation**:
  - Output **all 5 copy-paste-ready 9:16 prompts** sharing the exact same **Style Anchor** and B1/B2 safe zone, plus a one-line tip to paste prompts 1→5 sequentially in the same ChatGPT conversation (optionally attaching their own character IP) for maximum visual consistency.
  - Specify exact folder & filenames (`<WORKSPACE_DIR>/posters/01.png`–`05.png`) and **pause** until the user replies ready.
- **Rendering Posters**: Visually inspect the 5 posters via `read_file`, then render with **`poster_mode: true`** in `storyboard.json` — **zero dark scrim, zero top header bar, zero center white card** (adding ONLY the bottom heavy-bold subtitle box for B1, or zero overlays for B2). Hold each poster steadily across 1–3 consecutive spoken sentences (~6–15s).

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
1. Visually inspect 2–3 rendered PNGs via `read_file` (verify safe zones, zero text collision, zero orphan wraps; `reels_cli.py` enforces Aspect-Ratio Guard so landscape images are never cropped into 9:16).
2. Confirm `mux-video` prints `start_time=0.000000` on both streams and audible `mean_volume` (`-18 dB` to `-12 dB`).
3. Always increment filename suffix (`_v2.mp4`, `_v3.mp4`) when re-exporting.

---

## Cross-Platform Prerequisites (macOS & Windows)
- `python3` (3.9+), `ffmpeg` & `ffprobe` on PATH, `yt-dlp` on PATH, Google Chrome or Microsoft Edge.
- Optional for captionless videos: `mlx-whisper` (macOS) or `faster-whisper` / `openai-whisper`.
- **macOS**: Uses `aac_at` (Apple AudioToolbox) + `Lantinghei TC Heavy`.
- **Windows**: Automatically uses `aac` (`aac_low`, `192k`, `44.1 kHz`) + `os.devnull` (`NUL`) + auto-detected Chrome/Edge + `Noto Sans TC Black` / `Microsoft JhengHei Bold`.
