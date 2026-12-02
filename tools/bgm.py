#!/usr/bin/env python3
"""
HINA 参数化 BGM + 音效合成器（原创合成，无版权问题）

每期海报都可以生成一首新的：换风格预设、调式、速度、和弦走向或随机种子即可。

用法：
  python3 tools/bgm.py out.wav --dur 30
  python3 tools/bgm.py out.wav --dur 199 --mood tech --key D --seed 4
  python3 tools/bgm.py out.wav --dur 30 --bpm 100 --mode major --prog "I V vi IV"
  python3 tools/bgm.py out.wav --dur 30 --no-sfx          # 只要音乐
  python3 tools/bgm.py out.wav --dur 30 --sfx-only        # 只要音效（配外部音乐用）

风格预设（--mood）：
  ocean  默认，清凉电子：120 BPM，小调，i–VI–III–VII
  bright 明亮轻快：128 BPM，大调，I–V–vi–IV
  tech   硬核电子：126 BPM，小调，i–VII–VI–VII，更重的低音和鼓
  chill  舒缓 lo-fi：90 BPM，大调七和弦感，I–vi–ii–V，鼓更轻
  retro  8-bit 像素风：140 BPM，方波音色（适合游戏主题）

音效默认对准模板的入场时间轴（templates/weekly/hina.css）：
  0.1 色条展开（风声）  0.7/0.85 徽章（啵）  1.1 盖章（闷响）  1.3 标题（上扬风声）
  2.3–2.8 五个图标（上行音阶）  2.9 溪流（流水）  3.6 汇合点（铃）  3.8 海浪（浪声）
  4.3/4.5 左右内容（风声）  5.6–6.05 二维码（上行铃音）  7s 后零星气泡
改了入场时间轴，就用 --cues 传自己的 json：[{"t":0.1,"sfx":"whoosh"},...]
"""
import argparse, json
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
NOTE = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
PRESETS = {
  'ocean':  dict(bpm=120, mode='minor', prog='i VI III VII', wave='saw',    drums=1.0, bass=1.0, cut=1400),
  'bright': dict(bpm=128, mode='major', prog='I V vi IV',    wave='saw',    drums=1.0, bass=0.9, cut=2200),
  'tech':   dict(bpm=126, mode='minor', prog='i VII VI VII', wave='saw',    drums=1.3, bass=1.4, cut=1100),
  'chill':  dict(bpm=90,  mode='major', prog='I vi ii V',    wave='tri',    drums=0.5, bass=0.8, cut=900),
  'retro':  dict(bpm=140, mode='minor', prog='i VI III VII', wave='square', drums=1.0, bass=1.0, cut=4000),
}
ROMAN = {'i':0,'ii':1,'iii':2,'iv':3,'v':4,'vi':5,'vii':6}
SCALE = {'major':[0,2,4,5,7,9,11],'minor':[0,2,3,5,7,8,10]}
DEFAULT_CUES = ([{'t':0.05,'sfx':'whoosh'},{'t':0.7,'sfx':'pop'},{'t':0.85,'sfx':'pop'},{'t':1.1,'sfx':'thud'},
  {'t':1.3,'sfx':'rise'}]+[{'t':2.3+i*0.12,'sfx':'note','n':i} for i in range(5)]+
  [{'t':2.9,'sfx':'trickle'},{'t':3.6,'sfx':'bell'},{'t':3.8,'sfx':'splash'},{'t':4.3,'sfx':'whoosh'},{'t':4.5,'sfx':'whoosh'}]+
  [{'t':5.6+i*0.15,'sfx':'chime','n':i} for i in range(4)])

