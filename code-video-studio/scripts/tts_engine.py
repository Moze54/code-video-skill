#!/usr/bin/env python3
"""
tts_engine.py — 真人级自然语音合成引擎（Audio-First 核心工具）
自动路由优先级：
  Tier S (商用情感大模型): minimax / volcengine / fish_audio / elevenlabs / qwen_tts
  Tier A (本地开源高拟真): indextts / cosyvoice_local / fish_local
  Tier B (调优神经兜底):   edge_tuned (逐句按情绪调 rate/pitch，拒绝机械干读)

输出：每个镜头独立 48kHz 立体声 WAV + voice_manifest.json（含精确毫秒时长）。
"""
import argparse
import asyncio
import base64
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import uuid
import wave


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


def wav_duration_ms(wav_path):
    with wave.open(wav_path, "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return round((frames / float(rate)) * 1000.0, 2)


def normalize_to_wav(src_path, dst_wav, ffmpeg_exe):
    if ffmpeg_exe:
        cmd = [
            ffmpeg_exe, "-y", "-v", "error", "-i", src_path,
            "-af", "highpass=f=75,afade=t=in:st=0:d=0.01",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", dst_wav,
        ]
        subprocess.check_call(cmd)
    else:
        if src_path.lower().endswith(".wav"):
            shutil.copyfile(src_path, dst_wav)
        else:
            raise RuntimeError(f"需要 FFmpeg 将 {src_path} 转为 48kHz WAV，请先安装 FFmpeg 或 `pip install imageio-ffmpeg`")


def apply_pronunciation_hints(text, hints):
    if not hints:
        return text
    out = text
    for k, v in hints.items():
        out = out.replace(k, v)
    return out


def http_post_json(url, payload, headers=None, expect_json=True):
    data = json.dumps(payload).encode("utf-8")
    hdrs = {"Content-Type": "application/json", "User-Agent": "CodeVideoStudio/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read()
        return json.loads(raw.decode("utf-8")) if expect_json else raw


# ---------------- Providers ----------------

def synth_minimax(text, delivery, voice_id, tmp_path):
    api_key = os.environ["MINIMAX_API_KEY"]
    group_id = os.environ["MINIMAX_GROUP_ID"]
    emotion_map = {
        "excited": "happy", "happy": "happy", "sarcastic": "happy",
        "angry": "angry", "serious": "neutral", "sad": "sad",
        "surprised": "surprised", "deadpan": "neutral", "neutral": "neutral",
    }
    emo = emotion_map.get(delivery.get("emotion", "neutral"), "neutral")
    speed = float(delivery.get("speed_ratio", 1.0))
    url = f"https://api.minimax.chat/v1/t2a_v2?GroupId={group_id}"
    payload = {
        "model": os.environ.get("MINIMAX_TTS_MODEL", "speech-02-hd"),
        "text": text,
        "stream": False,
        "voice_setting": {
            "voice_id": voice_id or os.environ.get("MINIMAX_VOICE_ID", "male-qn-qingse"),
            "speed": max(0.5, min(2.0, speed)),
            "vol": 1.0,
            "pitch": 0,
            "emotion": emo,
        },
        "audio_setting": {"sample_rate": 48000, "bitrate": 192000, "format": "mp3", "channel": 1},
    }
    resp = http_post_json(url, payload, headers={"Authorization": f"Bearer {api_key}"}, expect_json=True)
    hex_audio = (resp.get("data") or {}).get("audio")
    if not hex_audio:
        raise RuntimeError(f"MiniMax TTS 返回异常: {resp}")
    with open(tmp_path, "wb") as f:
        f.write(bytes.fromhex(hex_audio))


def synth_fish_audio(text, delivery, voice_id, tmp_path):
    api_key = os.environ["FISH_API_KEY"]
    ref_id = voice_id or os.environ.get("FISH_REFERENCE_ID")
    payload = {"text": text, "format": "mp3", "mp3_bitrate": 192, "normalize": True}
    if ref_id:
        payload["reference_id"] = ref_id
    raw = http_post_json(
        "https://api.fish.audio/v1/tts",
        payload,
        headers={"Authorization": f"Bearer {api_key}"},
        expect_json=False,
    )
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_elevenlabs(text, delivery, voice_id, tmp_path):
    api_key = os.environ["ELEVENLABS_API_KEY"]
    vid = voice_id or os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
    payload = {
        "text": text,
        "model_id": os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2"),
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.78,
            "style": 0.35 if delivery.get("emotion") in ("excited", "sarcastic") else 0.15,
            "use_speaker_boost": True,
        },
    }
    raw = http_post_json(
        url, payload,
        headers={"xi-api-key": api_key, "Accept": "audio/mpeg"},
        expect_json=False,
    )
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_volcengine(text, delivery, voice_id, tmp_path):
    appid = os.environ["VOLC_APPID"]
    token = os.environ["VOLC_ACCESS_TOKEN"]
    cluster = os.environ.get("VOLC_CLUSTER", "volcano_tts")
    vtype = voice_id or os.environ.get("VOLC_VOICE_TYPE", "zh_male_yangguangqingnian_moon_bigtts")
    payload = {
        "app": {"appid": appid, "token": token, "cluster": cluster},
        "user": {"uid": "code-video-studio"},
        "audio": {
            "voice_type": vtype,
            "encoding": "mp3",
            "speed_ratio": float(delivery.get("speed_ratio", 1.0)),
            "volume_ratio": 1.0,
            "pitch_ratio": 1.0,
        },
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "text_type": "plain",
            "operation": "query",
        },
    }
    resp = http_post_json(
        "https://openspeech.bytedance.com/api/v1/tts",
        payload,
        headers={"Authorization": f"Bearer;{token}"},
        expect_json=True,
    )
    b64 = resp.get("data")
    if not b64:
        raise RuntimeError(f"豆包语音返回异常: {resp}")
    with open(tmp_path, "wb") as f:
        f.write(base64.b64decode(b64))


