# 专业动画库矩阵、多场景编排与电影级特效词典（v2.0）

纯代码视频要想摆脱“简陋滑动 PPT”感，核心在于：**不同场景按叙事意图自由选用最擅长的专业动画库，并用确定性时间 `t`（或帧号 `frame`）统一驱动**。

> **核心技术原则**：任何进入视频管线的动画库，严禁让它靠浏览器真实时钟（`requestAnimationFrame` / `setInterval` / CSS `transition`）自由播放，必须采用 **Paused + Seek(t)** 或 **固定步长确定性更新**，确保同一帧重渲 100 次永远像素级一致。

---

## 1. 七大确定性专业动画库选型矩阵

所有库均可通过 `python "<skill_dir>/scripts/vendor_libs.py" --libs <列表> --outdir <project>/scenes/vendor` 一键缓存到本地同源目录，渲染期零断网风险：

| 动画库 | 擅长领域与视觉杀招 | 确定性逐帧绑定法 | 最佳匹配视频风格 |
|---|---|---|---|
| **1. GSAP 3.13+ 全家桶**<br>(`gsap` + `SplitText` + `DrawSVGPlugin` + `MorphSVGPlugin`) | **Web 动效绝对王者（2025起全插件免费商用）**：逐字/逐词电影爆裂排版、SVG 路径精准手绘生长、任意两个矢量图形丝滑 Morph 变形、复杂编排时间线 | 创建 `const tl = gsap.timeline({ paused: true });`；在 `renderFrame(t)` 中调用 **`tl.time(t)`**（或 `CVS.syncGSAP(tl, t)`），零误差精确到微秒！ | **全风格通吃主力**（尤其杂志视频论文、极简发布、高留存竖屏、爆笑大字冲击） |
| **2. Rough.js**<br>(`rough`) | **彻底去 AI 味的手绘/素描/手账神器**：真实铅笔/马克笔笔触的框线、斜线填充、红圈标注、手绘折线与柱状图 | 传入确定性种子 `seed`；每隔 4–5 帧（6fps）切换一次种子 `seed = base + Math.floor(frame / 5)`，即可做出顶级动画片才有的 **手绘沸腾线（Boiling Line）** 生命感！ | `sketch-whiteboard`、`comic-scrapbook`、`history-archive`、`editorial-essay` |
| **3. Lottie-web**<br>(`lottie`) | **直接播放 After Effects 顶级矢量动效 JSON**：专业角色动作、庆祝撒花、精密 UI 微动效、丝滑转场遮罩 | 初始化 `{ autoplay: false }`；每帧调用 **`anim.goToAndStop(localFrame, true)`**（或 `CVS.syncLottie(anim, t, startSec)`）精确停在指定帧 | `keynote-minimal`、`viral-short-9x16`、`meme-comedy`、`editorial-essay` |
| **4. Matter.js**<br>(`matter`) | **真实 2D 物理碰撞与重力引擎**：表情包从天而降堆叠弹跳、钞票/金币/报错弹窗物理砸落、被标题一拳撞飞四散 | 不启动 `Runner`！在初始化时设好初始状态，或在主循环按帧调用固定步长 **`Matter.Engine.update(engine, 1000 / fps)`**（预仿真缓存每帧刚体坐标 `[x, y, angle]`，支持任意跳帧渲染！） | `meme-comedy`（爆笑神技！）、`versus-roast`、`data-journalism`（实体球堆叠） |
| **5. Three.js**<br>(`three`) | **电影级 3D 镜头与空间质感**：产品 3D 旋转、立体卡片走廊、粒子星空、Shader 滤镜与景深推镜 | `WebGLRenderer({ preserveDrawingBuffer: true, antialias: true })`；禁止内部 `clock.getDelta()`，全部物体旋转与 `camera.position` 由 `t` 直接计算后调用 `renderer.render(scene, camera)` | `keynote-minimal`、`dev-explainer`（3D 架构拓扑）、`biz-documentary` |
| **6. ECharts / D3.js**<br>(`echarts`, `d3`) | **新闻级复杂数据可视化**：条形图竞速、多维度雷达、K 线股价回放、地理飞线地图、气泡演化 | 初始化关闭内部动画（`animation: false`），每帧根据 `t` 用缓动曲线插值当前时刻数据集，调用 `chart.setOption({ series: [...] }, { notMerge: false, lazyUpdate: false })` | `data-journalism`、`biz-documentary`、`versus-roast` |
| **7. Anime.js v4**<br>(`anime`) | **极轻量现代物理与 SVG 错峰**：弹性网格波纹（Grid Stagger）、SVG 路径跟随运动、丝滑弹簧 | 创建 `{ autoplay: false }` 实例，在 `renderFrame(t)` 中调用 **`anim.seek(t * 1000)`** | `dev-explainer`、`keynote-minimal`、`viral-short-9x16` |

---

## 2. 确定性逐帧绑定标准代码模板

### A. GSAP 3.13+（含免费 SplitText + DrawSVG）确定性模板
```html
<script src="./vendor/gsap.min.js"></script>
<script src="./vendor/SplitText.min.js"></script>
<script src="./vendor/DrawSVGPlugin.min.js"></script>
<script>
  gsap.registerPlugin(SplitText, DrawSVGPlugin);
  const split = new SplitText('#headline', { type: 'chars,words' });

  // 1. 建一条暂停的导演时间线（秒级编排，极致可读）
  const tl = gsap.timeline({ paused: true });
  tl.from(split.chars, {
      y: 60, opacity: 0, rotateZ: -8,
      stagger: 0.035, duration: 0.55, ease: 'back.out(1.7)'
    }, 0.1)
    .fromTo('#red-circle path', { drawSVG: '0%' }, { drawSVG: '100%', duration: 0.65, ease: 'power3.out' }, 0.85)
    .from('#evidence-card', { x: 90, opacity: 0, rotate: 4, duration: 0.6, ease: 'expo.out' }, 0.4);

  // 2. 渲染器每帧只需一行精确寻帧！
  window.renderFrame = async (t, frame) => {
    await CVS.syncMedia(t);
    tl.time(t);
  };
</script>
```

