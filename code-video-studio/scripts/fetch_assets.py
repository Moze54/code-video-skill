#!/usr/bin/env python3
"""
fetch_assets.py — 观点驱动的全类型真实素材猎手（支持预设来源自动梯队路由）
支持六类真实素材抓取：
  - 零 API Key 直连：openverse_image / openverse_audio(含Freesound真实音效&BGM) /
                    wikimedia_image / wikimedia_video / wikimedia_audio /
                    archive_video / nasa_video / imgflip_meme
  - 免费 Key 商业级：pexels_video / pexels_photo / pixabay_video / pixabay_photo /
                    klipy / giphy / freesound
  - 本地常驻预设库：local_lib（从环境变量 CVS_ASSET_LIBRARY 或 --local-lib 秒查复用）

特色能力：
  1. --auto-type video|image|meme|sfx|bgm 按 assets/sources.preset.json 自动逐级检索；
  2. 下载动态 GIF 或 .webm/.ogv 视频时，自动用 FFmpeg 同步生成 H.264 MP4 帧可控副本，
     供 HTML <video> + CVS.syncMedia(t) 与代码动效 100% 帧级精准混剪；
  3. 自动登记到 assets_manifest.json（含分辨率、版权与 editorial_purpose）。
"""
import argparse
import html
import importlib.util
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

UA = "CodeVideoStudio/1.2 (+https://github.com/code-video-studio)"
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
PRESET_FILE = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "assets", "sources.preset.json"))

# 常见带斜纹水印或严防盗链的商业图库域名，自动跳过确保画面干净无水印
WATERMARK_HOST_BLACKLIST = (
    "699pic.com", "vcg.com", "veer.com", "shutterstock.com", "gettyimages.",
    "istockphoto.com", "alamy.com", "dreamstime.com", "588ku.com", "ibaotu.com",
    "nipic.com", "quanjing.com", "tuchong.com", "hellorf.com", "123rf.com",
    "depositphotos.com", "stock.adobe.com", "mizimg.com", "tukuppt.com",
)


def has_cjk(text):
    return bool(re.search(r"[\u4e00-\u9fff]", text or ""))


def is_blacklisted_url(url):
    low = (url or "").lower()
    return any(h in low for h in WATERMARK_HOST_BLACKLIST)


def build_ssl_context():
    ctx = ssl.create_default_context()
    # 兼容 Windows / OpenSSL 3.x 在代理或 CDN 下偶发 UNEXPECTED_EOF_WHILE_READING
    if hasattr(ssl, "OP_IGNORE_UNEXPECTED_EOF"):
        ctx.options |= ssl.OP_IGNORE_UNEXPECTED_EOF
    return ctx


SSL_CTX = build_ssl_context()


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


def http_get_json(url, headers=None, retries=2):
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=25, context=SSL_CTX) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    raise last_err


def download_file(url, dest_path, headers=None, retries=2):
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=90, context=SSL_CTX) as resp, open(dest_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
            return
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    raise last_err


def slugify(text):
    s = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "_", text).strip("_")
    return s[:36] or "asset"


def load_manifest(manifest_path):
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"assets": []}


