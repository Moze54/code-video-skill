# 风格趋势雷达：各平台爆火视频形态调研与仿型设计方法论

> 核心目的：**让 Skill 不再固定一套模板**。当用户说"做一个 X 类型的视频"时，先调研该类型**当前**在各平台最火的**形态**（钩子、节奏、字幕语言、转场、封面、BGM 用法），蒸馏成 `trend_profile.json`，再把形态映射到本技能的主题/动画库/转场体系进行**仿型设计**。

---

## 1. 调研工作流（三步，约 5–10 分钟）

### Step 1：抓热榜事实锚点（免 Key 直连）
```bash
python "<skill_dir>/scripts/trend_radar.py" --hot \
  --platform bilibili --platform douyin \
  --genre "<视频类型>" --out "<project>/hot_snapshot.json"
```
- **B站综合热门 API** 与 **抖音热点榜 API** 已实测免 Key 直连；微博（403 防爬）自动降级跳过；
- 热榜只回答"**当下什么内容在火**"，是事实锚点；它不直接告诉你"形态长什么样"。

### Step 2：形态拆解（WebSearch + 打开代表链接）
对 `genre_match=强相关` 的条目与 WebSearch 补充结果（搜索词建议：`<类型>视频 爆款 结构`、`<类型> 抖音 高赞 形式`、`bilibili <类型> 百万播放 节奏`），逐条打开观察并填 `trend_profile.json` 的 8 个形态字段：
1. **hook_pattern**：前 3 秒用什么抓人（冲突现场 / 反常识结论前置 / 极端数字 / 第一人称沉浸）；
2. **duration_sec**：当期该类型的甜蜜时长区间（注意：热点节奏变化很快，形式生命周期约 2–6 个月）；
3. **beat_density**：切换密度（几秒一切换、多久一个小爆点）；
4. **caption_style**：字幕语言（逐词高亮大字 / 底部双行 / 弹幕流 / 无字幕全靠画面）；
5. **visual_motifs**：≥3 个高频视觉母题（实拍第一视角 / 手写批注 / 数据卡片 / 分屏对照 / 监控视角 / 聊天记录还原）；
6. **transitions**：主流转场（硬切卡点 / whip pan / 虹膜 / 闪白 / 转场音效先行）；
7. **bgm_vibe + cover_style**：BGM 气质与封面形态（封面是否统一色卡+编号体系、关键词字号趋势）；
8. **persona**：口播人设（毒舌损友 / 冷静拆解者 / 第一人称当事人 / 沉浸式旁白）。

> **evidence 必须 ≥2 条真实拆解过的链接**（`why_hot` 一句话 + `observed_form` 形态速写），禁止凭想象编"趋势"。

### Step 3：仿型映射（形态 → 设计决策）
在 `derived_design` 中把观察映射为本技能的具体设计 token：
- `primary_style` → `styles-catalog.md` 10 大风格选最贴近的 1 个（可混搭）；
- `theme` → `anti-ai-design.md` 6 套视觉体系；
- `animation_libs` → 依形态选库（信息密度流→GSAP；手作感→Rough.js；实体梗掉落→Matter.js；数据流→ECharts）；
- `transitions` → `CVS.transition` 的 10 种转场 id。

完成后跑 `python trend_radar.py --validate <project>/trend_profile.json`，通过才允许锁定 `brief.json` 进入 Stage 2。

---

## 2. 当期主流爆款形态原型库（起点参考，必须用 Step 2 验证时效）

> 形态会迭代，以下原型是 2025–2026 观察到的常见范式，用作"看懂对标视频"的词典，**不能直接照搬为当前趋势**：

| 原型 | 形态特征 | 常见品类 | 映射建议 |
|---|---|---|---|
| **高能预警卡点流** | 0.5–1s 超快硬切 + 每拍一变 + 大字逐词炸入 + 鼓点 SFX | 搞笑混剪、名场面盘点 | `meme-comedy` + GSAP SplitText + `flash-cut`/`hard-cut` |
| **第一人称沉浸吐槽** | 实拍/录屏第一视角 + 手写字幕贴边 + 低语速自嘲 | 职场、生活、测评 | `comic-scrapbook` + Rough.js 手绘批注 |
| **极限信息密度 PPT 流** | 一屏塞满证据卡片，2 秒一翻页，红圈荧光笔狂划 | 财经、社会事件拆解 | `swiss-data` + GSAP + `wipe-left` |
| **纪录片拉片流** | 黑暗影调 + 时间码大字 + 双镜头分屏对照 + 原声引用 | 影视讲解、导演拆解 | `film-warm-noir` + `film-dissolve` + cameraZoom |
| **聊天记录还原流** | 微信/群聊气泡逐条弹出 + 打字音效 + 定格反转 | 吃瓜、维权、剧情 | `comic-scrapbook` + 群聊版式 + `pop` |
| **数据可视化竞速流** | 条形图竞速/折线飙升 + 数字滚动 + 榜单变化 | 榜单、排行、行业对比 | `data-journalism` + ECharts |
| **白噪声解压流** | 极简画面 + ASMR 音效 + 手写/擦拭过程 | 学习方法、手工、治愈 | `sketch-whiteboard` + Rough.js + 环境音 |
| **对比表格流** | 左右分屏 PK + 逐项打钩/打叉 + 最终评分盖章 | 测评、对比、避坑 | `versus-roast` + `curtain-split` + 印章动效 |

---

## 3. 仿型的合规边界（重要）

- ✅ **可以仿**：钩子模式、节奏密度、字幕样式、版式构图、转场语言、封面排版体系、BGM 用法结构——这些是**表达形式**；
- ❌ **不可以抄**：他人视频的文案/台词、独家素材、具体内容结构与结论、直接搬运画面片段冒充自己的实拍；
- 判断口诀：**"换一个完全不同的题材，这套形式是否依然成立？"** 成立 = 形态仿型 OK；不成立 = 你在抄内容。
- 对标视频的画面/片段一律**不直接使用**；需要示例对照时用自己的素材重演同款形态。

---

## 4. trend_profile → 工程落点清单

| trend_profile 字段 | 落到工程哪里 |
|---|---|
| `duration_sec.sweet_spot` | `brief.json.video_config.target_duration_sec` |
| `hook_pattern` | Stage 1 钩子设计 + `script.json` S01 `role: "hook"` 的具体写法 |
| `beat_density` | 各幕时长上限与 `visual.visual_beats` 密度（lint_script 会校验超长幕） |
| `caption_style` | 场景 HTML 字幕层实现（`stage.html` L5 字幕样式） |
| `visual_motifs` / `transitions` | 各幕 `layout`、`transition_in` 与动画库选型 |
| `bgm_vibe` | `audio_design.bgm_plan` 曲目气质与 `mute_windows` 用法 |
| `cover_style` | `cover.json`（make_covers 的关键词字号/色卡/编号体系） |
| `persona` | `script.json` 顶部 `persona` 字段（lint 与配音情绪统一参照） |
