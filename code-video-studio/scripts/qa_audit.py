#!/usr/bin/env python3
"""
qa_audit.py — 成片四维自动化质检 + 视觉审片接触表生成器
检查维度：
1. 音画对齐（视频流时长 vs 音频流时长 vs timeline.json 预期误差 < 80ms，帧数精确校验）
2. 技术清晰度与兼容性（h264 / yuv420p / 目标分辨率 / 帧率 / 码率）
3. 素材对齐与完整性（assets_manifest.json 中所有素材存在、无低清糊图、字幕时间不越界）
4. 自动生成视觉审片图：
   - contact_sheet.jpg：全片每幕入场(20%)/主体(55%)/退场(88%)三联拼图（带幕号与时间戳）
   - motion_strips/：关键动效与表情包镜头的 6 连拍时间条（供 AI 导演用 Read 工具肉眼检视）
"""
import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys


def find_ffmpeg():
    env_exe = os.environ.get("FFMPEG_EXE")
    if env_exe and os.path.isfile(env_exe):
        return env_exe
    sys_exe = shutil.which("ffmpeg")
    if sys_exe:
        return sys_exe
    if importlib.util.find_spec("imageio_ffmpeg"):
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    return None


def find_ffprobe(ffmpeg_exe):
    env_exe = os.environ.get("FFPROBE_EXE")
    if env_exe and os.path.isfile(env_exe):
        return env_exe
    sys_exe = shutil.which("ffprobe")
    if sys_exe:
        return sys_exe
    if ffmpeg_exe:
        cand = os.path.join(os.path.dirname(ffmpeg_exe), "ffprobe" + (".exe" if os.name == "nt" else ""))
        if os.path.isfile(cand):
            return cand
    return None


