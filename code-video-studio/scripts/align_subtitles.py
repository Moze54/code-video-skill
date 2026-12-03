#!/usr/bin/env python3
"""
align_subtitles.py — Audio-First 时间轴编译器与字/词级字幕对齐工具
1. 读取 script.json + voice_manifest.json，按真实音频毫秒时长计算每幕精确起止帧，生成 timeline.json；
2. 把脚本中的 meme_triggers（表情包踩词弹出）和 sfx 解析为精确秒/帧时间戳；
3. 支持可选 WhisperX / faster-whisper 强制词级对齐，或高精度中英文音节权重切分，输出 captions.json 与 captions.srt。
"""
import argparse
import importlib.util
import json
import os
import re
import sys


def format_srt_time(sec):
    ms_total = max(0, int(round(sec * 1000)))
    h = ms_total // 3600000
    m = (ms_total % 3600000) // 60000
    s = (ms_total % 60000) // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_caption_lines(text, max_chars=16):
    """把长句按自然标点和阅读长度拆成同屏单行可读的短字幕。"""
    raw_chunks = [c.strip() for c in re.split(r"(?<=[，。！？；：、,.!?;:])", text) if c.strip()]
    lines = []
    buf = ""
    for ch in raw_chunks:
        clean_len = len(re.sub(r"\s+", "", buf + ch))
        if buf and clean_len > max_chars:
            lines.append(buf.strip("，、 "))
            buf = ch
        else:
            buf += ch
    if buf.strip():
        lines.append(buf.strip("，、 "))

    # 如果某段无标点仍超长，按字数硬切
    final = []
    for ln in lines:
        if len(ln) <= max_chars + 4:
            final.append(ln)
        else:
            for i in range(0, len(ln), max_chars):
                final.append(ln[i:i + max_chars])
    return final


def char_weight(ch):
    if ch in "，、：；":
        return 1.6
    if ch in "。！？…":
        return 2.2
    if ch.isspace():
        return 0.25
    if ord(ch) < 128:
        return 0.45
    return 1.0


def build_weighted_words(text, start_sec, end_sec):
    """在无 Whisper 时的精准音节权重字/词时间戳估算。"""
    tokens = re.findall(r"[A-Za-z0-9_'-]+|[\u4e00-\u9fff]|[^\s\w\u4e00-\u9fff]", text)
    if not tokens:
        return []
    weights = [sum(char_weight(c) for c in tok) for tok in tokens]
    total_w = sum(weights) or 1.0
    dur = max(0.05, end_sec - start_sec)
    cursor = start_sec
    words = []
    for tok, w in zip(tokens, weights):
        seg = dur * (w / total_w)
        words.append({
            "word": tok,
            "start": round(cursor, 3),
            "end": round(cursor + seg, 3),
        })
        cursor += seg
    return words


def try_faster_whisper_words(wav_path, offset_sec, language="zh"):
    if not wav_path or not os.path.isfile(wav_path):
        return None
    if importlib.util.find_spec("faster_whisper") is None:
        return None
    from faster_whisper import WhisperModel
    model_name = os.environ.get("WHISPER_MODEL", "small")
    model = WhisperModel(model_name, device="auto", compute_type="int8")
    segments, _ = model.transcribe(wav_path, language=language, word_timestamps=True)
    words = []
    for seg in segments:
        for w in (seg.words or []):
            words.append({
                "word": w.word.strip(),
                "start": round(offset_sec + w.start, 3),
                "end": round(offset_sec + w.end, 3),
            })
    return words or None


def locate_keyword_time(keyword, words, fallback_start, fallback_end):
    """查找表情包/高亮触发词在口播中的精确出现时刻。"""
    if not keyword or not words:
        return round((fallback_start + fallback_end) * 0.5, 3)
    joined = ""
    spans = []
    for w in words:
        s_idx = len(joined)
        joined += w["word"]
        spans.append((s_idx, len(joined), w["start"]))
    pos = joined.lower().find(keyword.lower())
    if pos >= 0:
        for s_idx, e_idx, ts in spans:
            if s_idx <= pos < e_idx:
                return round(ts, 3)
    return round(fallback_start + (fallback_end - fallback_start) * 0.4, 3)