def synth_qwen_tts(text, delivery, voice_id, tmp_path):
    api_key = os.environ["DASHSCOPE_API_KEY"]
    model = os.environ.get("QWEN_TTS_MODEL", "cosyvoice-v2")
    voice = voice_id or os.environ.get("QWEN_TTS_VOICE", "longxiaochun_v2")
    payload = {
        "model": model,
        "input": {"text": text},
        "parameters": {
            "voice": voice,
            "format": "mp3",
            "sample_rate": 48000,
            "rate": float(delivery.get("speed_ratio", 1.0)),
        },
    }
    raw = http_post_json(
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2speech/synthesis",
        payload,
        headers={"Authorization": f"Bearer {api_key}"},
        expect_json=False,
    )
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_siliconflow(text, delivery, voice_id, tmp_path):
    """硅基流动国内直连 API（免费注册送额度，支持 FunAudioLLM/CosyVoice2-0.5B 与 Fish Speech）。"""
    api_key = os.environ["SILICONFLOW_API_KEY"]
    model = os.environ.get("SILICONFLOW_TTS_MODEL", "FunAudioLLM/CosyVoice2-0.5B")
    voice = voice_id or os.environ.get("SILICONFLOW_VOICE_ID", f"{model}:alex")
    if ":" not in voice and model.startswith("FunAudioLLM/"):
        voice = f"{model}:{voice}"
    payload = {
        "model": model,
        "input": text,
        "voice": voice,
        "response_format": "mp3",
        "sample_rate": 44100,
        "speed": max(0.5, min(2.0, float(delivery.get("speed_ratio", 1.0)))),
        "gain": 0,
    }
    raw = http_post_json(
        "https://api.siliconflow.cn/v1/audio/speech",
        payload,
        headers={"Authorization": f"Bearer {api_key}"},
        expect_json=False,
    )
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_pollinations(text, delivery, voice_id, tmp_path):
    """Pollinations.ai OpenAI 兼容 /v1/audio/speech（2026 需在 enter.pollinations.ai 免费注册 Pollen Key）。"""
    api_key = os.environ["POLLINATIONS_API_KEY"]
    model = os.environ.get("POLLINATIONS_TTS_MODEL", "openai/tts-1")
    voice = voice_id or os.environ.get("POLLINATIONS_VOICE_ID", "nova")
    payload = {
        "model": model,
        "input": text,
        "voice": voice,
        "response_format": "mp3",
        "speed": max(0.5, min(2.0, float(delivery.get("speed_ratio", 1.0)))),
    }
    raw = http_post_json(
        "https://gen.pollinations.ai/v1/audio/speech",
        payload,
        headers={"Authorization": f"Bearer {api_key}"},
        expect_json=False,
    )
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_local_http(provider, text, delivery, voice_id, tmp_path):
    env_map = {
        "indextts": "INDEXTTS_API_URL",
        "cosyvoice_local": "COSYVOICE_API_URL",
        "fish_local": "FISH_LOCAL_URL",
    }
    url = os.environ[env_map[provider]]
    payload = {
        "text": text,
        "voice": voice_id or "",
        "emotion": delivery.get("emotion", "neutral"),
        "speed": float(delivery.get("speed_ratio", 1.0)),
    }
    raw = http_post_json(url, payload, expect_json=False)
    with open(tmp_path, "wb") as f:
        f.write(raw)


