#!/usr/bin/env node
/* 静态截图 + 溢出检查
   用法：node tools/shot.js <poster.html> <out.png> [t秒]
   - 不给 t：截静态海报（?mode=static）
   - 给 t：截动画第 t 秒的画面（用于抽查）
   会打印超出画布、或内容溢出容器的元素。 */
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [, , inp, out, t] = process.argv;
  if (!inp || !out) { console.error('用法: node tools/shot.js poster.html out.png [t]'); process.exit(1); }
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 2000, height: 2000 } });
  const url = 'file://' + path.resolve(inp) + (t === undefined ? '?mode=static' : '?mode=rec');
  await p.goto(url, { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  const size = await p.evaluate(() => { const r = document.querySelector('.hn').getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; });
  await p.setViewportSize({ width: size.w, height: size.h });
  if (t !== undefined) await p.evaluate(t => HN.seek(t), +t);
  await p.waitForTimeout(300);
  await p.screenshot({ path: out, clip: { x: 0, y: 0, width: size.w, height: size.h } });
  const issues = await p.evaluate(() => {
    const root = document.querySelector('.hn'), R = root.getBoundingClientRect(), out = [];
    root.querySelectorAll('*').forEach(e => {
      if (e.closest('.amb,.cutbox,.vstrip,svg,.shine')) return;
      const r = e.getBoundingClientRect(); if (!r.width || !r.height) return;
      const name = (e.className && e.className.baseVal === undefined ? e.className : e.tagName) + ' "' + (e.textContent || '').trim().slice(0, 12) + '"';
      if (r.right > R.right + 1 || r.bottom > R.bottom + 1 || r.left < R.left - 1) out.push('超出画布: ' + name);
      const cs = getComputedStyle(e);
      if (e.scrollHeight > e.clientHeight + 2 && cs.overflow !== 'visible' && e.clientHeight > 0) out.push('内容溢出: ' + name);
      if (e.scrollWidth > e.clientWidth + 2 && cs.whiteSpace === 'nowrap' && e.children.length === 0 && e.clientWidth > 0 && cs.overflow !== 'visible') out.push('文字被截断: ' + name);
    });
    root.querySelectorAll('.tl,.oneline').forEach(e => {
      const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.3;
      if (e.getBoundingClientRect().height > lh * 1.5) out.push('标题行换行了（应为一行）: "' + e.textContent.trim().slice(0, 16) + '"');
    });
    return [...new Set(out)].slice(0, 30);
  });
  console.log(`已保存 ${out}（${size.w}×${size.h}）`);
  console.log(issues.length ? '⚠ 检查到问题:\n  ' + issues.join('\n  ') : '✓ 没有溢出');
  await b.close();
})();
