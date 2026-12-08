#!/usr/bin/env python3
"""
reels_cli.py — Cross-platform (macOS / Windows / Linux) helper CLI for reels-clipper Skill v3.2.

Subcommands:
  fetch-transcript  Fetch YouTube metadata & millisecond-accurate captions via InnerTube API.
  transcribe        Local Whisper fallback when a video has no built-in subtitles.
  check-api         Safely detect GEMINI_API_KEY (env or local .env) & permanent refs without printing secrets.
  generate-posters  Generate 9:16 illustrated posters via user's paid Gemini API Key (supports guest/character refs).
  cut-clips         Extract & crossfade original voice clips from YouTube URL or local video.
  render-frames     Render 1080x1920 9:16 HTML/CSS frames with Reels Safe Zones, custom backgrounds,
                    poster_mode, progress dots, and cross-platform Heavy Bold subtitles (特黑粗黑體).
  mux-video         Two-stage CFR H.264 + OS-native AAC mux with cross-platform audio verification.
"""
import argparse, base64, html, json, os, platform, re, shutil, subprocess, sys, time, urllib.error, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path

IS_MAC = platform.system() == "Darwin"
IS_WIN = platform.system() == "Windows"

def find_headless_browser() -> str:
    env_bin = os.environ.get("REELS_CHROME_PATH")
    if env_bin and Path(env_bin).exists():
        return env_bin
    candidates = []
    if IS_MAC:
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    elif IS_WIN:
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            rf"{pf}\Google\Chrome\Application\chrome.exe",
            rf"{pf86}\Google\Chrome\Application\chrome.exe",
            rf"{local_app}\Google\Chrome\Application\chrome.exe",
            rf"{pf}\Microsoft\Edge\Application\msedge.exe",
            rf"{pf86}\Microsoft\Edge\Application\msedge.exe",
        ]
    else:
        candidates = ["google-chrome", "chromium", "chromium-browser", "microsoft-edge"]

    for c in candidates:
        if Path(c).exists():
            return c
        found = shutil.which(c)
        if found:
            return found
    raise FileNotFoundError(
        "Could not find Google Chrome or Microsoft Edge. Install Chrome/Edge or set REELS_CHROME_PATH."
    )

def http_request(url: str, data: bytes = None, headers: dict = None) -> str:
    """Use system curl if available (handles OS trust store cleanly), else fallback to urllib."""
    curl_bin = shutil.which("curl")
    if curl_bin:
        cmd = [curl_bin, "-sL"]
        if data is not None:
            cmd += ["-X", "POST", "--data-binary", "@-"]
        for k, v in (headers or {}).items():
            cmd += ["-H", f"{k}: {v}"]
        cmd.append(url)
        res = subprocess.check_output(cmd, input=data)
        return res.decode("utf-8", errors="replace")
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")

def extract_yt_id(url: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)
    if not m:
        raise ValueError(f"Could not extract YouTube video ID from: {url}")
    return m.group(1)