def synth_edge_tuned(text, delivery, voice_id, tmp_path):
    import edge_tts

    voice = voice_id or "zh-CN-YunxiNeural"
    speed = float(delivery.get("speed_ratio", 1.0))
    emo = delivery.get("emotion", "neutral")

    # 按情绪动态微调语速与音高，避免全程平铺直叙
    rate_delta = round((speed - 1.0) * 100)
    pitch_str = delivery.get("pitch_shift")
    if not pitch_str:
        pitch_map = {
            "excited": "+4Hz",
            "sarcastic": "+2Hz",
            "surprised": "+5Hz",
            "serious": "-2Hz",
            "deadpan": "-3Hz",
            "sad": "-4Hz",
        }
        pitch_str = pitch_map.get(emo, "+0Hz")
    rate_str = f"{rate_delta:+d}%"

    async def _run():
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate_str, pitch=pitch_str)
        await comm.save(tmp_path)

    asyncio.run(_run())


def detect_provider():
    order = [
        ("minimax", lambda: bool(os.environ.get("MINIMAX_API_KEY") and os.environ.get("MINIMAX_GROUP_ID"))),
        ("volcengine", lambda: bool(os.environ.get("VOLC_APPID") and os.environ.get("VOLC_ACCESS_TOKEN"))),
        ("siliconflow", lambda: bool(os.environ.get("SILICONFLOW_API_KEY"))),
        ("qwen_tts", lambda: bool(os.environ.get("DASHSCOPE_API_KEY"))),
        ("fish_audio", lambda: bool(os.environ.get("FISH_API_KEY"))),
        ("elevenlabs", lambda: bool(os.environ.get("ELEVENLABS_API_KEY"))),
        ("pollinations", lambda: bool(os.environ.get("POLLINATIONS_API_KEY"))),
        ("indextts", lambda: bool(os.environ.get("INDEXTTS_API_URL"))),
        ("cosyvoice_local", lambda: bool(os.environ.get("COSYVOICE_API_URL"))),
        ("fish_local", lambda: bool(os.environ.get("FISH_LOCAL_URL"))),
        ("edge_tuned", lambda: importlib.util.find_spec("edge_tts") is not None),
    ]
    for name, check in order:
        if check():
            return name
    return None


def find_imported_audio(import_dir, shot_id):
    for ext in (".wav", ".mp3", ".m4a", ".ogg", ".flac"):
        cand = os.path.join(import_dir, f"{shot_id}{ext}")
        if os.path.isfile(cand):
            return cand
    return None


