#!/usr/bin/env python3
"""
import_materials.py — 用户自有素材一键融合工具
把任意文件夹里的音频 / 视频 / 图片素材批量探测、归类、登记进工程 assets_manifest.json，
并生成可编辑的 materials_plan.template.json（在 script.json 各幕 material_clips 中引用即可融合进成片）。

用法:
  # 1) 扫描 + 登记（自动复制进 <project>/assets/user/）
  python import_materials.py --dir "我的素材" --manifest "<project>/assets/assets_manifest.json" --prefix user

  # 2) 打印建议编排（use_as: video_with_audio / broll_video / photo / voice_clip / sfx_clip / bgm_track）
  python import_materials.py --dir "我的素材" --scan-only

探测信息包含：类型、分辨率、时长、是否含音轨，并按启发式规则给出建议用途。
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

UA = "CodeVideoStudio/2.1"

VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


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


def probe_media(path, ffmpeg_exe):
    """返回 {kind, width, height, duration_sec, has_audio}；图片走 PIL，音视频走 ffmpeg -i 解析。"""
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXTS:
        info = {"kind": "image", "width": 0, "height": 0, "duration_sec": 0.0, "has_audio": False}
        if importlib.util.find_spec("PIL"):
            try:
                from PIL import Image
                with Image.open(path) as im:
                    info["width"], info["height"] = im.size
            except Exception:
                pass
        return info

    info = {"kind": "audio" if ext in AUDIO_EXTS else "video", "width": 0, "height": 0,
            "duration_sec": 0.0, "has_audio": False}
    if not ffmpeg_exe:
        return info
    proc = subprocess.run([ffmpeg_exe, "-i", path], stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    text = proc.stderr or ""
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", text)
    if m_dur:
        info["duration_sec"] = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    m_v = re.search(r"Video:\s*\w+.*?,\s*\w+(?:\([^)]*\))?,\s*(\d+)x(\d+)", text)
    if m_v:
        info["width"], info["height"] = int(m_v.group(1)), int(m_v.group(2))
    info["has_audio"] = bool(re.search(r"Stream #\d+:\d+.*Audio:", text))
    return info


def suggest_use(info):
    d = info["duration_sec"]
    if info["kind"] == "image":
        return "photo"
    if info["kind"] == "audio":
        if d <= 3.5:
            return "sfx_clip"
        if d <= 90:
            return "voice_clip"
        return "bgm_track"
    # video
    if info["has_audio"] and d >= 2.0:
        return "video_with_audio"
    return "broll_video"


def scan_dir(src_dir):
    items = []
    for fn in sorted(os.listdir(src_dir)):
        fpath = os.path.join(src_dir, fn)
        if not os.path.isfile(fpath):
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext not in (VIDEO_EXTS | AUDIO_EXTS | IMAGE_EXTS):
            continue
        items.append((fpath, ext))
    return items


def main():
    p = argparse.ArgumentParser(description="用户自有素材（音频/视频/图片）扫描、归类与登记融合")
    p.add_argument("--dir", required=True, help="素材来源文件夹")
    p.add_argument("--manifest", default="", help="工程 assets_manifest.json 路径（提供则登记并复制素材）")
    p.add_argument("--assets-dir", default="", help="素材复制目标目录（默认 <manifest同级>/user/）")
    p.add_argument("--prefix", default="user", help="素材 ID 前缀")
    p.add_argument("--scan-only", action="store_true", help="仅扫描打印建议用途，不登记不复制")
    args = p.parse_args()

    if not os.path.isdir(args.dir):
        print(f"素材目录不存在: {args.dir}", file=sys.stderr)
        sys.exit(1)

    ffmpeg_exe = find_ffmpeg()
    items = scan_dir(args.dir)
    if not items:
        print("文件夹里没有可识别的音频/视频/图片素材", file=sys.stderr)
        sys.exit(2)

    manifest_path = args.manifest
    assets_dir = args.assets_dir or (
        os.path.join(os.path.dirname(os.path.abspath(manifest_path)), "user") if manifest_path else ""
    )
    if manifest_path and not args.scan_only:
        os.makedirs(assets_dir, exist_ok=True)
        manifest = {"assets": []}
        if os.path.isfile(manifest_path):
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        existing_ids = {a["id"] for a in manifest.get("assets", [])}

    records = []
    idx = 0
    for fpath, ext in items:
        idx += 1
        info = probe_media(fpath, ffmpeg_exe)
        use = suggest_use(info)
        stem = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "_", os.path.splitext(os.path.basename(fpath))[0])[:32] or "mat"
        asset_id = f"{args.prefix}_{stem}_{idx:02d}"
        dest_rel, dest_abs = "", ""
        if manifest_path and not args.scan_only:
            while asset_id in existing_ids:
                idx += 1
                asset_id = f"{args.prefix}_{stem}_{idx:02d}"
            dest_abs = os.path.join(assets_dir, asset_id + ext)
            shutil.copyfile(fpath, dest_abs)
            dest_rel = os.path.relpath(dest_abs, os.path.dirname(os.path.dirname(os.path.abspath(manifest_path)))).replace("\\", "/")
            existing_ids.add(asset_id)
            manifest["assets"].append({
                "id": asset_id,
                "type": "gif" if ext == ".gif" else info["kind"],
                "path": dest_rel,
                "abs_path": os.path.abspath(dest_abs),
                "width": info["width"],
                "height": info["height"],
                "duration_sec": round(info["duration_sec"], 3),
                "has_audio": info["has_audio"],
                "source": "user_material",
                "license": "User Provided (自行确认版权)",
                "editorial_purpose": "(请在 script.json material_clips 中编排使用)",
                "used_in_shots": [],
                "fit": "contain" if ext == ".gif" else "cover",
            })

        records.append({"asset_id": asset_id, "file": fpath, **info, "suggested_use": use})

    # 打印扫描表
    print("=== 用户素材扫描结果 ===")
    print(f"{'素材ID':<28} {'类型':<7} {'分辨率':<12} {'时长':>8} {'音轨':<5} {'建议用途'}")
    print("-" * 84)
    for r in records:
        res = f"{r['width']}x{r['height']}" if r["width"] else "-"
        dur = f"{r['duration_sec']:.1f}s" if r["kind"] != "image" else "-"
        aud = "有" if r["has_audio"] else "-"
        print(f"{r['asset_id']:<28} {r['kind']:<7} {res:<12} {dur:>8} {aud:<5} {r['suggested_use']}")

    if manifest_path and not args.scan_only:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        # 生成可编辑编排模板
        plan_path = os.path.join(os.path.dirname(os.path.abspath(manifest_path)), "materials_plan.template.json")
        plan = []
        for r in records:
            plan.append({
                "asset_id": r["asset_id"],
                "use_as": r["suggested_use"],
                "trigger_word": "(说到哪个词时出现，或改用 at_sec)",
                "at_sec": None,
                "trim": None if r["kind"] == "image" else [0.0, round(min(r["duration_sec"], 6.0), 2)],
                "duration_sec": 3.0 if r["kind"] == "image" else None,
                "kenburns": r["kind"] == "image",
                "layout": "fullscreen" if r["kind"] != "image" else "polaroid-4-6",
                "volume_db": -6 if r["suggested_use"] in ("voice_clip", "video_with_audio") else -12,
            })
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump({"materials": plan}, f, ensure_ascii=False, indent=2)
        print(f"\n已登记 {len(records)} 份素材 -> {manifest_path}")
        print(f"编排模板已生成 -> {plan_path}（把条目抄进 script.json 对应幕的 material_clips 即可融合）")


if __name__ == "__main__":
    main()
