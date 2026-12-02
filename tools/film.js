#!/usr/bin/env node
/* 逐帧录制动画片段 → MP4（无声）
   用法：node tools/film.js <poster.html> <out.mp4> <起始秒> <结束秒> [fps=30]
   原理：页面以 ?mode=rec 打开，每帧调用 HN.seek(t)，把所有 CSS 动画定格到第 t 秒再截图，
   所以不会掉帧，结果可重复。0–7 秒是入场，7 秒之后是 48 秒循环。 */
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
(async () => {
  const [, , inp, out, t0s, t1s, fpss] = process.argv;
  if (!t1s) { console.error('用法: node tools/film.js poster.html out.mp4 起始秒 结束秒 [fps]'); process.exit(1); }
  const fps = +(fpss || 30), t0 = +t0s, t1 = +t1s, N = Math.round((t1 - t0) * fps);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 2000, height: 2000 } });
  await p.goto('file://' + path.resolve(inp) + '?mode=rec', { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  const s = await p.evaluate(() => { const r = document.querySelector('.hn').getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; });
  await p.setViewportSize({ width: s.w, height: s.h });
  const tmp = out.replace(/\.mp4$/, '') + '.part.mp4';
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', String(fps), tmp], { stdio: ['pipe', 'ignore', 'inherit'] });
  for (let i = 0; i < N; i++) {
    await p.evaluate(t => HN.seek(t), t0 + i / fps);
    const buf = await p.screenshot({ type: 'jpeg', quality: 92, clip: { x: 0, y: 0, width: s.w, height: s.h } });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % (fps * 5) === 0) process.stdout.write(`\r${out}: ${(i / fps).toFixed(0)}/${(t1 - t0)}s`);
  }
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  await b.close();
  if (code !== 0) { console.error('\nffmpeg 失败'); process.exit(1); }
  fs.renameSync(tmp, out); console.log(`\n✓ ${out}`);
})();
