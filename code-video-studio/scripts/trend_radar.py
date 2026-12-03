#!/usr/bin/env python3
"""
trend_radar.py — 各平台爆火视频风格趋势雷达
解决"固定模板"问题：当用户要做某一类型（不是内容）的视频时，先调研该类型当前在各平台的
爆款形态（钩子/节奏/字幕/转场/封面/BGM 气质），蒸馏成 trend_profile.json 再仿型设计。

三步用法（配合 ZCode WebSearch 深度调研）:
  # 1) 抓平台实时热榜（免 Key，B站/抖音已验证直连；微博/知乎自动降级跳过）
  python trend_radar.py --hot --platform bilibili --platform douyin --genre 职场吐槽

  # 2) 生成风格画像模板（人肉/WebSearch 调研后填写）
  python trend_radar.py --init <project> --genre 职场吐槽

  # 3) 校验画像完整性（缺关键字段会明确指出）
  python trend_radar.py --validate <project>/trend_profile.json
"""
import argparse
import datetime
import json
import os
import ssl
import sys
import urllib.request
import urllib.parse

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def build_ctx():
    ctx = ssl.create_default_context()
    if hasattr(ssl, "OP_IGNORE_UNEXPECTED_EOF"):
        ctx.options |= ssl.OP_IGNORE_UNEXPECTED_EOF
    return ctx


def get_json(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=build_ctx()) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))


def fetch_bilibili(genre, limit=12):
    """B站综合热门（当前全站流量最好的视频样本池）。"""
    out = []
    try:
        d = get_json(f"https://api.bilibili.com/x/web-interface/popular?ps={min(limit, 20)}")
        for v in (d.get("data") or {}).get("list", [])[:limit]:
            out.append({
                "platform": "bilibili",
                "title": v.get("title", ""),
                "author": v.get("owner", {}).get("name", ""),
                "duration_sec": v.get("duration", 0),
                "views": v.get("stat", {}).get("view", 0),
                "danmaku": v.get("stat", {}).get("danmaku", 0),
                "bvid": v.get("bvid", ""),
                "url": f"https://www.bilibili.com/video/{v.get('bvid', '')}",
                "genre_match": "强相关" if any(k in v.get("title", "") for k in _tokens(genre)) else "参考",
            })
    except Exception as e:
        print(f"  B站热榜获取失败（已跳过）: {e}", file=sys.stderr)
    return out


def fetch_douyin(genre, limit=12):
    """抖音热点榜（当前抖音在推的话题/内容风向）。"""
    out = []
    try:
        d = get_json("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/")
        for it in (d.get("word_list") or [])[:limit]:
            title = it.get("word", "")
            out.append({
                "platform": "douyin",
                "title": title,
                "hot_value": it.get("hot_value", 0),
                "url": f"https://www.douyin.com/search/{urllib.parse.quote(title)}",
                "genre_match": "强相关" if any(k in title for k in _tokens(genre)) else "参考",
            })
    except Exception as e:
        print(f"  抖音热榜获取失败（已跳过）: {e}", file=sys.stderr)
    return out


def fetch_weibo(genre, limit=8):
    """微博热搜（2026 实测 403 防爬，保留接口做优雅降级）。"""
    out = []
    try:
        d = get_json("https://weibo.com/ajax/side/hotSearch")
        for it in (d.get("data", {}).get("realtime") or [])[:limit]:
            title = it.get("word", "")
            out.append({
                "platform": "weibo",
                "title": title,
                "hot_value": it.get("num", 0),
                "genre_match": "强相关" if any(k in title for k in _tokens(genre)) else "参考",
            })
    except Exception as e:
        print(f"  微博热搜获取失败（已跳过，不影响调研）: {e}", file=sys.stderr)
    return out


def _tokens(genre):
    return [t for t in (genre or "").replace("视频", "").split() if t] + list(genre or "")


def cmd_hot(args):
    genre = args.genre or ""
    items = []
    if not args.platform or "bilibili" in args.platform:
        items += fetch_bilibili(genre, args.limit)
    if not args.platform or "douyin" in args.platform:
        items += fetch_douyin(genre, args.limit)
    if args.platform and ("weibo" in args.platform):
        items += fetch_weibo(genre, args.limit)

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        payload = {
            "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "genre": genre,
            "note": "热榜只提供'当下什么在火'的事实锚点；形态观察（钩子/节奏/字幕/转场）请结合 WebSearch 打开代表性视频链接拆解后填入 trend_profile.json",
            "items": items,
        }
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"热榜快照已保存 -> {args.out}")

    print(f"=== 平台热榜快照 ({datetime.date.today()} | 类型过滤: {genre or '全部'}) ===")
    for it in items:
        tag = f"[{it.get('genre_match', '')}]"
        extra = f" 播放{it['views']}" if it.get("views") else (f" 热度{it['hot_value']}" if it.get("hot_value") else "")
        print(f"{tag:<6} {it['platform']:<9} {it['title'][:40]}{extra}")
    if not items:
        print("（本次未抓到条目，请直接用 WebSearch 调研该类型近期爆款）")