def save_manifest(manifest_path, data):
    os.makedirs(os.path.dirname(os.path.abspath(manifest_path)), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def convert_to_seekable_mp4(src_path, dst_mp4, ffmpeg_exe):
    """把 GIF / WebM / OGV 转成全 I 帧或短 GOP H.264 MP4，确保 HTML <video> 逐帧 seek 零延迟不花屏。"""
    if not ffmpeg_exe:
        return False
    cmd = [
        ffmpeg_exe, "-y", "-v", "error", "-i", src_path,
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-g", "15",
        "-an", "-movflags", "+faststart", dst_mp4,
    ]
    proc = subprocess.run(cmd)
    return proc.returncode == 0 and os.path.isfile(dst_mp4)


# ================= 本地常驻预设素材库 =================

def search_local_lib(query, count, auto_type, lib_dir):
    root = lib_dir or os.environ.get("CVS_ASSET_LIBRARY", "")
    if not root or not os.path.isdir(root):
        return []
    sub_map = {
        "video": ("videos", {".mp4", ".mov", ".webm"}),
        "image": ("images", {".jpg", ".jpeg", ".png", ".webp"}),
        "meme": ("memes", {".gif", ".png", ".jpg", ".jpeg", ".webp", ".mp4"}),
        "sfx": ("sfx", {".wav", ".mp3", ".ogg", ".m4a"}),
        "bgm": ("bgm", {".mp3", ".wav", ".ogg", ".m4a"}),
    }
    sub, exts = sub_map.get(auto_type, ("", {".mp4", ".jpg", ".png", ".gif", ".wav", ".mp3"}))
    search_root = os.path.join(root, sub) if sub and os.path.isdir(os.path.join(root, sub)) else root
    tokens = [t.lower() for t in re.split(r"[\s,，_/-]+", query) if t]
    scored = []
    for dirpath, _, files in os.walk(search_root):
        for fn in files:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in exts:
                continue
            low = fn.lower()
            score = sum(1 for tok in tokens if tok in low)
            if score > 0:
                scored.append((score, os.path.join(dirpath, fn), ext))
    scored.sort(key=lambda x: -x[0])
    results = []
    for _, fpath, ext in scored[:count]:
        mtype = "gif" if ext == ".gif" else ("video" if ext in (".mp4", ".mov", ".webm") else ("audio" if ext in (".wav", ".mp3", ".ogg", ".m4a") else "image"))
        results.append({
            "type": mtype,
            "local_src": fpath,
            "ext": ext,
            "width": 0,
            "height": 0,
            "source": "local_lib",
            "license": "Local User Asset Library",
        })
    return results


# ================= 国内直连公开预设源（免代理 / 零 Key） =================

def search_bing_cn(query, count, meme_mode=False):
    """
    国内直连必应中国（cn.bing.com）检索中文高清图或中文表情包/GIF动图。
    自动过滤视觉中国/摄图网等带水印域名；meme_mode=True 时优先检索动态 GIF 并回退高清梗图。
    """
    def _fetch(q_str, gif_only):
        params = {"q": q_str, "first": 0, "count": min(count * 8, 35), "mmasync": 1}
        params["qft"] = "+filterui:photo-animatedgif" if gif_only else "+filterui:imagesize-large"
        url = "https://cn.bing.com/images/async?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={
            "User-Agent": BROWSER_UA,
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://cn.bing.com/images/",
        })
        with urllib.request.urlopen(req, timeout=18, context=SSL_CTX) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
        matches = re.findall(r'm="(\{[^"]*?murl[^"]*?\})"', body)
        out = []
        seen = set()
        for raw in matches:
            try:
                obj = json.loads(html.unescape(raw))
            except Exception:
                continue
            murl = obj.get("murl") or ""
            if not murl or murl in seen or is_blacklisted_url(murl):
                continue
            seen.add(murl)
            path_ext = os.path.splitext(urllib.parse.urlparse(murl).path)[1].lower()
            is_gif = gif_only or path_ext == ".gif" or ".gif" in murl.lower()
            ext = ".gif" if is_gif else (path_ext if path_ext in (".jpg", ".jpeg", ".png", ".webp") else ".jpg")
            out.append({
                "type": "gif" if is_gif else "image",
                "url": murl,
                "ext": ext,
                "width": 0,
                "height": 0,
                "source": "bing_cn_meme" if meme_mode else "bing_cn_image",
                "license": "Web Commentary / Fair Use (商用请复核来源版权)",
                "title": (obj.get("t") or "")[:60],
            })
        return out

    if meme_mode:
        q_meme = query if ("表情" in query or "梗" in query or "meme" in query.lower()) else f"{query} 表情包"
        items = _fetch(q_meme, gif_only=True)
        if len(items) < count:
            items.extend(_fetch(q_meme, gif_only=False))
        return items[: count * 3]
    return _fetch(query, gif_only=False)[: count * 3]


