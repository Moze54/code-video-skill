---
name: code-video-studio
description: |
  专业级纯代码视频制作工作流技能（不依赖任何视频生成模型）。通过「独立观点选题 → 专业 A/V 分镜脚本 → 观点驱动的多类型素材搜集（视频/图片/金句/表情包）→ 真人级自然语音合成与词级字幕对齐 → 反 AI 味高审美动画页面编码（Remotion 或 HTML5/Canvas/SVG + Playwright）→ 专业人声/BGM闪避/SFX混音 → 四维自动化+视觉抽帧质检」全流程制作 1080p/4K 高清视频。
  支持 10+ 种风格及混搭（爆笑表情包吐槽剧场、深度观点视频论文、硬核技术拆解、商业财经纪实、历史文化科普、视觉数据新闻、极简产品发布、高留存竖屏短视频、对比锐评、手绘白板等）。
  只要用户想用代码做视频、做科普/吐槽/搞笑/解说/产品/知识类视频、做口播动画视频、想要脚本+配音+字幕+素材剪辑一条龙、或要求“不依赖视频模型用代码生成高质量视频”，都应触发本技能（纯无口播 120BPM 卡点风格展示短片优先用 code-video-showcase）。
---

# Code Video Studio — 专业级纯代码视频制片工作室

> **核心信条**：不调用任何视频生成模型。用**编辑部级的内容见解**、**真人级自然配音**、**去 AI 味的人类审美设计**、**电影级代码动效**与**严苛的成片质检**，按专业视频制作者全流程交付 1080p / 4K 高清成片。

---

## 铁律（贯穿全程的 7 条不可妥协原则）

1. **素材与代码协同，绝不偷懒全靠代码硬画**：不调用视频生成模型，但**不是**把所有画面都用代码画矢量图敷衍。必须按 `assets/sources.preset.json` 预设来源采集**真实高清视频 B-Roll、真实照片/档案、真实表情包/GIF、真实 BGM/音效**，用代码负责剪辑编排、反 AI 味杂志版式、数据可视化、动态高亮与词级字幕，实现「真实影像素材 + 精密代码动效」深度混剪。
2. **观点先于素材，拒绝干巴巴搬运**：检索资料后必须先提炼你自己的判断、反常识洞察或幽默切入点，再根据论点去“猎取”精准对应的视频、图片、文字截图或表情包。禁止把搜索结果原样堆成 PPT。
3. **Audio-First（先配音，后定帧）**：专业剪辑绝不靠猜时长。必须先完成真人级自然配音并测出每句精确毫秒时长，再由音频时长驱动分镜起止帧、动画节点与字幕时间轴——这是音画绝对对齐的根本保障。
4. **禁止干瘪机械语音**：严禁直接用默认机器人音色干读书面稿。必须做「口语呼吸稿改写 + 情绪/停顿标记 + 高拟真语音引擎（商用情感 API 或开源大模型 TTS）」。
5. **彻底去 AI 味**：讲解页必须像顶级杂志编辑部或 B站/YouTube 头部百万粉创作者做的画面，禁止“黑底紫蓝渐变 + 发光圆角卡片 + 三栏图标 + 满屏 Emoji + 居中废话副标题”。
6. **代码动效必须有物理生命力**：所有动画必须是帧/时间 `t` 的纯确定性函数（禁止 `Math.random()`、`Date.now()`、CSS `transition`），使用弹簧/贝塞尔缓动、多属性组合入场、元素错峰（Stagger）与镜头微动，绝不做死板线性滑动或静态 PPT。**每幕最后 0.38s 必须有退场动画**（整片统一 `opacity→0 + scale 0.97`），配合下一幕的入场转场与 `pre_lap` 音效先入，杜绝拼接硬切的突兀感。
7. **不经质检绝不交付**：必须跑通自动化审计（音画误差、素材完整性、响度）**并且**抽出关键帧拼接触表，用 `Read` 工具亲眼审片，确认无文字溢出、无破图、无 AI 味、动画节奏合理后再交付最终 MP4。

