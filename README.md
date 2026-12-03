<div align="center">

# 🎬 Code Video Studio

**专业级纯代码视频制片技能 · 不依赖任何视频生成模型**

*一句话需求 → 独立观点策划 → 爆款形态仿型 → 编剧门禁 → 素材猎取 → 真人级配音 → 多风格动画 → 专业混音 → 四维质检 → 1080P 成片*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)]()
[![Video](https://img.shields.io/badge/output-1080P%2F4K%20H.264-red)]()
[![No Video Model](https://img.shields.io/badge/video%20model-%E2%9D%8E%20%E7%BA%AF%E4%BB%A3%E7%A0%81-brightgreen)]()

**📹 成片效果（视频文件随本仓库 Release 分发，下方播放器可直接观看）**

<video src="https://github.com/Moze54/code-video-skill/releases/download/v1.0-demo/demo_skill_intro.mp4" controls muted playsinline width="100%"></video>

*功能介绍片（75s）— 本片即由本 Skill 全流程自动制作*

<video src="https://github.com/Moze54/code-video-skill/releases/download/v1.0-demo/demo_coffee_myth.mp4" controls muted playsinline width="100%"></video>

*爆笑科普样片 — 咖啡因「高利贷」理论（手账漫画风 + 表情包踩词）*

[![功能介绍片封面](docs/images/cover_intro.png)](https://github.com/Moze54/code-video-skill/releases/download/v1.0-demo/demo_skill_intro.mp4)
[![咖啡因科普片封面](docs/images/cover_demo1.png)](https://github.com/Moze54/code-video-skill/releases/download/v1.0-demo/demo_coffee_myth.mp4)

<sub>↑ 封面大图版（点击直接播放/下载）。若你的查看环境不支持内联播放，clone 到本地后双击 mp4 即可观看。</sub>

</div>

---

## 这是什么？

一个给 AI Agent（ZCode / Claude Code 等）用的 **Skill 技能包**。安装后，你对 Agent 说一句
*"帮我用代码做一个 XXX 视频"*，它就会按**专业影视制片流程**自动完成整条片子——

- ❌ 不调用任何文生视频模型，画面全部由 **HTML5 / Canvas / SVG 逐帧确定性渲染**
- ✅ 真实素材深度融合：你的照片/带声视频/录音 + 国内直连免版权素材库 + 表情包
- ✅ 真人级配音：CosyVoice2 / MiniMax / 豆包 / IndexTTS-2 等多引擎，**词级字幕对齐到毫秒**
- ✅ 彻底去 AI 味：6 套人类编辑部美学体系，禁止紫蓝渐变发光卡片

## 🎞️ 效果预览（同一支片内的 8 个异构风格场景）

| 片头钩子 | 杂志微片头 | 八阶段流水线 | 真人级配音 |
|:-:|:-:|:-:|:-:|
| ![](docs/images/scene_s01_hook.jpg) | ![](docs/images/scene_s02_bumper.jpg) | ![](docs/images/scene_s03_pipeline.jpg) | ![](docs/images/scene_s04_voice.jpg) |
| **素材融合** | **风格×动画引擎** | **效率高潮** | **片尾回扣** |
| ![](docs/images/scene_s05_materials.jpg) | ![](docs/images/scene_s06_styles.jpg) | ![](docs/images/scene_s07_climax.jpg) | ![](docs/images/scene_s08_outro.jpg) |

> 全片接触表（每幕入场/主体/退场三帧）：[docs/images/contact_sheet_intro.jpg](docs/images/contact_sheet_intro.jpg) · 竖屏封面（抖音/小红书 3:4）：[docs/images/cover_intro_3x4.png](docs/images/cover_intro_3x4.png)

## 🧭 八阶段制片流水线

```mermaid
flowchart LR
    A[0.需求定调<br>环境预检] --> B[1.趋势雷达<br>爆款形态仿型]
    B --> C[2.编剧脚本<br>逻辑链+情绪弧线]
    C --> D{脚本门禁<br>lint_script}
    D -->|不通过| C
    D -->|通过| E[3.素材猎取<br>国内源+自有素材]
    E --> F[4.真人配音<br>词级字幕对齐]
    F --> G[5.多风格动画<br>GSAP/Rough/Matter]
    G --> H[6.专业混音<br>闪避+静音+J-Cut]
    H --> I[7.四维质检<br>自动化+肉眼审片]
    I -->|不通过| G
    I -->|全绿| J[📦 1080P 成片<br>双版封面+发布包]
```

## ✨ 核心特性

| | 特性 | 说明 |
|---|---|---|
| 🎭 | **风格趋势雷达** | 调研该类型**当前**在抖音/B站的爆款**形态**（钩子/节奏/转场/封面），生成 `trend_profile.json` 仿型设计，**不套死模板** |
| ✍️ | **专业编剧门禁** | 「但是/因此」因果逻辑链、5 套主播人设+口头禅、AI 腔黑名单扫描、字数-时长预算（±12%）、片头/高潮(65-85%)/片尾结构强制校验，`lint_script.py --strict` 不过不配音 |
| 🗣️ | **真人级语音** | 商用 API（MiniMax/豆包/硅基流动 CosyVoice2/Fish/ElevenLabs）→ 本地开源（IndexTTS-2/CosyVoice3）→ 兜底，支持情绪/语速/停顿标注与**人声克隆** |
| 🎯 | **词级音画同步** | Audio-First：先配音测毫秒时长，反推每幕帧数；表情包/高亮**踩词弹出**，误差 <半帧 |
| 🖼️ | **素材三路线** | ① 国内直连免 Key（Bing中国/闪萌/Openverse/Wikimedia/Archive/NASA）② 免费Key增强（Pexels/Pixabay/KLIPY）③ **你的自有素材**（音频/视频/图片扔进文件夹自动归类融合） |
| 🎨 | **去 AI 味设计** | 6 套编辑部美学体系 × 10 大视频风格（爆笑表情包剧场/杂志论文/数据新闻/影视拉片…），AI 味视觉黑名单一票否决 |
| 🌀 | **7 大动画库** | GSAP 3.13 全家桶(免费)/Rough.js 沸腾线/Lottie/Matter.js 物理碰撞/Three.js/ECharts/Anime.js + 10 种影视转场 + 7 大特效原语，**多场景异构混编**（每幕不同风格不同库） |
 | 🔊 | **专业混音** | 人声 -14 LUFS + BGM 分段切换/侧链闪避/**突然静音蓄力** + J-Cut 声画错位 + SFX 毫秒卡点 |
| 🖼️ | **高 CTR 封面** | 一次产出 16:9 + 3:4 双版海报，三元素法则，封面文字≠标题 |
| ✅ | **四维质检** | 音画对齐(<80ms)/素材完整性/编码兼容/动画合理性，自动出接触表+动画连拍+平台遮挡安全区模拟图，**AI 导演亲眼审片** |
| ⚡ | **速度与省 Token** | 多幕并行渲染(`--jobs`)、草稿模式(`--draft`)、局部重渲(`--only`)、轻量审片(`--light`)、渐进式手册加载 |

## 🚀 安装

### 方式一：对话式安装（推荐 — 复制下面整段，直接发给你的 AI 助手即可）

```text
请帮我安装一个名为 code-video-studio 的视频制作技能，步骤：

1. 克隆仓库（浅克隆即可）：
   git clone --depth 1 https://github.com/Moze54/code-video-skill.git

2. 把其中的 code-video-studio/ 目录完整复制到我的用户级技能目录：
   ~/.agents/skills/code-video-studio
   （目录不存在就创建；Windows 同理，即 C:\Users\<我>\.agents\skills\code-video-studio）

3. 安装完成后运行环境预检：
   python ~/.agents/skills/code-video-studio/scripts/preflight.py
   并按预检建议帮我补齐依赖（playwright、imageio-ffmpeg、pillow、edge-tts 等，
   含 playwright install chromium）。

4. 最后告诉我：装好了没有、当前环境可用的渲染引擎与语音引擎分别是什么。
```

> 💡 ZCode / Claude Code 等 Agent 会在下一轮自动发现新技能；之后你只需说
> *"帮我用代码做一个 XXX 视频"* 即可触发。也可把上面第 3 步换成
> *"先不要装依赖，把预检报告给我看"*，由你决定装什么。

### 方式二：手动安装（三条命令）

```bash
git clone --depth 1 https://github.com/Moze54/code-video-skill.git
mkdir -p ~/.agents/skills && cp -r code-video-skill/code-video-studio ~/.agents/skills/
python ~/.agents/skills/code-video-studio/scripts/preflight.py
```

### 可选：解锁真人级配音

默认兜底配音即可出片；若想要百万粉 UP 主级的人声，注册任一免费额度服务并把 Key 设为环境变量即可（如
`SILICONFLOW_API_KEY` / `MINIMAX_API_KEY` / `DASHSCOPE_API_KEY`）。**不要把 Key 写进任何文件**，对话式安装时也不需要提供给 AI。

### 3. 一句话开工

对 Agent 说：

> 帮我用代码做一个 60 秒的搞笑科普视频：《为什么程序员总说"在我本地是好的"》，手账漫画风，要表情包、配音和字幕。

Agent 将自动走完 8 阶段流水线并交付 `final.mp4 + 双版封面 + 字幕 + 审片报告`。

### 4. 常用命令速查

```bash
# 脚本审校门禁（逻辑链/时长/AI腔/高潮位置）
python scripts/lint_script.py --script script.json --brief brief.json --strict

# 抓平台热榜 + 生成风格画像
python scripts/trend_radar.py --hot --platform bilibili --platform douyin --genre 职场吐槽
python scripts/trend_radar.py --init ./my-project --genre 职场吐槽

# 一键搜素材（免Key可直连Wikimedia/Openverse/Bing中国）
python scripts/fetch_assets.py --auto-type meme --query "吃瓜 表情包" --outdir assets

# 用户自有素材一键融合（音频/视频/图片）
python scripts/import_materials.py --dir "我的素材" --manifest assets/assets_manifest.json

# 配音 → 时间轴/字幕 → 并行渲染 → 混音 → 质检
python scripts/tts_engine.py --script script.json --outdir audio/clips --manifest audio/voice_manifest.json --provider auto
python scripts/align_subtitles.py --script script.json --voice-manifest audio/voice_manifest.json --out-timeline timeline.json --out-captions audio/captions.json --out-srt audio/captions.srt
python scripts/render_html_video.py --timeline timeline.json --root . --out output/final.mp4 --jobs 4
python scripts/mix_audio.py --timeline timeline.json --sfx-dir assets/sfx --out audio/final_mix.wav --mux-video output/final.mp4 --final-mp4 output/final.mp4
python scripts/qa_audit.py --video output/final.mp4 --timeline timeline.json --outdir qa

# 独立双版封面
python scripts/make_covers.py --cover cover.json --outdir output/
```

## 🎨 风格 · 视觉 · 动画

| 10 大风格（可混搭） | 6 套去AI味视觉体系 | 7 大确定性动画库 |
|---|---|---|
| 爆笑表情包剧场 · 杂志视频论文 · 硬核技术拆解 · 商业财经纪实 · 视觉数据新闻 · 历史档案手账 · 极简产品发布 · 竖屏高留存 · 对比锐评天梯 · 手绘白板 | 杂志编辑部 · 爆笑手账贴纸 · 瑞士网格数据 · 暖胶片纪录片 · 极简工业 · 极客工作台 | **GSAP 3.13** 全家桶(免费) · **Rough.js** 手绘沸腾线 · **Lottie** AE动效 · **Matter.js** 物理碰撞 · **Three.js** 3D镜头 · **ECharts/D3** 数据图 · **Anime.js** |

完整配方见 [`code-video-studio/references/`](code-video-studio/references/)（架构选型 / 编剧节奏 / 风格目录 / 反AI味设计 / 动画库矩阵 / 语音混音 / 趋势雷达 / QA 清单）。

## 📁 仓库结构

```text
├── code-video-studio/          # Skill 主体（复制到 ~/.agents/skills/ 即安装）
│   ├── SKILL.md                # 8 阶段制片流程 + 6 条铁律 + Token/速度预算
│   ├── references/             # 8 份按需加载的专业手册
│   ├── scripts/                # 11 个可运行工具（preflight/trend_radar/lint/fetch/import/tts/align/render/mix/qa/covers）
│   └── assets/                 # 预设素材源表 / 模板 / 主题引擎
├── examples/
│   ├── demo_skill_intro.mp4    # 📹 功能介绍片（75s，Skill 自制）
│   ├── demo_coffee_myth.mp4    # 📹 爆笑科普样片（咖啡因高利贷）
│   └── project-studio-intro/   # 介绍片的完整工程源码（8个场景HTML+脚本+时间轴+字幕），供学习复刻
└── docs/images/                # README 配图
```

## ⚖️ 素材版权边界（重要）

- **电影/影视讲解**：仅限短片段、单帧的**评论性引用**（Fair Use），画面上必须叠加你自己的分析；
- **抖音热歌**：属平台内授权，烧进 MP4 分发到其他平台会侵权；本技能采用**热歌同款氛围的免版权平替** + 支持自有授权音频直用；
- **表情包/图片**：`fetch_assets.py` 自动过滤水印图库域名；`bing_cn` 源标注为评论性使用，商用前请复核来源授权。

## 📄 License

[MIT](LICENSE) © Moze54 — 动画库（GSAP/Rough.js/Matter.js 等）按其自身开源协议随 vendor 一起分发。
