/**
 * captions.js — 多场景批量渲染的字幕共享助手
 * 读取 ?shot=SXX，把 timeline.json / captions.json 的全局时间换算为本幕局部时间。
 * 场景只需放一个 <div id="subtitle-pill"></div>，在 renderFrame 里调 CVSSubs.update(t)。
 */
(async function () {
  const params = new URLSearchParams(location.search);
  const shotId = params.get('shot') || 'S01';
  try {
    const [tl, caps] = await Promise.all([
      fetch('../timeline.json').then((r) => r.json()),
      fetch('../audio/captions.json').then((r) => r.json()),
    ]);
    const shot = tl.shots.find((s) => s.id === shotId) || tl.shots[0];
    window.CVSShot = shot;

    const off = shot.start_sec;
    const list = (caps.captions || [])
      .filter((c) => c.shot_id === shotId)
      .map((c) => ({
        text: c.text,
        start: c.start - off,
        end: c.end - off,
        words: (c.words || []).map((w) => ({ word: w.word, start: w.start - off, end: w.end - off })),
      }));

    window.CVSSubs = {
      list,
      update(t) {
        const el = document.getElementById('subtitle-pill');
        if (!el) return;
        const c = list.find((x) => t >= x.start && t < x.end);
        if (!c) { el.style.display = 'none'; return; }
        el.style.display = 'block';
        let html = c.text;
        const kws = window.CVS_SUB_KEYWORDS || [];
        for (const kw of kws) {
          if (html.includes(kw)) {
            html = html.replace(kw, `<span style="color:${window.CVS_SUB_HL || '#FFD43B'}">${kw}</span>`);
            break;
          }
        }
        const active = (c.words || []).find((w) => t >= w.start && t < w.end);
        if (active && !html.includes('<span')) {
          html = html.replace(active.word, `<span style="color:${window.CVS_SUB_HL || '#FFD43B'}">${active.word}</span>`);
        }
        el.innerHTML = html;
      },
    };
  } catch (e) {
    if (window.__bootError === null || window.__bootError === undefined) {
      window.__bootError = 'captions.js: ' + String(e);
    }
  }
})();
