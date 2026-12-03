#!/usr/bin/env python3
"""
vendor_libs.py — 顶级开源动画库一键离线缓存工具
将 GSAP 3.13+ 全家桶（含免费 SplitText / DrawSVGPlugin / MorphSVGPlugin）、
Rough.js、Lottie-web、Matter.js、Three.js、ECharts、Anime.js 下载到项目本地 scenes/vendor/ 目录，
通过本地同源服务器离线加载，渲染 100% 稳定零断网白屏。
"""
import argparse
import os
import ssl
import sys
import time
import urllib.request

UA = "CodeVideoStudio/2.0"

# 主 CDN (jsDelivr) + 国内友好镜像备用 (unpkg / cdn.staticfile / fastly)
LIBS = {
    "gsap": [
        ("gsap.min.js", [
            "https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js",
            "https://fastly.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js",
            "https://unpkg.com/gsap@3.13.0/dist/gsap.min.js",
        ]),
        ("SplitText.min.js", [
            "https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/SplitText.min.js",
            "https://fastly.jsdelivr.net/npm/gsap@3.13.0/dist/SplitText.min.js",
            "https://unpkg.com/gsap@3.13.0/dist/SplitText.min.js",
        ]),
        ("DrawSVGPlugin.min.js", [
            "https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/DrawSVGPlugin.min.js",
            "https://fastly.jsdelivr.net/npm/gsap@3.13.0/dist/DrawSVGPlugin.min.js",
            "https://unpkg.com/gsap@3.13.0/dist/DrawSVGPlugin.min.js",
        ]),
        ("MorphSVGPlugin.min.js", [
            "https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/MorphSVGPlugin.min.js",
            "https://fastly.jsdelivr.net/npm/gsap@3.13.0/dist/MorphSVGPlugin.min.js",
            "https://unpkg.com/gsap@3.13.0/dist/MorphSVGPlugin.min.js",
        ]),
    ],
    "rough": [
        ("rough.js", [
            "https://cdn.jsdelivr.net/npm/roughjs@4.6.6/bundled/rough.js",
            "https://fastly.jsdelivr.net/npm/roughjs@4.6.6/bundled/rough.js",
            "https://unpkg.com/roughjs@4.6.6/bundled/rough.js",
        ]),
    ],
    "lottie": [
        ("lottie.min.js", [
            "https://cdn.jsdelivr.net/npm/lottie-web@5.12.2/build/player/lottie.min.js",
            "https://fastly.jsdelivr.net/npm/lottie-web@5.12.2/build/player/lottie.min.js",
            "https://unpkg.com/lottie-web@5.12.2/build/player/lottie.min.js",
        ]),
    ],
    "matter": [
        ("matter.min.js", [
            "https://cdn.jsdelivr.net/npm/matter-js@0.20.0/build/matter.min.js",
            "https://fastly.jsdelivr.net/npm/matter-js@0.20.0/build/matter.min.js",
            "https://unpkg.com/matter-js@0.20.0/build/matter.min.js",
        ]),
    ],
    "three": [
        ("three.min.js", [
            "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js",
            "https://fastly.jsdelivr.net/npm/three@0.160.0/build/three.min.js",
            "https://unpkg.com/three@0.160.0/build/three.min.js",
        ]),
    ],
    "echarts": [
        ("echarts.min.js", [
            "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js",
            "https://fastly.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js",
            "https://unpkg.com/echarts@5.5.1/dist/echarts.min.js",
        ]),
    ],
    "anime": [
        ("anime.umd.min.js", [
            "https://cdn.jsdelivr.net/npm/animejs@4.0.0/lib/anime.umd.min.js",
            "https://fastly.jsdelivr.net/npm/animejs@4.0.0/lib/anime.umd.min.js",
            "https://unpkg.com/animejs@4.0.0/lib/anime.umd.min.js",
        ]),
    ],
}


def build_ssl_ctx():
    ctx = ssl.create_default_context()
    if hasattr(ssl, "OP_IGNORE_UNEXPECTED_EOF"):
        ctx.options |= ssl.OP_IGNORE_UNEXPECTED_EOF
    return ctx


def download_with_mirrors(urls, dest):
    ctx = build_ssl_ctx()
    last_err = None
    for url in urls:
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
                    data = resp.read()
                if len(data) < 500:
                    raise RuntimeError(f"下载内容异常过小 ({len(data)} bytes)")
                with open(dest, "wb") as f:
                    f.write(data)
                return url, len(data)
            except Exception as e:
                last_err = e
                time.sleep(0.5)
    raise RuntimeError(f"全部镜像下载失败: {last_err}")


def main():
    p = argparse.ArgumentParser(description="一键离线缓存专业动画库到项目本地 vendor/ 目录")
    p.add_argument("--libs", required=True,
                   help=f"逗号分隔的库名，支持: {','.join(LIBS.keys())} 或 all")
    p.add_argument("--outdir", required=True, help="输出目录（如 <project>/scenes/vendor）")
    args = p.parse_args()

    wanted = list(LIBS.keys()) if args.libs.strip() == "all" else [x.strip() for x in args.libs.split(",") if x.strip()]
    unknown = [x for x in wanted if x not in LIBS]
    if unknown:
        print(f"未知动画库: {', '.join(unknown)}；可选: {', '.join(LIBS.keys())}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)
    for lib in wanted:
        for filename, urls in LIBS[lib]:
            dest = os.path.join(args.outdir, filename)
            if os.path.isfile(dest) and os.path.getsize(dest) > 500:
                print(f"已缓存跳过 [{lib}] {filename} ({os.path.getsize(dest)//1024} KB)")
                continue
            used_url, nbytes = download_with_mirrors(urls, dest)
            print(f"已下载 [{lib}] {filename} ({nbytes//1024} KB) <- {used_url}")


if __name__ == "__main__":
    main()