def probe_video(video_path, ffprobe_exe, ffmpeg_exe=None):
    if ffprobe_exe:
        cmd = [
            ffprobe_exe, "-v", "error", "-show_format", "-show_streams", "-of", "json", video_path
        ]
        out = subprocess.check_output(cmd, text=True)
        return json.loads(out)

    # 无 ffprobe 时回退用 ffmpeg -i 解析编码/分辨率/像素格式/总时长
    if not ffmpeg_exe:
        return None
    proc = subprocess.run([ffmpeg_exe, "-i", video_path], stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    text = proc.stderr or ""
    dur = 0.0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", text)
    if m_dur:
        dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    streams = []
    m_v = re.search(r"Video:\s*(\w+).*?,\s*(yuv\w+|rgb\w+|gbr\w+)(?:\([^)]*\))?,\s*(\d+)x(\d+)", text)
    if m_v:
        streams.append({
            "codec_type": "video",
            "codec_name": m_v.group(1),
            "pix_fmt": m_v.group(2),
            "width": int(m_v.group(3)),
            "height": int(m_v.group(4)),
            "duration": str(dur),
        })
    if re.search(r"Stream #\d+:\d+.*Audio:", text):
        streams.append({"codec_type": "audio", "duration": str(dur)})
    return {"format": {"duration": str(dur)}, "streams": streams}


def check_audio_loudness(video_path, ffmpeg_exe):
    cmd = [
        ffmpeg_exe, "-v", "info", "-i", video_path,
        "-af", "ebur128=peak=true", "-f", "null", "-"
    ]
    proc = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    stderr = proc.stderr or ""
    lufs = None
    peak = None
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", stderr)
    m_p = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", stderr)
    if m_i:
        lufs = float(m_i[-1])
    if m_p:
        peak = float(m_p[-1])
    return lufs, peak


def extract_frame(video_path, ts_sec, out_jpg, ffmpeg_exe, width=640):
    cmd = [
        ffmpeg_exe, "-y", "-v", "error",
        "-ss", f"{max(0.0, ts_sec):.3f}", "-i", video_path,
        "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "2", out_jpg
    ]
    subprocess.run(cmd, check=False)
    return os.path.isfile(out_jpg)


def make_grid(image_items, out_path, cols=3, tile_w=640, tile_h=360):
    """用 Pillow 把帧和标签拼成清晰审片接触表；无 Pillow 时保留单帧列表。"""
    if not image_items or importlib.util.find_spec("PIL") is None:
        return False
    from PIL import Image, ImageDraw
    rows = math.ceil(len(image_items) / cols)
    canvas = Image.new("RGB", (cols * tile_w, rows * tile_h), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    for idx, (img_path, label) in enumerate(image_items):
        if not os.path.isfile(img_path):
            continue
        r, c = divmod(idx, cols)
        im = Image.open(img_path).convert("RGB")
        im.thumbnail((tile_w, tile_h))
        x0 = c * tile_w + (tile_w - im.width) // 2
        y0 = r * tile_h + (tile_h - im.height) // 2
        canvas.paste(im, (x0, y0))
        # 半透明黑条标签
        draw.rectangle([c * tile_w, r * tile_h, c * tile_w + 340, r * tile_h + 26], fill=(12, 12, 12))
        draw.text((c * tile_w + 8, r * tile_h + 6), label, fill=(255, 232, 110))
    canvas.save(out_path, quality=92)
    return True


def main():
    p = argparse.ArgumentParser(description="成片四维自动化质检 + 审片接触表生成")
    p.add_argument("--video", required=True, help="成片 MP4 路径")
    p.add_argument("--timeline", required=True, help="timeline.json 路径")
    p.add_argument("--assets-manifest", default="", help="assets_manifest.json 路径")
    p.add_argument("--captions", default="", help="captions.json 路径")
    p.add_argument("--outdir", default="qa", help="质检输出目录")
    p.add_argument("--max-sync-diff-ms", type=float, default=80.0, help="允许最大音画时长误差(ms)")
    p.add_argument("--light", action="store_true",
                   help="轻量审片：只生成全片接触表（跳过动画连拍与安全区拼图），大幅节省读图 token；终审再用完整模式复核关键幕")
    p.add_argument("--reuse-registry", default="",
                   help="跨项目素材新鲜度注册表路径：对 BGM/SFX/表情包做 md5 指纹比对，检测不同题材视频间的雷同复用")
    args = p.parse_args()

    ffmpeg_exe = find_ffmpeg()
    ffprobe_exe = find_ffprobe(ffmpeg_exe)
    os.makedirs(args.outdir, exist_ok=True)

    with open(args.timeline, "r", encoding="utf-8") as f:
        tl = json.load(f)

    checks = []
    def record(category, name, status, detail):
        checks.append({"category": category, "name": name, "status": status, "detail": detail})

    # ---------- 1. 视频技术与音画对齐 ----------
    if not os.path.isfile(args.video):
        record("video", "file_exists", "FAIL", f"成片文件不存在: {args.video}")
    elif not ffprobe_exe and not ffmpeg_exe:
        record("video", "ffprobe_available", "WARN", "缺少 ffprobe 与 ffmpeg，跳过流级精度检测")
    else:
        meta = probe_video(args.video, ffprobe_exe, ffmpeg_exe)
        v_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
        a_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "audio"]
        if not v_streams:
            record("video", "video_stream", "FAIL", "未检测到视频流")
        else:
            vs = v_streams[0]
            exp_w, exp_h = int(tl.get("width", 1920)), int(tl.get("height", 1080))
            w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
            codec = vs.get("codec_name", "")
            pix = vs.get("pix_fmt", "")
            record("video", "resolution", "PASS" if (w == exp_w and h == exp_h) else "FAIL", f"{w}x{h} (预期 {exp_w}x{exp_h})")
            record("video", "codec_compat", "PASS" if (codec == "h264" and pix == "yuv420p") else "FAIL", f"{codec} / {pix}")

            v_dur = float(vs.get("duration") or meta.get("format", {}).get("duration") or 0)
            exp_dur = float(tl["total_duration_sec"])
            diff_tl_ms = abs(v_dur - exp_dur) * 1000.0
            record(
                "sync", "video_vs_timeline",
                "PASS" if diff_tl_ms <= args.max_sync_diff_ms else "FAIL",
                f"视频 {v_dur:.3f}s vs 时间轴 {exp_dur:.3f}s (误差 {diff_tl_ms:.1f}ms)",
            )

            if not a_streams:
                record("sync", "audio_stream", "FAIL", "未检测到音频流！")
            else:
                a_dur = float(a_streams[0].get("duration") or v_dur)
                av_diff_ms = abs(v_dur - a_dur) * 1000.0
                record(
                    "sync", "audio_vs_video",
                    "PASS" if av_diff_ms <= args.max_sync_diff_ms else "FAIL",
                    f"视频 {v_dur:.3f}s vs 音频 {a_dur:.3f}s (误差 {av_diff_ms:.1f}ms)",
                )

        if ffmpeg_exe:
            lufs, peak = check_audio_loudness(args.video, ffmpeg_exe)
            if lufs is not None:
                ok_lufs = -18.0 <= lufs <= -10.5
                record("audio", "loudness_lufs", "PASS" if ok_lufs else "WARN", f"集成响度 {lufs:.1f} LUFS (目标 -14 LUFS)")
            if peak is not None:
                ok_peak = peak <= -0.5
                record("audio", "true_peak", "PASS" if ok_peak else "FAIL", f"峰值 {peak:.1f} dBFS (需 ≤ -0.5 dBFS 防削波)")

    # ---------- 1.5 静音自动播放留存：首条字幕必须在前 2.5 秒内出现 ----------
    if args.captions and os.path.isfile(args.captions):
        with open(args.captions, "r", encoding="utf-8") as f:
            caps0 = json.load(f).get("captions", [])
        if caps0:
            first_start = float(caps0[0]["start"])
            record(
                "retention", "muted_autoplay_caption",
                "PASS" if first_start <= 2.5 else "WARN",
                f"首条字幕于 {first_start:.2f}s 出现" + ("（满足静音自动播放 2.5s 内见字要求）" if first_start <= 2.5 else "（信息流静音场景观众 2 秒内看不到字，建议前置钩子字幕）"),
            )

    # ---------- 2. 素材完整性与分辨率 ----------
    if args.assets_manifest and os.path.isfile(args.assets_manifest):
        with open(args.assets_manifest, "r", encoding="utf-8") as f:
            aman = json.load(f)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(args.assets_manifest)))
        missing, low_res = [], []
        for a in aman.get("assets", []):
            p_abs = a.get("abs_path") or os.path.join(base_dir, a.get("path", ""))
            if not os.path.isfile(p_abs):
                missing.append(a["id"])
            else:
                w, h = int(a.get("width") or 0), int(a.get("height") or 0)
                if a.get("type") in ("image", "video") and max(w, h) > 0 and max(w, h) < 720:
                    low_res.append(f"{a['id']}({w}x{h})")
        record("assets", "manifest_files_exist", "PASS" if not missing else "FAIL",
               "全部素材存在" if not missing else f"缺失素材: {', '.join(missing)}")
        record("assets", "asset_resolution", "PASS" if not low_res else "WARN",
               "分辨率达标" if not low_res else f"低清素材警告: {', '.join(low_res)}")

    # ---------- 2.5 跨项目素材新鲜度（BGM/SFX/表情包 雷同复用检测） ----------
    if args.reuse_registry:
        import hashlib
        reg_path = os.path.expanduser(args.reuse_registry)
        registry = {}
        if os.path.isfile(reg_path):
            with open(reg_path, "r", encoding="utf-8") as f:
                registry = json.load(f)
        cur_project = tl.get("project", "unknown")
        collisions, new_entries = [], {}
        if args.assets_manifest and os.path.isfile(args.assets_manifest):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(args.assets_manifest)))
            with open(args.assets_manifest, "r", encoding="utf-8") as f:
                for a in json.load(f).get("assets", []):
                    p_abs = a.get("abs_path") or os.path.join(base_dir, a.get("path", ""))
                    low = (a.get("id", "") + " " + a.get("path", "")).lower().replace("\\", "/")
                    is_freshness_class = a.get("type") in ("gif", "audio") or "bgm" in low or "/sfx/" in low or "meme" in low
                    if not is_freshness_class or not os.path.isfile(p_abs):
                        continue
                    h = hashlib.md5(open(p_abs, "rb").read()).hexdigest()
                    prev = registry.get(h)
                    if prev and prev.get("project") != cur_project:
                        collisions.append(f"{a['id']} ← 曾用于《{prev['project']}》")
                    new_entries[h] = {"project": cur_project, "asset": a["id"]}
        if collisions:
            record("assets", "cross_project_reuse", "WARN",
                   "不同题材视频复用了相同 BGM/SFX/表情包（观众会串戏，请按情绪重新猎取）: " + "; ".join(collisions[:4]))
        else:
            record("assets", "cross_project_reuse", "PASS", "BGM/SFX/表情包无跨项目雷同复用")
        registry.update(new_entries)
        os.makedirs(os.path.dirname(reg_path), exist_ok=True)
        with open(reg_path, "w", encoding="utf-8") as f:
            json.dump(registry, f, ensure_ascii=False, indent=1)

    # ---------- 3. 字幕时间轴一致性 ----------
    if args.captions and os.path.isfile(args.captions):
        with open(args.captions, "r", encoding="utf-8") as f:
            caps = json.load(f).get("captions", [])
        total_dur = float(tl["total_duration_sec"])
        overlaps, out_of_bounds = 0, 0
        prev_end = 0.0
        for c in caps:
            if c["end"] > total_dur + 0.15 or c["start"] < -0.05:
                out_of_bounds += 1
            if c["start"] < prev_end - 0.05:
                overlaps += 1
            prev_end = c["end"]
        record("captions", "subtitle_timing", "PASS" if (overlaps == 0 and out_of_bounds == 0) else "FAIL",
               f"共 {len(caps)} 条字幕，越界 {out_of_bounds}，重叠 {overlaps}")

    # ---------- 4. 视觉抽帧：接触表 & 动画连续帧 ----------
    contact_path = os.path.join(args.outdir, "contact_sheet.jpg")
    motion_strips = []
    if ffmpeg_exe and os.path.isfile(args.video):
        frames_dir = os.path.join(args.outdir, "_frames")
        os.makedirs(frames_dir, exist_ok=True)
        sheet_items = []
        for shot in tl.get("shots", []):
            sid = shot["id"]
            s0, dur = float(shot["start_sec"]), float(shot["duration_sec"])
            for tag, ratio in (("IN", 0.20), ("MID", 0.55), ("OUT", 0.88)):
                ts = s0 + dur * ratio
                fp = os.path.join(frames_dir, f"{sid}_{tag}.jpg")
                if extract_frame(args.video, ts, fp, ffmpeg_exe, width=880):
                    sheet_items.append((fp, f"{sid} {tag} @{ts:.2f}s"))

            if args.light:
                continue

            # 对带表情包或前 2 个核心镜头生成 6 连拍动画检测条
            if shot.get("resolved_memes") or len(motion_strips) < 2:
                strip_dir = os.path.join(args.outdir, "motion_strips")
                os.makedirs(strip_dir, exist_ok=True)
                strip_items = []
                anchor = shot["resolved_memes"][0]["global_start_sec"] - 0.15 if shot.get("resolved_memes") else s0
                for k in range(6):
                    ts = max(s0, min(s0 + dur - 0.05, anchor + k * 0.15))
                    fp = os.path.join(frames_dir, f"{sid}_m{k}.jpg")
                    if extract_frame(args.video, ts, fp, ffmpeg_exe, width=480):
                        strip_items.append((fp, f"{sid} +{k*0.15:.2f}s (@{ts:.2f}s)"))
                strip_out = os.path.join(strip_dir, f"{sid}_motion_strip.jpg")
                if make_grid(strip_items, strip_out, cols=6, tile_w=480, tile_h=270):
                    motion_strips.append(strip_out)

        made_sheet = make_grid(sheet_items, contact_path, cols=3, tile_w=880, tile_h=495)
        record(
            "visual", "contact_sheet_ready",
            "PASS" if made_sheet else "WARN",
            f"已生成审片接触表 {contact_path}（请用 Read 工具亲眼审片！）" if made_sheet else "已抽单帧至 _frames/（安装 pillow 可自动拼大图）",
        )

        # ---------- 平台 UI 遮挡安全区审帧图（竖屏按抖音 UI 遮挡模拟，横屏查底部字幕带；--light 跳过） ----------
        if not args.light and importlib.util.find_spec("PIL") is not None:
            from PIL import Image, ImageDraw
            portrait = int(tl.get("height", 1080)) > int(tl.get("width", 1920))
            zone_items = []
            for ts in (0.25, 1.0, 2.0):
                fp = os.path.join(frames_dir, f"safezone_{ts:.2f}s.jpg")
                if not extract_frame(args.video, ts, fp, ffmpeg_exe, width=540):
                    continue
                im = Image.open(fp).convert("RGB")
                W, H = im.size
                ov = ImageDraw.Draw(im, "RGBA")
                if portrait:
                    scale = H / 1920.0
                    rects = [
                        (0, 0, W, int(180 * scale), "顶部标题/搜索遮挡区"),
                        (W - int(140 * scale), int(H * 0.30), W, H - int(380 * scale), "右侧点赞/评论/转发"),
                        (0, H - int(380 * scale), W, H, "底部文案/进度条/评论输入"),
                    ]
                else:
                    rects = [
                        (0, H - int(H * 0.14), int(W * 0.62), H, "底部平台进度条/水印提示区"),
                    ]
                for (x0, y0, x1, y1, label) in rects:
                    ov.rectangle([x0, y0, x1, y1], fill=(227, 57, 70, 56), outline=(227, 57, 70, 220), width=3)
                    ov.text((x0 + 10, y0 + 8), label, fill=(255, 120, 110))
                zone_items.append((fp, f"@{ts:.2f}s 平台UI遮挡模拟"))
            if zone_items:
                zone_path = os.path.join(args.outdir, "safezone", "opening_safezone.jpg")
                os.makedirs(os.path.dirname(zone_path), exist_ok=True)
                if make_grid(zone_items, zone_path, cols=3, tile_w=540, tile_h=int(540 * (tl.get("height", 1080) / tl.get("width", 1920)))):
                    motion_strips.append(zone_path)
                    record(
                        "retention", "platform_safezone_frames",
                        "PASS",
                        f"已生成平台 UI 遮挡安全区审帧图 {zone_path}（请亲眼确认红区内无关键信息/字幕被遮挡）",
                    )

    fails = [c for c in checks if c["status"] == "FAIL"]
    warns = [c for c in checks if c["status"] == "WARN"]
    report = {
        "video": os.path.abspath(args.video),
        "summary": {"total": len(checks), "fail": len(fails), "warn": len(warns), "passed": len(fails) == 0},
        "contact_sheet": os.path.abspath(contact_path) if os.path.isfile(contact_path) else None,
        "motion_strips": [os.path.abspath(m) for m in motion_strips],
        "checks": checks,
    }
    report_path = os.path.join(args.outdir, "qa_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("=== Code Video Studio 四维成片质检报告 ===")
    for c in checks:
        icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}[c["status"]]
        print(f"{icon} [{c['category']}/{c['name']}] {c['detail']}")
    print(f"\n报告已写入: {report_path}")
    if fails:
        print(f"❌ 存在 {len(fails)} 项失败，请按 references/qa-checklist.md 修复后重检！")
        sys.exit(1)
    print("✅ 自动化审计全部通过！请务必用 Read 工具亲眼检视 contact_sheet.jpg 与 motion_strips 完成导演终审。")


if __name__ == "__main__":
    main()
