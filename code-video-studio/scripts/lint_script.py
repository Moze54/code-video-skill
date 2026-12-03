#!/usr/bin/env python3
"""
lint_script.py — 专业影视脚本审校官（Stage 2 强制门禁）
在配音和渲染前自动审计脚本的专业性：
  1. 时长与字数预算校验（按风格语速精确估算，误差超出目标 ±18% 报错/警告）
  2. 完整结构校验（是否含 hook 片头钩子、明确分段 section、climax 高潮且位置在 60%–88%、outro 片尾）
  3. 逻辑因果链校验（检查每幕 logic_link，拦截东拉西扯的“然后体”流水账）
  4. AI 腔与书面作文腔黑名单扫描（精准定位行号与触发词）
  5. 口语呼吸与单句长度检查（拦下 >26 字不换气的窒息长句）
  6. 重点设计检查（是否安排了 key_point / climax 及对应视觉高亮/音效手段）
  7. 输出全片「分段节奏 + 情绪能量弧线图」，一目了然看透脚本质量
"""
import argparse
import json
import os
import re
import sys

AI_CLICHE_PATTERNS = [
    ("大家好，今天我们来聊聊", "前3秒劝退开场，改用反常识/冲突冷开场"),
    ("今天我们来聊", "平淡开场白，直接抛悬念或痛点"),
    ("众所周知", "说教书面腔，直接陈述事实或改‘大家平时都以为’"),
    ("综上所述", "高考议论文收尾，改‘说白了就是一句话’"),
    ("总而言之", "书面腔，改自然口语收口"),
    ("不仅如此，更重要的是", "典型 GPT 模板连接词，改‘这还不算完，更绝的是’"),
    ("值得注意的是", "报告/论文腔，改‘重点就在这’或‘你看这组数字’"),
    ("毋庸置疑", "AI 腔高频词，直接删除或用具体证据说话"),
    ("显而易见", "书面说教词，用画面直接让观众自己看出来"),
    ("让我们一起来看看", "廉价营销号过渡词，改‘直接看图’或‘咱拆开看’"),
    ("归根结底", "偏书面，可改‘说到底’"),
    ("由此可见", "论文腔，改‘所以你看明白了吧’"),
]

# 不同节奏的中文参考语速（字/秒）
SPEED_CPS = {
    "meme-comedy": 4.7,
    "viral-short-9x16": 4.9,
    "versus-roast": 4.6,
    "editorial-essay": 4.1,
    "dev-explainer": 4.2,
    "data-journalism": 4.2,
    "biz-documentary": 3.7,
    "history-archive": 3.7,
    "keynote-minimal": 3.8,
    "sketch-whiteboard": 4.1,
}


def count_spoken_units(text):
    """估算等效中文字数（中文算 1，英文单词按 1.6 字音节算，标点按停顿微加权）。"""
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_words = len(re.findall(r"[A-Za-z0-9]+", text))
    punc = len(re.findall(r"[，。！？；：、,.!?;:—…]", text))
    return zh + en_words * 1.6 + punc * 0.35


