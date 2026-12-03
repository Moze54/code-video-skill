#!/usr/bin/env python3
"""
make_covers.py — 独立高点击率(CTR)封面生成器
封面是视频的"第一作品"（决定 70% 点击率），绝不随手截帧！
- 三元素法则：1 个强情绪主关键词（≤8 字超大粗字）+ 1 个强视觉焦点（荧光底/红圈/表情包）+ 1 个小副标签
- 封面文字绝不照抄标题（与标题打悬念配合）
- 一次产出双版：16:9 横屏 1920×1080（B站/YouTube）+ 3:4 竖屏 1080×1440（小红书/抖音）
用法:
  python make_covers.py --cover cover.json --outdir output/
cover.json 字段见 assets/templates/cover.example.json
"""
import argparse
import html
import json
import os
import sys
import importlib.util

THEMES = {
    "comic": {
        "bg": "#FBF7EE", "ink": "#1A1A1A", "accent": "#E63946",
        "marker": "#FFD43B", "surface": "#FFFFFF",
        "font_head": '"Noto Sans SC", "Microsoft YaHei", sans-serif',
        "font_mono": 'Consolas, "JetBrains Mono", monospace',
        "border": 4, "hard_shadow": True,
    },
    "editorial": {
        "bg": "#F4EFE6", "ink": "#161614", "accent": "#C93B2B",
        "marker": "#FFE566", "surface": "#FCF9F2",
        "font_head": '"Noto Serif SC", "Songti SC", Georgia, serif',
        "font_mono": '"JetBrains Mono", Consolas, monospace',
        "border": 2, "hard_shadow": False,
    },
    "noir": {
        "bg": "#141311", "ink": "#EFEAE0", "accent": "#C89B54",
        "marker": "#9E2A2B", "surface": "#1F1D1A",
        "font_head": '"Noto Serif SC", Georgia, serif',
        "font_mono": '"JetBrains Mono", Consolas, monospace',
        "border": 2, "hard_shadow": False,
    },
}


def build_html(cfg, theme, w, h, kw_fs, badge_img=None):
    kw = html.escape(cfg.get("cover_keyword", ""))
    sub = html.escape(cfg.get("sub_label", ""))
    badge = html.escape(cfg.get("badge", ""))
    meme_img = cfg.get("meme_image")
    bg_img = cfg.get("bg_image")
    border = theme["border"]
    shadow = f"{w//230}px {w//230}px 0 {theme['ink']}" if theme["hard_shadow"] else "0 22px 60px rgba(0,0,0,0.25)"
    meme_html = ""
    if meme_img:
        meme_html = (
            f'<div class="polaroid"><img src="file:///{meme_img.replace(os.sep, "/")}"/></div>'
        )
    bg_style = (
        f'background-image:linear-gradient(105deg, rgba(0,0,0,0.44) 0%, rgba(0,0,0,0.12) 55%, rgba(0,0,0,0) 100%), url("file:///{bg_img.replace(os.sep, "/")}");'
        if bg_img
        else f"background:{theme['bg']};"
    )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:{w}px;height:{h}px;overflow:hidden;position:relative;font-family:{theme['font_head']};}}
