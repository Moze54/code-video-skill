#!/usr/bin/env python3
"""
render_html_video.py — 确定性 HTML5 / Canvas / SVG 逐帧高清视频渲染器
基于 Python Playwright + 本地同源静态服务器 + FFmpeg image2pipe 管道，不依赖任何视频模型。

支持两种模式：
1. 静帧抽检（快速看构图、反 AI 味与字体）:
   python render_html_video.py --page scenes/S01.html --stills 0.2,1.5,3.2 --outdir qa/stills/S01
2. 逐帧高清渲染（输出 H.264 High yuv420p MP4）:
   python render_html_video.py --page scenes/S01.html --duration 4.8 --fps 30 --out output/shots/S01.mp4
"""
import argparse
import functools
import http.server
import importlib.util
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse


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


class QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path.split("?")[0] == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        # 支持 HTTP 206 Range 请求，让嵌入的真实 <video> 素材逐帧 seek 零卡顿
        range_hdr = self.headers.get("Range")
        path = self.translate_path(self.path)
        if range_hdr and os.path.isfile(path) and range_hdr.startswith("bytes="):
            file_size = os.path.getsize(path)
            m = range_hdr.replace("bytes=", "").split(",")[0].strip().split("-")
            start = int(m[0]) if m[0] else 0
            end = int(m[1]) if len(m) > 1 and m[1] else file_size - 1
            end = min(end, file_size - 1)
            length = max(0, end - start + 1)
            ctype = self.guess_type(path)
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                remain = length
                while remain > 0:
                    chunk = f.read(min(65536, remain))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remain -= len(chunk)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def start_static_server(root_dir):
    handler = functools.partial(QuietStaticHandler, directory=root_dir)
    httpd = ReusableTCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def launch_browser(p, headed=False, gpu=False):
    args = [
        "--disable-gpu-sandbox",
        "--autoplay-policy=no-user-gesture-required",
    ]
    if gpu:
        # 硬件光栅化（有独显/核显的机器大幅加速 Canvas/WebGL 场景）
        args += ["--enable-gpu-rasterization", "--enable-zero-copy", "--ignore-gpu-blocklist"]
    else:
        # 软渲染兜底（无 GPU 环境）
        args += ["--use-angle=swiftshader", "--enable-webgl", "--enable-unsafe-swiftshader"]
    chrome_exe = os.environ.get("CHROME_EXE")
    if chrome_exe and os.path.isfile(chrome_exe):
        return p.chromium.launch(headless=not headed, executable_path=chrome_exe, args=args)
    try:
        return p.chromium.launch(headless=not headed, args=args)
    except Exception:
        # Windows 兜底系统 Edge
        if os.name == "nt":
            return p.chromium.launch(headless=not headed, channel="msedge", args=args)
        raise


def wait_scene_ready(page, timeout_ms=60000):
    deadline = time.time() + timeout_ms / 1000.0
    while time.time() < deadline:
        state = page.evaluate("""() => ({
            ready: Boolean(window.__ready),
            err: window.__bootError || null,
            fonts: document.fonts ? document.fonts.status : 'loaded'
        })""")
        if state["err"]:
            raise RuntimeError(f"场景初始化报错 (__bootError): {state['err']}")
        if state["ready"] and state["fonts"] == "loaded":
            return
        time.sleep(0.05)
    raise TimeoutError(f"等待场景 window.__ready 超时 ({timeout_ms}ms)")