---

## 工作目录结构（每部视频独立建工程）

开始一部新视频时，在用户指定目录（或 `./video-projects/<slug>/`）建立清晰制片工程：

```text
<project>/
├── brief.json                # Stage 0: 题材/目标受众/风格/画幅/语音方案
├── research_notes.md         # Stage 1: 深度调研 + 独立核心观点 + 反常识钩子
├── script.json               # Stage 2: 专业 A/V 双栏分镜脚本
├── assets/                   # Stage 3: 已下载校验的图片/视频/表情包/字体/BGM/SFX
│   └── assets_manifest.json  # 每个素材的来源、分辨率、与论点的对应关系
├── audio/                    # Stage 4: 逐句自然语音 WAV + 合成人声 + 混音成品
│   ├── voice_manifest.json   # 每句音频精确时长（ms）
│   └── captions.json / .srt  # 字/词级对齐字幕
├── scenes/                   # Stage 5: Remotion 组件或确定性 HTML5/Canvas/SVG 场景
├── timeline.json             # 音频驱动的总时间轴（帧级精确）
├── qa/                       # Stage 7: 接触表、关键帧、qa_report.json
└── output/
    ├── final.mp4             # 最终交付高清成片
    └── cover.png             # 高清封面帧
```

---

## 八阶段专业视频制作流水线

### Stage 0：需求定调与环境预检

1. **运行环境探测**（了解当前机器能用哪套渲染与语音方案）：
   ```bash
   python "<skill_dir>/scripts/preflight.py"
   ```
   根据输出决定渲染引擎（Node ≥18 可选 **Remotion**；任意环境或轻量单页直接走 **HTML5/Canvas/SVG + Playwright**）及语音引擎（详见 `references/natural-tts-and-audio.md`）。若缺少 `ffmpeg`，先引导或协助安装再进入渲染。
2. **用最多 1 轮简洁沟通确认 5 个制片要素**（用户未说明的项给出合理默认值并告知，不反复打断）：
   - **主题与想表达的核心方向**（如：讲清某件事、吐槽某现象、评测某工具）
   - **主风格 + 可选副风格混搭**（查 `references/styles-catalog.md`，共 10+ 种风格；例如「硬核科普 + 30% 爆笑表情包吐槽」）
   - **画幅与分辨率**：横屏 `1920×1080`（默认，可选 4K `3840×2160`）或竖屏 `1080×1920`，帧率 `30fps`（动效极密可用 `60fps`）
   - **目标时长**：如 60–90 秒快节奏短片，或 3–5 分钟深度解说
   - **配音音色与引擎偏好**：优先检查已配置的商用情感 API / 本地开源高拟真模型，向用户说明音质等级
3. 参考 `assets/templates/brief.example.json` 写出项目根 `brief.json`。

---

### Stage 1：深度调研、独立观点策划与「风格趋势雷达」

> **开始前必读**：`references/editorial-and-assets.md` §1 与 `references/trend-and-references.md`

**Step 0 — 风格趋势雷达（杜绝固定模板！）**：用户提出"做一个 X 类型的视频"时，先调研该类型**当前**在各平台的爆款**形态**（不是内容），蒸馏成 `trend_profile.json` 再仿型设计：
```bash
# 抓热榜事实锚点（B站/抖音免Key直连）→ WebSearch 拆解代表爆款形态 → 填写画像 → 校验
python "<skill_dir>/scripts/trend_radar.py" --hot --platform bilibili --platform douyin \
  --genre "<视频类型>" --out "<project>/hot_snapshot.json"
python "<skill_dir>/scripts/trend_radar.py" --init "<project>" --genre "<视频类型>"
python "<skill_dir>/scripts/trend_radar.py" --validate "<project>/trend_profile.json"
```
校验通过后按 `trend_profile.derived_design` 锁定 `brief.json` 的风格/主题/动画库/转场（只仿形态不抄内容，边界见手册）。