### B. Rough.js 手绘 6fps 沸腾线（去 AI 味神器）
```js
const rc = rough.canvas(canvas);
window.renderFrame = (t, frame) => {
  ctx.clearRect(0, 0, 1920, 1080);
  // 每 5 帧换一次确定性 seed = 经典 6fps 手绘定格沸腾感
  const boilSeed = 100 + Math.floor(frame / 5);
  const p = CVS.ease.outExpo(CVS.progress(t, 0.3, 0.6));
  rc.rectangle(160, 220, 680 * p, 340, {
    roughness: 1.8, strokeWidth: 3.5, stroke: '#1A1A1A',
    fill: '#FFD43B', fillStyle: 'hachure', seed: boilSeed
  });
};
```

### C. Matter.js 确定性预仿真（表情包/弹窗物理掉落，支持任意跳帧！）
```js
// 启动时一次跑完 30fps 物理仿真并缓存所有帧坐标，renderFrame(t, frame) O(1) 读取，静帧/整片 100% 一致！
const engine = Matter.Engine.create();
const bodies = items.map((it, i) => Matter.Bodies.rectangle(400 + i * 160, -100 - i * 180, 140, 140, { restitution: 0.55 }));
const floor = Matter.Bodies.rectangle(960, 940, 1920, 60, { isStatic: true });
Matter.Composite.add(engine.world, [...bodies, floor]);

const simFrames = [];
for (let f = 0; f < Math.ceil(window.DURATION * 30); f++) {
  Matter.Engine.update(engine, 1000 / 30);
  simFrames.push(bodies.map((b) => ({ x: b.position.x, y: b.position.y, a: b.angle })));
}
window.renderFrame = (t, frame) => {
  const snap = simFrames[Math.min(frame, simFrames.length - 1)];
  snap.forEach((p, i) => {
    domNodes[i].style.transform = `translate(${p.x - 70}px, ${p.y - 70}px) rotate(${p.a}rad)`;
  });
};
```

---

## 3. 多场景 × 多风格混编规范（一条视频支持任意异构场景！）

一部真正精彩的 1–5 分钟视频，**绝不该从头到尾套同一个 HTML 模板**。本技能原生支持**「一幕一场景文件」异构混编**：

1. 在 `script.json` / `timeline.json` 中为每一幕指定独立的 `scene_file`（例如 `scenes/S01_hook.html`、`scenes/S02_data.html`、`scenes/S03_meme_physics.html`、`scenes/S04_3d_reveal.html`）。
2. 每幕可以自由组合不同风格与不同动画库：
   - **S01 开场钩子**：`comic-scrapbook` + GSAP `SplitText` 砸字 + 真实 B-Roll 视频；
   - **S02 核心数据**：`swiss-data` + ECharts 动态条形图竞速 + `CVS.fx.countUp`；
   - **S03 原理白板**：`sketch-whiteboard` + Rough.js 沸腾线手绘流程图 + DrawSVG 红圈标注；
   - **S04 爆笑高潮**：`meme-comedy` + Matter.js 表情包暴雨掉落 + 真实动态 GIF；
   - **S05 高级收尾**：`film-warm-noir` + Three.js 轻 3D 质感或报刊大字定格。
3. 使用 `render_html_video.py --timeline <project>/timeline.json --root <project> --out <project>/output/video_silent.mp4` 一键按顺序批量渲染所有异构场景并无损拼接（每幕结尾与下一幕开头通过 `CVS.transition()` 做到丝滑影视转场！）。

---

## 4. 内置 10 种电影级转场（`stage_runtime.js` v2.0 开箱即用）

调用 `CVS.transition(el, mode, p)`（`p ∈ [0, 1]` 表示入场或退场进度）即可为任意场景添加丝滑转场，彻底告别生硬闪切：

| 转场 ID | 视觉效果 | 适用风格 |
|---|---|---|
| `wipe-left` / `wipe-up` | 干净利落的遮罩扫入/扫出（`clip-path: inset(...)`） | 杂志编辑部、数据新闻、极简发布 |
| `circle-iris` | 经典电影圆形虹膜扩大/收缩转场 | 搞笑剧场、历史档案、复古纪录片 |
| `zoom-punch` | 冲击推镜（`scale 1.18 → 1.0` + 淡入）配合转场 Whoosh 音效 | 高留存竖屏、爆笑反转、节奏卡点 |
| `paper-slide` | 像真实翻开一页硬卡纸手账（带轻微旋转与滑动） | 手账漫画、杂志剪报、白板课堂 |
| `curtain-split` | 上下或左右对开帷幕揭示 | 产品发布、章节大标题、对比 PK |
| `skew-whip` | 影视级快速鞭摇斜切（Whip Pan） | 爆笑吐槽快切、对比锐评 |
| `flash-cut` | 0.14s 胶片过曝高光闪切 | 情绪爆发、反转砸挂瞬间 |
| `film-dissolve` | 柔和暗调电影叠化 | 深度视频论文、商业纪录片 |
| `hard-cut` | 干脆零过渡硬切（踩鼓点/反转急停专用） | 喜剧急停、强节奏对话 |
