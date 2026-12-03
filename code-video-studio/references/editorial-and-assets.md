# 独立见解策划与观点驱动素材猎手指南

用户最反感“AI 把搜索结果干巴巴拼成流水账”的视频。好视频的核心不是信息堆砌，而是**清晰的编辑视角 + 精准呼应观点的多模态素材**。

---

## 1. Stage 1：如何形成“自己的见解”（Editorial Brain）

拿到任何选题后，在写 `research_notes.md` 时，强制自己完成以下 4 步思考，绝不跳过：

### Step A：穿透表面信息，找到“认知反差”
不要问“X 是什么？X 有哪些特点？”，而是问：
- **反常识**：大众普遍以为 A，但真实数据/源码/历史事实其实是 B？
- **真实代价或荒诞性**：这件事表面听起来很酷，但在真实生活中造成了什么让人哭笑不得的结果？
- **底层机制**：把复杂黑盒拆解成一句普通人秒懂的生活类比（例如把 CPU 缓存比作“厨师手边的调料罐 vs 跑去菜市场买菜”）。

### Step B：确定唯一核心主张（One-Sentence Thesis）
整支视频只能服务于 **1 个主观点**。把这句话写在 `research_notes.md` 第一行：
> 错误示范（流水账）：“本视频介绍咖啡的历史、种类以及喝咖啡的好处和坏处。”
> 正确示范（有见解）：“你以为喝咖啡是在给你‘充电’，其实它只是把你大脑里的‘疲劳报警器’贴上了黑胶带——债迟早是要还的。”

### Step C：设计叙事弧线（结构公式）
按视频类型选一种专业叙事结构：
1. **悬念剥洋葱（深度科普/商业）**：反常识钩子（0–5s）→ 抛出看似合理的错误共识（5–20s）→ 第一层反转+一手证据（20–50s）→ 底层真相可视化拆解（50–90s）→ 回扣开头的升华金句（结尾 10s）。
2. **三段式升级吐槽（爆笑/锐评）**：精准共鸣的荒诞痛点（0–5s）→ 离谱案例 1（轻吐槽）→ 离谱案例 2（升级+表情包连击）→ 最离谱案例 3（情绪顶峰+神反转急停）→ 看似正经实则补刀的收尾。
3. **问题-顿悟-实证（硬核技术/产品）**：直观展示“老办法有多折磨人” → 提出核心新思路（一张图讲透）→ 关键细节动画拆解 → 真实对比数据收口。

### Step D：把每个论点翻译成“视觉需求清单”
为每段口播写下：**这里观众眼睛应该看到什么才能瞬间信服或发笑？**
- 提到具体数据/排名 → 必须上动态数据可视化或一手财报/论文截图+红框标出；
- 提到历史事件/真实人物 → 必须上真实档案照片/新闻剪报，严禁画一个空洞的抽象小图标敷衍；
- 提到情绪槽点/尴尬瞬间 → 上精准踩词的表情包/GIF 或搞笑情景演艺；
- 提到抽象机制 → 用代码写一个 5 秒内能看懂的交互感原理动画。

---

## 2. Stage 3：国内优先（CN-First）六大类预设素材来源总表

**核心原则**：
1. 不依赖视频生成模型 ≠ 全靠代码硬画画面。顶级代码视频是 **「真实实拍视频 / 真实中文图片 / 真实中文表情包 GIF / 真实 BGM 与音效 / 真人级配音」与「代码排版 / 数据动效 / 荧光高亮 / 词级字幕」的深度混剪**。
2. **国内优先（CN-First）**：当搜索词含中文时，`scripts/fetch_assets.py --auto-type` 自动优先本地库与**国内直连源（免代理、免 Key、贴合中文语境）**；国际免费商用源用于补强 4K 视频与 CC 音效。