def main():
    p = argparse.ArgumentParser(description="按 script.json 逐镜头生成高拟真自然语音并精准测时")
    p.add_argument("--script", required=True, help="输入 script.json 路径")
    p.add_argument("--outdir", required=True, help="分段 WAV 输出目录")
    p.add_argument("--manifest", required=True, help="输出 voice_manifest.json 路径")
    p.add_argument("--provider", default="auto",
                   choices=["auto", "minimax", "volcengine", "siliconflow", "fish_audio", "elevenlabs",
                            "qwen_tts", "pollinations", "indextts", "cosyvoice_local", "fish_local",
                            "import_dir", "edge_tuned"])
    p.add_argument("--import-dir", default="", help="配合 --provider import_dir 使用：导入现成 S01.mp3/S02.wav 分段配音")
    p.add_argument("--voice", default="", help="覆盖默认音色 ID")
    p.add_argument("--only", default="", help="仅重渲指定镜头 ID（逗号分隔，如 S03,S05）")
    args = p.parse_args()

    provider = detect_provider() if args.provider == "auto" else args.provider
    if not provider:
        print(
            "错误：未检测到可用的语音引擎。\n"
            "请配置任一高拟真 API（MINIMAX_API_KEY/VOLC_ACCESS_TOKEN/FISH_API_KEY/ELEVENLABS_API_KEY/DASHSCOPE_API_KEY）、\n"
            "或本地开源服务（INDEXTTS_API_URL/COSYVOICE_API_URL），或安装兜底 `pip install edge-tts`。",
            file=sys.stderr,
        )
        sys.exit(1)

    if provider == "edge_tuned":
        print("⚠️ 提示：当前使用 edge_tuned 情绪调优兜底方案；配置 MiniMax/豆包/Fish Audio/ElevenLabs 或本地 IndexTTS-2 可获得更强真人感情表现力。")

    ffmpeg_exe = find_ffmpeg()
    with open(args.script, "r", encoding="utf-8") as f:
        script = json.load(f)

    os.makedirs(args.outdir, exist_ok=True)
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None

    existing = {}
    if os.path.isfile(args.manifest):
        with open(args.manifest, "r", encoding="utf-8") as f:
            for item in json.load(f).get("clips", []):
                existing[item["shot_id"]] = item

    default_voice = args.voice or (script.get("voice_config") or {}).get("voice_id", "")
    global_hints = script.get("pronunciation_hints") or {}

    clips = []
    for shot in script.get("shots", []):
        sid = shot["id"]
        narration = (shot.get("narration") or "").strip()
        delivery = shot.get("delivery") or {}
        pause_before = int(delivery.get("pause_before_ms", 100))
        pause_after = int(delivery.get("pause_after_ms", 240))

        if only_set and sid not in only_set and sid in existing:
            clips.append(existing[sid])
            continue

        wav_path = os.path.join(args.outdir, f"{sid}.wav")
        if not narration:
            # 纯视觉/无口播镜头：采用脚本指定静默时长
            dur_ms = int(shot.get("silent_duration_ms", 2000))
            clips.append({
                "shot_id": sid,
                "narration": "",
                "wav_path": None,
                "voice_duration_ms": 0,
                "pause_before_ms": pause_before,
                "pause_after_ms": pause_after,
                "total_duration_ms": dur_ms,
                "provider": "silent",
            })
            continue

        tts_text = apply_pronunciation_hints(narration, {**global_hints, **(shot.get("pronunciation_hints") or {})})
        voice_id = delivery.get("voice_id") or default_voice
        tmp_ext = ".wav" if provider in ("indextts", "cosyvoice_local", "fish_local") else ".mp3"
        tmp_path = os.path.join(args.outdir, f"{sid}.tmp{tmp_ext}")

        print(f"[{provider}] 生成 {sid} ({delivery.get('emotion', 'neutral')}): {narration[:32]}...")
        if provider == "import_dir":
            if not args.import_dir:
                raise RuntimeError("使用 --provider import_dir 时必须指定 --import-dir <音频目录>")
            src_audio = find_imported_audio(args.import_dir, sid)
            if not src_audio:
                raise FileNotFoundError(f"在 {args.import_dir} 未找到 {sid}.wav/.mp3")
            tmp_path = src_audio
        elif provider == "minimax":
            synth_minimax(tts_text, delivery, voice_id, tmp_path)
        elif provider == "siliconflow":
            synth_siliconflow(tts_text, delivery, voice_id, tmp_path)
        elif provider == "pollinations":
            synth_pollinations(tts_text, delivery, voice_id, tmp_path)
        elif provider == "fish_audio":
            synth_fish_audio(tts_text, delivery, voice_id, tmp_path)
        elif provider == "elevenlabs":
            synth_elevenlabs(tts_text, delivery, voice_id, tmp_path)
        elif provider == "volcengine":
            synth_volcengine(tts_text, delivery, voice_id, tmp_path)
        elif provider == "qwen_tts":
            synth_qwen_tts(tts_text, delivery, voice_id, tmp_path)
        elif provider in ("indextts", "cosyvoice_local", "fish_local"):
            synth_local_http(provider, tts_text, delivery, voice_id, tmp_path)
        elif provider == "edge_tuned":
            synth_edge_tuned(tts_text, delivery, voice_id, tmp_path)

        normalize_to_wav(tmp_path, wav_path, ffmpeg_exe)
        if provider != "import_dir" and os.path.isfile(tmp_path):
            os.remove(tmp_path)

        dur_ms = wav_duration_ms(wav_path)
        total_ms = round(pause_before + dur_ms + pause_after, 2)
        clips.append({
            "shot_id": sid,
            "narration": narration,
            "wav_path": os.path.abspath(wav_path),
            "voice_duration_ms": dur_ms,
            "pause_before_ms": pause_before,
            "pause_after_ms": pause_after,
            "total_duration_ms": total_ms,
            "emotion": delivery.get("emotion", "neutral"),
            "provider": provider,
        })

    manifest_data = {
        "provider": provider,
        "sample_rate": 48000,
        "channels": 2,
        "total_duration_ms": round(sum(c["total_duration_ms"] for c in clips), 2),
        "clips": clips,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.manifest)), exist_ok=True)
    with open(args.manifest, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, ensure_ascii=False, indent=2)

    print(f"配音完成！共 {len(clips)} 幕，总时长 {manifest_data['total_duration_ms']/1000:.2f}s -> {args.manifest}")


if __name__ == "__main__":
    main()