def cmd_fetch_transcript(args):
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vid = extract_yt_id(args.url)
    payload = json.dumps({
        "context": {"client": {"clientName": "ANDROID", "clientVersion": "20.10.38", "hl": "zh-TW"}},
        "videoId": vid
    }).encode("utf-8")
    res = http_request(
        "https://www.youtube.com/youtubei/v1/player?prettyPrint=false",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "com.google.android.youtube/20.10.38 (Linux; U; Android 14)",
        },
    )
    data = json.loads(res)
    vd = data.get("videoDetails", {})
    meta = {
        "videoId": vid,
        "title": vd.get("title", ""),
        "author": vd.get("author", ""),
        "lengthSeconds": int(vd.get("lengthSeconds", 0) or 0),
        "description": vd.get("shortDescription", "")
    }
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    tracks = data.get("captions", {}).get("playerCaptionsTracklistRenderer", {}).get("captionTracks", [])
    if not tracks:
        print(json.dumps({"metadata": meta, "captions": 0}, ensure_ascii=False))
        return

    chosen = tracks[0]
    for t in tracks:
        if t.get("languageCode", "").startswith("zh") and t.get("kind") != "asr":
            chosen = t
            break
    else:
        for t in tracks:
            if t.get("languageCode", "").startswith("zh"):
                chosen = t
                break

    cap_xml = http_request(chosen["baseUrl"])
    (out_dir / "captions.xml").write_text(cap_xml, encoding="utf-8")

    root = ET.fromstring(cap_xml)
    lines = []
    for elem in root.iter():
        if elem.tag in ("text", "p"):
            t_ms = int(elem.attrib.get("t", 0)) if "t" in elem.attrib else int(float(elem.attrib.get("start", 0)) * 1000)
            d_ms = int(elem.attrib.get("d", 0)) if "d" in elem.attrib else int(float(elem.attrib.get("dur", 0)) * 1000)
            s = t_ms / 1000.0
            e = (t_ms + d_ms) / 1000.0
            txt = html.unescape("".join(elem.itertext()).strip().replace("\n", " "))
            if txt:
                lines.append(f"{s:7.2f} -> {e:7.2f} ({int(s//60):02d}:{s%60:05.2f}) | {txt}")

    (out_dir / "transcript_ms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: {meta['title']} ({meta['author']}) | {len(lines)} caption lines saved to {out_dir / 'transcript_ms.txt'}")

def ff_escape_concat(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "'\\''")