def max_sentence_len(text):
    parts = [p.strip() for p in re.split(r"[，。！？；：、,.!?;:—…\n]+", text) if p.strip()]
    if not parts:
        return 0, ""
    longest = max(parts, key=lambda s: len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", s)))
    n = len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", longest))
    return n, longest


def main():
    p = argparse.ArgumentParser(description="专业影视脚本逻辑、语气、时长与高潮重点审计")
    p.add_argument("--script", required=True, help="script.json 路径")
    p.add_argument("--brief", default="", help="可选 brief.json 路径（用于校对目标时长与风格语速）")
    p.add_argument("--strict", action="store_true", help="将警告也视为失败退出码")
    args = p.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        script = json.load(f)

    brief = {}
    if args.brief and os.path.isfile(args.brief):
        with open(args.brief, "r", encoding="utf-8") as f:
            brief = json.load(f)

    primary_style = ((brief.get("style") or {}).get("primary")) or script.get("style_primary") or "editorial-essay"
    base_cps = SPEED_CPS.get(primary_style, 4.2)
    target_sec = float(((brief.get("video_config") or {}).get("target_duration_sec")) or script.get("target_duration_sec") or 0)

    shots = script.get("shots") or []
    if not shots:
        print("❌ FAIL: script.json 中没有任何 shots！", file=sys.stderr)
        sys.exit(1)

    issues = []
    def add(level, code, msg):
        issues.append((level, code, msg))

    # 1. 逐幕估算时长、扫描 AI 腔、呼吸长度、逻辑与重点
    shot_stats = []
    total_est_sec = 0.0
    total_zh = 0
    roles_seen = []
    sections_seen = set()
    climax_indices = []
    key_points = 0
    missing_logic = 0

    for idx, s in enumerate(shots):
        sid = s.get("id", f"S{idx+1:02d}")
        nar = (s.get("narration") or "").strip()
        deliv = s.get("delivery") or {}
        spd = float(deliv.get("speed_ratio", 1.0))
        pb = int(deliv.get("pause_before_ms", 120))
        pa = int(deliv.get("pause_after_ms", 240))
        role = s.get("role", "act")
        section = s.get("section", "")
        logic = s.get("logic_link", "")
        emph = s.get("emphasis_level", "normal")
        energy = int(s.get("energy", 6))

        roles_seen.append(role)
        if section:
            sections_seen.add(section)
        if role == "climax" or emph == "climax":
            climax_indices.append(idx)
        if emph in ("key_point", "climax", "punchline"):
            key_points += 1
        if idx > 0 and role != "title_bumper" and not logic:
            missing_logic += 1

        if nar:
            units = count_spoken_units(nar)
            est = (pb + pa) / 1000.0 + units / (base_cps * max(0.7, spd))
            total_zh += len(re.findall(r"[\u4e00-\u9fff]", nar))
        else:
            est = int(s.get("silent_duration_ms", 1600)) / 1000.0

        # 扫描 AI 书面腔
        for cliché, fix in AI_CLICHE_PATTERNS:
            if cliché in nar:
                add("FAIL", f"{sid}/ai_cliche", f"发现 AI 作文腔「{cliché}」→ 建议：{fix}")

        # 呼吸长度检查
        mlen, mtext = max_sentence_len(nar)
        if mlen > 26:
            add("WARN", f"{sid}/long_sentence", f"存在 {mlen} 字不换气长句「{mtext[:24]}…」，建议拆成短句增加口语呼吸感")

        # 单幕过长检查（>13s 需拆幕或配多视觉节拍）
        vbeats = (s.get("visual") or {}).get("visual_beats") or []
        if est > 13.0 and len(vbeats) < 3:
            add("WARN", f"{sid}/shot_too_long", f"预估时长 {est:.1f}s 偏长且未规划足够 visual_beats（≥3），建议拆成两幕防止视觉疲劳")

        # 重点镜头是否配了视觉突出手段
        vis = s.get("visual") or {}
        if emph in ("key_point", "climax", "punchline"):
            has_hl = bool(vis.get("highlight_words") or vis.get("emphasis_visual") or vis.get("meme_triggers") or s.get("sfx"))
            if not has_hl:
                add("WARN", f"{sid}/weak_emphasis", f"标注为重点({emph})，但未配置 highlight_words / emphasis_visual / meme_triggers / sfx 视觉听觉强化")

        shot_stats.append({
            "id": sid, "role": role, "section": section or "-", "logic": logic or "-",
            "emph": emph, "energy": energy, "start": total_est_sec, "dur": est,
        })
        total_est_sec += est

    # 2. 目标时长预算校验
    if target_sec > 0:
        diff_ratio = (total_est_sec - target_sec) / target_sec
        if abs(diff_ratio) > 0.25:
            add("FAIL", "pacing/duration_budget",
                f"预估总时长 {total_est_sec:.1f}s 与目标 {target_sec:.0f}s 偏差 {diff_ratio*100:+.0f}%（超 ±25% 红线），请增删文案或调整分段！")
        elif abs(diff_ratio) > 0.15:
            add("WARN", "pacing/duration_budget",
                f"预估总时长 {total_est_sec:.1f}s 与目标 {target_sec:.0f}s 偏差 {diff_ratio*100:+.0f}%（建议控制在 ±12% 内）")
        else:
            add("PASS", "pacing/duration_budget",
                f"预估总时长 {total_est_sec:.1f}s（目标 {target_sec:.0f}s，偏差 {diff_ratio*100:+.1f}%，节奏精准）")
    else:
        add("PASS", "pacing/duration_estimate", f"预估总时长 {total_est_sec:.1f}s（约 {total_zh} 汉字，按 {primary_style} {base_cps} 字/秒估算）")

    # 3. 完整结构校验（片头钩子 / 分段 / 高潮位置 / 片尾）
    if roles_seen[0] != "hook":
        add("WARN", "structure/missing_hook", f"第 1 幕 role='{roles_seen[0]}'，建议明确设为 'hook' 确保前 3 秒强开场抓人")
    else:
        first_dur = shot_stats[0]["dur"]
        add("PASS", "structure/hook", f"具备冷开场钩子 {shot_stats[0]['id']}（预估 {first_dur:.1f}s）")

    if total_est_sec >= 50 and "title_bumper" not in roles_seen:
        add("WARN", "structure/title_bumper", "视频 ≥50 秒，建议在钩子后加入 1.5s 极简微片头卡（role='title_bumper'）建立专业节目感")

    if not climax_indices:
        add("FAIL", "structure/missing_climax", "全片未标注高潮幕（role='climax' 或 emphasis_level='climax'），缺少情绪顶点设计！")
    else:
        c_idx = climax_indices[-1]
        c_pos = (shot_stats[c_idx]["start"] + shot_stats[c_idx]["dur"] * 0.5) / max(0.1, total_est_sec)
        if 0.58 <= c_pos <= 0.88:
            add("PASS", "structure/climax_position", f"高潮 {shot_stats[c_idx]['id']} 落在全片 {c_pos*100:.0f}% 处（黄金高潮区间 60%–88%）")
        else:
            add("WARN", "structure/climax_position", f"高潮 {shot_stats[c_idx]['id']} 落在全片 {c_pos*100:.0f}% 处，建议调整至 65%–85% 黄金蓄力区")

    if roles_seen[-1] != "outro":
        add("WARN", "structure/missing_outro", f"末幕 role='{roles_seen[-1]}'，建议设为 'outro' 做首尾呼应与专业片尾收口")
    else:
        add("PASS", "structure/outro", f"具备完整片尾收口 {shot_stats[-1]['id']}（{shot_stats[-1]['dur']:.1f}s）")

    if missing_logic == 0:
        add("PASS", "logic/causal_chain", "全片每幕均声明了清晰逻辑关系（logic_link），无松散流水账")
    else:
        add("WARN", "logic/causal_chain", f"有 {missing_logic} 幕未填写 logic_link（but/therefore/escalate/contrast/callback），请确认幕间逻辑承接紧密")

    if key_points >= 2:
        add("PASS", "emphasis/hierarchy", f"全片共设计 {key_points} 处重点/高潮/砸挂镜头，轻重层级分明")
    else:
        add("WARN", "emphasis/hierarchy", "重点镜头不足 2 处，容易显得平铺直叙，建议用 emphasis_level 明确标注核心重点")

    # 6. 反清单口播 / 人设戏剧化 / 重点幕详细度
    for s in shots:
        nar = s.get("narration") or ""
        if nar.count("、") >= 5:
            add("WARN", f"{s.get('id', '?')}/list_like",
                "口播出现大串顿号罗列（清单感/念目录），建议改成有画面的说法或拆成演示镜头")
    persona = script.get("persona")
    catch = script.get("persona_catchphrase")
    if not persona:
        add("WARN", "persona/missing", "未设定主播人设 persona，口播容易念成产品说明书")
    if not catch:
        add("WARN", "persona/catchphrase", "建议提供 persona_catchphrase（人设口头禅），并在口播中自然出现 1-2 次")
    elif not any(catch in (s.get("narration") or "") for s in shots):
        add("WARN", "persona/catchphrase", f"人设口头禅「{catch}」没有在任何口播中出现，人设立不住")
    for s in shots:
        if s.get("emphasis_level") in ("key_point", "climax", "punchline"):
            zh = len(re.findall(r"[\u4e00-\u9fff]", s.get("narration") or ""))
            if 0 < zh < 30:
                add("WARN", f"{s.get('id', '?')}/too_brief",
                    f"重点幕口播仅 {zh} 字：重点必须讲出『是什么+怎么用+例子/数字』的细节，不能一句话带过")

    # 4. 打印情绪曲线与分段节奏可视化图
    print("=== Code Video Studio 专业脚本审校报告 ===")
    print(f"项目: {script.get('project', '-')} | 主风格: {primary_style} | 共 {len(shots)} 幕 | 预估 {total_est_sec:.1f}s\n")
    print("分段节奏与情绪能量弧线:")
    print(f"{'幕号':<6} {'角色':<13} {'逻辑链':<10} {'重点级别':<10} {'估时':>6}  {'能量弧线 (1-10)'}")
    print("-" * 74)
    for st in shot_stats:
        bar = "█" * max(1, min(10, st["energy"])) + "░" * (10 - max(1, min(10, st["energy"])))
        mark = " ★" if st["role"] == "climax" or st["emph"] == "climax" else (" ◆" if st["emph"] == "key_point" else "")
        print(f"{st['id']:<6} {st['role']:<13} {st['logic']:<10} {st['emph']:<10} {st['dur']:5.1f}s  {bar} ({st['energy']}){mark}")

    print("\n审计项详情:")
    fails, warns = 0, 0
    for lvl, code, msg in issues:
        icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}[lvl]
        print(f"{icon} [{code}] {msg}")
        if lvl == "FAIL":
            fails += 1
        elif lvl == "WARN":
            warns += 1

    print(f"\n汇总: {fails} 项失败, {warns} 项警告")
    if fails > 0 or (args.strict and warns > 0):
        sys.exit(1)
    print("✅ 脚本通过专业编剧门禁，可以进入 Stage 3 素材猎取与 Stage 4 配音！")


if __name__ == "__main__":
    main()
