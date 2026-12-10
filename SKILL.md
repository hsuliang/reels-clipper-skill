---
name: reels-clipper
description: >
  Cross-platform (macOS & Windows) skill that turns any YouTube video URL or
  local video file into one or more 9:16 vertical educational Reels (Facebook
  Reels / IG Reels / YouTube Shorts) using the speaker's 100% original voice.
  Supports no-caption Whisper fallback, mandatory transcript cleaning,
  information-density auto-segmentation (~30s Teaser & Full-Episode),
  mode-first selection, plain-text keyframe storyboard approval (no blind
  popups), per-episode guest/protagonist reference images, and two visual
  paths: (A) Built-in Dark-UI Card Mode, or (B1/B2) Complete 9:16 Illustrated
  Poster Mode supporting auto-detected paid Gemini API (gemini-3-pro-image /
  3.1-flash-image), automated Web Gemini or Web ChatGPT browser generation,
  native sequential generation (anti-503/429 fallback), or 5-prompt external
  export.
---

# Reels Clipper Skill v3.5（跨平台原音 Reels 全通路生圖＋社群上架文版）

Turns any YouTube URL or local video file into one or more **9:16 vertical Reels (`1080×1920`)** preserving **100% original voice**, with a clean, zero-friction, cross-platform workflow for macOS and Windows.

---

## Converged End-to-End Pipeline

### Step 1: Fetch Subtitles & Metadata (with 3-Tier No-Caption Fallback)
1. **YouTube URL**: Run `python3 scripts/reels_cli.py fetch-transcript "<YOUTUBE_URL>" --out-dir "<SCRATCH_DIR>"` (fetches manual zh-TW/zh captions first, then auto-generated ASR captions).
2. **Local Video File**: Check for companion `.srt` / `.vtt` in the same folder.
3. **If No Captions Exist**:
   - Check if `mlx-whisper`, `faster-whisper`, or `openai-whisper` is installed locally; if present, run `python3 scripts/reels_cli.py transcribe "<SOURCE>" --out-dir "<SCRATCH_DIR>"` to generate millisecond-accurate `transcript_ms.txt`.
   - If none is installed, ask the user whether to **(A) auto-install `faster-whisper` / `openai-whisper` and transcribe**, or **(B) let the user paste a transcript / `.srt` file**.