| 素材大类 | 国内直连 / 本土优先来源 | 国际免费商用互补源 | 零 Key 能否直出？ |
|---|---|---|---|
| **1. 中文表情包 / GIF** (`--auto-type meme`) | `local_lib`（私藏中文梗图库）→ **闪萌 API**（`SHANMENG_API_KEY`）→ **`bing_cn_meme`（国内直连秒抓熊猫头/猫猫/柴犬/B站热梗静图与 GIF 动图，自动滤水印站并转帧可控 MP4！）** → ZCode 内置 `search_image` | KLIPY / GIPHY / Imgflip | ✅ **国内直连零 Key 秒出中文梗图与 GIF** |
| **2. 高清图片 / 实拍图** (`--auto-type image`) | `local_lib` → **`bing_cn_image`（国内直连必应中国高清大图，自动跳过视觉中国/摄图网等水印站）** → Pexels 中文模式（`locale=zh-CN`）→ ZCode 内置 `search_image` + 真实网页截图 | Openverse（8亿+ CC 图）/ Wikimedia Commons / Pixabay | ✅ **国内直连零 Key 秒出中文实拍** |
| **3. 真实高清视频 B-Roll** (`--auto-type video`) | `local_lib`（推荐从 **爱给网 CC专区 / 菜鸟图库 / 潮点** 囤常用实拍空镜）→ **Pexels 中文版**（国内通常可直连，支持中文词检索免费 4K 实拍） | Pixabay / Wikimedia Video / Internet Archive / NASA | ✅ **免 Key 有公开库；免费 Pexels Key 可直搜中文 4K** |
| **4. 喜剧 / 转场音效 SFX** (`--auto-type sfx`) | `local_lib`（强烈建议从国内 **耳聆网 `ear0.com`（全站 CC 商用）/ 爱给网 CC 专区 / 淘声网 `tosound.com`** 囤 10–20 个核心音效永久复用） | Freesound / **Openverse Audio（免 Key 聚合 Freesound 真实音效）** | ✅ **本地库 + Openverse 免 Key 兜底** |
| **5. 背景配乐 BGM** (`--auto-type bgm`) | `local_lib`（推荐从国内 **飞声无版权音乐 `freesound.cn` / 爱给网免费商用专区 / 耳聆网** 囤按风格分类的纯音乐） | Openverse Audio / Wikimedia Audio | ✅ **本地库 + Openverse 免 Key 兜底** |
| **6. 真人级配音 Voice** (`tts_engine.py`) | **100% 国内第一梯队优先**：**MiniMax Speech 2.x** → **火山豆包语音** → **阿里百炼 CosyVoice/Qwen-TTS** → **Fish Audio / Fish Speech S2** → **B站开源 IndexTTS-2** | ElevenLabs（英文天花板）/ `edge_tuned` | ✅ **中文大模型语音本就是国内全球最强** |

> 为什么国内很多素材站（爱给网、耳聆网、淘声网、菜鸟图库）没法用脚本直接一键爬？因为它们采用网页端登录/人机防爬验证、未开放个人免费 REST API。最佳实践是：**在线自动抓取走 `bing_cn`（国内直连）+ Pexels 中文 + Openverse + 内置 `search_image`，同时把你在耳聆网/爱给网收藏的高频音效、BGM 和中文表情包放进 `CVS_ASSET_LIBRARY` 本地常驻库，脚本永远第一优先秒级复用！**

---

## 3. 使用素材猎手脚本（`scripts/fetch_assets.py`）与本地常驻库

### 一键按预设梯队自动抓取（推荐 `--auto-type`）
```bash
# 1. 自动抓真实高清视频（先查本地库 → Pexels/Pixabay → 免Key Wikimedia/Archive/NASA）
python "<skill_dir>/scripts/fetch_assets.py" \
  --auto-type video --query "coffee pouring" \
  --count 2 --outdir "<project>/assets" \
  --purpose "S01: 真实倒冰美式慢动作底镜，搭配右侧代码剪报"

# 2. 自动抓高清实拍图/档案图（免 Key 可直连 Openverse / Wikimedia）
python "<skill_dir>/scripts/fetch_assets.py" \
  --auto-type image --query "espresso coffee cup" \
  --count 2 --outdir "<project>/assets" \
  --purpose "S01: 高清冰美式配图"

# 3. 自动抓表情包 / 反应图（本地库 → KLIPY/GIPHY → 免Key Imgflip；GIF自动转帧可控MP4）
python "<skill_dir>/scripts/fetch_assets.py" \
  --auto-type meme --query "surprised" \
  --count 2 --outdir "<project>/assets" \
  --purpose "S02: 反转吐槽瞬间弹出的震惊反应图"

# 4. 自动抓真实喜剧/转场音效（免 Key 直连 Openverse 聚合 Freesound 真实音效！）
python "<skill_dir>/scripts/fetch_assets.py" \
  --auto-type sfx --query "whoosh transition" \
  --count 1 --outdir "<project>/assets/sfx" --id-prefix "whoosh" \
  --purpose "S02: 镜头切换转场音效"

# 5. 自动抓免版权背景配乐（免 Key 直连 Openverse CC 音乐）
python "<skill_dir>/scripts/fetch_assets.py" \
  --auto-type bgm --query "chill lo-fi beat" \
  --count 1 --outdir "<project>/assets" --id-prefix "bgm" \
  --purpose "全片轻快科普背景铺底音乐"
```

### 建立你自己的本地常驻预设素材库（强烈推荐！）
只要设置环境变量 `CVS_ASSET_LIBRARY="E:/my-video-assets"`（或命令行传 `--local-lib`），并按以下子目录存放你平时收藏的中文表情包、常用音效和 BGM，`fetch_assets.py` 会**永远第一优先秒级复用你的私有宝库**：
```text
E:/my-video-assets/
├── videos/   # 常用实拍 B-Roll 空镜
├── images/   # 常用高清底图/贴图
├── memes/    # 熊猫头/猫猫震惊/柴犬/黑人问号等中文经典表情包（PNG/GIF/MP4）
├── sfx/      # pop.wav, whoosh.wav, vine_boom.wav, ding.wav, record_scratch.wav
└── bgm/      # comedy_quirky.mp3, lofi_explainer.mp3, documentary_warm.mp3
```