**Step 1 — 内容调研与独立观点**：不要拿到题目就立刻写稿。先用 `WebSearch` / `WebFetch`（或阅读用户提供的资料/代码）做一手调研，产出 `research_notes.md`，必须包含：
- **核心判断（Thesis）**：一句话说清“我为什么觉得这件事值得讲，我的独特视角是什么”，而非百科式客观复述。
- **前 3 秒黄金钩子（Hook）**：用反常识结论、荒诞场景、具体痛点数字或犀利吐槽抓人，严禁“大家好，今天我们来聊聊……”。
- **3–5 个论点支柱 + 证据/段子**：每个论点配具体事实、真实引文、对比数据，或（搞笑类）反转包袱与喜剧三段式（铺垫 → 升级 → 反转/砸挂）。
- **视觉化隐喻清单**：哪些抽象概念要做成动态图表/动画，哪些适合配真实影像/截图/表情包。

---

### Stage 2：专业影视编剧、A/V 双栏分镜脚本 & 脚本审校门禁

> **开始前必读**：`references/screenwriting-and-pacing.md`（逻辑链、去 AI 腔语气、字数时长控制、片头/分段/高潮/重点/片尾规范）与 `references/styles-catalog.md`

把 `research_notes.md` 转化为机器可读、导演可审的 `script.json`（完整结构见 `assets/templates/script.example.json`），必须严格落实五大专业编剧要求：

1. **「但是 / 因此」因果逻辑链**：每幕声明 `logic_link`（`hook` / `but` / `therefore` / `escalate` / `contrast` / `callback`），消灭“然后……还有……”流水账。
2. **精准时长与字数预算**：按风格语速（吐槽 4.7 字/秒、科普 4.2 字/秒、纪录片 3.7 字/秒）锁死总字数，目标时长误差 ≤ ±12%；单幕 4–11 秒，单句不换气 ≤ 22 字。
3. **专业四段式结构（片头 + 主体分段 + 高潮 + 片尾）**：
   - **片头**：先抛 3–6 秒强冲突冷开场（`role: "hook"`），再切 1.5 秒杂志级微片头卡（`role: "title_bumper"`），绝不劝退；
   - **主体分段**：划分清晰章节 `section`，每 15–25 秒一个微循环留存闭环；
   - **高潮设计（`role: "climax"`，落在全片 65%–85%）**：蓄力留白（`pause_before_ms: 350–450`）+ 最大反转/顿悟 + 全片最高规格动效；
   - **片尾（`role: "outro"`）**：首尾呼应（Callback）+ 一句可带走的金句 + 2 秒克制片尾卡淡出。
4. **人设戏剧化（反说明书口播）**：`persona` + `persona_catchphrase`（口头禅）必填，且口头禅必须在口播中自然出现 1–2 次；每幕用「我」的视角讲、带对话感（反问/自嘲/对观众喊话），**严禁顿号罗列式清单口播**（lint 会拦截）；介绍类内容每个重点必须讲出「是什么 + 怎么用 + 具体例子/数字」，重点幕口播 <30 字会被警告。
5. **重点设计与五维突出**：为每幕标注 `emphasis_level`（`normal`/`key_point`/`climax`/`punchline`）和情绪能量 `energy`（1–10）；重点镜头同时启用「画面减法 + 荧光/红圈标记 + 镜头推近 + 降速停顿 + 音效点缀」。
6. **去 AI 腔真人口设口播**：选定统一主播语气（如毒舌损友 / 咖啡馆聪明朋友 / 硬核师兄），严禁“综上所述、众所周知、不仅如此、让我们一起来看看”等 AI 作文腔。

