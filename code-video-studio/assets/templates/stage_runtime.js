/**
 * stage_runtime.js v2.0 — Code Video Studio 确定性视频动效、多场景转场与反 AI 味主题引擎
 * 严禁使用 Date.now() / Math.random() / CSS transition；一切画面皆为 (t, frame) 的纯函数。
 *
 * 新增 v2.0 能力：
 *  - CVS.transition(el, mode, progress, isExit): 10 种影视级场景转场
 *  - CVS.fx: 7 大开箱即用高阶动画原语（splitReveal / drawStroke / countUp / typewriter / confettiBurst / cameraZoom / boilingJitter）
 *  - CVS.syncGSAP / CVS.syncLottie / CVS.syncMedia: 顶级专业动画库与真实视频帧级同步桥接
 */
(function (global) {
  'use strict';

  const THEMES = {
    'newspaper-editorial': {
      name: '杂志编辑部',
      bg: '#F4EFE6', surface: '#FCF9F2', ink: '#161614', muted: '#5A5751',
      line: '#D8D0C3', accent: '#C93B2B', highlight: '#FFE566',
      borderWidth: 1, hardShadow: false, paperGrain: 0.035, dotGrid: false,
      fontHeading: '"Noto Serif SC", "Songti SC", Georgia, serif',
      fontBody: '"Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
    'comic-scrapbook': {
      name: '爆笑手账贴纸剧场',
      bg: '#FBF7EE', surface: '#FFFFFF', ink: '#1A1A1A', muted: '#524E46',
      line: '#1A1A1A', accent: '#E63946', highlight: '#FFD43B',
      borderWidth: 3, hardShadow: true, paperGrain: 0.02, dotGrid: true,
      fontHeading: '"Noto Sans SC", "Microsoft YaHei", sans-serif',
      fontBody: '"Noto Sans SC", "Microsoft YaHei", sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
    'swiss-data': {
      name: '瑞士网格数据新闻',
      bg: '#FAF9F5', surface: '#FFFFFF', ink: '#111111', muted: '#616161',
      line: '#D8D5CE', accent: '#D62828', highlight: '#DCEBFF',
      borderWidth: 1, hardShadow: false, paperGrain: 0.01, dotGrid: false,
      fontHeading: '"Noto Sans SC", "Helvetica Neue", Arial, sans-serif',
      fontBody: '"Noto Sans SC", "Helvetica Neue", Arial, sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
    'film-warm-noir': {
      name: '暖胶片纪录片',
      bg: '#141311', surface: '#1F1D1A', ink: '#EFEAE0', muted: '#A39C90',
      line: '#33302B', accent: '#C89B54', highlight: '#4A3B22',
      borderWidth: 1, hardShadow: false, paperGrain: 0.05, dotGrid: false,
      fontHeading: '"Noto Serif SC", Georgia, serif',
      fontBody: '"Noto Sans SC", "Microsoft YaHei", sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
    'studio-monochrome': {
      name: '极简工业发布',
      bg: '#F5F5F7', surface: '#FFFFFF', ink: '#1D1D1F', muted: '#6E6E73',
      line: '#E2E2E6', accent: '#FF5500', highlight: '#FFE2D1',
      borderWidth: 1, hardShadow: false, paperGrain: 0.0, dotGrid: false,
      fontHeading: '"Noto Sans SC", -apple-system, sans-serif',
      fontBody: '"Noto Sans SC", -apple-system, sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
    'workbench-dev': {
      name: '极客工作台',
      bg: '#1B1D21', surface: '#23262C', ink: '#E6E4DD', muted: '#8F949E',
      line: '#32363F', accent: '#E09145', highlight: '#3D3122',
      borderWidth: 1, hardShadow: false, paperGrain: 0.015, dotGrid: true,
      fontHeading: '"Noto Sans SC", sans-serif',
      fontBody: '"Noto Sans SC", sans-serif',
      fontMono: '"JetBrains Mono", Consolas, monospace',
    },
  };

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function lerp(a, b, t) {
    return a + (b - a) * clamp(t, 0, 1);
  }

  function progress(t, start, dur) {
    if (dur <= 0) return t >= start ? 1 : 0;
    return clamp((t - start) / dur, 0, 1);
  }

  const ease = {
    outCubic: (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3),
    inCubic: (x) => Math.pow(clamp(x, 0, 1), 3),
    inOutCubic: (x) => {
      const k = clamp(x, 0, 1);
      return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    },
    outQuint: (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 5),
    outExpo: (x) => (x >= 1 ? 1 : x <= 0 ? 0 : 1 - Math.pow(2, -10 * x)),
    outBack: (x, s = 1.70158) => {
      const k = clamp(x, 0, 1) - 1;
      return 1 + (s + 1) * k * k * k + s * k * k;
    },
    outElastic: (x) => {
      const k = clamp(x, 0, 1);
      if (k === 0 || k === 1) return k;
      return Math.pow(2, -10 * k) * Math.sin((k * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1;
    },
  };

  /** 阻尼弹簧物理曲线（闭式解析解，严格确定性） */
  function spring(t, opts = {}) {
    if (t <= 0) return 0;
    const k = opts.stiffness ?? 180;
    const c = opts.damping ?? 18;
    const m = opts.mass ?? 1;
    const w0 = Math.sqrt(k / m);
    const zeta = c / (2 * Math.sqrt(k * m));
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      const env = Math.exp(-zeta * w0 * t);
      return 1 - env * (Math.cos(wd * t) + ((zeta * w0) / wd) * Math.sin(wd * t));
    }
    const env = Math.exp(-w0 * t);
    return 1 - env * (1 + w0 * t);
  }

  /** 可复现种子随机 */
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /** 喜剧/反转镜头微抖动 */
  function screenShake(t, start, duration = 0.22, amplitude = 10) {
    if (t < start || t > start + duration) return { x: 0, y: 0 };
    const p = (t - start) / duration;
    const decay = Math.pow(1 - p, 2);
    return {
      x: Math.sin(p * 42) * amplitude * decay,
      y: Math.cos(p * 37) * amplitude * 0.65 * decay,
    };
  }

  function getTheme(id) {
    const params = new URLSearchParams(location.search);
    const key = id || params.get('theme') || 'newspaper-editorial';
    return THEMES[key] || THEMES['newspaper-editorial'];
  }

  function getQueryNumber(name, fallback) {
    const v = new URLSearchParams(location.search).get(name);
    if (v === null || v === '') return fallback;
    const n = Number(v);
    return Number.isFinite(n) && n > 0 ? n : fallback;
  }

  // ==================== 10 种影视级场景转场引擎 ====================
  /**
   * 对整个场景容器或卡片应用确定性转场效果
   * @param {HTMLElement} el
   * @param {string} mode - wipe-left | wipe-up | circle-iris | zoom-punch | paper-slide | curtain-split | skew-whip | flash-cut | film-dissolve | hard-cut
   * @param {number} p - 0(隐藏) -> 1(完全显示)
   */
  function transition(el, mode, p) {
    const k = clamp(p, 0, 1);
    el.style.clipPath = 'none';
    el.style.filter = 'none';
    if (mode === 'hard-cut') {
      el.style.opacity = k > 0 ? '1' : '0';
      el.style.transform = 'none';
      return;
    }
    if (mode === 'wipe-left') {
      const e = ease.outQuint(k);
      el.style.opacity = '1';
      el.style.clipPath = `inset(0 ${((1 - e) * 100).toFixed(2)}% 0 0)`;
      el.style.transform = `translateX(${((1 - e) * 48).toFixed(1)}px)`;
    } else if (mode === 'wipe-up') {
      const e = ease.outQuint(k);
      el.style.opacity = '1';
      el.style.clipPath = `inset(${((1 - e) * 100).toFixed(2)}% 0 0 0)`;
      el.style.transform = `translateY(${((1 - e) * 44).toFixed(1)}px)`;
    } else if (mode === 'circle-iris') {
      const e = ease.outExpo(k);
      el.style.opacity = '1';
      el.style.clipPath = `circle(${(e * 120).toFixed(2)}% at 50% 50%)`;
      el.style.transform = 'none';
    } else if (mode === 'zoom-punch') {
      const e = ease.outExpo(k);
      el.style.opacity = clamp(k * 2.2, 0, 1).toFixed(3);
      el.style.transform = `scale(${lerp(1.16, 1.0, e).toFixed(4)})`;
    } else if (mode === 'paper-slide') {
      const e = ease.outQuint(k);
      el.style.opacity = clamp(k * 2.4, 0, 1).toFixed(3);
      el.style.transform = `translateX(${((1 - e) * 260).toFixed(1)}px) rotate(${((1 - e) * 4.5).toFixed(2)}deg)`;
    } else if (mode === 'curtain-split') {
      const e = ease.outExpo(k);
      const half = ((1 - e) * 50).toFixed(2);
      el.style.opacity = '1';
      el.style.clipPath = `inset(${half}% 0 ${half}% 0)`;
      el.style.transform = 'none';
    } else if (mode === 'skew-whip') {
      const e = ease.outExpo(k);
      el.style.opacity = clamp(k * 2.5, 0, 1).toFixed(3);
      el.style.transform = `translateX(${((1 - e) * -320).toFixed(1)}px) skewX(${((1 - e) * 16).toFixed(2)}deg)`;
    } else if (mode === 'flash-cut') {
      const e = ease.outCubic(k);
      el.style.opacity = clamp(k * 3, 0, 1).toFixed(3);
      el.style.filter = `brightness(${lerp(2.1, 1.0, e).toFixed(3)})`;
      el.style.transform = `scale(${lerp(1.04, 1.0, e).toFixed(4)})`;
    } else {
      // film-dissolve
      el.style.opacity = ease.inOutCubic(k).toFixed(3);
      el.style.transform = `scale(${lerp(1.02, 1.0, ease.outCubic(k)).toFixed(4)})`;
    }
  }

  // ==================== 7 大开箱即用特效原语 ====================
  const fx = {
    /** 1. 零依赖电影级逐字/逐词弹跳揭示（类似 SplitText） */
    prepareSplit(el) {
      if (el.dataset.cvsSplitDone) return Array.from(el.querySelectorAll('.cvs-char'));
      const text = el.textContent || '';
      el.textContent = '';
      const chars = [];
      for (const ch of Array.from(text)) {
        const sp = document.createElement('span');
        sp.className = 'cvs-char';
        sp.style.display = 'inline-block';
        sp.style.whiteSpace = ch === ' ' ? 'pre' : 'normal';
        sp.textContent = ch;
        el.appendChild(sp);
        chars.push(sp);
      }
      el.dataset.cvsSplitDone = '1';
      return chars;
    },

    splitReveal(el, t, start = 0, opts = {}) {
      const chars = fx.prepareSplit(el);
      const stagger = opts.stagger ?? 0.032;
      const dy = opts.dy ?? 44;
      const rot = opts.rotate ?? -7;
      const stiffness = opts.stiffness ?? 240;
      const damping = opts.damping ?? 15;
      chars.forEach((ch, idx) => {
        const p = spring(t - (start + idx * stagger), { stiffness, damping });
        ch.style.opacity = clamp(p * 1.8, 0, 1).toFixed(3);
        ch.style.transform = `translateY(${((1 - p) * dy).toFixed(1)}px) rotate(${((1 - p) * rot).toFixed(2)}deg)`;
      });
    },

    /** 2. SVG 路径精准逐笔绘制（手绘红圈、箭头、折线图生长） */
    drawStroke(pathEl, p) {
      const len = Number(pathEl.dataset.cvsLen || pathEl.getTotalLength());
      pathEl.dataset.cvsLen = String(len);
      pathEl.style.strokeDasharray = String(len);
      pathEl.style.strokeDashoffset = (len * (1 - clamp(p, 0, 1))).toFixed(2);
    },

    /** 3. 数据新闻级等宽数字滚动 */
    countUp(el, from, to, p, opts = {}) {
      const e = ease.outExpo(clamp(p, 0, 1));
      const val = lerp(from, to, e);
      const dec = opts.decimals ?? 0;
      const prefix = opts.prefix ?? '';
      const suffix = opts.suffix ?? '';
      el.style.fontVariantNumeric = 'tabular-nums';
      el.textContent = `${prefix}${val.toFixed(dec)}${suffix}`;
    },

    /** 4. 真实代码/终端逐字打字机 + 确定性闪烁光标 */
    typewriter(el, fullText, t, start, duration, showCursor = true) {
      const p = progress(t, start, duration);
      const n = Math.floor(Array.from(fullText).length * p);
      const sliced = Array.from(fullText).slice(0, n).join('');
      const blink = showCursor && p > 0 && (p < 1 || Math.floor(t * 2.5) % 2 === 0);
      el.textContent = sliced + (blink ? '▌' : '');
    },

    /** 5. 确定性彩纸/粒子爆发（绘制在指定 Canvas 2D 上） */
    confettiBurst(ctx, t, start, origin = { x: 960, y: 540 }, opts = {}) {
      const dt = t - start;
      const dur = opts.duration ?? 1.6;
      if (dt < 0 || dt > dur) return;
      const count = opts.count ?? 42;
      const colors = opts.colors ?? ['#E63946', '#FFD43B', '#2A9D8F', '#1D4E89', '#1A1A1A'];
      const rand = mulberry32(opts.seed ?? 9901);
      const gravity = opts.gravity ?? 780;
      for (let i = 0; i < count; i++) {
        const ang = rand() * Math.PI * 2;
        const spd = 220 + rand() * 580;
        const vx = Math.cos(ang) * spd;
        const vy = Math.sin(ang) * spd - 260;
        const x = origin.x + vx * dt;
        const y = origin.y + vy * dt + 0.5 * gravity * dt * dt;
        const rot = rand() * 6 + dt * (4 + rand() * 8);
        const w = 10 + rand() * 12;
        const h = 6 + rand() * 8;
        const alpha = clamp(1 - Math.pow(dt / dur, 2), 0, 1);
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.translate(x, y);
        ctx.rotate(rot);
        ctx.fillStyle = colors[i % colors.length];
        ctx.fillRect(-w / 2, -h / 2, w, h);
        ctx.restore();
      }
    },

    /** 6. 电影级多关键帧镜头推拉聚焦（Zoom-to-Detail） */
    cameraZoom(el, t, keyframes) {
      // keyframes: [{ t: 0, x: 0, y: 0, scale: 1 }, { t: 2.5, x: -240, y: -120, scale: 1.45 }]
      if (!keyframes || keyframes.length === 0) return;
      let a = keyframes[0], b = keyframes[keyframes.length - 1];
      for (let i = 0; i < keyframes.length - 1; i++) {
        if (t >= keyframes[i].t && t <= keyframes[i + 1].t) {
          a = keyframes[i];
          b = keyframes[i + 1];
          break;
        }
      }
      if (t <= keyframes[0].t) b = a;
      if (t >= keyframes[keyframes.length - 1].t) a = b;
      const p = a.t === b.t ? 1 : ease.inOutCubic(progress(t, a.t, b.t - a.t));
      const x = lerp(a.x ?? 0, b.x ?? 0, p);
      const y = lerp(a.y ?? 0, b.y ?? 0, p);
      const s = lerp(a.scale ?? 1, b.scale ?? 1, p);
      el.style.transformOrigin = 'center center';
      el.style.transform = `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) scale(${s.toFixed(4)})`;
    },

    /** 7. 手绘定格 6fps 沸腾微颤（消除静态矢量僵硬感） */
    boilingJitter(frame, fps = 30, boilFps = 6, amp = 1.6) {
      const step = Math.floor(frame / Math.max(1, Math.round(fps / boilFps)));
      const rand = mulberry32(4242 + step * 97);
      return {
        x: (rand() - 0.5) * 2 * amp,
        y: (rand() - 0.5) * 2 * amp,
        rot: (rand() - 0.5) * 1.1,
        seed: 100 + step,
      };
    },
  };

  // ==================== 真实媒体与专业动画库帧级同步桥接 ====================
  async function preloadMedia() {
    await document.fonts.ready;
    const imgs = Array.from(document.querySelectorAll('img'));
    await Promise.all(
      imgs.map((img) => {
        if (img.complete && img.naturalWidth > 0) {
          return img.decode ? img.decode().catch(() => {}) : Promise.resolve();
        }
        return new Promise((resolve, reject) => {
          img.addEventListener('load', () => resolve(), { once: true });
          img.addEventListener('error', () => reject(new Error(`图片加载失败: ${img.src}`)), { once: true });
        });
      })
    );

    const videos = Array.from(document.querySelectorAll('video'));
    await Promise.all(
      videos.map((v) => {
        v.muted = true;
        v.playsInline = true;
        v.preload = 'auto';
        v.pause();
        if (v.readyState >= 2) return Promise.resolve();
        return new Promise((resolve, reject) => {
          v.addEventListener('loadeddata', () => resolve(), { once: true });
          v.addEventListener('error', () => reject(new Error(`视频加载失败: ${v.currentSrc || v.src}`)), { once: true });
          v.load();
        });
      })
    );
  }

  async function syncMedia(t) {
    const videos = Array.from(document.querySelectorAll('video[data-sync-media]'));
    await Promise.all(
      videos.map((v) => {
        const dur = Number.isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
        if (dur <= 0) return Promise.resolve();
        const start = Number(v.dataset.start || 0);
        const offset = Number(v.dataset.offset || 0);
        const rate = Number(v.dataset.rate || 1);
        const loop = v.dataset.loop !== 'false';
        let target = offset + Math.max(0, t - start) * rate;
        if (loop) target = target % Math.max(0.05, dur - 0.04);
        else target = clamp(target, 0, Math.max(0, dur - 0.04));

        if (Math.abs(v.currentTime - target) < 0.008) return Promise.resolve();
        return new Promise((resolve) => {
          const timer = setTimeout(resolve, 400);
          v.addEventListener('seeked', () => { clearTimeout(timer); resolve(); }, { once: true });
          v.currentTime = target;
        });
      })
    );
  }

  function syncGSAP(tl, t) {
    if (tl && typeof tl.time === 'function') {
      tl.pause();
      tl.time(Math.max(0, t), false);
    }
  }

  function syncLottie(anim, t, startSec = 0, loop = true) {
    if (!anim || typeof anim.goToAndStop !== 'function') return;
    const totalFrames = anim.totalFrames || 1;
    const fr = anim.frameRate || 30;
    let f = Math.max(0, (t - startSec) * fr);
    f = loop ? (f % totalFrames) : clamp(f, 0, totalFrames - 1);
    anim.goToAndStop(f, true);
  }

  global.CVS = {
    VERSION: '2.0',
    THEMES,
    getTheme,
    getQueryNumber,
    preloadMedia,
    syncMedia,
    syncGSAP,
    syncLottie,
    transition,
    fx,
    clamp,
    lerp,
    progress,
    ease,
    spring,
    mulberry32,
    screenShake,
  };
})(window);