def main():
    p = argparse.ArgumentParser(description="编译音频驱动的 timeline.json 与同步字幕 captions.json/srt")
    p.add_argument("--script", required=True)
    p.add_argument("--voice-manifest", required=True)
    p.add_argument("--out-timeline", required=True)
    p.add_argument("--out-captions", required=True)
    p.add_argument("--out-srt", required=True)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--max-chars", type=int, default=16, help="单行字幕最大字数")
    p.add_argument("--force-align", action="store_true", help="使用 faster-whisper 识别精确词级时间戳")
    p.add_argument("--lang", default="zh")
    p.add_argument("--assets-manifest", default="", help="可选 assets_manifest.json 路径（解析 material_clips 用户素材时需要）")
    args = p.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        script = json.load(f)
    with open(args.voice_manifest, "r", encoding="utf-8") as f:
        vman = json.load(f)

    asset_index = {}
    if args.assets_manifest and os.path.isfile(args.assets_manifest):
        with open(args.assets_manifest, "r", encoding="utf-8") as f:
            for a in json.load(f).get("assets", []):
                asset_index[a["id"]] = a

    clip_map = {c["shot_id"]: c for c in vman.get("clips", [])}
    fps = args.fps

    timeline_shots = []
    all_captions = []
    srt_entries = []
    cursor_frame = 0

    for shot in script.get("shots", []):
        sid = shot["id"]
        clip = clip_map.get(sid)
        if not clip:
            raise KeyError(f"voice_manifest.json 缺少镜头 {sid} 的配音记录")
        delivery = shot.get("delivery") or {}

        total_sec = clip["total_duration_ms"] / 1000.0
        dur_frames = max(1, int(round(total_sec * fps)))
        start_frame = cursor_frame
        end_frame = start_frame + dur_frames
        start_sec = round(start_frame / fps, 4)
        end_sec = round(end_frame / fps, 4)

        voice_start_sec = round(max(0.0, start_sec + (clip["pause_before_ms"] - int(delivery.get("audio_lead_ms", 0))) / 1000.0), 4)
        voice_end_sec = round(voice_start_sec + clip["voice_duration_ms"] / 1000.0, 4)

        narration = clip.get("narration", "").strip()
        words = []
        if narration:
            if args.force_align:
                words = try_faster_whisper_words(clip.get("wav_path"), voice_start_sec, args.lang) or []
            if not words:
                words = build_weighted_words(narration, voice_start_sec, voice_end_sec)

            # 按阅读舒适度切分为单行字幕，并给每行分配精准起止时间
            lines = split_caption_lines(narration, max_chars=args.max_chars)
            line_weights = [sum(char_weight(c) for c in ln) for ln in lines]
            lw_sum = sum(line_weights) or 1.0
            l_cur = voice_start_sec
            v_dur = max(0.05, voice_end_sec - voice_start_sec)
            for ln, lw in zip(lines, line_weights):
                l_end = min(voice_end_sec, l_cur + v_dur * (lw / lw_sum))
                sub_words = [w for w in words if w["start"] >= l_cur - 0.05 and w["start"] < l_end + 0.05]
                cap_item = {
                    "id": len(all_captions) + 1,
                    "shot_id": sid,
                    "text": ln,
                    "start": round(l_cur, 3),
                    "end": round(l_end, 3),
                    "words": sub_words,
                }
                all_captions.append(cap_item)
                srt_entries.append(
                    f"{cap_item['id']}\n{format_srt_time(l_cur)} --> {format_srt_time(l_end)}\n{ln}\n"
                )
                l_cur = l_end

        # 解析表情包踩词触发精确时间（相对镜头内时间 local_sec 和 全局时间 global_sec）
        resolved_memes = []
        for mt in (shot.get("visual") or {}).get("meme_triggers", []):
            kw = mt.get("trigger_word", "")
            global_t = locate_keyword_time(kw, words, voice_start_sec, voice_end_sec)
            resolved_memes.append({
                **mt,
                "global_start_sec": global_t,
                "local_start_sec": round(max(0.0, global_t - start_sec), 3),
                "duration_sec": float(mt.get("duration_sec", 1.2)),
            })

        # 解析 SFX 绝对时间点（pre_lap_ms 可让转场音效先于画面切入，形成影视级 J-Cut 声画错位）
        resolved_sfx = []
        for sfx in shot.get("sfx", []):
            if "trigger_word" in sfx:
                t_abs = locate_keyword_time(sfx["trigger_word"], words, voice_start_sec, voice_end_sec)
            else:
                t_abs = round(start_sec + float(sfx.get("offset_sec", 0.0)), 3)
            if "pre_lap_ms" in sfx:
                t_abs = round(max(0.0, t_abs - int(sfx["pre_lap_ms"]) / 1000.0), 3)
            resolved_sfx.append({
                "name": sfx["name"],
                "time_sec": t_abs,
                "volume_db": float(sfx.get("volume_db", -14.0)),
            })

        # 解析用户自有素材融合编排（material_clips：视频/图片→画面层，音频→混音层）
        resolved_materials = []
        resolved_audio_clips = []
        for mc in (shot.get("material_clips") or []):
            asset = asset_index.get(mc.get("asset_id", ""))
            if not asset:
                print(f"⚠️ [{sid}] material_clips 引用的素材未登记: {mc.get('asset_id')}（先跑 import_materials.py）", file=sys.stderr)
                continue
            use_as = mc.get("use_as") or ("voice_clip" if asset.get("type") == "audio" else "photo")
            # 出场时刻：trigger_word 踩词 > at_sec > offset_sec
            if mc.get("at_sec") is not None:
                t_abs = round(start_sec + float(mc["at_sec"]), 3)
            elif mc.get("trigger_word"):
                t_abs = locate_keyword_time(mc["trigger_word"], words, voice_start_sec, voice_end_sec)
            else:
                t_abs = round(start_sec + float(mc.get("offset_sec", 0.0)), 3)

            if use_as in ("voice_clip", "sfx_clip", "interview"):
                trim = mc.get("trim") or [0.0, round(asset.get("duration_sec") or 0.0, 3)]
                resolved_audio_clips.append({
                    "asset_id": mc["asset_id"],
                    "use_as": use_as,
                    "path": asset.get("abs_path") or asset.get("path"),
                    "start_sec": t_abs,
                    "trim": trim,
                    "volume_db": float(mc.get("volume_db", -6.0 if use_as != "sfx_clip" else -12.0)),
                })
            else:
                trim = mc.get("trim") or [0.0, round(asset.get("duration_sec") or 0.0, 3)]
                dur_v = float(mc.get("duration_sec") or (trim[1] - trim[0]) or 3.0)
                resolved_materials.append({
                    "asset_id": mc["asset_id"],
                    "use_as": use_as,
                    "path": asset.get("abs_path") or asset.get("path"),
                    "rel_path": asset.get("path"),
                    "kind": asset.get("type"),
                    "global_start_sec": t_abs,
                    "local_start_sec": round(max(0.0, t_abs - start_sec), 3),
                    "duration_sec": round(dur_v, 3),
                    "trim": trim,
                    "layout": mc.get("layout", "fullscreen"),
                    "kenburns": bool(mc.get("kenburns", use_as == "photo")),
                    "loop": bool(mc.get("loop", use_as in ("broll_video", "gif"))),
                })

        timeline_shots.append({
            "id": sid,
            "title": shot.get("title", sid),
            "scene_file": shot.get("scene_file", f"scenes/{sid}.html"),
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration_frames": dur_frames,
            "start_sec": start_sec,
            "end_sec": end_sec,
            "duration_sec": round(dur_frames / fps, 4),
            "voice_start_sec": voice_start_sec,
            "voice_end_sec": voice_end_sec,
            "wav_path": clip.get("wav_path"),
            "emotion": clip.get("emotion", "neutral"),
            "visual": shot.get("visual", {}),
            "resolved_memes": resolved_memes,
            "resolved_sfx": resolved_sfx,
            "resolved_materials": resolved_materials,
            "resolved_audio_clips": resolved_audio_clips,
        })
        cursor_frame = end_frame

    audio_design = script.get("audio_design") or {}
    timeline = {
        "project": script.get("project", "untitled"),
        "fps": fps,
        "width": (script.get("video_config") or {}).get("width", 1920),
        "height": (script.get("video_config") or {}).get("height", 1080),
        "total_frames": cursor_frame,
        "total_duration_sec": round(cursor_frame / fps, 4),
        "bgm_plan": audio_design.get("bgm_plan", []),
        "mute_windows": audio_design.get("mute_windows", []),
        "shots": timeline_shots,
    }

    for path in (args.out_timeline, args.out_captions, args.out_srt):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    with open(args.out_timeline, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)
    with open(args.out_captions, "w", encoding="utf-8") as f:
        json.dump({"fps": fps, "captions": all_captions}, f, ensure_ascii=False, indent=2)
    with open(args.out_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_entries))

    print(
        f"时间轴编译完成！共 {len(timeline_shots)} 幕 / {cursor_frame} 帧 ({timeline['total_duration_sec']:.2f}s)，"
        f"生成 {len(all_captions)} 条同步字幕。"
    )


if __name__ == "__main__":
    main()