def render_single(page_path, root_dir, out_mp4, duration, fps, width, height, crf, preset,
                  stills, outdir, query_extra, headed, jpeg_quality, img_format, explicit_frames=0,
                  gpu=False, draft=False):
    if draft:
        # 草稿模式：构图/同步快速预览，牺牲少量画质换速度（终渲仍走原参数不降质）
        jpeg_quality = min(jpeg_quality, 85)
        crf = crf + 4
        preset = "veryfast"
    from playwright.sync_api import sync_playwright

    abs_root = os.path.abspath(root_dir)
    if page_path.startswith("http://") or page_path.startswith("https://"):
        url = page_path
        httpd = None
    else:
        abs_page = os.path.abspath(page_path)
        if not os.path.isfile(abs_page):
            raise FileNotFoundError(f"场景文件不存在: {abs_page}")
        rel = os.path.relpath(abs_page, abs_root).replace("\\", "/")
        if rel.startswith(".."):
            # 如果页面不在 root_dir 内，自动切到页面所在父目录的上一级或当前目录
            abs_root = os.path.dirname(abs_page)
            rel = os.path.basename(abs_page)
        httpd, port = start_static_server(abs_root)
        sep = "&" if "?" in rel else "?"
        q_params = {"fps": fps, **query_extra}
        if duration > 0:
            q_params["dur"] = duration
        qs = urllib.parse.urlencode(q_params)
        url = f"http://127.0.0.1:{port}/{rel}{sep}{qs}"

    console_errors = []
    try:
        with sync_playwright() as p:
            browser = launch_browser(p, headed=headed, gpu=gpu)
            context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
            page = context.new_page()
            page.on("pageerror", lambda e: console_errors.append(f"PAGEERROR: {e}"))
            page.on("console", lambda m: console_errors.append(f"CONSOLE {m.type}: {m.text}") if m.type == "error" else None)

            page.goto(url, wait_until="networkidle", timeout=60000)
            wait_scene_ready(page)

            # 若未显式传 duration，尝试读取 window.DURATION
            if duration <= 0:
                duration = float(page.evaluate("() => Number(window.DURATION || 3)"))

            if stills:
                os.makedirs(outdir, exist_ok=True)
                for ts in stills:
                    frame_idx = int(round(ts * fps))
                    page.evaluate("async ([t, f]) => { await window.renderFrame(t, f); }", [ts, frame_idx])
                    out_img = os.path.join(outdir, f"still_{ts:06.2f}s.png")
                    page.screenshot(path=out_img, type="png")
                    print(f"静帧已保存: {out_img}")
            else:
                ffmpeg_exe = find_ffmpeg()
                if not ffmpeg_exe:
                    raise RuntimeError("未找到 FFmpeg！请安装 `winget install Gyan.FFmpeg` 或 `pip install imageio-ffmpeg`")

                total_frames = explicit_frames if explicit_frames > 0 else max(1, int(round(duration * fps)))
                os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
                vcodec = "png" if img_format == "png" else "mjpeg"
                ff_cmd = [
                    ffmpeg_exe, "-y", "-v", "error",
                    "-f", "image2pipe", "-vcodec", vcodec, "-framerate", str(fps), "-i", "pipe:0",
                    "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                    "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:v", "libx264", "-profile:v", "high", "-preset", preset,
                    "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    out_mp4,
                ]
                proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
                cdp = context.new_cdp_session(page)
                t0 = time.time()
                log_step = max(1, total_frames // 8)  # 日志降频：全程只打 ~8 条进度，省 token
                try:
                    for i in range(total_frames):
                        t_sec = i / float(fps)
                        page.evaluate("async ([t, f]) => { await window.renderFrame(t, f); }", [t_sec, i])
                        if img_format == "png":
                            res = cdp.send("Page.captureScreenshot", {"format": "png"})
                        else:
                            res = cdp.send("Page.captureScreenshot", {
                                "format": "jpeg", "quality": jpeg_quality, "optimizeForSpeed": True,
                            })
                        import base64
                        proc.stdin.write(base64.b64decode(res["data"]))
                        if (i + 1) % log_step == 0 or i + 1 == total_frames:
                            elapsed = time.time() - t0
                            print(f"  [{os.path.basename(out_mp4)}] {i + 1}/{total_frames} 帧 ({(i + 1)/total_frames*100:.0f}%) [{elapsed:.1f}s]")
                finally:
                    proc.stdin.close()
                    ret = proc.wait()
                if ret != 0:
                    raise RuntimeError(f"FFmpeg 编码失败，退出码: {ret}")
                print(f"渲染完成: {out_mp4} ({total_frames} 帧 @ {fps}fps, {width}x{height})")

            browser.close()
    finally:
        if httpd:
            httpd.shutdown()
            httpd.server_close()

    if console_errors:
        print("⚠️ 渲染期间捕获浏览器错误:", file=sys.stderr)
        for err in console_errors[:10]:
            print("  " + err, file=sys.stderr)
        sys.exit(3)


def render_timeline_batch(timeline_path, root_dir, out_mp4, shots_dir, crf, preset,
                          headed, jpeg_quality, img_format, only_ids=None, theme="",
                          jobs=1, gpu=False, draft=False):
    """
    多场景异构批量渲染模式：
    遍历 timeline.json 中每个 shot.scene_file（每幕可用不同风格/不同动画库），
    按 duration_frames 精确渲染各幕 MP4，最后用 FFmpeg concat 无损拼成整片。
    --jobs N: N 个独立浏览器实例并行渲染不同幕（幕间天然无状态依赖，速度≈最慢一幕而非求和）。
    """
    ffmpeg_exe = find_ffmpeg()
    if not ffmpeg_exe:
        raise RuntimeError("未找到 FFmpeg！请安装 `winget install Gyan.FFmpeg` 或 `pip install imageio-ffmpeg`")

    with open(timeline_path, "r", encoding="utf-8") as f:
        tl = json.load(f)

    fps = int(tl.get("fps", 30))
    width = int(tl.get("width", 1920))
    height = int(tl.get("height", 1080))
    os.makedirs(shots_dir, exist_ok=True)

    pending = []          # 需要渲染的 (sid, scene_abs, dur_frames)
    shot_mp4s = []
    for shot in tl.get("shots", []):
        sid = shot["id"]
        scene_rel = shot.get("scene_file") or f"scenes/{sid}.html"
        scene_abs = scene_rel if os.path.isabs(scene_rel) else os.path.join(os.path.abspath(root_dir), scene_rel)
        dur_frames = int(shot["duration_frames"])
        shot_mp4 = os.path.join(shots_dir, f"{sid}.mp4")
        shot_mp4s.append(shot_mp4)
        if only_ids and sid not in only_ids and os.path.isfile(shot_mp4):
            print(f"[跳过复用] {sid} -> {shot_mp4}")
            continue
        pending.append((sid, scene_abs, dur_frames))

    def _render_one(task):
        sid, scene_abs, dur_frames = task
        dur_sec = dur_frames / float(fps)
        print(f"\n=== 渲染场景 {sid} ({dur_frames} 帧 / {dur_sec:.2f}s) ===")
        extra = {"shot": sid}
        if theme:
            extra["theme"] = theme
        render_single(
            page_path=scene_abs,
            root_dir=root_dir,
            out_mp4=os.path.join(shots_dir, f"{sid}.mp4"),
            duration=dur_sec,
            fps=fps,
            width=width,
            height=height,
            crf=crf,
            preset=preset,
            stills=None,
            outdir="",
            query_extra=extra,
            headed=headed,
            jpeg_quality=jpeg_quality,
            img_format=img_format,
            explicit_frames=dur_frames,
            gpu=gpu,
            draft=draft,
        )
        return sid

    if jobs > 1 and len(pending) > 1:
        from concurrent.futures import ThreadPoolExecutor, as_completed
        print(f"\n>>> 并行渲染 {len(pending)} 幕（--jobs {jobs} 个浏览器实例）")
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {pool.submit(_render_one, t): t[0] for t in pending}
            done_ids = []
            for fut in as_completed(futures):
                done_ids.append(futures[fut])
                print(f"[并行完成 {len(done_ids)}/{len(pending)}] {futures[fut]}")
    else:
        for t in pending:
            _render_one(t)

    concat_txt = os.path.join(shots_dir, "concat_list.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p_mp4 in shot_mp4s:
            safe_p = os.path.abspath(p_mp4).replace("\\", "/").replace("'", "'\\''")
            f.write(f"file '{safe_p}'\n")

    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    subprocess.check_call([
        ffmpeg_exe, "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-c", "copy", "-movflags", "+faststart", out_mp4,
    ])
    print(f"\n多场景无损拼接完成: {out_mp4} (共 {len(shot_mp4s)} 幕 / {tl.get('total_frames')} 帧)")


def main():
    p = argparse.ArgumentParser(description="确定性 HTML5/Canvas/SVG 高清逐帧视频渲染器（支持单场景与 --timeline 多场景异构混编）")
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--page", help="单场景 HTML 路径或 http URL")
    grp.add_argument("--timeline", help="timeline.json 路径：自动批量渲染所有异构场景并无损拼接")
    p.add_argument("--root", default=".", help="本地静态服务器根目录（默认当前目录，建议设为项目根以便访问 assets/）")
    p.add_argument("--out", default="", help="输出 MP4 路径")
    p.add_argument("--shots-dir", default="", help="搭配 --timeline 使用：分段 MP4 缓存目录（默认 <out同级>/shots）")
    p.add_argument("--only", default="", help="搭配 --timeline 使用：仅重渲指定幕 ID（逗号分隔，如 S02,S04）其余复用")
    p.add_argument("--duration", type=float, default=0.0, help="片段时长（秒）；0 表示自动读取 window.DURATION")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--crf", type=int, default=16, help="libx264 CRF（越小越高清，推荐 15-17）")
    p.add_argument("--preset", default="medium")
    p.add_argument("--format", default="jpeg", choices=["jpeg", "png"], help="管道帧格式（jpeg q96 极快且无可见损，png 全无损）")
    p.add_argument("--quality", type=int, default=96, help="JPEG 管道质量")
    p.add_argument("--stills", default="", help="仅抽静帧时间点（逗号分隔，如 0.2,1.5,3.2）")
    p.add_argument("--outdir", default="qa/stills", help="静帧保存目录")
    p.add_argument("--shot", default="", help="附加 ?shot=xxx URL 参数")
    p.add_argument("--theme", default="", help="附加 ?theme=xxx URL 参数")
    p.add_argument("--jobs", type=int, default=1, help="搭配 --timeline：N 个浏览器并行渲染不同幕（推荐 2-4）")
    p.add_argument("--draft", action="store_true", help="草稿模式：q85/crf+4/veryfast 快速预览构图与同步（终渲不加此参数）")
    p.add_argument("--gpu", action="store_true", help="启用硬件光栅化加速 Canvas/WebGL（无独显勿用）")
    p.add_argument("--headed", action="store_true", help="显示浏览器窗口用于调试")
    args = p.parse_args()

    if args.timeline:
        if not args.out:
            p.error("--timeline 模式必须指定 --out <video.mp4>")
        shots_dir = args.shots_dir or os.path.join(os.path.dirname(os.path.abspath(args.out)), "shots")
        only_ids = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
        render_timeline_batch(
            timeline_path=args.timeline,
            root_dir=args.root,
            out_mp4=args.out,
            shots_dir=shots_dir,
            crf=args.crf,
            preset=args.preset,
            headed=args.headed,
            jpeg_quality=args.quality,
            img_format=args.format,
            only_ids=only_ids,
            theme=args.theme,
            jobs=max(1, args.jobs),
            gpu=args.gpu,
            draft=args.draft,
        )
        return

    stills = [float(x) for x in args.stills.split(",") if x.strip()] if args.stills else None
    if not stills and not args.out:
        p.error("必须指定 --out <video.mp4> 或 --stills <t1,t2,...>")

    extra = {}
    if args.shot:
        extra["shot"] = args.shot
    if args.theme:
        extra["theme"] = args.theme

    render_single(
        page_path=args.page,
        root_dir=args.root,
        out_mp4=args.out,
        duration=args.duration,
        fps=args.fps,
        width=args.width,
        height=args.height,
        crf=args.crf,
        preset=args.preset,
        stills=stills,
        outdir=args.outdir,
        query_extra=extra,
        headed=args.headed,
        jpeg_quality=args.quality,
        img_format=args.format,
    )


if __name__ == "__main__":
    main()