def cmd_cut_clips(args):
    out_dir = Path(args.out_dir)
    clips_dir = out_dir / "orig_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clips = json.loads(Path(args.clips_json).read_text(encoding="utf-8"))
    is_url = args.source.startswith("http://") or args.source.startswith("https://")
    speed = float(args.speed)

    timeline = []
    cur = 0.0
    concat_entries = []

    for c in clips:
        cid = c["id"]
        s, e = str(c["start"]), str(c["end"])
        pad = float(c.get("pad", 0.14))
        wav = clips_dir / f"{cid}.wav"

        if is_url:
            for old in clips_dir.glob(f"{cid}.*"):
                old.unlink()
            subprocess.check_call([
                "yt-dlp", "--no-check-certificates", "-f", "bestaudio[ext=m4a]/bestaudio",
                "--force-keyframes-at-cuts", "--retries", "3",
                "--download-sections", f"*{s}-{e}",
                "-o", str(clips_dir / f"{cid}.%(ext)s"),
                args.source
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raw = next(p for p in clips_dir.glob(f"{cid}.*") if p.suffix != ".wav")
            ff_in = ["-i", str(raw)]
        else:
            ff_in = ["-ss", s, "-to", e, "-i", args.source]

        tmp_wav = clips_dir / f"{cid}_tmp.wav"
        af_chain = []
        if abs(speed - 1.0) > 1e-3:
            af_chain.append(f"atempo={speed:.3f}")
        cmd_tmp = ["ffmpeg", "-y"] + ff_in + (["-af", ",".join(af_chain)] if af_chain else []) + ["-vn", "-ar", "48000", "-ac", "2", str(tmp_wav)]
        subprocess.check_call(cmd_tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        dur_raw = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(tmp_wav)
        ]).decode().strip())
        fout = max(0.0, dur_raw - 0.05)

        subprocess.check_call([
            "ffmpeg", "-y", "-i", str(tmp_wav),
            "-af", f"afade=t=in:st=0:d=0.04,afade=t=out:st={fout:.3f}:d=0.05,apad=pad_dur={pad}",
            "-ar", "48000", "-ac", "2", str(wav)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_wav.unlink(missing_ok=True)

        dur = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(wav)
        ]).decode().strip())
        timeline.append({"id": cid, "start": round(cur, 3), "duration": round(dur, 3), "end": round(cur + dur, 3)})
        concat_entries.append(f"file '{ff_escape_concat(wav)}'")
        cur += dur
        print(f"{cid}: {s}-{e} -> {dur:.2f}s")

    concat_txt = clips_dir / "concat.txt"
    concat_txt.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")
    out_wav = out_dir / "orig_narration.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(out_wav)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    (out_dir / "clips_timeline.json").write_text(
        json.dumps({"total": round(cur, 3), "clips": timeline}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print(f"Total narration: {cur:.2f}s -> {out_wav}")

BASE_CSS = """
@font-face {
  font-family: 'HeavyTC';
  src: local('Lantinghei TC Heavy'), local('Noto Sans TC Black'), local('Noto Sans CJK TC Black'),
       local('Microsoft JhengHei Bold'), local('Hiragino Sans GB W6'), local('PingFang TC Semibold');
  font-weight: 900;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1080px; height: 1920px; overflow: hidden;
  font-family: 'HeavyTC', 'Lantinghei TC Heavy', 'Noto Sans TC', 'Microsoft JhengHei', 'PingFang TC', sans-serif;
  background: #0B111E; color: #FFFFFF; -webkit-font-smoothing: antialiased;
}
.canvas { position: relative; width: 1080px; height: 1920px; overflow: hidden; display: flex; flex-direction: column; }
.bg-black { background: #000000; }
.bg-grid {
  background-color: #0B111E;
  background-image: linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px);
  background-size: 64px 64px;
}
.bg-radar {
  background-color: #0B111E;
  background-image:
    radial-gradient(circle at 50% 47%, transparent 150px, rgba(46,204,113,0.12) 151px, transparent 153px),
    radial-gradient(circle at 50% 47%, transparent 290px, rgba(46,204,113,0.10) 291px, transparent 293px),
    radial-gradient(circle at 50% 47%, rgba(245,184,46,0.08) 0%, transparent 60%);
}
.bg-radar-gold {
  background-color: #0B111E;
  background-image:
    radial-gradient(circle at 50% 46%, transparent 160px, rgba(245,184,46,0.16) 161px, transparent 163px),
    radial-gradient(circle at 50% 46%, transparent 310px, rgba(245,184,46,0.11) 311px, transparent 313px),
    radial-gradient(circle at 50% 46%, rgba(245,184,46,0.12) 0%, transparent 55%);
}
.bg-photo { background-size: cover; background-position: center; }
.photo-scrim { position: absolute; inset: 0; z-index: 1; background: linear-gradient(180deg, rgba(11,17,30,0.86) 0%, rgba(11,17,30,0.12) 24%, rgba(11,17,30,0.08) 64%, rgba(11,17,30,0.90) 100%); }
.custom-scrim { position: absolute; inset: 0; z-index: 1; background: rgba(11,17,30,0.18); }
.top-bar {
  position: relative; z-index: 10; width: 100%;
  padding: 96px 64px 32px 64px; background: rgba(11, 17, 30, 0.88);
  display: flex; flex-direction: column; align-items: center; text-align: center;
}
.top-bar.gold { border-bottom: 3px solid #F5B82E; }
.top-bar.coral { border-bottom: 3px solid #E05A47; }
.top-bar.emerald { border-bottom: 3px solid #2ECC71; }
.pill-row { display: flex; align-items: center; gap: 18px; margin-bottom: 18px; }
.pill { display: inline-block; padding: 11px 32px; border-radius: 999px; font-size: 32px; font-weight: 900; letter-spacing: 0.04em; }
.pill.gold { background: rgba(245,184,46,0.18); color: #FFD046; border: 2px solid #F5B82E; }
.pill.coral { background: rgba(224,90,71,0.20); color: #FF7B6B; border: 2px solid #E05A47; }
.pill.emerald { background: rgba(46,204,113,0.18); color: #4AE88E; border: 2px solid #2ECC71; }
.dots { display: flex; gap: 10px; align-items: center; }
.dot { width: 14px; height: 14px; border-radius: 50%; background: rgba(255,255,255,0.22); }
.dot.active { background: #FFD046; width: 32px; border-radius: 999px; }
.section-title { font-size: 52px; font-weight: 900; color: #FFFFFF; line-height: 1.25; }
.stage {
  position: relative; z-index: 5; flex: 1; width: 100%;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 36px 116px 470px 64px;
}
.cream-card {
  width: 100%; background: #FFFDF5; color: #1A2233; border-radius: 30px;
  padding: 42px 44px; box-shadow: 0 24px 60px rgba(0,0,0,0.55);
  border: 4px solid #F5B82E; position: relative;
}
.cream-card.coral-border { border-color: #E05A47; }
.cream-card.emerald-border { border-color: #2ECC71; }
.stamp {
  position: absolute; padding: 16px 32px; border: 7px solid #E05A47; border-radius: 16px;
  color: #E05A47; background: rgba(255,253,245,0.95); font-size: 50px; font-weight: 900;
  transform: rotate(-8deg); box-shadow: 0 12px 30px rgba(224,90,71,0.35);
}
.subtitle-wrap { position: absolute; left: 44px; right: 112px; bottom: 270px; z-index: 30; display: flex; justify-content: center; }
.subtitle-box {
  background: rgba(8, 13, 24, 0.90); border: 2px solid rgba(255,255,255,0.16);
  border-radius: 26px; padding: 24px 36px; box-shadow: 0 14px 40px rgba(0,0,0,0.65); text-align: center;
}
.subtitle-text {
  font-family: 'HeavyTC', 'Lantinghei TC Heavy', 'Noto Sans TC', 'Microsoft JhengHei', 'PingFang TC', sans-serif;
  font-weight: 900; font-size: 50px; line-height: 1.44; color: #FFFFFF;
  -webkit-text-stroke: 1.4px rgba(255,255,255,0.85); paint-order: stroke fill;
  text-shadow: 0 4px 14px rgba(0,0,0,0.85);
}
.hl { color: #FFD046; font-size: 54px; -webkit-text-stroke: 1.6px #FFD046; }
.hl-red { color: #FF7B6B; font-size: 54px; -webkit-text-stroke: 1.6px #FF7B6B; }
.hl-green { color: #4AE88E; font-size: 54px; -webkit-text-stroke: 1.6px #4AE88E; }
.watermark {
  position: absolute; left: 52px; top: 44px; z-index: 25;
  font-size: 28px; font-weight: 900; color: rgba(255,255,255,0.55); letter-spacing: 0.08em;
}
"""

def file_to_data_uri(path_str: str) -> str:
    p = Path(path_str)
    mime = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"

def get_image_dimensions(path_str: str):
    """Pure-Python PNG/JPEG dimension reader (zero external dependencies) for Aspect-Ratio Guard."""
    data = Path(path_str).read_bytes()
    # PNG header
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w = int.from_bytes(data[16:20], "big")
        h = int.from_bytes(data[20:24], "big")
        return w, h
    # JPEG SOF parser
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h = int.from_bytes(data[i + 5:i + 7], "big")
                w = int.from_bytes(data[i + 7:i + 9], "big")
                return w, h
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                i += 2
            else:
                seg_len = int.from_bytes(data[i + 2:i + 4], "big")
                i += 2 + seg_len
    return None, None

def cmd_render_frames(args):
    browser = find_headless_browser()
    out_dir = Path(args.out_dir)
    html_dir = out_dir / "html"
    frames_dir = out_dir / "frames"
    html_dir.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    spec = json.loads(Path(args.storyboard_json).read_text(encoding="utf-8"))
    watermark = spec.get("watermark", "")
    wm_html = f'<div class="watermark">{html.escape(watermark)}</div>' if watermark else ""
    skill_assets = Path(__file__).resolve().parent.parent / "assets"
    def find_asset_bg(role: str):
        for ext in (".png", ".jpg", ".jpeg"):
            cand = skill_assets / f"bg_{role}{ext}"
            if cand.exists():
                return str(cand)
        return None

    bg_defaults = {
        "main": args.bg_main or spec.get("bg_main") or find_asset_bg("main"),
        "cover": args.bg_cover or spec.get("bg_cover") or find_asset_bg("cover"),
        "outro": args.bg_outro or spec.get("bg_outro") or find_asset_bg("outro"),
    }
    concat_lines = []

    for b in spec["beats"]:
        bid = b["id"]
        dur = float(b["duration"])
        bg_class = b.get("bg_class", "bg-grid")
        bg_style = ""
        scrim = ""

        # Priority: explicit per-beat bg_image -> role custom bg (cover/outro/main) -> CSS bg_class
        role = b.get("bg_role", "main")
        poster_mode = bool(b.get("poster_mode", False))
        img_path = b.get("bg_image") or bg_defaults.get(role) or bg_defaults.get("main")
        stage_html = b.get("stage_html", "")
        if img_path and Path(img_path).exists():
            iw, ih = get_image_dimensions(img_path)
            # Aspect-Ratio Guard: never stretch/crop a landscape image (w > h) into full-bleed 9:16!
            if iw and ih and iw > ih:
                print(f"[Aspect-Ratio Guard] {bid}: {Path(img_path).name} is landscape ({iw}x{ih}); auto-framing inside safe 16:9 card.")
                framed_uri = file_to_data_uri(img_path)
                framed_card = (
                    f'<div class="cream-card" style="padding:20px; margin-bottom:20px;">'
                    f'<div style="width:100%; aspect-ratio:16/9; border-radius:18px; '
                    f'background-image:url(\'{framed_uri}\'); background-size:cover; background-position:center;"></div></div>'
                )
                stage_html = framed_card + stage_html
                fallback_bg = bg_defaults.get("main")
                if fallback_bg and Path(fallback_bg).exists() and fallback_bg != img_path:
                    bg_class = "bg-photo"
                    bg_style = f"background-image:url('{file_to_data_uri(fallback_bg)}');"
                    scrim = '<div class="custom-scrim"></div>'
            else:
                bg_class = "bg-photo"
                bg_style = f"background-image:url('{file_to_data_uri(img_path)}');"
                if poster_mode:
                    # Complete 9:16 illustrated poster: zero dark scrim, zero clutter!
                    scrim = ""
                else:
                    scrim = '<div class="photo-scrim"></div>' if b.get("bg_image") else '<div class="custom-scrim"></div>'

        header_html = ""
        if b.get("pill") and not poster_mode:
            theme = b.get("theme", "gold")
            dots_html = ""
            if b.get("step_total"):
                dots = "".join(
                    f'<span class="dot {"active" if i == b.get("step_index") else ""}"></span>'
                    for i in range(1, int(b["step_total"]) + 1)
                )
                dots_html = f'<div class="dots">{dots}</div>'
            header_html = (
                f'<div class="top-bar {theme}">'
                f'<div class="pill-row"><div class="pill {theme}">{b["pill"]}</div>{dots_html}</div>'
                f'<div class="section-title">{b.get("title", "")}</div></div>'
            )

        sub_html = ""
        if b.get("subtitle_html"):
            sub_html = f'<div class="subtitle-wrap"><div class="subtitle-box"><div class="subtitle-text">{b["subtitle_html"]}</div></div></div>'

        doc = f"""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><style>{BASE_CSS}</style></head>
<body><div class="canvas {bg_class}" style="{bg_style}">{scrim}{"" if poster_mode else wm_html}{header_html}
<div class="stage">{"" if poster_mode else stage_html}</div>{sub_html}</div></body></html>"""

        hp = html_dir / f"{bid}.html"
        pp = frames_dir / f"{bid}.png"
        hp.write_text(doc, encoding="utf-8")
        subprocess.check_call([
            browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=1", "--window-size=1080,1920",
            f"--screenshot={pp}", hp.resolve().as_uri()
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        concat_lines.append(f"file '{ff_escape_concat(pp)}'")
        concat_lines.append(f"duration {dur:.3f}")
        print(f"Rendered {pp.name} ({dur:.2f}s)")

    concat_lines.append(f"file '{ff_escape_concat(frames_dir / (spec['beats'][-1]['id'] + '.png'))}'")
    vconcat = out_dir / "video_concat.txt"
    vconcat.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    print(f"Saved concat list: {vconcat}")

def cmd_mux_video(args):
    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    v_only = out_mp4.parent / f".tmp_{out_mp4.stem}_vonly.mp4"

    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", args.audio
    ]).decode().strip())
    fade_out = max(0.0, dur - 0.60)

    # Stage 1: Clean 30fps CFR H.264 video-only MP4
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", args.concat_txt,
        "-vf", f"fps=30,scale=1080:1920,fade=t=in:st=0:d=0.30,fade=t=out:st={fade_out:.3f}:d=0.60,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-an", str(v_only)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Stage 2: Cross-platform AAC mux (Apple aac_at on macOS; standard aac_low on Windows/Linux)
    aac_args = ["-c:a", "aac_at", "-b:a", "192k"] if IS_MAC else ["-c:a", "aac", "-profile:a", "aac_low", "-b:a", "192k"]
    subprocess.check_call([
        "ffmpeg", "-y", "-i", str(v_only), "-i", args.audio,
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-af", "highpass=f=80,volume=1.35,alimiter=limit=0.95:attack=5:release=50,aresample=44100",
        *aac_args, "-ac", "2", "-ar", "44100",
        "-movflags", "+faststart", "-shortest", str(out_mp4)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    v_only.unlink(missing_ok=True)

    # Cross-platform stream & loudness verification (uses os.devnull -> NUL on Windows)
    probe = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "stream=index,codec_type,codec_name,sample_rate,channels,start_time,duration",
        "-of", "default=noprint_wrappers=1", str(out_mp4)
    ]).decode()
    vol = subprocess.run(
        ["ffmpeg", "-i", str(out_mp4), "-af", "volumedetect", "-f", "null", os.devnull],
        capture_output=True, text=True
    ).stderr
    vol_lines = [l for l in vol.splitlines() if "mean_volume" in l or "max_volume" in l]
    print(f"SUCCESS [{platform.system()}]: {out_mp4} ({out_mp4.stat().st_size} bytes)")
    print(probe.strip())
    for l in vol_lines:
        print(l.strip())

