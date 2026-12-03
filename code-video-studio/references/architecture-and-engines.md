# 架构选型、开源项目借鉴与动效 10 铁律

本手册总结了 GitHub 顶级纯代码视频开源项目的工程最佳实践，并明确本技能的双渲染引擎架构与电影级动效规范。

---

## 1. GitHub 优秀开源项目精华吸收

在设计本技能时，我们深度拆解并吸收了以下开源项目的核心做法：

| 开源项目 | 核心亮点 | 我们如何吸收到本技能 |
|---|---|---|
| **[remotion-dev/remotion](https://github.com/remotion-dev/remotion)** & **[remotion-dev/skills](https://github.com/remotion-dev/skills)** | React/TypeScript 组件化「Video-as-Code」，确定性帧驱动（`useCurrentFrame`, `spring`, `interpolate`, `<OffthreadVideo>`），支持原生词级字幕与高帧率 4K 渲染 | 作为 **引擎 A（复杂组件/混剪主力）**，完全沿用帧驱动纯函数与 `fps` 相对时间计算原则 |
| **[haidrrrry/claude-remotion-skill](https://github.com/haidrrrry/claude-remotion-skill)** | 总结出「10 条不可妥协的动效铁律」与强制的「渲染→抽帧肉眼检查→修复→重渲」视觉验证循环 | 直接内化为本手册的 **动效 10 铁律**，并在 Stage 7 强制要求通过 `Read` 工具看接触表和动画连续帧 |
| **[digitalsamba/claude-code-video-toolkit](https://github.com/digitalsamba/claude-code-video-toolkit)** | 完整的专业视频制片生命周期（Planning → Assets → Review → Audio → Editing → Rendering → Complete）与品牌配置持久化 | 升级为本技能的 **8 阶段专业制片流水线**，并将项目状态通过 `brief.json` / `script.json` / `timeline.json` 严格串联 |
| **[Manim Community](https://github.com/ManimCommunity/manim)** & **[Motion Canvas](https://github.com/motion-canvas/motion-canvas)** | 数学/算法/原理的精准几何推导动画、信号与时间线驱动 | 当视频涉及复杂公式推导、微积分/线性代数/神经网络可视化时，允许把 Manim 渲染出的透明通道或深底片段作为素材嵌入主工程 |
| **[WhisperX](https://github.com/m-bain/whisperX)** | 基于音素强制对齐（Forced Alignment）将已知文本与生成音频对齐到单字/单词毫秒级时间戳 | 解决开源/商用 TTS 不提供字级时间戳的痛点，实现高精度卡拉OK字幕与表情包踩字弹出 |
| **确定性 HTML/Playwright 管线**（如 `code-video-showcase`） | 零重框架依赖、内置本地静态服务器、通过 CDP 截帧直接管道输入 FFmpeg `image2pipe`，跨 Windows/Linux 极其稳定 | 作为 **引擎 B（轻量/任意环境通吃主力）**，配合 `scripts/render_html_video.py` 开箱即用 |

---

## 2. 双代码渲染引擎选型指南

绝对禁止调用任何文生视频 / 图生视频模型。根据项目复杂度与机器环境自动选择引擎：

### 引擎 A：Remotion（React + TypeScript）
- **适用条件**：Node.js ≥ 18，视频时长 > 60 秒，需要大量复用 UI 组件（字幕条、人物对话气泡、数据图表、新闻卡片）、混合多段真实 MP4 视频（`<OffthreadVideo>`）、或团队需要可视化在 Remotion Studio 里微调。
- **关键工程规范**：
  - 所有时长、延迟、动画速度均基于 `const { fps } = useVideoConfig()` 推导，严禁写死帧数（如写 `Math.round(0.4 * fps)` 而非 `12`）。
  - 所有外部图片/视频/字体通过 `staticFile()` 引用，禁止散落外链防止渲染断网白屏。
  - 每个场景做成独立 `<Sequence from={shot.startFrame} durationInFrames={shot.durationFrames}>`，帧数据直接读取 Stage 4 生成的 `timeline.json`。

### 引擎 B：HTML5 / Canvas / SVG + Playwright 确定性逐帧引擎
- **适用条件**：Node < 18（例如本机为 Node 16）、仅 Python 环境、追求极致启动速度（无需 `npm install` 数百 MB 依赖）、或需要高度自由的 Canvas/SVG 手绘、复杂报纸拼贴、表情包粒子特效、Three.js 3D 场景。
- **确定性渲染契约（每个场景 HTML 必须遵守）**：
  ```js
  window.VIDEO_FPS = 30;
  window.DURATION = 5.2;          // 由 timeline.json 注入或脚本参数覆盖
  window.__ready = false;         // 字体(document.fonts.ready) + 图片(img.decode) 全部就绪后设为 true
  window.__bootError = null;      // 资源加载失败时立刻写入报错信息，阻断无效渲染
  window.renderFrame = (t, frame) => {
    // 纯函数！同一 (t, frame) 必须画出完全一致的像素
    // 禁止 requestAnimationFrame / setInterval / CSS transition / Date.now() / Math.random()
  };
  ```
- **高画质编码标准**：
  - 视口 1:1 原生分辨率（`1920×1080` 或 `3840×2160`，`device_scale_factor=1` 或高清文字用 `2` 缩采样）。
  - 截帧走无损 PNG 或高质量 JPEG（q=96）通过 stdin 管道直连 FFmpeg，绝不向磁盘写几千张临时散图。
  - 视频编码：`libx264 -profile:v high -pix_fmt yuv420p -crf 15`（或 2-pass 8–12 Mbps），确保文字边缘锐利无色块、全平台播放器 100% 兼容。

---

## 3. 电影级代码动效 10 条铁律

为什么很多“代码生成的视频”看起来像劣质 PPT？因为它们只有匀速滑入和呆板淡入。必须严格执行以下 10 条铁律：

1. **禁止线性插值（No Linear Motion）**：真实世界没有物体匀速启动又瞬间刹停。所有位移、缩放、旋转必须使用 **阻尼弹簧（Spring）** 或 **带减速收尾的贝塞尔曲线**（如 `easeOutExpo`、`easeOutQuint`、`easeOutBack`），并且务必对边界进行 `clamp`。
2. **多属性组合入场（2–3 Properties Together）**：元素入场不要只改 `opacity`！标准组合是：`位移(translateY: 28px → 0) + 透明度(0 → 1) + 轻缩放(0.95 → 1.0)`，或者配合 `clip-path` 遮罩擦除揭示文字。
3. **万物错峰（Stagger Everything）**：标题、副标题、图片、标签绝不能在同一帧“啪”地一起出现。按视觉阅读顺序错开 **3–6 帧（0.10–0.20s）**，产生流动的阅读引导感。
4. **退场必须存在且快于入场**：入场给观众建立认知（0.35–0.55s），退场干脆利落（0.18–0.28s，`easeInCubic`），绝不把上一幕元素硬切抹掉。
5. **五层画面纵深栈（Five-Layer Visual Stack）**：
   - L1 底纸/纹理背景层（带极轻微缓慢光影或网格漂移）
   - L2 真实素材层（视频 B-Roll / 实拍图 / 剪报，带轻柔 Ken Burns 缓推）
   - L3 核心讲解与信息图形层（大字金句 / 数据图表 / 代码块 / 手绘批注）
   - L4 情绪强化层（表情包弹窗 / 吐槽贴纸 / 红圈高亮 / 箭头指示）
   - L5 电影质感与字幕层（极克制的纸纹/胶片微颗粒 + 清晰可读字幕）
6. **所有静图必加生命感（Ken Burns / Parallax）**：任何静态照片或截图放进视频里，必须给缓慢的推镜/拉镜（如整段 `scale 1.00 → 1.06`）或前后景轻微视差位移，绝不让图片死贴在屏幕上。
7. **悬停呼吸感（Idle Micro-Motion）**：画面主体完成入场后，若停留超过 1.5 秒，用低频正弦波给局部配饰（表情包、便签、箭头、图标）加 2–4px 的微浮动或 0.5° 微摇摆，消除“视频卡死了”的错觉。
8. **每 2–4 秒必有视觉事件（Anti-Dead-Screen Rule）**：严禁连续超过 3 秒画面毫无新变化！在长口播句中，通过“重点词高亮划线 → 相关证据图弹出 → 关键数字跳动 → 表情包吐槽闪现”保持观众多巴胺节奏。
9. **物理节奏服务于风格**：
   - 严肃科普/杂志风：阻尼偏高（`damping: 18–24, stiffness: 160`），沉稳无多余回弹。
   - 爆笑表情包/吐槽风：弹性拉满（`damping: 9–12, stiffness: 280`），配合 0.12s 轻微镜头震动（Screen Shake）和 1.15x 瞬间冲击缩放，喜剧感瞬间翻倍。
10. **可复现种子随机**：需要撒纸屑、手绘抖动线、颗粒噪点时，一律使用 `mulberry32(seed)` 等确定性伪随机数生成器，保证重渲第 N 帧永远像素级一致。
