#!/usr/bin/env python3
"""
mix_audio.py — 专业三轨视频混音与音画合流脚本
功能：
1. 严格按 timeline.json 的绝对时间戳（voice_start_sec）铺排每一幕人声 WAV，彻底消除累积漂移；
2. 人声响度标准化至 -14 LUFS；
3. 自动循环背景音乐（BGM），并在人声开口时用 sidechaincompress 自动闪避（Ducking）至 -24dB 左右，结尾 2s 自然淡出；
4. 按 timeline.json 精确毫秒点叠入转场/搞笑音效（SFX）；
5. 可选直接将拼接好的视频与混音成品合流输出最终 H.264 + AAC 192kbps 成片。
"""
import argparse
import importlib.util
import json
import os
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


def resolve_sfx_file(sfx_dir, name):
    if not sfx_dir or not os.path.isdir(sfx_dir):
        return None
    for ext in ("", ".wav", ".mp3", ".ogg", ".m4a"):
        cand = os.path.join(sfx_dir, name + ext)
        if os.path.isfile(cand):
            return cand
    return None


def main():
    p = argparse.ArgumentParser(description="专业三轨混音（人声 -14 LUFS + BGM 自动闪避 + SFX 精准卡点）")
    p.add_argument("--timeline", required=True, help="timeline.json 路径")
    p.add_argument("--out", required=True, help="输出混音 WAV 路径")
    p.add_argument("--bgm", default="", help="可选背景音乐路径（MP3/WAV）")
    p.add_argument("--bgm-vol-db", type=float, default=-18.0, help="无人声时 BGM 基础音量(dB)，默认 -18")
    p.add_argument("--sfx-dir", default="", help="可选音效目录（按 timeline 中 resolved_sfx.name 匹配文件）")
    p.add_argument("--mux-video", default="", help="可选：把无声拼接视频与此音轨直接封装为最终 MP4")
    p.add_argument("--final-mp4", default="", help="搭配 --mux-video 使用的最终成片输出路径")
    args = p.parse_args()

    ffmpeg_exe = find_ffmpeg()
    if not ffmpeg_exe:
        print("错误：需要 FFmpeg 才能混音，请安装 `winget install Gyan.FFmpeg` 或 `pip install imageio-ffmpeg`", file=sys.stderr)
        sys.exit(1)

    with open(args.timeline, "r", encoding="utf-8") as f:
        tl = json.load(f)

    total_sec = float(tl["total_duration_sec"])
    inputs = []
    filter_parts = []

    # Input 0: 静音底轨，确保总时长与 timeline.json 一毫秒不差
    inputs.extend(["-f", "lavfi", "-t", f"{total_sec:.4f}", "-i", "anullsrc=r=48000:cl=stereo"])
    next_idx = 1

    voice_labels = ["[0:a]"]
    mat_sfx_labels = []

    # 素材自带音频（用户 Interview / 录音 / 画外音）并入人声总线：参与 BGM 闪避与 -14 LUFS 统一响度
    for shot in tl.get("shots", []):
        for clip in shot.get("resolved_audio_clips", []):
            mpath = clip.get("path") or ""
            if not os.path.isfile(mpath):
                print(f"⚠️ 素材音频文件不存在，跳过: {mpath}", file=sys.stderr)
                continue
            t0, t1 = clip.get("trim") or [0.0, 0.0]
            vol_db = float(clip.get("volume_db", -6.0))
            delay_ms = max(0, int(round(float(clip["start_sec"]) * 1000)))
            inputs.extend(["-i", mpath])
            chain = (
                f"[{next_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"atrim=start={float(t0):.3f}:end={float(t1):.3f},asetpts=PTS-STARTPTS,"
                f"volume={vol_db}dB,afade=t=in:d=0.03,afade=t=out:st={max(0.0, float(t1)-float(t0)-0.03):.3f}:d=0.03,"
                f"adelay={delay_ms}|{delay_ms}"
            )
            if clip.get("use_as") == "sfx_clip":
                lbl = f"[msfx{next_idx}]"
                filter_parts.append(chain + lbl)
                mat_sfx_labels.append(lbl)
            else:
                lbl = f"[v{next_idx}]"
                filter_parts.append(chain + lbl)
                voice_labels.append(lbl)
            next_idx += 1

    for shot in tl.get("shots", []):
        wav = shot.get("wav_path")
        if not wav or not os.path.isfile(wav):
            continue
        delay_ms = max(0, int(round(float(shot["voice_start_sec"]) * 1000)))
        inputs.extend(["-i", wav])
        lbl = f"[v{next_idx}]"
        filter_parts.append(
            f"[{next_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"adelay={delay_ms}|{delay_ms}{lbl}"
        )
        voice_labels.append(lbl)
        next_idx += 1

    # 合成干净人声主轨并标准化到 -14 LUFS
    filter_parts.append(
        "".join(voice_labels)
        + f"amix=inputs={len(voice_labels)}:duration=first:dropout_transition=0:normalize=0,"
        + "loudnorm=I=-14:TP=-1.5:LRA=9[voice_bus]"
    )

    mix_buses = []
    voice_sc_label = None
    if args.bgm and os.path.isfile(args.bgm):
        inputs.extend(["-stream_loop", "-1", "-i", args.bgm])
        bgm_idx = next_idx
        next_idx += 1
        fade_out_st = max(0.0, total_sec - 2.0)
        filter_parts.append("[voice_bus]asplit=2[voice_out][voice_sc]")
        voice_sc_label = "[voice_sc]"
        filter_parts.append(
            f"[{bgm_idx}:a]atrim=0:{total_sec:.4f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"volume={args.bgm_vol_db}dB,"
            f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_st:.3f}:d=2.0[bgm_ducked]"
        )
        mix_buses.extend(["[voice_out]", "[bgm_ducked]"])
    else:
        mix_buses.append("[voice_bus]")

    # 多段 BGM 计划（timeline.json 的 bgm_plan 优先）：按章节切换情绪曲目 + 突然静音窗口（ mute_windows ）
    tl_base = os.path.dirname(os.path.abspath(args.timeline))
    bgm_plan = tl.get("bgm_plan") or []
    if bgm_plan:
        seg_labels = []
        for si, seg in enumerate(bgm_plan):
            fpath = seg.get("file", "")
            if not os.path.isabs(fpath):
                fpath = os.path.join(tl_base, fpath)
            if not os.path.isfile(fpath):
                print(f"⚠️ bgm_plan[{si}] 文件不存在，跳过: {fpath}", file=sys.stderr)
                continue
            s0 = max(0.0, float(seg.get("start_sec", 0.0)))
            s1 = min(total_sec, float(seg.get("end_sec", total_sec)))
            if s1 - s0 < 0.3:
                continue
            vol_db = float(seg.get("vol_db", -18.0))
            fade_in = float(seg.get("fade_in_sec", 0.7 if si > 0 else 0.3))
            fade_out = float(seg.get("fade_out_sec", 1.6 if abs(s1 - total_sec) < 0.2 else 0.6))
            inputs.extend(["-stream_loop", "-1", "-i", fpath])
            lbl = f"[bgms{next_idx}]"
            filter_parts.append(
                f"[{next_idx}:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS,"
                f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"adelay={int(s0*1000)}|{int(s0*1000)},"
                f"volume={vol_db}dB,"
                f"afade=t=in:st={s0:.3f}:d={fade_in:.2f},"
                f"afade=t=out:st={max(s0, s1 - fade_out):.3f}:d={fade_out:.2f}{lbl}"
            )
            seg_labels.append(lbl)
            next_idx += 1

        if seg_labels:
            if voice_sc_label is None:
                filter_parts.append("[voice_bus]asplit=2[voice_out][voice_sc]")
                voice_sc_label = "[voice_sc]"
                mix_buses.remove("[voice_bus]")
                mix_buses.append("[voice_out]")
            filter_parts.append(
                "".join(seg_labels)
                + f"amix=inputs={len(seg_labels)}:duration=longest:dropout_transition=0:normalize=0[bgm_raw]"
            )
            # 突然静音窗口（喜剧社死/高潮蓄力瞬间 BGM 骤停）
            mute_windows = tl.get("mute_windows") or []
            mute_expr = "".join(
                f":volume='if(between(t,{float(w['start_sec']):.3f},{float(w['end_sec']):.3f}),0,1)':eval=frame"
                for w in mute_windows
            )
            if mute_expr:
                filter_parts.append(f"[bgm_raw]volume=enable='between(t,0,{total_sec:.3f})'{mute_expr}[bgm_muted]")
                bgm_src = "[bgm_muted]"
            else:
                bgm_src = "[bgm_raw]"
            filter_parts.append(
                f"{bgm_src}{voice_sc_label}sidechaincompress=threshold=0.015:ratio=6:attack=40:release=320:makeup=1[bgm_ducked]"
            )
            mix_buses.append("[bgm_ducked]")

    # SFX 音效轨（含用户素材 sfx_clip）
    sfx_labels = list(mat_sfx_labels)
    for shot in tl.get("shots", []):
        for sfx in shot.get("resolved_sfx", []):
            sf = resolve_sfx_file(args.sfx_dir, sfx["name"])
            if not sf:
                continue
            delay_ms = max(0, int(round(float(sfx["time_sec"]) * 1000)))
            vol_db = float(sfx.get("volume_db", -14.0))
            inputs.extend(["-i", sf])
            lbl = f"[sfx{next_idx}]"
            filter_parts.append(
                f"[{next_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"volume={vol_db}dB,adelay={delay_ms}|{delay_ms}{lbl}"
            )
            sfx_labels.append(lbl)
            next_idx += 1

    if sfx_labels:
        filter_parts.append(
            "".join(sfx_labels)
            + f"amix=inputs={len(sfx_labels)}:duration=longest:dropout_transition=0:normalize=0[sfx_bus]"
        )
        mix_buses.append("[sfx_bus]")

    if len(mix_buses) == 1:
        filter_parts.append(f"{mix_buses[0]}alimiter=limit=0.84:level=disabled:attack=3:release=40[master]")
    else:
        filter_parts.append(
            "".join(mix_buses)
            + f"amix=inputs={len(mix_buses)}:duration=first:dropout_transition=0:normalize=0,"
            + "alimiter=limit=0.84:level=disabled:attack=3:release=40[master]"
        )

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cmd = [
        ffmpeg_exe, "-y", "-v", "error",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[master]",
        "-t", f"{total_sec:.4f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        args.out,
    ]
    subprocess.check_call(cmd)
    print(f"混音母带已生成: {args.out} (时长 {total_sec:.2f}s, 48kHz Stereo)")

    if args.mux_video and args.final_mp4:
        os.makedirs(os.path.dirname(os.path.abspath(args.final_mp4)), exist_ok=True)
        mux_cmd = [
            ffmpeg_exe, "-y", "-v", "error",
            "-i", args.mux_video,
            "-i", args.out,
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart",
            args.final_mp4,
        ]
        subprocess.check_call(mux_cmd)
        print(f"成片封装完成: {args.final_mp4}")


if __name__ == "__main__":
    main()