def search_shanmeng(query, count):
    """闪萌国内中文动图 API（需配置 SHANMENG_API_KEY）。"""
    key = os.environ.get("SHANMENG_API_KEY")
    if not key:
        return []
    qs = urllib.parse.urlencode({"apikey": key, "q": query, "limit": count})
    data = http_get_json(f"https://open.weshineapp.com/api/v1/index/search/{urllib.parse.quote(query)}?{qs}")
    items = data.get("data") or []
    results = []
    for it in items[:count]:
        url = (it.get("original") or {}).get("gif") or it.get("url")
        if not url:
            continue
        results.append({
            "type": "gif", "url": url, "ext": ".gif", "width": 0, "height": 0,
            "source": "shanmeng", "license": "Shanmeng API",
        })
    return results


# ================= 免 Key 公开预设源 =================

def search_openverse_image(query, count):
    qs = urllib.parse.urlencode({"q": query, "page_size": min(count * 3, 20)})
    data = http_get_json(f"https://api.openverse.org/v1/images/?{qs}")
    results = []
    for item in data.get("results", []):
        w, h = int(item.get("width") or 0), int(item.get("height") or 0)
        url = item.get("url")
        if not url or (max(w, h) > 0 and max(w, h) < 720):
            continue
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        results.append({
            "type": "image",
            "url": url,
            "ext": ext,
            "width": w,
            "height": h,
            "source": "openverse_image",
            "license": f"CC-{item.get('license', 'unknown')} ({item.get('creator', 'Openverse')})",
        })
        if len(results) >= count:
            break
    return results


def search_openverse_audio(query, count, category="sfx"):
    params = {"q": query, "page_size": min(count * 3, 20)}
    if category == "sfx":
        params["category"] = "sound_effect"
    elif category == "bgm":
        params["category"] = "music"
    qs = urllib.parse.urlencode(params)
    data = http_get_json(f"https://api.openverse.org/v1/audio/?{qs}")
    items = data.get("results", [])
    if not items and "category" in params:
        # 放宽 category 再搜一次
        params.pop("category")
        data = http_get_json(f"https://api.openverse.org/v1/audio/?{urllib.parse.urlencode(params)}")
        items = data.get("results", [])
    results = []
    for item in items:
        url = item.get("url")
        if not url:
            continue
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
        if ext not in (".mp3", ".wav", ".ogg", ".flac", ".m4a"):
            ext = ".mp3"
        results.append({
            "type": "audio",
            "url": url,
            "ext": ext,
            "width": 0,
            "height": 0,
            "duration_sec": round((item.get("duration") or 0) / 1000.0, 2),
            "source": f"openverse_audio:{item.get('provider', 'openverse')}",
            "license": f"CC-{item.get('license', 'unknown')} ({item.get('creator', '')})",
        })
        if len(results) >= count:
            break
    return results


