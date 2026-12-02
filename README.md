# HINA Poster Kit · 海纳百川海报工坊

智慧网络算法协会「海纳百川 HINA WEEKLY TALK」系列讲座的**海报、动画、BGM 素材与模板库**。

给 AI 用：把 `SKILL.md` 装成 Claude 的 skill（或直接让 AI 读它），说“帮我做海纳百川第 N 期的海报”。
给人用：照 `docs/05-技术流程.md` 的命令走，改模板里 `✏` 标记的地方就能出片。

![EP04 横版](docs/preview-h.png)

## 一份文件，三种用途
模板是一个 HTML：浏览器打开就**播放动画**，加 `?mode=static` 是**静态海报**，用 `tools/make_video.sh` 录下来就是**视频**。改一次文字，三样同步。

## 目录

```
SKILL.md              给 AI 的使用说明（规则 + 步骤）
docs/                 01 风格规范 · 02 内容规则 · 03 动画规范 · 04 BGM 规范 · 05 技术流程
templates/weekly/     周讲模板：poster-h.html（1920×1080）、poster-v.html（1080×1920）、hina.css、hina.js
assets/
  logos/              校徽、协会会标、数字技能先锋工坊标志（原图 / 圆形 / 去背景）
  qrcodes/            最终方案：signup 报名、website 协会官网、qq-group QQ 群、channels 视频号；archive/ 旧码
  fonts/              思源黑体、思源宋体、Unbounded、JetBrains Mono（均 OFL）、Zpix 像素字
  palettes/           色板 json、说明、预览图
  components/         汇流图、五个领域图标、骰子编号、联名 × 的 SVG
tools/
  shot.js             静态截图 + 溢出 / 截断 / 换行检查
  film.js             逐帧录制动画片段
  make_video.sh       一键出片：入场 + 48 秒循环 × N，配乐
  bgm.py              参数化 BGM + 音效合成（5 种风格，可换调和种子）
  subset_fonts.py     字体子集（发画布 / 网页用）
examples/             EP01、EP02、EP04、AI 分享会的源文件和成品图
reference/            风格参考图、活动方案
```

## 快速开始

```bash
pip install numpy scipy fonttools
npm i playwright && npx playwright install chromium   # 另需 ffmpeg

mkdir -p episodes/ep05 && cp templates/weekly/* episodes/ep05/
# 编辑 episodes/ep05/poster-h.html / poster-v.html 里 ✏ 的内容
node tools/shot.js episodes/ep05/poster-h.html out/h.png
tools/make_video.sh episodes/ep05/poster-h.html out/横屏循环.mp4 --mood tech --seed 5
tools/make_video.sh episodes/ep05/poster-v.html out/竖屏.mp4 --length 30 --mood tech --seed 5
```

## 待补
- **得意黑**（Smiley Sans，OFL）：从 https://github.com/atelier-anchor/smiley-sans/releases 下载 `SmileySans-Oblique.ttf` 放进 `assets/fonts/`，模板自动启用。

## 授权
详见 [LICENSE](LICENSE)：
- **代码、模板、文档**：MIT，随便用、随便改，保留版权声明即可。
- **字体**：沿用各自许可证（思源黑体 / 宋体、Unbounded、JetBrains Mono 为 SIL OFL 1.1；Zpix 对外商用前请查其授权）。
- **校徽、会标、二维码、成品海报**：不开源，归各自单位所有，仅用于协会活动宣传。
- **BGM**：`tools/bgm.py` 现场合成，原创；外部音乐请使用有授权的曲目。