**强制门禁 — 运行脚本审校官（不通过不进 Stage 3/4！）**：
```bash
python "<skill_dir>/scripts/lint_script.py" \
  --script "<project>/script.json" \
  --brief "<project>/brief.json"
```
检查输出的情绪能量弧线、时长偏差、高潮位置与 AI 腔扫描结果，修到 0 FAIL 再继续。如果是完整长片且尚未确认方向，可将这份脚本节奏表向用户简明确认。

---

### Stage 3：观点驱动的真实素材猎手（按预设来源梯队采集）

> **开始前必读**：`references/editorial-and-assets.md` §2–§4 与 `assets/sources.preset.json`

严禁跳过真实素材只靠代码画纯文字/纯图形！按 `script.json` 需求，用 `scripts/fetch_assets.py --auto-type <type>` 按预设来源梯队一键搜集五大类真实素材：
1. **真实高清视频（`--auto-type video`）**：`local_lib` → Pexels/Pixabay（免费 Key，现代 4K 实拍）→ Wikimedia Video / Internet Archive / NASA（**零 Key 直连**），自动转码帧可控 MP4 供页面 `<video>` 帧级混剪。
2. **高清图片 / 历史档案（`--auto-type image`）**：`local_lib` → Pexels/Pixabay → Openverse / Wikimedia Commons（**零 Key 直连**）→ ZCode 内置 `search_image` + 真实网页截图。
3. **表情包 / GIF / 贴纸（`--auto-type meme`）**：`local_lib`（推荐沉淀中文梗图库）→ KLIPY / GIPHY（自动转帧可控 MP4 防止动态 GIF 时钟漂移）→ Imgflip（**零 Key**）→ ZCode 内置 `search_image`（搜中文热梗最强）。
4. **真实 BGM 与喜剧/转场音效（`--auto-type bgm` / `--auto-type sfx`）**：`local_lib` → Freesound（免费 Token）→ **Openverse Audio（零 Key 直连，原生聚合海量 Freesound CC0/CC-BY 真实音效与免版权配乐）** → Wikimedia Audio。
5. **原生文字证据卡片（Quote / Data / Code）**：一手原文金句、财报/论文截图高亮、聊天记录/热评还原。

全部素材落盘 `assets/` 并登记到 `assets/assets_manifest.json`（含 `id`, `type`, `path`, `seekable_mp4`, `width`, `height`, `editorial_purpose`, `license`），淘汰分辨率低于 720p 或水印严重的素材。

**跨项目素材新鲜度铁律**：不同题材/不同方向的视频，**默认禁止复用之前的 BGM、音效包与表情包**（观众会瞬间串戏）。每个项目必须按本片情绪重新猎取（换关键词、换曲目、换梗图角色）；QA 用 `--reuse-registry` 做 md5 指纹跨项目查重，复用会打 WARN。仅同系列账号有意构建的"固定片头曲/固定 IP 形象"除外（需在 brief.json 声明 `series_assets: true`）。

**用户自有素材一键融合（音频 / 视频 / 图片任意混合）**：
```bash
# 扫描探测 + 自动归类建议 + 登记进 manifest + 生成 materials_plan.template.json 编排模板
python "<skill_dir>/scripts/import_materials.py" \
  --dir "我的素材文件夹" \
  --manifest "<project>/assets/assets_manifest.json" \
  --prefix user
```
把模板条目按叙事抄进 `script.json` 对应幕的 `material_clips`（`use_as`: `video_with_audio` / `broll_video` / `photo` / `voice_clip` / `sfx_clip`，支持 `trigger_word` 踩词出场、`trim` 裁剪、`kenburns`、`volume_db`）。`align_subtitles.py` 解析出全局精确时间（`--assets-manifest` 参数）；**素材自带的 Interview/录音音频会并入人声总线**——BGM 自动为它闪避、统一 -14 LUFS；视频画面在场景 HTML 用 `<video data-sync-media data-start="<global_start>" data-offset="<trim[0]>" data-loop="false" src="../assets/user/xxx.mp4">` 嵌入即逐帧精准混剪。

