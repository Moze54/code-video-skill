#!/usr/bin/env python3
"""
preflight.py — Code Video Studio 环境预检工具
探测渲染引擎 (Remotion / Playwright)、FFmpeg、字幕对齐、素材 API 与真人级 TTS 可用性。
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys


def run_version(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=8)
        return out.strip().splitlines()[0]
    except Exception:
        return None


def has_py_pkg(name):
    return importlib.util.find_spec(name) is not None


def find_ffmpeg():
    env_exe = os.environ.get("FFMPEG_EXE")
    if env_exe and os.path.isfile(env_exe):
        return env_exe
    sys_exe = shutil.which("ffmpeg")
    if sys_exe:
        return sys_exe
    if has_py_pkg("imageio_ffmpeg"):
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.isfile(exe):
                return exe
        except Exception:
            pass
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


def parse_node_major(ver_str):
    if not ver_str:
        return 0
    m = re.search(r"v?(\d+)\.", ver_str)
    return int(m.group(1)) if m else 0


def main():
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    node_ver = run_version(["node", "-v"])
    node_major = parse_node_major(node_ver)
    ffmpeg_exe = find_ffmpeg()
    ffprobe_exe = find_ffprobe(ffmpeg_exe)

    py_playwright = has_py_pkg("playwright")
    py_pillow = has_py_pkg("PIL")
    py_edge_tts = has_py_pkg("edge_tts")
    py_whisperx = has_py_pkg("whisperx")
    py_faster_whisper = has_py_pkg("faster_whisper")
    py_imageio_ffmpeg = has_py_pkg("imageio_ffmpeg")

    tts_providers = {
        "minimax": bool(os.environ.get("MINIMAX_API_KEY") and os.environ.get("MINIMAX_GROUP_ID")),
        "volcengine": bool(os.environ.get("VOLC_APPID") and os.environ.get("VOLC_ACCESS_TOKEN")),
        "siliconflow": bool(os.environ.get("SILICONFLOW_API_KEY")),
        "qwen_tts": bool(os.environ.get("DASHSCOPE_API_KEY")),
        "fish_audio": bool(os.environ.get("FISH_API_KEY")),
        "elevenlabs": bool(os.environ.get("ELEVENLABS_API_KEY")),
        "pollinations": bool(os.environ.get("POLLINATIONS_API_KEY")),
        "indextts": bool(os.environ.get("INDEXTTS_API_URL")),
        "cosyvoice_local": bool(os.environ.get("COSYVOICE_API_URL")),
        "fish_local": bool(os.environ.get("FISH_LOCAL_URL")),
        "edge_tuned": py_edge_tts,
    }

    asset_apis = {
        "local_lib": bool(os.environ.get("CVS_ASSET_LIBRARY") and os.path.isdir(os.environ.get("CVS_ASSET_LIBRARY", ""))),
        "bing_cn(中文图/中文表情包GIF-国内直连免Key)": True,
        "shanmeng(闪萌中文动图)": bool(os.environ.get("SHANMENG_API_KEY")),
        "openverse(图/音效/BGM-免Key)": True,
        "wikimedia(图/视频/音频-免Key)": True,
        "pexels(支持中文)": bool(os.environ.get("PEXELS_API_KEY")),
        "pixabay": bool(os.environ.get("PIXABAY_API_KEY")),
        "klipy": bool(os.environ.get("KLIPY_API_KEY")),
        "freesound": bool(os.environ.get("FREESOUND_API_KEY")),
    }

    # Engine & TTS recommendations
    if node_major >= 18:
        recommended_engine = "remotion_or_html_playwright"
    elif py_playwright:
        recommended_engine = "html_playwright_python"
    else:
        recommended_engine = "needs_playwright_or_node18"

    active_tier_s = [k for k in ("minimax", "volcengine", "siliconflow", "qwen_tts", "fish_audio", "elevenlabs", "pollinations") if tts_providers[k]]
    active_tier_a = [k for k in ("indextts", "cosyvoice_local", "fish_local") if tts_providers[k]]
    if active_tier_s:
        recommended_tts = active_tier_s[0]
    elif active_tier_a:
        recommended_tts = active_tier_a[0]
    elif py_edge_tts:
        recommended_tts = "edge_tuned"
    else:
        recommended_tts = "none_configured"

    actions = []
    if not ffmpeg_exe:
        actions.append("安装 FFmpeg（推荐: `winget install Gyan.FFmpeg` 或 `pip install imageio-ffmpeg`）")
    if not py_playwright and node_major < 18:
        actions.append("安装渲染器: `pip install playwright && playwright install chromium` 或升级 Node 至 20+ 使用 Remotion")
    if not py_pillow:
        actions.append("安装 Pillow 以生成带标签的 QA 接触表: `pip install pillow`")
    if recommended_tts == "none_configured":
        actions.append(
            "配置自然语音 TTS（强烈推荐配 MINIMAX_API_KEY / FISH_API_KEY / VOLC_ACCESS_TOKEN / ELEVENLABS_API_KEY / DASHSCOPE_API_KEY，"
            "或本地部署 IndexTTS-2/CosyVoice，或安装应急兜底: `pip install edge-tts`）"
        )
    elif recommended_tts == "edge_tuned":
        actions.append(
            "当前仅检测到 edge-tts 兜底方案；若追求真正百万粉 UP 主级自然感情语音，建议配置 MiniMax / 豆包 / Fish Audio / ElevenLabs API 或本地 IndexTTS-2"
        )

    report = {
        "python": py_ver,
        "node": node_ver,
        "remotion_ready": node_major >= 18,
        "ffmpeg": ffmpeg_exe,
        "ffprobe": ffprobe_exe,
        "python_packages": {
            "playwright": py_playwright,
            "pillow": py_pillow,
            "edge_tts": py_edge_tts,
            "imageio_ffmpeg": py_imageio_ffmpeg,
            "whisperx": py_whisperx,
            "faster_whisper": py_faster_whisper,
        },
        "tts_providers": tts_providers,
        "asset_apis": asset_apis,
        "recommended_engine": recommended_engine,
        "recommended_tts": recommended_tts,
        "next_actions": actions,
    }

    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    print("=== Code Video Studio 环境预检 ===")
    print(f"Python       : {py_ver}")
    print(f"Node.js      : {node_ver or '未安装'} ({'支持 Remotion' if node_major >= 18 else '低于 Node 18，优先走 Python Playwright 确定性引擎'})")
    print(f"FFmpeg       : {ffmpeg_exe or '缺失 ❌'}")
    print(f"FFprobe      : {ffprobe_exe or '缺失 ⚠️ (部分 QA 检查将使用备用方案)'}")
    print(f"Playwright   : {'已就绪 ✅' if py_playwright else '缺失 ❌'}")
    print(f"Pillow (QA)  : {'已就绪 ✅' if py_pillow else '未安装 ⚠️'}")
    print(f"词级对齐     : {'WhisperX ✅' if py_whisperx else ('faster-whisper ✅' if py_faster_whisper else '智能音节对齐模式（可装 faster-whisper 升级）')}")
    print(f"推荐渲染引擎 : {recommended_engine}")
    print(f"推荐语音引擎 : {recommended_tts}")
    print("素材源状态   : " + ", ".join(f"{k}:{'✅' if v else '未配Key'}" for k, v in asset_apis.items()))
    if actions:
        print("\n建议补齐项:")
        for idx, act in enumerate(actions, 1):
            print(f"  {idx}. {act}")
    else:
        print("\n全部核心依赖已就绪，可直接开始制片！")


if __name__ == "__main__":
    main()