.stage{{position:absolute;inset:0;{bg_style}background-size:cover;background-position:center;}}
.scrim{{position:absolute;inset:0;background:linear-gradient(to top, rgba(0,0,0,0.30), rgba(0,0,0,0) 46%);}}
.badge{{position:absolute;top:{int(h*0.055)}px;left:{int(w*0.05)}px;background:{theme['ink']};color:{theme['marker']};
  font-family:{theme['font_mono']};font-weight:800;font-size:{max(20, w//64)}px;padding:10px 20px;letter-spacing:0.1em;}}
.kw-wrap{{position:absolute;left:{int(w*0.055)}px;bottom:{int(h*0.10 if not meme_img else h*0.16)}px;max-width:{int(w*0.72)}px;}}
.kw-line{{position:relative;display:inline-block;z-index:1;}}
.kw-bar{{position:absolute;left:-10px;right:-14px;bottom:6px;height:0.42em;background:{theme['marker']};z-index:-1;
  transform:rotate(-1.6deg);border-radius:4px;box-shadow:0 4px 0 rgba(0,0,0,0.18);}}
.kw{{font-size:{kw_fs}px;font-weight:900;line-height:1.12;color:{theme['ink']};letter-spacing:-0.015em;
  text-shadow:0 3px 0 rgba(255,255,255,0.16);}}
.sub{{display:inline-block;margin-bottom:{int(h*0.035)}px;background:{theme['surface']};color:{theme['ink']};
  border:{border}px solid {theme['ink']};box-shadow:{shadow};padding:{int(h*0.012)}px {int(w*0.024)}px;
  font-size:{max(24, w//42)}px;font-weight:900;border-radius:6px;}}
.accent{{color:{theme['accent']};}}
.polaroid{{position:absolute;right:{int(w*0.035)}px;bottom:{int(h*0.055)}px;width:{int(w*0.27)}px;background:#fff;
  border:{border}px solid {theme['ink']};padding:{int(w*0.012)}px {int(w*0.012)}px {int(w*0.03)}px;
  box-shadow:{shadow};transform:rotate(5deg);}}
.polaroid img{{width:100%;display:block;border:{max(2, border-1)}px solid {theme['ink']};object-fit:cover;aspect-ratio:1/1;}}
</style></head><body>
<div class="stage"><div class="scrim"></div></div>
<div class="badge">{badge}</div>
<div class="kw-wrap">
  <div class="sub">{sub}</div><br/>
  <span class="kw-line"><span class="kw-bar"></span><span class="kw accent">{kw}</span></span>
</div>
{meme_html}
</body></html>"""


def shot(page, html_path, w, h, out_png):
    page.set_viewport_size({"width": w, "height": h})
    page.goto("file:///" + html_path.replace(os.sep, "/"), wait_until="networkidle")
    page.evaluate("() => document.fonts.ready")
    page.screenshot(path=out_png, type="png")


def main():
    p = argparse.ArgumentParser(description="高 CTR 封面生成器（16:9 + 3:4 双版）")
    p.add_argument("--cover", required=True, help="cover.json 路径")
    p.add_argument("--outdir", required=True)
    p.add_argument("--theme", default="", help="覆盖 cover.json 的 theme")
    args = p.parse_args()

    if importlib.util.find_spec("playwright") is None:
        print("需要 playwright：pip install playwright && playwright install chromium", file=sys.stderr)
        sys.exit(1)

    with open(args.cover, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    theme_id = args.theme or cfg.get("theme", "comic")
    theme = THEMES.get(theme_id, THEMES["comic"])

    title = cfg.get("title", "")
    kw = cfg.get("cover_keyword", "").strip()
    if not kw:
        print("cover_keyword（封面大字关键词）不能为空", file=sys.stderr)
        sys.exit(1)
    if len(kw) > 8:
        print(f"⚠️ 警告: 封面关键词「{kw}」{len(kw)} 字超过 8 字上限，手机小图会看不清，建议精简")
    if title and kw == title.strip():
        print("⚠️ 警告: 封面文字与标题完全相同。封面应与标题打悬念配合而非复读，建议重写（如标题问原因，封面写结论反差）")
    if cfg.get("bg_image") and not os.path.isfile(cfg["bg_image"]):
        print(f"❌ 背景图不存在: {cfg['bg_image']}", file=sys.stderr)
        sys.exit(1)
    if cfg.get("meme_image") and not os.path.isfile(cfg["meme_image"]):
        print(f"❌ 表情包图不存在: {cfg['meme_image']}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)
    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        tmp_html = os.path.join(args.outdir, "_cover_tmp.html")

        variants = [
            ("16x9", 1920, 1080, 150),
            ("3x4", 1080, 1440, 152),
        ]
        for name, w, h, kw_fs in variants:
            html_str = build_html(cfg, theme, w, h, kw_fs)
            with open(tmp_html, "w", encoding="utf-8") as f:
                f.write(html_str)
            out_png = os.path.join(args.outdir, f"cover_{name}.png")
            shot(page, tmp_html, w, h, out_png)
            results.append(out_png)
            print(f"封面已生成: {out_png}")
        browser.close()
    tmp = os.path.join(args.outdir, "_cover_tmp.html")
    if os.path.isfile(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