---

### Stage 4：真人级自然语音合成与字幕精准对齐

> **开始前必读**：`references/natural-tts-and-audio.md`

1. **选择最优自然语音引擎**并逐镜头生成高保真音频（48kHz WAV）：
   ```bash
   python "<skill_dir>/scripts/tts_engine.py" \
     --script "<project>/script.json" \
     --outdir "<project>/audio/clips" \
     --manifest "<project>/audio/voice_manifest.json" \
     --provider auto
   ```
   引擎优先级：`minimax` / `volcengine` / `fish_audio` / `elevenlabs` / `qwen_tts`（商用情感大模型）→ `indextts` / `cosyvoice` / `fish_speech_local`（本地开源高拟真）→ `edge_tuned`（仅在无 API 且无 GPU 时启用，自动注入 SSML 语速/音高变化与自然呼吸停顿，杜绝干瘪机械感）。
2. **多音字与听感预审**：对关键专有名词、英文混读词、多音字在脚本 `pronunciation_hints` 中标注校正；如某句语调僵硬，微调断句标点或情绪参数重跑该单句。
3. **字幕与总时间轴对齐（Audio-First 核心步骤）**：
   ```bash
   python "<skill_dir>/scripts/align_subtitles.py" \
     --script "<project>/script.json" \
     --voice-manifest "<project>/audio/voice_manifest.json" \
     --assets-manifest "<project>/assets/assets_manifest.json" \
     --out-timeline "<project>/timeline.json" \
     --out-captions "<project>/audio/captions.json" \
     --out-srt "<project>/audio/captions.srt" \
     --fps 30
   ```
   若本机装有 `whisperx` 或 `faster-whisper`，加上 `--force-align` 获取精确到单字/单词的毫秒级时间戳，驱动卡拉OK高亮或弹跳字幕与表情包精确踩字弹出！

---

### Stage 5：反 AI 味视觉页面设计、多库动画编排 & 多场景高清渲染

> **开始前必读**：`references/anti-ai-design.md`、`references/animation-libraries.md` 与 `references/architecture-and-engines.md`

1. **视觉定调（反 AI 味）**：从 `references/anti-ai-design.md` 的 6 套人类编辑部视觉体系选定基础模板，**或者**按参考风格现场定制配色/字体/肌理。支持**同一支视频内不同幕自由切换风格**（如 S01 搞笑手账 → S02 瑞士数据新闻 → S03 手绘白板 → S04 暖胶片收尾）。
2. **按场景选配顶级确定性动画库**（用 `vendor_libs.py` 一键离线缓存至 `scenes/vendor/`）：
   ```bash
   python "<skill_dir>/scripts/vendor_libs.py" \
     --libs gsap,rough,matter,echarts \
     --outdir "<project>/scenes/vendor"
   ```
   可选 7 大库：**GSAP 3.13+ 全家桶**（免费含 SplitText/DrawSVG/MorphSVG，`tl.time(t)` 寻帧）、**Rough.js**（手绘 6fps 沸腾线）、**Lottie-web**（AE 矢量动效 `goToAndStop`）、**Matter.js**（2D 物理碰撞表情包掉落）、**Three.js**（3D 镜头）、**ECharts/D3**（新闻级动态图表）、**Anime.js v4**；外加 `stage_runtime.js v2.0` 内置的 **10 种影视转场（`CVS.transition`）** 与 **7 大特效原语（`CVS.fx`）**。