### 真实素材与代码动效无缝混剪写法（HTML 场景示范）
当你在 HTML 场景中嵌入真实视频或由 GIF 转制的 `*_seekable.mp4` 时，用 `stage_runtime.js` 内置的 `CVS.preloadMedia()` 和 `CVS.syncMedia(t)`，即可实现 **100% 帧级同步混剪**：
```html
<!-- 全屏/分栏真实 B-Roll 视频（data-offset 可精确裁切最精彩片段起点） -->
<video data-sync-media data-start="0" data-offset="2.5" data-loop="true"
       src="../assets/pexels_video_coffee_01.mp4" style="object-fit:cover"></video>

<!-- 帧可控动态表情包视频（精确在 t=2.35s 弹出并从第 0 帧开始播） -->
<video data-sync-media data-start="2.35" data-offset="0" data-loop="true"
       src="../assets/klipy_cat_01_seekable.mp4" style="object-fit:contain"></video>

<script>
window.renderFrame = async (t, frame) => {
  await CVS.syncMedia(t);   // 精确 seek 所有真实视频/表情包到对应帧
  // 叠加你的代码排版、高亮划线、Spring 弹窗与同步字幕...
};
CVS.preloadMedia().then(() => { window.__ready = true; });
</script>
```

### 用户自有素材一键融合（音频 / 视频 / 图片任意混合）
把你手头的素材（手机拍的实拍、产品演示录屏、采访录音、语音备忘录、客户 Logo 图……）丢进一个文件夹，`import_materials.py` 自动完成「探测 → 归类 → 登记 → 给出编排模板」：

```bash
python "<skill_dir>/scripts/import_materials.py" \
  --dir "我的素材" \
  --manifest "<project>/assets/assets_manifest.json" \
  --prefix user
```
- 自动探测：类型 / 分辨率 / 时长 / 是否含音轨；
- 启发式归类建议：带声视频 ≥2s → `video_with_audio`（画面+原声都融进成片）；无声视频 → `broll_video`；图片 → `photo`（自动 Ken Burns）；音频 ≤3.5s → `sfx_clip`；3.5s–90s → `voice_clip`（Interview/画外音）；>90s → `bgm_track`；
- 素材复制进 `assets/user/`，登记 manifest，并生成 `materials_plan.template.json`。

把模板条目按叙事抄进对应幕的 `material_clips`（`script.json`）：
```json
"material_clips": [
  { "asset_id": "user_interview_01", "use_as": "video_with_audio",
    "trigger_word": "用户怎么说", "trim": [2.0, 6.5], "layout": "fullscreen" },
  { "asset_id": "user_photo_02", "use_as": "photo",
    "trigger_word": "现场照片", "duration_sec": 3.0, "kenburns": true, "layout": "polaroid-4-6" },
  { "asset_id": "user_voice_memo", "use_as": "voice_clip",
    "trigger_word": "录音里说", "trim": [0.5, 4.2], "volume_db": -4 }
]
```
随后 `align_subtitles.py --assets-manifest ...` 把它们解析为全局精确时刻（`resolved_materials` 画面层 / `resolved_audio_clips` 混音层）；**音频素材并入人声总线**——BGM 自动闪避、响度统一 -14 LUFS；带声视频的画面在场景 HTML 用 `data-sync-media` 嵌入（`data-offset` 对应 `trim[0]`），其**原声**由 `mix_audio.py` 按 `trim` 裁剪后铺在同一起始时刻，声画天然同步。

---

## 4. `assets_manifest.json` 登记规范

所有进入视频的素材必须登记在 `assets/assets_manifest.json`，供渲染器和 Stage 7 质检脚本核验：

```json
{
  "assets": [
    {
      "id": "meme_cat_shock",
      "type": "gif",
      "path": "assets/meme_cat_shock.gif",
      "width": 480,
      "height": 480,
      "source": "giphy",
      "license": "Giphy Standard / Fair Use Commentary",
      "editorial_purpose": "S04 在说出‘账单直接翻了十倍’的瞬间从右下角弹入，制造喜剧反差",
      "used_in_shots": ["S04"],
      "fit": "contain"
    }
  ]
}
```

**严禁事项**：
- 禁止使用未在 `assets_manifest.json` 登记的孤儿文件或直接引用不稳定的在线 URL（渲染时断网或 403 会直接出破图）。
- 禁止用 `object-fit: fill` 暴力拉伸图片/视频导致人物变胖变瘦——必须用 `cover`（配合焦点定位）或 `contain`（配合相框/拍立得底衬）。