def main():
    ap = argparse.ArgumentParser(description='HINA BGM 合成')
    ap.add_argument('out'); ap.add_argument('--dur', type=float, required=True)
    ap.add_argument('--mood', default='ocean', choices=PRESETS)
    ap.add_argument('--bpm', type=float); ap.add_argument('--key', default='A')
    ap.add_argument('--mode', choices=['major','minor']); ap.add_argument('--prog')
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--no-sfx', action='store_true'); ap.add_argument('--sfx-only', action='store_true')
    ap.add_argument('--cues'); ap.add_argument('--drums-at', type=float, default=4.0)
    ap.add_argument('--fade', type=float, default=1.2)
    a = ap.parse_args()
    P = dict(PRESETS[a.mood])
    if a.bpm: P['bpm'] = a.bpm
    if a.mode: P['mode'] = a.mode
    if a.prog: P['prog'] = a.prog
    rng = np.random.default_rng(a.seed)
    N = int(SR*a.dur); L = np.zeros(N); R = np.zeros(N)

    def put(sig, t, g=1.0, pan=0.0):
        i = int(t*SR)
        if i >= N or i < 0: return
        j = min(N, i+len(sig)); s = sig[:j-i]*g
        L[i:j] += s*np.sqrt((1-pan)/2)*1.414; R[i:j] += s*np.sqrt((1+pan)/2)*1.414
    def env(n, a_, d, s=0.0, r=0.0, hold=0.0):
        e = np.concatenate([np.linspace(0,1,max(int(a_*SR),1)), np.linspace(1,s,max(int(d*SR),1)),
                            np.full(int(hold*SR), s), np.linspace(s,0,max(int(r*SR),1))])
        return e[:n] if len(e) >= n else np.pad(e,(0,n-len(e)))
    lp = lambda x,fc: sosfilt(butter(2,min(fc,SR/2-100)/(SR/2),'low',output='sos'),x)
    hp = lambda x,fc: sosfilt(butter(2,fc/(SR/2),'high',output='sos'),x)
    bp = lambda x,lo,hi: sosfilt(butter(2,[lo/(SR/2),hi/(SR/2)],'band',output='sos'),x)
    f = lambda m: 440*2**((m-69)/12)
    def osc(kind, fr, n, det=0.0):
        t = np.arange(n)/SR; ph = (t*fr*(1+det)) % 1
        if kind == 'saw': return 2*ph-1
        if kind == 'square': return np.sign(ph-0.5)
        if kind == 'tri': return 2*np.abs(2*ph-1)-1
        return np.sin(2*np.pi*ph)

    # ---------------- 音乐 ----------------
    if not a.sfx_only:
        root = 57 + NOTE[a.key.capitalize() if len(a.key)==1 else a.key[0].upper()+a.key[1:]] - 9  # A3 附近
        sc = SCALE[P['mode']]
        def chord(sym):
            deg = ROMAN[sym.lower().rstrip('7')]
            notes = [root + sc[(deg+k) % 7] + 12*((deg+k)//7) for k in (0,2,4)]
            return deg, notes
        prog = [chord(s) for s in P['prog'].split()]
        beat = 60/P['bpm']; bar = 4*beat; W = P['wave']
        pat = rng.permutation([0,1,2,1,2,0,1,2])  # 每首不同的琶音型
        octs = rng.choice([12,24], size=8, p=[.7,.3])
        for b in range(int(np.ceil(a.dur/bar))):
            deg, ch = prog[b % len(prog)]; t0 = b*bar; n = int((bar+0.6)*SR)
            pad = sum(osc(W if W!='square' else 'tri', f(m+12), n, d) for m in ch for d in (-.004,.004))/6
            pad = lp(pad, P['cut'] if b >= 2 else P['cut']*0.5)*env(n,.5,.3,.8,.6,hold=bar-.8)
            put(pad,t0,.10,-.2); put(pad,t0,.10,.2)
            if t0 >= 2.0 and P['bass'] > 0:
                for k in range(8):
                    n2 = int(.24*SR); bs = osc('sine', f(ch[0]-12), n2)+.25*osc('sine', f(ch[0]), n2)
                    put(np.tanh(1.5*bs)*env(n2,.005,.2), t0+k*beat/2, .16*P['bass'])
            if t0 >= 1.0:
                for k in range(16):
                    tt = t0+k*beat/4
                    if tt < 1.1: continue
                    m = ch[pat[k % 8]] + octs[k % 8]
                    n3 = int(.35*SR); pl = lp(osc(W,f(m),n3)*(.6 if W=='square' else 1)+.3*osc('saw',f(m),n3), 3500)*env(n3,.003,.3)
                    put(pl, tt, .045, -.5 if k % 2 else .5)
        def kick():
            n = int(.35*SR); t = np.arange(n)/SR; ph = 2*np.pi*np.cumsum(45+90*np.exp(-t*30))/SR
            return np.sin(ph)*np.exp(-t*9)
        hat = lambda: hp(rng.standard_normal(int(.06*SR)),7000)*np.exp(-np.arange(int(.06*SR))/SR*70)
        clap = lambda: bp(rng.standard_normal(int(.2*SR)),900,3000)*np.exp(-np.arange(int(.2*SR))/SR*25)
        tt = a.drums_at; k = 0
        while tt < a.dur-.3 and P['drums'] > 0:
            put(kick(), tt, .45*min(P['drums'],1.2)); put(hat(), tt+beat/2, .07*P['drums'], .3)
            if k % 2 == 1: put(clap(), tt, .12*P['drums'], -.1)
            tt += beat; k += 1

    # ---------------- 音效 ----------------
    if not a.no_sfx:
        def whoosh(dur, lo, hi):
            n = int(dur*SR); x = rng.standard_normal(n); out = np.zeros(n); y = 0.0
            al = 1-np.exp(-2*np.pi*np.geomspace(lo,hi,n)/SR)
            for i in range(n): y += al[i]*(x[i]-y); out[i] = y
            out = hp(out, lo*.5)*np.sin(np.linspace(0,np.pi,n))**1.5
            return out/(np.max(np.abs(out))+1e-9)
        def pop(f0=1000,f1=350):
            n = int(.12*SR); t = np.arange(n)/SR; return np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-t*40))/SR)*np.exp(-t*30)
        def bell(fr, dur=1.2):
            n = int(dur*SR); t = np.arange(n)/SR
            return (np.sin(2*np.pi*fr*t)*np.exp(-t*4)+.5*np.sin(2*np.pi*fr*2.76*t)*np.exp(-t*7)+.25*np.sin(2*np.pi*fr*5.4*t)*np.exp(-t*12))/1.75
        def thud():
            n = int(.4*SR); t = np.arange(n)/SR
            return np.sin(2*np.pi*np.cumsum(60+120*np.exp(-t*25))/SR)*np.exp(-t*10)+.4*lp(rng.standard_normal(n),2500)*np.exp(-t*60)
        def splash():
            n = int(1.4*SR); t = np.arange(n)/SR; x = lp(rng.standard_normal(n),1800)*(1-np.exp(-t*20))*np.exp(-t*2.8)
            return x/np.max(np.abs(x))
        def bubble(fr):
            n = int(.09*SR); t = np.arange(n)/SR; return np.sin(2*np.pi*np.cumsum(fr*(1+3*t/.09))/SR)*np.sin(np.pi*t/.09)
        def trickle(dur=1.2):
            n = int(dur*SR); out = np.zeros(n)
            for _ in range(int(dur*14)):
                i = int(rng.uniform(0,dur-.1)*SR); bb = bubble(rng.uniform(500,1300)); out[i:i+len(bb)] += bb*rng.uniform(.3,1)
            return out*np.linspace(.4,1,n)
        tone = lambda m, n=0.5: lp(osc('tri',f(m),int(n*SR)),5000)*env(int(n*SR),.002,n-.05)
        cues = json.load(open(a.cues, encoding='utf-8')) if a.cues else DEFAULT_CUES
        for c in cues:
            t, s, n = c['t'], c['sfx'], c.get('n',0)
            if s == 'whoosh': put(whoosh(.7,300,5000), t, .18, rng.uniform(-.4,.4))
            elif s == 'rise': put(whoosh(.7,200,4000), t, .18)
            elif s == 'pop': put(pop(1000+n*150, 350), t, .22, .5)
            elif s == 'thud': put(thud(), t, .42); put(pop(2400,1600), t+.02, .08)
            elif s == 'note': put(tone([81,84,86,88,91][n % 5]), t, .10, -.6+n*.3)
            elif s == 'trickle': put(trickle(), t, .12)
            elif s == 'bell': put(bell(f(93),1.6), t, .12)
            elif s == 'splash': put(splash(), t, .22)
            elif s == 'chime': put(bell(f([88,91,93,96][n % 4]),.9), t, .07, -.5+n*.33)
        tt = 7.2
        while tt < a.dur-1.0:
            put(bubble(rng.uniform(600,1100)), tt, .05, rng.uniform(-.5,.5)); tt += rng.uniform(.7,1.6)

    st = np.stack([L,R],1)
    fd = int(a.fade*SR); st[-fd:] *= np.linspace(1,0,fd)[:,None]; st[:int(.02*SR)] *= np.linspace(0,1,int(.02*SR))[:,None]
    st = np.tanh(st*1.2)/np.tanh(1.2); st = st/(np.max(np.abs(st))+1e-9)*.89   # 峰值约 -1 dB
    wavfile.write(a.out, SR, (st*32767).astype(np.int16))
    print(f'✓ {a.out}  {a.dur}s  mood={a.mood} bpm={P["bpm"]} key={a.key} {P["mode"]} prog="{P["prog"]}" seed={a.seed}')

if __name__ == '__main__':
    main()