TEMPLATE = {
    "genre": "(必填) 视频类型，如：职场吐槽 / 手机测评 / 影视拉片 / 美食探店",
    "researched_at": "(必填) 调研日期 YYYY-MM-DD",
    "platforms_observed": ["(必填) 实际观察的平台：douyin / bilibili / xiaohongshu / youtube"],
    "evidence": [
        {
            "url": "(必填≥2条) 你实际拆解过的爆款链接",
            "why_hot": "一句话判断它火的原因（钩子/情绪/信息密度）",
            "observed_form": "形态描述：时长/节奏/字幕样式/转场/画面构成",
        }
    ],
    "hook_pattern": "(必填) 当期主流开场钩子模式，如：3秒冲突现场直击 / 反常识结论前置 / 极端数字对比",
    "duration_sec": {"min": 35, "max": 90, "sweet_spot": 60},
    "beat_density": "(必填) 视觉切换密度，如：2-3秒一切换，每15秒一个小爆点",
    "caption_style": "(必填) 字幕风格，如：逐词高亮大字居中偏下 / 双行小字底部 / 关键词弹幕流",
    "visual_motifs": ["(必填≥3) 当期高频视觉母题：实拍第一视角 / 手写批注 / 数据卡片弹出 / 分屏对照 ..."],
    "transitions": ["(必填) 主流转场：硬切卡点 / whip pan / 圆形虹膜 / 闪白"],
    "bgm_vibe": "(必填) BGM 气质与用法：Lo-Fi 打底+人声闪避 / 热歌副歌卡点 / 突然静音社死",
    "cover_style": "(必填) 封面形态：超大字关键词+真实表情 / 三分屏拼接 / 统一色卡+编号",
    "persona": "(必填) 当期主流口播人设与语气",
    "derived_design": {
        "primary_style": "(必填) 映射到本技能风格 id（styles-catalog 10 选 1）",
        "theme": "(必填) 映射到 6 套反AI味视觉体系 id",
        "animation_libs": ["(必填) 依形态选用的动画库：gsap / rough / matter / echarts / lottie ..."],
        "transitions": ["(必填) 映射到 CVS.transition 转场 id"],
        "notes": "形态→设计的关键推导说明（为什么这样仿）",
    },
    "imitation_boundary": "只仿形态（钩子/节奏/版式/转场），绝不搬运文案、素材与内容结构本身（版权与平台原创规范）",
}


def cmd_init(args):
    path = os.path.join(args.init, "trend_profile.json")
    os.makedirs(args.init, exist_ok=True)
    payload = {
        "_guide": "填写前：1) 先跑 --hot 抓热榜锚点 2) 用 WebSearch 打开 evidence 链接逐条拆解形态 3) 只仿形态不抄内容",
        "genre": args.genre or TEMPLATE["genre"],
        **{k: (json.loads(json.dumps(v)) if isinstance(v, (dict, list)) else v) for k, v in TEMPLATE.items() if k != "genre"},
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"风格画像模板已生成 -> {path}\n调研完成后填写，再用 --validate 校验。")


REQUIRED_SIMPLE = ["genre", "researched_at", "hook_pattern", "beat_density", "caption_style", "bgm_vibe", "cover_style", "persona"]
REQUIRED_LISTS = {"platforms_observed": 1, "evidence": 2, "visual_motifs": 3, "transitions": 1}


def cmd_validate(args):
    with open(args.validate, "r", encoding="utf-8") as f:
        d = json.load(f)
    problems = []
    for k in REQUIRED_SIMPLE:
        v = d.get(k, "")
        if not v or str(v).startswith("("):
            problems.append(f"缺少必填字段: {k}")
    for k, n in REQUIRED_LISTS.items():
        v = d.get(k) or []
        if len(v) < n:
            problems.append(f"{k} 至少需要 {n} 条，当前 {len(v)}")
    dd = d.get("derived_design") or {}
    for k in ("primary_style", "theme", "animation_libs", "transitions"):
        v = dd.get(k)
        if not v or str(v).startswith("(") or (isinstance(v, list) and not v):
            problems.append(f"derived_design.{k} 未映射到本技能设计体系")
    dur = d.get("duration_sec") or {}
    if not (dur.get("sweet_spot") or dur.get("min")):
        problems.append("duration_sec 未给出节奏区间")

    if problems:
        print("❌ trend_profile.json 不完整：")
        for x in problems:
            print(f"  - {x}")
        sys.exit(1)
    print(f"✅ 风格画像完整：类型「{d.get('genre')}」，证据 {len(d.get('evidence', []))} 条，可据此仿型设计。")
    print("边界提醒：只仿形态（钩子/节奏/版式/转场），不搬运文案与内容本身。")


def main():
    p = argparse.ArgumentParser(description="各平台爆火视频风格趋势雷达")
    p.add_argument("--hot", action="store_true", help="抓平台实时热榜做事实锚点")
    p.add_argument("--platform", action="append", choices=["bilibili", "douyin", "weibo"], default=None)
    p.add_argument("--genre", default="", help="视频类型（用于相关性标注与模板预填）")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--out", default="", help="热榜快照保存路径（如 <project>/hot_snapshot.json）")
    p.add_argument("--init", default="", help="生成 trend_profile.json 模板的目标工程目录")
    p.add_argument("--validate", default="", help="待校验的 trend_profile.json 路径")
    args = p.parse_args()

    did = False
    if args.hot:
        cmd_hot(args)
        did = True
    if args.init:
        cmd_init(args)
        did = True
    if args.validate:
        cmd_validate(args)
        did = True
    if not did:
        p.print_help()


if __name__ == "__main__":
    main()