3. **选择渲染引擎与多场景批渲**：
   - **前 2 秒静音自动播放留存铁律（信息流近半观众静音刷到）**：第 0 帧即见完整强视觉主画面（黑场淡入 ≤ 0.3s），首条字幕必须在 2.5 秒内出现且为钩子句，静音状态也能看懂开场的 50% 信息；竖屏严禁把关键信息放进平台遮挡死区（顶部 ~180px / 底部 ~380px / 右侧 ~140px，QA 会出遮挡模拟审帧图）。
   - **路径 A — Remotion（React + TypeScript）**：Node ≥ 18 且需要大型 React 组件库复用的项目。
   - **路径 B — HTML5 / Canvas / SVG + Playwright 确定性逐帧引擎**：任意环境开箱即用，支持单幕抽静帧、单文件多幕舞台、以及 **`--timeline` 多独立场景异构批量渲染并无损拼接（支持 `--only S02` 局部重渲）**：
     ```bash
     # 先抽关键静帧看构图，再一键异构多场景批量渲染并无缝拼接
     python "<skill_dir>/scripts/render_html_video.py" \
       --timeline "<project>/timeline.json" \
       --root "<project>" --crf 16 \
       --out "<project>/output/video_silent.mp4"
     ```

---

### Stage 6：专业音频混音、封面设计与视频最终封装

> **开始前必读**：`references/natural-tts-and-audio.md` §5

1. **三轨专业混音（支持多段 BGM 情绪切换 + 突然静音 + J-Cut）**：
   在 `script.json` 的 `audio_design` 中声明分段 BGM 计划与静音窗口（也可用 `--bgm` 单曲兜底）：
   ```json
   "audio_design": {
     "bgm_plan": [
       { "file": "assets/bgm_intro.mp3",  "start_sec": 0.0,  "end_sec": 9.8,  "vol_db": -18 },
       { "file": "assets/bgm_main.mp3",   "start_sec": 9.8,  "end_sec": 33.8, "vol_db": -17 }
     ],
     "mute_windows": [
       { "start_sec": 21.9, "end_sec": 22.6, "purpose": "高潮反转前 BGM 骤停 0.7s 只留人声，冲击力拉满" }
     ]
   }
   ```
   ```bash
   python "<skill_dir>/scripts/mix_audio.py" \
     --timeline "<project>/timeline.json" \
     --sfx-dir "<project>/assets/sfx" \
     --out "<project>/audio/final_mix.wav" \
     --mux-video "<project>/output/video_silent.mp4" \
     --final-mp4 "<project>/output/final.mp4"
   ```
   标准：人声稳在 **-14 LUFS**，人声开口时 BGM 自动下潜（Sidechain Ducking）；章节换曲自动交叉淡化；`mute_windows` 精准骤停；J-Cut 声画错位用 `delivery.audio_lead_ms`（下一幕人声先入）与 `sfx.pre_lap_ms`（转场音效提前 0.15s 先入）实现，观众毫无硬切感；整体 True Peak ≤ -1.0 dBTP。
2. **独立高 CTR 封面（封面的第一作品原则，绝不随手截帧）**：
   ```bash
   python "<skill_dir>/scripts/make_covers.py" \
     --cover "<project>/cover.json" \
     --outdir "<project>/output/"
   ```
   一次产出 **16:9 横屏（B站/YouTube）** 与 **3:4 竖屏（抖音/小红书）** 双版海报；遵守「三元素法则」（≤8 字超大情绪关键词 + 荧光底/表情包强焦点 + 小副标签），**封面文字绝不照抄标题**（与标题打悬念配合）。
3. **无损拼接与高码率封装**：多场景由 `render_html_video.py --timeline` 拼接后，与 `final_mix.wav` 合流（H.264 High Profile, `yuv420p`, CRF 15–17, AAC 48kHz 192kbps, `-movflags +faststart`），同步生成 `output/cover.png` 帧供封面底图参考。

---

### Stage 7：四维全量质检与修复闭环（Mandatory QA Gate）

> **开始前必读**：`references/qa-checklist.md`

任何成片在交付给用户之前，**必须**执行完整的四维检查：