### Step 2: Mandatory Auto-Cleaning, Density Analysis & Silent Capability Check
Run silently in the background before Interaction 1:
- Fix ASR homophone typos (place names, proper nouns, domain terms) and strip verbal filler words (`那個`、`就是`、`然後`、`嗯`) from **display subtitles** while preserving exact original-voice timestamps.
- Do **NOT** slice long videos mechanically every N minutes; strip small talk/ads and group into standalone Knowledge Units.
- Run `python3 scripts/reels_cli.py check-api` to silently detect `has_api_key` (`GEMINI_API_KEY` in env or `<SKILL_DIR>/.env`), `default_model`, and any permanent mascot/brand reference images in `assets/refs/` (never prints secrets).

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
- **If Path B1 or B2 was chosen**: Show the **5 Posters (`01.png`–`05.png`)** mapping — for each poster, list its spoken segment timestamps, cleaned subtitles (for B1), poster headline, and numbered takeaways. Right below the table, invite the user to optionally use workspace reference folders (`<WORKSPACE_DIR>/refs/host/` for permanent mascot/host and `<WORKSPACE_DIR>/refs/guest/` for this episode's guest, or paste/name files directly) and choose the image generation method:
  - **If `check-api` returned `has_api_key: true`** (show API fast-lane first):
    > 以上 5 張海報分鏡請過目，確認沒問題請回覆「OK」（或告知修改處；若本集要帶入角色參考圖，請放入工作資料夾的 `refs/host/`（常駐角色）與 `refs/guest/`（本集來賓），或直接告知檔名／貼圖），並選擇生圖方式：
    > - **⚡① 自備付費 Gemini API 極速生圖（推薦，預設 `gemini-3.1-flash-image-preview` 1K，約 40 秒全自動存檔；需要更精細可告知改用 Pro）**
    > - **② 開網頁版 ChatGPT 自動代操並存檔（`chatgpt.com`，支援自訂角色專案，免 API 費）**
    > - **③ 開網頁版 Gemini 自動代操並存檔（`gemini.google.com`，免 API 費）**
    > - **④ Antigravity 原生模型自動生圖（遇 `503/429` 自動切換備援）**
    > - **⑤ 給我 5 組風格鎖定提示詞，我自己用外部工具生**
  - **If `check-api` returned `has_api_key: false`** (hide API option completely for zero friction):
    > 以上 5 張海報分鏡請過目，確認沒問題請回覆「OK」（或告知修改處；若本集要帶入角色參考圖，請放入工作資料夾的 `refs/host/`（常駐角色）與 `refs/guest/`（本集來賓），或直接告知檔名／貼圖），並選擇生圖方式：
    > - **① Antigravity 原生模型自動生圖（遇 `503/429` 自動切換備援）**
    > - **② 開網頁版 ChatGPT 自動代操並存檔（`chatgpt.com`，免 API 費，首次登入一次即可）**
    > - **③ 開網頁版 Gemini 自動代操並存檔（`gemini.google.com`，免 API 費，首次登入一次即可）**
    > - **④ 給我 5 組風格鎖定提示詞，我自己用外部工具生**

### Step 5: Visual Asset Preparation
#### Path A: 系統預設字卡樣式（Fast 10s Render）
- Uses built-in dark navy technical grid / golden radar CSS (or optional user backgrounds in `assets/bg_cover|main|outro.png`) + cream keyword cards (4–8 chars) + top pill & progress dots + bottom **Heavy Bold (`特黑粗黑體`)** subtitles, switching cards every ~3–5s.

#### Path B1 / B2: 完整圖文插畫海報模式（Shared 5-Poster Rule）
- **Reference Image Resolution (`<WORKSPACE_DIR>/refs/host/` & `<WORKSPACE_DIR>/refs/guest/`)**:
  1. **Explicit filenames win**: If the user named specific files (e.g., `refs/guest/謝老師.jpg`), use ONLY those specified files without asking again.
  2. **Multi-image disambiguation**: If the user did NOT name specific files and either `refs/host/` or `refs/guest/` contains **more than 1 image**, visually inspect all images via `read_file` and list them with brief descriptions (e.g., `1. bo.png（眼鏡吉祥物）`, `2. ep184.jpg（牛仔外套老師）`) so the user can pick which ones to include in one line — never blindly mix leftover photos from previous episodes.
  3. **Role binding & mandatory reference directive**: Whenever reference image(s) are selected, **physically upload/pass them** to the image engine AND prepend a mandatory Character Reference Directive to all 5 prompts clearly binding each image's role (`host` = permanent mascot/host, `guest` = this episode's speaker/guest), requiring faithful preservation of hairstyle, outfit, accessories, and likeness in a **warm hand-drawn chibi / stylized cartoon illustration style (NOT a photorealistic photo)** with 100% consistency across all 5 posters.
- **Shared 5-Image Rule & Strict Painterly Safe-Zone Wording (Scheme A)**:
  - Even when multiple segments were selected (e.g., `Part 0` + `全集精華`), use **one shared set of 5 `9:16` illustrated infographic posters** (`<WORKSPACE_DIR>/posters/01.png`–`05.png`) with a unified **Style Anchor**.
  - **CRITICAL Prompting Rule**: Express strict Reels 9:16 safe zones in **natural visual composition language** (NEVER raw CSS/pixel coordinates like `Y: 6%–72%` that trigger Web Gemini text-AI refusals):
    - **B1（海報＋底部粗黑體同步字幕）**：Lock `9:16 直式海報`, place all hand-drawn titles, characters, and numbered takeaway boxes in the upper & middle area with comfortable top & right margins, and strictly require **「畫面最下方約三分之一必須保留完全乾淨、無文字、無人物、無雜物的純色／柔和漸層留白區，供後製放字幕」**.
    - **B2（純海報無動態字幕）**：Lock `9:16 直式海報`, keep top & right margins clear, and strictly require **「畫面最下方約五分之一保持乾淨無重要文字，避免被手機短影音介面遮擋」**.