def search_wikimedia(query, count, media_kind="image"):
    ft_map = {"image": "bitmap", "video": "video", "audio": "audio"}
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:{ft_map[media_kind]}",
        "gsrnamespace": 6,
        "gsrlimit": min(count * 4, 24),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
    })
    data = http_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = (data.get("query") or {}).get("pages") or {}
    results = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        url = info.get("url", "")
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        size_bytes = int(info.get("size") or 0)
        if media_kind == "image":
            if max(w, h) < 800 or not mime.startswith("image/"):
                continue
            ext = ".jpg" if "jpeg" in mime else (".png" if "png" in mime else ".webp")
        elif media_kind == "video":
            if not mime.startswith("video/") or size_bytes > 80 * 1024 * 1024:
                continue
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".webm"
        else:
            if not (mime.startswith("audio/") or mime == "application/ogg") or size_bytes > 30 * 1024 * 1024:
                continue
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".ogg"

        lic = ((info.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "Wikimedia Commons")
        results.append({
            "type": media_kind,
            "url": url,
            "ext": ext,
            "width": w,
            "height": h,
            "source": f"wikimedia_{media_kind}",
            "license": lic,
        })
        if len(results) >= count:
            break
    return results


def search_archive_video(query, count):
    qs = urllib.parse.urlencode({
        "q": f"({query}) AND mediatype:(movies)",
        "fl[]": ["identifier", "title"],
        "rows": min(count * 3, 12),
        "output": "json",
    }, doseq=True)
    data = http_get_json(f"https://archive.org/advancedsearch.php?{qs}")
    docs = (data.get("response") or {}).get("docs") or []
    results = []
    for doc in docs:
        ident = doc.get("identifier")
        if not ident:
            continue
        try:
            meta = http_get_json(f"https://archive.org/metadata/{ident}/files")
            mp4s = [
                f for f in meta.get("result", [])
                if str(f.get("name", "")).lower().endswith(".mp4") and int(f.get("size") or 0) < 80 * 1024 * 1024
            ]
            if not mp4s:
                continue
            pick = mp4s[0]
            url = f"https://archive.org/download/{ident}/{urllib.parse.quote(pick['name'])}"
            results.append({
                "type": "video",
                "url": url,
                "ext": ".mp4",
                "width": int(pick.get("width") or 1280),
                "height": int(pick.get("height") or 720),
                "source": "archive_video",
                "license": "Internet Archive Public Domain / Open",
            })
            if len(results) >= count:
                break
        except Exception:
            continue
    return results


def search_nasa_video(query, count):
    qs = urllib.parse.urlencode({"q": query, "media_type": "video"})
    data = http_get_json(f"https://images-api.nasa.gov/search?{qs}")
    items = (data.get("collection") or {}).get("items") or []
    results = []
    for item in items[: count * 3]:
        href = item.get("href")
        if not href:
            continue
        try:
            assets = http_get_json(href)
            mp4s = [u for u in assets if isinstance(u, str) and u.lower().endswith(".mp4")]
            if not mp4s:
                continue
            pick = next((u for u in mp4s if "medium" in u or "orig" in u), mp4s[0])
            results.append({
                "type": "video",
                "url": pick,
                "ext": ".mp4",
                "width": 1920,
                "height": 1080,
                "source": "nasa_video",
                "license": "NASA Public Domain",
            })
            if len(results) >= count:
                break
        except Exception:
            continue
    return results


def search_imgflip_meme(query, count):
    """免 Key 检索 Imgflip 热门经典梗图高清原图模板。"""
    data = http_get_json("https://api.imgflip.com/get_memes")
    memes = ((data.get("data") or {}).get("memes")) or []
    tokens = [t.lower() for t in re.split(r"[\s,，_-]+", query) if t]
    scored = []
    for m in memes:
        name = (m.get("name") or "").lower()
        score = sum(2 for tok in tokens if tok in name)
        if score > 0:
            scored.append((score, m))
    # 若无精确英文词命中，返回按热度排序的经典反应梗图供挑选
    picks = [m for _, m in sorted(scored, key=lambda x: -x[0])][:count]
    if not picks and memes:
        picks = memes[:count]
    results = []
    for m in picks:
        url = m.get("url")
        if not url:
            continue
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
        results.append({
            "type": "image",
            "url": url,
            "ext": ext,
            "width": int(m.get("width") or 0),
            "height": int(m.get("height") or 0),
            "source": "imgflip_meme",
            "license": "Meme Template / Fair Use Commentary",
            "meme_name": m.get("name", ""),
        })
    return results


# ================= 免费 API Key 商业级增强源 =================

def search_pexels(query, count, media_type, orientation):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return []
    hdrs = {"Authorization": key}
    locale = "zh-CN" if has_cjk(query) else "en-US"
    if media_type == "video":
        qs = urllib.parse.urlencode({"query": query, "per_page": count, "orientation": orientation, "locale": locale})
        data = http_get_json(f"https://api.pexels.com/videos/search?{qs}", headers=hdrs)
        results = []
        for v in data.get("videos", []):
            files = sorted(
                [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and (f.get("width") or 0) >= 1280],
                key=lambda x: abs((x.get("width") or 0) - 1920),
            ) or v.get("video_files", [])
            if not files:
                continue
            pick = files[0]
            results.append({
                "type": "video", "url": pick["link"], "ext": ".mp4",
                "width": pick.get("width", 0), "height": pick.get("height", 0),
                "duration_sec": v.get("duration", 0), "source": "pexels_video", "license": "Pexels Free License",
            })
        return results[:count]
    qs = urllib.parse.urlencode({"query": query, "per_page": count, "orientation": orientation, "locale": locale})
    data = http_get_json(f"https://api.pexels.com/v1/search?{qs}", headers=hdrs)
    return [{
        "type": "image", "url": p["src"].get("large2x") or p["src"].get("original"), "ext": ".jpg",
        "width": p.get("width", 0), "height": p.get("height", 0),
        "source": "pexels_photo", "license": "Pexels Free License",
    } for p in data.get("photos", [])[:count]]


def search_pixabay(query, count, media_type):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []
    if media_type == "video":
        qs = urllib.parse.urlencode({"key": key, "q": query, "per_page": max(count, 3)})
        data = http_get_json(f"https://pixabay.com/api/videos/?{qs}")
        results = []
        for h in data.get("hits", [])[:count]:
            vid = h.get("videos", {}).get("large") or h.get("videos", {}).get("medium")
            if vid and vid.get("url"):
                results.append({
                    "type": "video", "url": vid["url"], "ext": ".mp4",
                    "width": vid.get("width", 0), "height": vid.get("height", 0),
                    "duration_sec": h.get("duration", 0), "source": "pixabay_video", "license": "Pixabay License",
                })
        return results
    qs = urllib.parse.urlencode({"key": key, "q": query, "per_page": max(count, 3), "image_type": "photo"})
    data = http_get_json(f"https://pixabay.com/api/?{qs}")
    return [{
        "type": "image", "url": h.get("largeImageURL") or h.get("webformatURL"), "ext": ".jpg",
        "width": h.get("imageWidth", 0), "height": h.get("imageHeight", 0),
        "source": "pixabay_photo", "license": "Pixabay License",
    } for h in data.get("hits", [])[:count]]


def search_klipy(query, count):
    key = os.environ.get("KLIPY_API_KEY")
    if not key:
        return []
    qs = urllib.parse.urlencode({"q": query, "per_page": count})
    data = http_get_json(f"https://api.klipy.com/api/v1/{key}/gifs/search?{qs}")
    items = ((data.get("data") or {}).get("data")) or data.get("results") or []
    results = []
    for item in items[:count]:
        files = (item.get("file") or {}).get("hd") or (item.get("file") or {}).get("md") or {}
        mp4 = (files.get("mp4") or {}).get("url")
        gif = (files.get("gif") or {}).get("url")
        url = mp4 or gif
        if not url:
            continue
        results.append({
            "type": "video" if mp4 else "gif",
            "url": url,
            "ext": ".mp4" if mp4 else ".gif",
            "width": int((files.get("mp4") or files.get("gif") or {}).get("width") or 480),
            "height": int((files.get("mp4") or files.get("gif") or {}).get("height") or 480),
            "source": "klipy",
            "license": "KLIPY Free GIF API / Commentary",
        })
    return results


def search_giphy(query, count):
    key = os.environ.get("GIPHY_API_KEY")
    if not key:
        return []
    qs = urllib.parse.urlencode({"api_key": key, "q": query, "limit": count, "rating": "pg-13"})
    data = http_get_json(f"https://api.giphy.com/v1/gifs/search?{qs}")
    results = []
    for item in data.get("data", [])[:count]:
        orig = (item.get("images") or {}).get("original") or {}
        url = orig.get("mp4") or orig.get("url")
        if not url:
            continue
        is_mp4 = url.endswith(".mp4")
        results.append({
            "type": "video" if is_mp4 else "gif",
            "url": url,
            "ext": ".mp4" if is_mp4 else ".gif",
            "width": int(orig.get("width") or 0),
            "height": int(orig.get("height") or 0),
            "source": "giphy",
            "license": "Giphy / Commentary",
        })
    return results


def search_freesound(query, count):
    key = os.environ.get("FREESOUND_API_KEY")
    if not key:
        return []
    qs = urllib.parse.urlencode({
        "query": query, "page_size": count,
        "fields": "id,name,duration,license,previews", "token": key,
    })
    data = http_get_json(f"https://freesound.org/apiv2/search/text/?{qs}")
    results = []
    for item in data.get("results", [])[:count]:
        previews = item.get("previews") or {}
        url = previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3")
        if not url:
            continue
        results.append({
            "type": "audio", "url": url, "ext": ".mp3", "width": 0, "height": 0,
            "duration_sec": round(float(item.get("duration") or 0), 2),
            "source": "freesound", "license": item.get("license", "Freesound CC"),
        })
    return results


def dispatch_source(source, query, count, orientation, auto_type, local_lib):
    if source == "local_lib":
        return search_local_lib(query, count, auto_type, local_lib)
    if source == "bing_cn_image":
        return search_bing_cn(query, count, meme_mode=False)
    if source == "bing_cn_meme":
        return search_bing_cn(query, count, meme_mode=True)
    if source == "shanmeng":
        return search_shanmeng(query, count)
    if source == "openverse_image":
        return search_openverse_image(query, count)
    if source == "openverse_audio":
        return search_openverse_audio(query, count, category="bgm" if auto_type == "bgm" else "sfx")
    if source in ("wikimedia", "wikimedia_image"):
        return search_wikimedia(query, count, "image")
    if source == "wikimedia_video":
        return search_wikimedia(query, count, "video")
    if source == "wikimedia_audio":
        return search_wikimedia(query, count, "audio")
    if source == "archive_video":
        return search_archive_video(query, count)
    if source == "nasa_video":
        return search_nasa_video(query, count)
    if source == "imgflip_meme":
        return search_imgflip_meme(query, count)
    if source == "pexels_video":
        return search_pexels(query, count, "video", orientation)
    if source == "pexels_photo":
        return search_pexels(query, count, "photo", orientation)
    if source == "pixabay_video":
        return search_pixabay(query, count, "video")
    if source == "pixabay_photo":
        return search_pixabay(query, count, "photo")
    if source == "klipy":
        return search_klipy(query, count)
    if source == "giphy":
        return search_giphy(query, count)
    if source == "freesound":
        return search_freesound(query, count)
    return []


def inspect_image_size(path):
    if importlib.util.find_spec("PIL") is None:
        return 0, 0
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return 0, 0


def main():
    all_sources = [
        "local_lib", "bing_cn_image", "bing_cn_meme", "shanmeng",
        "openverse_image", "openverse_audio",
        "wikimedia", "wikimedia_image", "wikimedia_video", "wikimedia_audio",
        "archive_video", "nasa_video", "imgflip_meme",
        "pexels_video", "pexels_photo", "pixabay_video", "pixabay_photo",
        "klipy", "giphy", "freesound",
    ]
    p = argparse.ArgumentParser(description="按国内优先预设梯队搜索并下载真实视频/图片/中文表情包/SFX/BGM")
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--source", choices=all_sources, help="指定单一素材来源")
    grp.add_argument("--auto-type", choices=["video", "image", "meme", "sfx", "bgm"],
                     help="按 assets/sources.preset.json 预设来源优先级自动检索（含中文词自动走国内直连优先）")
    p.add_argument("--query", required=True, help="搜索关键词（支持中文直搜）")
    p.add_argument("--count", type=int, default=2)
    p.add_argument("--orientation", default="landscape", choices=["landscape", "portrait", "square"])
    p.add_argument("--outdir", required=True, help="输出目录（如 <project>/assets）")
    p.add_argument("--purpose", required=True, help="编辑用途：说明该素材服务哪个镜头的哪个观点或笑点")
    p.add_argument("--shot", default="", help="绑定镜头 ID，如 S02")
    p.add_argument("--id-prefix", default="")
    p.add_argument("--local-lib", default="", help="可选本地常驻素材库路径（覆盖 CVS_ASSET_LIBRARY）")
    p.add_argument("--no-transcode", action="store_true", help="跳过 GIF/WebM 自动转帧可控 MP4")
    args = p.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    manifest_path = os.path.join(args.outdir, "assets_manifest.json")
    manifest = load_manifest(manifest_path)

    if args.auto_type:
        with open(PRESET_FILE, "r", encoding="utf-8") as f:
            preset = json.load(f)
        cat = preset["categories"][args.auto_type]
        order = cat.get("priority_order_zh", cat["priority_order"]) if has_cjk(args.query) else cat["priority_order"]
        items = []
        used_source = None
        for src in order:
            try:
                found = dispatch_source(src, args.query, args.count, args.orientation, args.auto_type, args.local_lib)
                if found:
                    items = found
                    used_source = src
                    print(f"[auto-type={args.auto_type}] 命中预设源: {src} (候选 {len(found)} 条)")
                    break
            except Exception as e:
                print(f"  跳过源 {src}: {e}", file=sys.stderr)
    else:
        used_source = args.source
        items = dispatch_source(args.source, args.query, args.count, args.orientation, "", args.local_lib)

    if not items:
        print(
            f"未找到素材 (query={args.query})。建议直接调用内置 `search_image` 工具或放入本地素材库 CVS_ASSET_LIBRARY。",
            file=sys.stderr,
        )
        sys.exit(2)

    ffmpeg_exe = None if args.no_transcode else find_ffmpeg()
    prefix = args.id_prefix or f"{used_source}_{slugify(args.query)}"
    existing_ids = {a["id"] for a in manifest["assets"]}

    saved = []
    idx = 0
    for item in items:
        if len(saved) >= args.count:
            break
        idx += 1
        asset_id = f"{prefix}_{idx:02d}"
        while asset_id in existing_ids:
            idx += 1
            asset_id = f"{prefix}_{idx:02d}"

        dest = os.path.join(args.outdir, asset_id + item["ext"])
        try:
            if "local_src" in item:
                shutil.copyfile(item["local_src"], dest)
                print(f"复用本地库 [{asset_id}] -> {dest}")
            else:
                download_file(item["url"], dest, headers={"User-Agent": BROWSER_UA})
                if os.path.getsize(dest) < 2048:
                    os.remove(dest)
                    continue
                if item["type"] in ("image", "gif") and (item["width"] == 0 or item["height"] == 0):
                    w, h = inspect_image_size(dest)
                    if w == 0 or h == 0:
                        os.remove(dest)
                        continue
                    item["width"], item["height"] = w, h
                print(f"下载 [{asset_id}] ({item['source']}, {item['width']}x{item['height']}) -> {dest}")
        except Exception as e:
            if os.path.isfile(dest):
                os.remove(dest)
            print(f"  候选下载跳过 ({e})", file=sys.stderr)
            continue

        existing_ids.add(asset_id)

        # GIF 或非 MP4 视频自动转一份帧可控 MP4 副本，供 HTML <video> + CVS.syncMedia(t) 逐帧精准混剪
        seekable_mp4 = None
        if item["ext"] in (".gif", ".webm", ".ogv", ".mkv") and ffmpeg_exe:
            cand_mp4 = os.path.join(args.outdir, asset_id + "_seekable.mp4")
            if convert_to_seekable_mp4(dest, cand_mp4, ffmpeg_exe):
                seekable_mp4 = os.path.relpath(cand_mp4, os.path.dirname(os.path.abspath(args.outdir))).replace("\\", "/")
                print(f"  已生成帧可控混剪副本: {cand_mp4}")

        record = {
            "id": asset_id,
            "type": item["type"],
            "path": os.path.relpath(dest, os.path.dirname(os.path.abspath(args.outdir))).replace("\\", "/"),
            "abs_path": os.path.abspath(dest),
            "width": item["width"],
            "height": item["height"],
            "source": item["source"],
            "license": item["license"],
            "editorial_purpose": args.purpose,
            "used_in_shots": [args.shot] if args.shot else [],
            "fit": "contain" if item["type"] == "gif" else "cover",
        }
        if seekable_mp4:
            record["seekable_mp4"] = seekable_mp4
        if "duration_sec" in item:
            record["duration_sec"] = item["duration_sec"]
        if "meme_name" in item:
            record["meme_name"] = item["meme_name"]

        manifest["assets"].append(record)
        saved.append(record)

    if not saved:
        print("所有候选链接均下载失败（可能防盗链），请换词或用内置 search_image 重试。", file=sys.stderr)
        sys.exit(2)

    save_manifest(manifest_path, manifest)
    print(f"完成！已保存 {len(saved)} 份真实素材并登记到 {manifest_path}")


if __name__ == "__main__":
    main()