1. **运行自动化审计脚本**：
   ```bash
   python "<skill_dir>/scripts/qa_audit.py" \
     --video "<project>/output/final.mp4" \
     --timeline "<project>/timeline.json" \
     --assets-manifest "<project>/assets/assets_manifest.json" \
     --captions "<project>/audio/captions.json" \
     --outdir "<project>/qa"
   ```
   自动校验：
   - **音画对齐**：成片总时长 vs 时间轴总时长误差 `< 80ms`，各分段帧数精确等于 `round(duration * fps)`，人声无截断/削波/超标静音死区。
   - **素材对齐与质量**：`assets_manifest.json` 所有引用素材真实存在、无低清糊图、无严重拉伸畸变、素材出场时间窗口与口播关键词时间戳对齐。
   - **技术指标**：编码 `h264/yuv420p`、分辨率 `1920×1080`（或设定目标）、帧率稳定、码率充足（画质锐利）。
   - **静音自动播放留存**：首条字幕必须在 2.5 秒内出现。
   - **自动生成视觉审片图**：按每幕抽取 **入场 / 稳定 / 退场** 关键帧，拼出 `qa/contact_sheet.jpg`、动画过渡连续帧 `qa/motion_strips/*.jpg`，以及**平台 UI 遮挡安全区模拟图 `qa/safezone/opening_safezone.jpg`**（竖屏叠加抖音顶部/右侧/底部遮挡红区，肉眼核对关键信息零遮挡）。

2. **AI 导演肉眼审片（必须用 `Read` 工具查看生成的接触表与连续帧！）**：
   - **页面正确性**：文字有无截断、重叠、跑出安全区？字幕是否被画面底部元素遮挡？图片/表情包是否加载失败或比例失真？
   - **反 AI 味复查**：是否不小心冒出了发光霓虹卡片、紫蓝渐变、三栏图标墙？留白、字体层级、配色气质是否自然高级？
   - **动画合理性**：看连续帧——入场是不是僵硬瞬移？元素有没有穿模？搞笑表情包是不是正好砸在吐槽点上？有没有超过 3 秒画面完全一动不动的“PPT 死屏”？

3. **发现任何问题 → 定位到具体 `shot_id` → 修复代码/音频/素材 → 仅重渲受影响分段 → 重新混流并二次跑 QA**，直到四维全绿才向用户交付！

---

## Token 与速度预算（贯穿全程的效率纪律，不改变上述流程本身）

1. **参考手册按需单份读取**：每个 Stage 只读当下需要的那 1 份 reference；读完把关键决策（主题 id / 动画库 / 转场 / BGM 计划）**立刻固化进 brief.json / script.json**，后续阶段引用工程文件，禁止回头重读手册。
2. **审片读图上限**：日常迭代用 `qa_audit.py --light` 只出 1 张接触表；终审 = 1 张 contact_sheet + **最多 2 张**定向图（某幕 motion_strip 或 safezone）。严禁逐张 Read 所有静帧。
3. **大文件摘要化**：timeline.json / voice_manifest.json / assets_manifest.json / 热榜快照一律用 python 一行式提取关键字段（如 `python -c "import json;d=json.load(open(...));print(d['total_frames'],[s['duration_sec'] for s in d['shots']])"`），**禁止 cat 整个 JSON**。
4. **渲染迭代法（速度核心）**：
   - 抽帧构图：`--stills`（秒级）→ **草稿全片**：`render_html_video.py --timeline ... --draft --jobs 3`（多幕并行 + q85/veryfast，速度≈最慢一幕）→ 修问题幕：`--only S02` 单幕重渲 → **终渲**：不带 `--draft` 全参数正式渲染一次；
   - 有独显的机器加 `--gpu` 走硬件光栅化（默认软渲染兼容一切机器）；
   - 混音/QA 秒级完成，每次迭代只重跑受影响环节，绝不从头重跑 8 个 Stage。
5. **长任务委托子代理**：多轮素材搜索、逐幕场景编码等高消耗工作可派 general-purpose 子代理执行，主对话只收「结论 + 文件路径」摘要，保持主上下文精简。
6. **口播重配只动 affected**：`tts_engine.py --only S03` + `align_subtitles.py` 重编译 + `render --only` 对应幕，三步局部更新。

