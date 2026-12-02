#!/usr/bin/env python3
"""
字体子集：只保留海报里用到的字，把几十 MB 的中文字体压到一两百 KB。
发到 Claude 画布、网页或别人电脑上时用（本地预览和出片不需要）。

用法：python3 tools/subset_fonts.py <poster.html> [更多 html ...] --out <目录>
输出：<目录>/NotoSansSC.woff 等，与 assets/fonts 里的字体一一对应。
"""
import argparse, html, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'assets', 'fonts')

ap = argparse.ArgumentParser(); ap.add_argument('html', nargs='+'); ap.add_argument('--out', required=True)
a = ap.parse_args()
txt = ''
for p in a.html:
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', '', s, flags=re.S)
    txt += html.unescape(re.sub(r'<[^>]+>', ' ', s))
txt += '0123456789:：–-—·，。、！？（）×▶' + ''.join(chr(c) for c in range(0x20, 0x7f))
os.makedirs(a.out, exist_ok=True)
chars = os.path.join(a.out, 'chars.txt'); open(chars, 'w', encoding='utf-8').write(''.join(sorted(set(txt))))
for f in sorted(os.listdir(FONTS)):
    if not f.lower().endswith(('.ttf', '.otf')): continue
    dst = os.path.join(a.out, os.path.splitext(f)[0] + '.woff')
    subprocess.run([sys.executable, '-m', 'fontTools.subset', os.path.join(FONTS, f), f'--text-file={chars}',
                    '--flavor=woff', '--layout-features=*', f'--output-file={dst}'], check=True)
    print(f'✓ {dst}  {os.path.getsize(dst)//1024} KB')