def cmd_transcribe(args):
    """Fallback local transcription when a YouTube or local video has no built-in subtitles."""
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src = args.source
    audio_path = out_dir / "transcribe_audio.m4a"
    if src.startswith("http://") or src.startswith("https://"):
        subprocess.check_call([
            "yt-dlp", "--no-check-certificates", "-f", "bestaudio[ext=m4a]/bestaudio",
            "-o", str(audio_path), src
        ])
    else:
        audio_path = Path(src)

    # Try faster-whisper, then openai-whisper CLI
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(args.model, compute_type="int8")
        segments, _ = model.transcribe(str(audio_path), language="zh")
        lines = []
        for seg in segments:
            s, e = seg.start, seg.end
            txt = seg.text.strip()
            if txt:
                lines.append(f"{s:7.2f} -> {e:7.2f} ({int(s//60):02d}:{s%60:05.2f}) | {txt}")
        (out_dir / "transcript_ms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"OK [faster-whisper]: {len(lines)} lines saved to {out_dir / 'transcript_ms.txt'}")
        return
    except ImportError:
        pass

    whisper_cli = shutil.which("whisper")
    if whisper_cli:
        subprocess.check_call([
            whisper_cli, str(audio_path), "--model", args.model, "--language", "Chinese",
            "--output_format", "json", "--output_dir", str(out_dir)
        ])
        jpath = out_dir / f"{audio_path.stem}.json"
        jdata = json.loads(jpath.read_text(encoding="utf-8"))
        lines = []
        for seg in jdata.get("segments", []):
            s, e, txt = seg["start"], seg["end"], seg["text"].strip()
            if txt:
                lines.append(f"{s:7.2f} -> {e:7.2f} ({int(s//60):02d}:{s%60:05.2f}) | {txt}")
        (out_dir / "transcript_ms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"OK [whisper CLI]: {len(lines)} lines saved to {out_dir / 'transcript_ms.txt'}")
        return

    print("ERROR: No local Whisper installed (install faster-whisper or openai-whisper).", file=sys.stderr)
    sys.exit(2)

def _load_dotenv_values() -> dict:
    """Read key=value pairs from <SKILL_DIR>/.env if present (never prints secrets)."""
    skill_dir = Path(__file__).resolve().parent.parent
    env_file = skill_dir / ".env"
    vals = {}
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                vals[k] = v
    return vals

def _get_api_config():
    dotenv = _load_dotenv_values()
    api_key = os.environ.get("GEMINI_API_KEY") or dotenv.get("GEMINI_API_KEY") or ""
    model = os.environ.get("GEMINI_IMAGE_MODEL") or dotenv.get("GEMINI_IMAGE_MODEL") or "gemini-3.1-flash-image-preview"
    skill_dir = Path(__file__).resolve().parent.parent
    refs_dir = skill_dir / "assets" / "refs"
    perm_refs = []
    if refs_dir.exists():
        for p in sorted(refs_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                perm_refs.append(str(p))
    return api_key, model, perm_refs

def cmd_check_api(args):
    """Safely check if GEMINI_API_KEY and permanent character refs exist (never prints the key)."""
    api_key, model, perm_refs = _get_api_config()
    print(json.dumps({
        "has_api_key": bool(api_key),
        "default_model": model,
        "permanent_refs": perm_refs,
    }, ensure_ascii=False))

def _mime_for_path(p: Path) -> str:
    ext = p.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"

def _post_gemini_json(url: str, api_key: str, payload: dict, tmp_dir: Path) -> tuple[int, str]:
    """POST JSON payload via curl (avoids Python SSL cert issues on macOS/proxies) with urllib fallback."""
    payload_file = tmp_dir / "_gemini_req.json"
    payload_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    curl_bin = shutil.which("curl")
    try:
        if curl_bin:
            resp_file = tmp_dir / "_gemini_resp.json"
            proc = subprocess.run([
                curl_bin, "-sS", "-X", "POST", url,
                "-H", "Content-Type: application/json",
                "-H", f"x-goog-api-key: {api_key}",
                "--data-binary", f"@{payload_file}",
                "-o", str(resp_file),
                "-w", "%{http_code}",
            ], capture_output=True, text=True)
            code = int(proc.stdout.strip()) if proc.stdout.strip().isdigit() else 0
            body = resp_file.read_text(encoding="utf-8", errors="replace") if resp_file.exists() else proc.stderr
            resp_file.unlink(missing_ok=True)
            return code, body
        req = urllib.request.Request(
            url,
            data=payload_file.read_bytes(),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", errors="replace")
    finally:
        payload_file.unlink(missing_ok=True)

def cmd_generate_posters(args):
    """Generate 9:16 illustrated posters sequentially using user's paid GEMINI_API_KEY."""
    api_key, default_model, perm_refs = _get_api_config()
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found in environment or <SKILL_DIR>/.env", file=sys.stderr)
        sys.exit(2)

    model = args.model or default_model
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_items = json.loads(Path(args.prompts_json).read_text(encoding="utf-8"))
    items = []
    for idx, it in enumerate(raw_items, 1):
        if isinstance(it, str):
            items.append({"filename": f"{idx:02d}.png", "prompt": it})
        else:
            items.append({
                "filename": it.get("filename") or f"{idx:02d}.png",
                "prompt": it["prompt"],
            })

    ref_paths = []
    if not args.no_skill_refs:
        ref_paths.extend(perm_refs)
    if args.ref:
        ref_paths.extend(args.ref)

    ref_parts = []
    for rp in ref_paths:
        p = Path(rp)
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            ref_parts.append({"inline_data": {"mime_type": _mime_for_path(p), "data": b64}})
        else:
            print(f"WARN: Reference image not found, skipping: {rp}", file=sys.stderr)

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    saved = []

    for idx, item in enumerate(items, 1):
        out_path = out_dir / item["filename"]
        parts = list(ref_parts) + [{"text": item["prompt"]}]
        payload = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "responseModalities": ["TEXT", "IMAGE"],
                "imageConfig": {
                    "aspectRatio": args.aspect,
                    "imageSize": args.size,
                },
            },
        }

        backoff = [10, 25]
        attempt = 0
        while True:
            attempt += 1
            code, body = _post_gemini_json(url, api_key, payload, out_dir)
            if code == 200:
                data = json.loads(body)
                img_bytes = None
                for cand in data.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            img_bytes = base64.b64decode(inline["data"])
                            break
                    if img_bytes:
                        break
                if img_bytes:
                    out_path.write_bytes(img_bytes)
                    saved.append(str(out_path))
                    print(f"OK [{idx}/{len(items)}] {model} ({args.size} {args.aspect}) -> {out_path} ({len(img_bytes)} bytes)")
                    break
                print(f"ERROR [{idx}/{len(items)}]: HTTP 200 but no image returned: {body[:400]}", file=sys.stderr)
                sys.exit(1)
            elif code == 429:
                print(f"ERROR_429 [{idx}/{len(items)}]: Quota exhausted (RESOURCE_EXHAUSTED). Saved so far: {len(saved)}", file=sys.stderr)
                sys.exit(42)
            elif code == 503 and attempt <= len(backoff):
                wait_s = backoff[attempt - 1]
                print(f"WARN [{idx}/{len(items)}]: HTTP 503 overload, retrying in {wait_s}s...", file=sys.stderr)
                time.sleep(wait_s)
            else:
                print(f"ERROR [{idx}/{len(items)}]: HTTP {code}: {body[:400]}", file=sys.stderr)
                sys.exit(53 if code == 503 else 1)

        if idx < len(items):
            time.sleep(2)

    print(f"ALL_DONE: {len(saved)}/{len(items)} posters saved in {out_dir}")

def main():
    p = argparse.ArgumentParser(description="reels-clipper v3.2 cross-platform helper CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("fetch-transcript")
    p1.add_argument("url")
    p1.add_argument("--out-dir", required=True)
    p1.set_defaults(func=cmd_fetch_transcript)

    p1b = sub.add_parser("transcribe")
    p1b.add_argument("source")
    p1b.add_argument("--out-dir", required=True)
    p1b.add_argument("--model", default="small")
    p1b.set_defaults(func=cmd_transcribe)

    p1c = sub.add_parser("check-api")
    p1c.set_defaults(func=cmd_check_api)

    p1d = sub.add_parser("generate-posters")
    p1d.add_argument("--prompts-json", required=True, help="JSON list of prompts or {filename, prompt} objects")
    p1d.add_argument("--out-dir", required=True, help="Folder to save 01.png..05.png")
    p1d.add_argument("--model", default=None, help="Override Gemini image model (default: gemini-3.1-flash-image-preview)")
    p1d.add_argument("--size", default="1K", choices=["0.5K", "1K", "2K", "4K"])
    p1d.add_argument("--aspect", default="9:16")
    p1d.add_argument("--ref", action="append", default=[], help="Guest/protagonist reference image path (repeatable)")
    p1d.add_argument("--no-skill-refs", action="store_true", help="Ignore permanent reference images in assets/refs/")
    p1d.set_defaults(func=cmd_generate_posters)

    p2 = sub.add_parser("cut-clips")
    p2.add_argument("--source", required=True)
    p2.add_argument("--clips-json", required=True)
    p2.add_argument("--out-dir", required=True)
    p2.add_argument("--speed", default="1.0")
    p2.set_defaults(func=cmd_cut_clips)

    p3 = sub.add_parser("render-frames")
    p3.add_argument("--storyboard-json", required=True)
    p3.add_argument("--out-dir", required=True)
    p3.add_argument("--bg-main", default=None, help="Custom 1080x1920 main background image path")
    p3.add_argument("--bg-cover", default=None, help="Custom 1080x1920 cover/hook background image path")
    p3.add_argument("--bg-outro", default=None, help="Custom 1080x1920 outro/summary background image path")
    p3.set_defaults(func=cmd_render_frames)

    p4 = sub.add_parser("mux-video")
    p4.add_argument("--concat-txt", required=True)
    p4.add_argument("--audio", required=True)
    p4.add_argument("--out", required=True)
    p4.set_defaults(func=cmd_mux_video)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