---

| 文件 | 何时读取 / 调用 |
|---|---|
| `references/architecture-and-engines.md` | Stage 0 / Stage 5：开源项目精华、Remotion vs Playwright 选型、10 条电影级动效铁律 |
| `references/editorial-and-assets.md` | Stage 1 / Stage 3：独立见解提炼方法论、四类素材猎取渠道与版权/质控规范 |
| `references/screenwriting-and-pacing.md` | Stage 2：专业编剧逻辑链、去 AI 腔语气、字数时长公式、片头/分段/高潮/五维重点突出与片尾设计 |
| `references/trend-and-references.md` | Stage 1：各平台爆款形态调研方法论、原型库、仿型合规边界与设计映射 |
| `references/styles-catalog.md` | Stage 0 / Stage 2：10 大视频风格配方（含爆笑表情包吐槽剧场完整指南）与风格混搭 |
| `references/anti-ai-design.md` | Stage 5：AI 味视觉黑名单、6 套人类编辑部美学体系、排版/字体/色彩/肌理铁律 |
| `references/animation-libraries.md` | Stage 5：7 大确定性专业动画库矩阵（GSAP/Rough/Lottie/Matter/Three/ECharts/Anime）、10 种影视转场与多场景异构编排 |
| `references/natural-tts-and-audio.md` | Stage 4 / Stage 6：高拟真 TTS 分级选型、去机械味口语调教法、字幕对齐与混音参数 |
| `references/qa-checklist.md` | Stage 7：四维质检通过标准与常见缺陷快速修复手册 |
| `scripts/trend_radar.py` | Stage 1：平台热榜抓取（B站/抖音免Key）+ 爆款风格画像 trend_profile.json 生成与校验 |
| `scripts/preflight.py` | Stage 0：环境探测（Python/Node/FFmpeg/Playwright/TTS 密钥/本地模型） |
| `scripts/lint_script.py` | Stage 2：专业脚本审校门禁（时长预算/片头高潮片尾结构/因果逻辑链/AI 腔扫描/重点标注/情绪弧线图） |
| `scripts/fetch_assets.py` | Stage 3：一键按国内优先预设源搜索下载真实视频/图片/表情包/SFX/BGM |
| `scripts/import_materials.py` | Stage 3：用户自有素材（音频/视频/图片）扫描探测、归类建议、登记 manifest 与编排模板生成 |
| `scripts/vendor_libs.py` | Stage 5：一键离线下载 GSAP 全家桶/Rough.js/Lottie/Matter.js/Three.js/ECharts 至本地同源目录 |
| `scripts/tts_engine.py` | Stage 4：统一调用 MiniMax/豆包/硅基流动 CosyVoice2/Fish/ElevenLabs/本地开源/音频导入并精准测时 |
| `scripts/align_subtitles.py` | Stage 4：汇总音频时长编译 `timeline.json` 并（可选 faster-whisper）生成词级字幕 |
| `scripts/render_html_video.py` | Stage 5：Playwright + FFmpeg 确定性逐帧渲染器（支持单场景抽静帧与 `--timeline` 多场景异构批量渲染拼接） |
| `scripts/mix_audio.py` | Stage 6：人声拼接 + -14 LUFS 标准化 + BGM 自动闪避 + SFX 精确卡点混音 |
| `scripts/qa_audit.py` | Stage 7：音画对齐/素材/响度自动化审计 + 抽帧接触表与动画连续帧生成 |
| `assets/sources.preset.json` | Stage 3 / Stage 4：视频/图片/表情包/SFX/BGM/语音六大类预设来源总表与优先级路由 |
| `assets/templates/` | 参考 `brief.example.json`、`script.example.json`、`stage_runtime.js`、`scene_editorial.html` |
