# 真人级自然语音合成（TTS）、口语调教与专业混音指南

干巴巴的传统机器配音会瞬间毁掉整部视频的观看欲望。本手册解决三个核心问题：**选对高拟真语音引擎**、**把文案写成“有呼吸感的口播稿”**、以及**做到字级音画同步与广播级混音**。

---

## 1. 为什么传统 TTS 听起来很恶心？（以及如何根治）

机械感主要来自 4 个病根，单靠换引擎只解决一半，**另外一半靠脚本和混音**：
1. **书面语腔调**：写“综上所述，该机制显著提升了系统吞吐量”——神仙配音也像播报员；改成“说白了，这么一改，它吞吐量直接飙了一大截”——瞬间像真人在聊。
2. **平直无气口**：每句话停顿完全一样长、没有轻重缓急。必须在搞笑反转前刻意多停 `350–450ms`，激动吐槽时语速提快 `1.08–1.15x`，金句收尾放慢到 `0.92–0.95x`。
3. **老旧声学模型**：如早期拼接/参数 TTS 或微软古董 SAPI5，缺乏韵律微颤、气音和情绪起伏。
4. **干音裸奔**：完全无背景音铺底、人声忽大忽小、没有转场/点缀音效托底，放大了合成音的违和感。

---

## 2. 真人级语音引擎分级选型矩阵（2026 实测推荐）

内置脚本 `scripts/tts_engine.py` 按以下优先级自动路由（也支持 `--provider` 手动指定）：

### Tier S：商用超拟真情感大模型 API（最自然、最省心、强烈推荐！）

| Provider 参数 | 服务与模型 | 中文/英文表现 | 情绪与控制能力 | 所需环境变量 |
|---|---|---|---|---|
| `minimax` | **MiniMax Speech 2.x** (`speech-02-hd` / `speech-2.5-hd-preview`) | 中文自然度顶级，呼吸感与口语停顿极像真人 UP 主 | 原生支持 `happy/sad/angry/fearful/disgusted/surprised/neutral` 情绪、语速、音高 | `MINIMAX_API_KEY`, `MINIMAX_GROUP_ID` |
| `volcengine` | **火山引擎·豆包大模型语音 TTS** | 中文播客/短视频口播天花板，极度地道自然 | 支持多情感音色、语速/音量/停顿控制 | `VOLC_APPID`, `VOLC_ACCESS_TOKEN` |
| `fish_audio` | **Fish Audio API (Fish Speech S2)** | 中英混读极强，情绪表现力与克隆自然度 SOTA | 支持参考音色 ID、自然语言情感标记（如 `(laughing)` `(sighing)`） | `FISH_API_KEY`（可选 `FISH_REFERENCE_ID`） |
| `elevenlabs` | **ElevenLabs** (`eleven_v3` / `eleven_multilingual_v2`) | 英文天花板，多语种情感细腻 | 支持 `stability`, `similarity_boost`, `style` 精细调节 | `ELEVENLABS_API_KEY`（可选 `ELEVENLABS_VOICE_ID`） |
| `qwen_tts` | **阿里云百炼 CosyVoice / Qwen-TTS** | 中文清晰自然、价格极低、多情感精品音色丰富 | 支持 SSML、情绪指令、多音色 | `DASHSCOPE_API_KEY` |
| `siliconflow` | **硅基流动 SiliconFlow（国内直连，强烈推荐白嫖额度！）** | 托管 **CosyVoice2-0.5B** & **Fish Speech 1.5**，国内直连秒开，注册即送免费额度（1 分钟视频仅几分钱，够做上百条） | 8 个高拟真预设音色（`alex`/`benjamin`/`anna`/`claire` 等）+ 支持上传 5 秒人声克隆 | `SILICONFLOW_API_KEY` |
| `pollinations` | **Pollinations.ai** (`/v1/audio/speech`) | 支持 `openai/tts-1` 等模型（2026 已关闭匿名音频，需在 `enter.pollinations.ai` 免费注册 Pollen Key） | 6 个标准音色 + 语速控制 | `POLLINATIONS_API_KEY` |
| `import_dir` | **外部免费网页导出 / 真人录音无缝导入** | 适合零 API Key 直接在魔搭 **ModelScope（Qwen3-TTS / CosyVoice / IndexTTS-2 免费体验页）** 或手机录好 `S01.mp3`/`S02.wav` 后自动接管字幕对齐与混音 | 100% 保留原始情绪与音质 | `--provider import_dir --import-dir <目录>` |