- **Method A — Paid Gemini API (`generate-posters`)**:
  - Save the 5 unified-style prompts to `<SCRATCH_DIR>/prompts.json` and run:
    ```bash
    python3 scripts/reels_cli.py generate-posters \
      --prompts-json "<SCRATCH_DIR>/prompts.json" \
      --out-dir "<WORKSPACE_DIR>/posters" \
      [--ref "<HOST_REF_IMAGE>"] [--ref "<GUEST_REF_IMAGE>"] [--size 1K] [--aspect 9:16]
    ```
  - Saves `01.png`–`05.png` sequentially, retries `503` up to 2x, and exits with code `42` on `429` for immediate fallback.
- **Method B — Automated Web ChatGPT (`browser` subagent, `Model: "flash"`)**:
  - Copy the selected `host` / `guest` reference image(s) (if any) as single-segment filenames into `<Artifact Directory Path>/browser_sandbox/uploads/`.
  - Invoke `browser` subagent (`Model: "flash"`) to open `https://chatgpt.com/` (if not signed in, pause once for user sign-in, then resume via `send_message`).
  - Instruct the browser subagent to **actually upload the reference image(s) via the web upload button**, then **batch-complete all 5 images + click download on each image continuously without pausing to ask the user per image** in the SAME conversation (or user's specified project/GPT chat).
  - Copy & rename the 5 downloaded images into `<WORKSPACE_DIR>/posters/01.png`–`05.png`.
- **Method C — Automated Web Gemini (`browser` subagent, `Model: "flash"`) — Anti-Refusal Protocol**:
  - Stage the selected `host` / `guest` reference image(s) into `<Artifact Directory Path>/browser_sandbox/uploads/` (if any).
  - Invoke `browser` subagent (`Model: "flash"`) to open `https://gemini.google.com/` (pause once only if Google sign-in is required).
  - **CRITICAL Anti-Refusal Rules (prevents "我是文字型 AI，這超出我的能力範圍了")**:
    1. **Activate Image Mode First**: Before sending prompt 1, click **Tools (工具) → Create image (建立圖片)** so Gemini routes directly to its image generator rather than text mode.
    2. **Upload Refs + Natural Painterly Prompt**: Actually upload any staged reference image(s) via the web upload button, begin every prompt with an explicit drawing verb (`請生成一張 9:16 直式手繪卡通插畫海報圖片：...`), use the strict painterly safe-zone wording above (no CSS/pixel coordinates), and require **warm hand-drawn chibi / stylized cartoon illustration** preserving reference likeness (never photorealistic photos).
    3. **Break Chained Refusals**: If Gemini still replies "我是文字型 AI", immediately open a **fresh New Chat**, re-enable **Create image**, re-upload refs, and retry with a simplified drawing prompt (never keep retrying inside a chat that already refused).
    4. **Zero-Interruption Batch Download**: Instruct the browser subagent to generate and click the download icon for **all 5 images continuously** without pausing to ask the user before downloading each image.
  - Copy & rename the 5 downloaded images into `<WORKSPACE_DIR>/posters/01.png`–`05.png`.
- **Method D — Native `image-generator` (with Anti-503/429 Protocol)**:
  - **Sequential only (Concurrency = 1)**: Generate strictly **1 image at a time**, waiting **3–5s** after saving each file.
  - **Smart Error Handling**: On `503`, retry up to **2 times** (`10s`, `25s`). On `429 RESOURCE_EXHAUSTED`, **skip retries immediately**.
  - **Graceful `503` / `429` Fallback**: Keep already-saved images in `posters/` and offer 4 choices:
    - **（甲）改開網頁版 ChatGPT 自動代操並存檔**（免 API 費、避開 Antigravity `429`）
    - **（乙）改開網頁版 Gemini 自動代操並存檔**（免 API 費、避開 Antigravity `429`）
    - **（丙）改用外部工具自己生**：Output **ALL 5 complete Style-Anchored prompts** (never only the failed subset, so art style stays 100% consistent across all 5 posters!) while noting which filenames already exist in `posters/`.
    - **（丁）改用 A 系統預設字卡直接出片**
- **Method E — External 5 Prompts**:
  - Output **all 5 copy-paste-ready 9:16 prompts** sharing the same **Style Anchor** and B1/B2 safe zone, plus a tip to paste prompts 1→5 sequentially in the same ChatGPT/Gemini conversation (attaching any guest/character ref image). Specify `<WORKSPACE_DIR>/posters/01.png`–`05.png` and **pause** until user replies ready.
- **Rendering Posters**: Visually inspect ALL 5 posters via `read_file` BEFORE rendering. **CRITICAL Top-Margin & Subtitle-Clearance Guard (prevents top-title clipping on tall `916×1717` ChatGPT/Gemini posters)**: Because web-generated tall posters (e.g. `916×1717`, narrower than `9:16`) get top-and-bottom cropped by `background-size: cover; background-position: center` in `1080×1920`, ALWAYS verify whether the poster's top title sits near the top edge or its aspect ratio is taller than `9:16` (`w/h < 0.56`). If so, pre-fit all 5 posters into exact `1080×1920` before `render-frames`: add `~110px` seamless top background padding (sampled from top corners, avoiding center text) AND fit the poster content block cleanly within `y = 110..1420` so BOTH (a) top titles have generous Reels top safe-zone breathing room with zero clipping AND (b) bottom takeaway cards/CTAs stay strictly above the B1 subtitle box (`y >= 1450`, zero overlap). Then render with **`poster_mode: true`** in `storyboard.json` — **zero dark scrim, zero top header bar, zero center white card** (adding ONLY the bottom heavy-bold subtitle box for B1, or zero overlays for B2). Hold each poster steadily across 1–3 consecutive spoken sentences (~6–15s).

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

**Mandatory Verification & Social Caption Delivery**:
1. Visually inspect 2–3 rendered PNGs via `read_file` (verify safe zones, zero text collision, zero orphan wraps; `reels_cli.py` enforces Aspect-Ratio Guard so landscape images are never cropped into 9:16).
2. Confirm `mux-video` prints `start_time=0.000000` on both streams and audible `mean_volume` (`-18 dB` to `-12 dB`).
3. Always increment filename suffix (`_v2.mp4`, `_v3.mp4`) when re-exporting.
4. **Mandatory Ready-to-Post Social Caption**: In the final delivery reply, right below the clickable `.mp4` link(s), ALWAYS provide a punchy, ready-to-copy **social media post caption under 100 Traditional Chinese characters (100 字以內)** including **3–5 relevant `#hashtag`s** tailored for FB Reels / IG Reels / YouTube Shorts (if multiple segments were exported, provide one concise <100-char caption per video).

---

## Cross-Platform Prerequisites (macOS & Windows)
- `python3` (3.9+), `ffmpeg` & `ffprobe` on PATH, `yt-dlp` on PATH, Google Chrome or Microsoft Edge.
- Optional for captionless videos: `mlx-whisper` (macOS) or `faster-whisper` / `openai-whisper`.
- Optional for paid API fast-lane: `GEMINI_API_KEY` in environment or `<SKILL_DIR>/.env` (gitignored); optional `GEMINI_IMAGE_MODEL` (defaults to `gemini-3.1-flash-image-preview` at `1K`; upgrade to `gemini-3-pro-image-preview` anytime).
- **macOS**: Uses `aac_at` (Apple AudioToolbox) + `Lantinghei TC Heavy`.
- **Windows**: Automatically uses `aac` (`aac_low`, `192k`, `44.1 kHz`) + `os.devnull` (`NUL`) + auto-detected Chrome/Edge + `Noto Sans TC Black` / `Microsoft JhengHei Bold`.