### Tier A：开源免费本地高拟真大模型（零 API 费，需本地/局域网 GPU 服务）

| Provider 参数 | 开源项目 | 亮点 | 对接方式 |
|---|---|---|---|
| `indextts` | **[IndexTTS-2 (B站开源)](https://github.com/index-tts/index-tts)** | **中文多音字/拼音精准纠错最强**，专为视频配音打造，支持情感参考音频 | `INDEXTTS_API_URL`（本地 Gradio/HTTP 服务） |
| `cosyvoice_local` | **[CosyVoice 3.0 (阿里开源)](https://github.com/FunAudioLLM/CosyVoice)** | 零样本克隆极像、自然语言控制语气（如“用开玩笑的语气说”） | `COSYVOICE_API_URL` |
| `fish_local` | **[Fish Speech S2 本地部署](https://github.com/fishaudio/fish-speech)** | OpenAI/Fish 兼容本地推理，超低延迟高情感 | `FISH_LOCAL_URL` |

### Tier B：零密钥/零 GPU 应急兜底（仅在无 Tier S/A 时使用）

| Provider 参数 | 引擎 | 如何让它“不再那么机械” |
|---|---|---|
| `edge_tuned` | **Microsoft Edge Neural TTS**（精选自然度最高的神经元音色，如中文 `zh-CN-YunxiNeural` 活泼叙事 / `zh-CN-XiaoxiaoNeural` 自然温暖 / `zh-CN-YunjianNeural` 纪录片解说 / `zh-CN-YunyangNeural` 专业新闻，英文 `en-US-AndrewMultilingualNeural` / `en-US-AvaMultilingualNeural`） | `tts_engine.py` **禁止平铺直叙整篇朗读**，而是按 `script.json` 逐句动态调节 `rate`（-8% ~ +16%）与 `pitch`（-4Hz ~ +6Hz），按情绪插入精准静音呼吸间隔，且**强制告知用户**：若追求真正百万粉 UP 主级人声质感，配置任意一个 Tier S 密钥（如 MiniMax / Fish Audio / 豆包 / 百炼，几毛钱一条视频）即可瞬间质变！ |

---

## 3. 口播剧本「去机械味」写作铁律

在 Stage 2 写 `script.json` 的 `narration` 字段时，必须亲自默读一遍并遵守：

1. **短句断气**：每句 8–18 个汉字，超过 22 字必须切分成两句或加逗号换气。
2. **加入自然口语锚词**：适当用“你别说”、“结果呢？”、“离谱的来了”、“重点就在这”、“听起来挺合理对吧？”——让声音自带抑扬顿挫。
3. **标点即导演指令**：
   - 用 `……` 或破折号 `——` 制造悬念微顿；
   - 用 `!` 和 `?` 触发大模型自然的升调与重音；
   - 严禁把一大段没有标点的长句喂给 TTS。
4. **多音字与中英混读预校正**：
   - 遇到易读错的词（如 `重(chóng)新`、`行(háng)业`、`调(diào)用`、`Remotion`），在 `script.json` 的 `pronunciation_hints` 标明读音或替代表达（如给中文 TTS 喂 `Remo-tion` 避免拼字母）。
5. **分段情绪标注（`delivery`）**：
   ```json
   {
     "emotion": "sarcastic",
     "speed_ratio": 1.08,
     "pitch_shift": "+2Hz",
     "pause_before_ms": 120,
     "pause_after_ms": 380
   }
   ```
   搞笑反转句的 `pause_after_ms` 给 `350–450ms`，给观众笑声和表情包留出反应时间！

---

## 4. Audio-First 字幕与时间轴对齐管线

绝对不要先写死“第 1 幕 5 秒，第 2 幕 6 秒”，再把 7.2 秒的配音硬塞进去导致截断或音画错位！

正确顺序（由 `scripts/align_subtitles.py` 自动完成）：
1. **逐句生成音频** → 用 `ffprobe` 或 WAV 头读取每一句的**真实毫秒时长**（`duration_ms`）。
2. **计算精准分镜帧数**：
   `shot_duration_sec = (pause_before_ms + voice_duration_ms + pause_after_ms) / 1000`
   `shot_duration_frames = round(shot_duration_sec * fps)`
   并累加得到每个镜头的 `start_frame`、`end_frame`、`start_sec`、`end_sec` 写入 `timeline.json`。
3. **字/词级时间戳对齐**：
   - **最高精度**：开启 `--force-align`（调用 `whisperx` 或 `faster-whisper` 对已知文本做强制对齐），精准拿到每个词的 `start/end`（误差 < 30ms），不仅能做卡拉OK逐词高亮字幕，还能让**表情包/关键词高亮精确在说到那个字的那一帧弹出！**
   - **无本地 Whisper 时的精准回退**：`align_subtitles.py` 自动按标点切分短句并基于音节权重（中文单字权重 1.0、逗号停顿 1.8、英文音节估算）生成贴合口播节奏的逐行字幕与高亮时间节点。

---

## 5. 专业三轨混音标准（`scripts/mix_audio.py`）

干瘪视频 vs 专业大片，音频混音占 50% 质感：

| 音轨 | 目标响度 / 电平 | 处理规范 |
|---|---|---|
| **轨 1：人声主轨（Voice）** | **-14 LUFS**（互联网视频黄金标准） | 高通滤波去低频嗡嗡声（80Hz）+ 轻压缩稳动态 + 句间自然衔接无爆音（10ms 微淡入淡出）+ 支持 `delivery.audio_lead_ms` 声音先入（J-Cut） |
| **轨 2：背景音乐（BGM）** | 无人声时 **-18 dB**；人声开口时 **自动闪避（Sidechain Ducking）压低至 -24 ~ -28 dB** | **多段 BGM 计划（`audio_design.bgm_plan`）**：按章节切换不同情绪曲目（开场悬疑→原理轻快→结尾温暖），交叉淡化衔接；**`mute_windows` 突然静音窗口**：喜剧社死/高潮反转瞬间 BGM 骤停 0.5–0.8s 只留人声，冲击力翻倍；**绝不选带人声歌词的 BGM 抢戏**；片尾最后 2 秒自然淡出 |
| **轨 3：情绪/转场音效（SFX）** | **-12 ~ -16 dB**（瞬间点缀，不刺耳） | 精准落在 `timeline.json` 毫秒位置；`sfx.pre_lap_ms` 让转场音效比画面提前 0.15s 先入（J-Cut 声画错位，消除硬切感） |
| **母带输出（Master）** | True Peak **≤ -1.0 dBTP**，48 kHz 立体声 WAV → 最终 AAC 192 kbps | 严禁削波失真（Clipping） |

---

## 6. 抖音爆款 BGM 使用边界与「爆款感」合规平替策略

**先说实话**：抖音热歌的授权是**平台内授权**（抖音/剪映站内曲库），只覆盖在抖音 App 生态内发布。把热歌音频下载后烧进自己导出的 MP4，再发 B站 / YouTube / 视频号，就脱离了授权范围——会被版权系统消音、限流、下架甚至索赔（YouTube Content ID 与 B站版权审查都会命中）。所谓"个人随便用"只是平台没逐个追责，不构成"合理使用"。

**按发布平台选择合规路线**：
1. **只发抖音**：用抖音发布页"添加配乐"或剪映站内曲库完成配乐（授权覆盖站内使用）——但该流程在 App/剪映内闭环，代码管线无法替代；本技能产出**无声或含自有授权配乐的成片**，再在抖音端内挂曲发布。
2. **多平台分发 / 商用频道（推荐主路线）**：使用免版权曲库中**"热歌同款氛围"平替曲**——在 `fetch_assets.py --auto-type bgm` 检索时，不搜歌名，而是搜**风格特征词**（如 `funny quirky ukulele`、`suspense tension build up`、`lo-fi chill beat`、`epic cinematic drums`），按 BPM 与情绪曲线匹配热歌同款听感，授权干净可商用。
3. **自有授权音频直用**：凡是你**持有授权**的音频（购买曲库、剪映会员商用曲、品牌方授权音乐），直接放进 `audio_design.bgm_plan` 分段编排，`mix_audio.py` 自动完成换曲/闪避/骤停，无需再进剪辑软件。

**爆款感的核心其实在结构不在歌**：热歌之所以抓耳，是"前 2 秒强节奏钩子 + 副歌情绪拐点与画面反转对位 + 突然抽空"。这三点分别由 BGM 片段 `fade_in=0` 硬进、`climax` 对齐换曲点、`mute_windows` 骤停来实现——用对结构，免版权曲一样炸。
