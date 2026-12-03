# -*- coding: utf-8 -*-
"""
スライドとA4まとめを作るためのスクリプト（ふだんは触らなくてよい）。

python/michio_settings.py のモデルから全章の数字とグラフ(SVG)を計算し、
slides_template.html / summary_template.html の {{名前}} を置きかえて
../slides.html と ../summary_a4.html を書き出す。
こうすることで、スライド・A4・Pythonスクリプトの数字が必ず同じになる。
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "python"))
from michio_settings import (  # noqa: E402
    LTV, 一回の利益, 客単価, 固定費, 生活費, 蓄え, 生涯来店回数, 常連の利益,
    平均利益, 新規客数, 資金が尽きる確率, 月の利益をたくさん作る, 安全ライン,
    広告のぶれ, 常連のぶれ, 変動費率,
)
from scipy.stats import norm  # noqa: E402

# ------------------------------------------------------------------ 数字
T = {}  # テンプレートに入れる文字列
NUM = {}  # 検算用の生の数字


def man(v, d=0):
    """円 → 「35」「35.3」のような万円表記（単位はテンプレート側で書く）"""
    s = f"{v/10_000:,.{d}f}"
    return s


def pct(p, d=1):
    return f"{p*100:.{d}f}"


def yen(v):
    return f"{v:,.0f}"


def 赤字確率(x):
    常連 = 常連の利益
    sd = np.sqrt((常連 * 常連のぶれ) ** 2 + (新規客数(x) * LTV * 広告のぶれ) ** 2)
    return float(norm.cdf(-平均利益(x) / sd))


T["LTV"] = yen(LTV)
T["GP"] = yen(一回の利益)
T["PRICE"] = yen(客単価)
T["VISITS"] = str(生涯来店回数)
T["FIX"] = man(固定費)
T["LIVE"] = man(生活費)
T["SAVE"] = man(蓄え)
T["BASE"] = man(常連の利益)
T["TAISEI"] = f"{蓄え/(固定費+生活費):.1f}"
T["VAR"] = f"{変動費率*100:.0f}"
T["ADNOISE"] = f"{広告のぶれ*100:.0f}"

xs_all = np.arange(0, 12_001, 100)
P_all = 平均利益(xs_all)
peak_x = int(xs_all[P_all.argmax()])
T["PEAKX"] = yen(peak_x)
T["PEAKP"] = man(P_all.max())
T["PEAKPd"] = man(P_all.max(), 1)
T["GRIDN"] = str(len(xs_all))
NUM["peak_x"] = peak_x

for x in [0, 1000, 2000, 3000, 4000, 4700, 5000, 6000, 8000, 12000]:
    n = float(新規客数(x)); p = float(平均利益(x))
    T[f"N{x}"] = f"{n:.0f}"
    T[f"B{x}"] = man(n * x, 1)
    T[f"P{x}"] = man(p)
    T[f"P{x}d"] = man(p, 1)
    T[f"RED{x}"] = pct(赤字確率(x))
    r = 資金が尽きる確率(x)
    T[f"RUIN{x}"] = pct(r)
    T[f"RUIND5_{x}"] = pct(資金が尽きる確率(x, 先取り額=50_000))
    T[f"RUIN300_{x}"] = pct(資金が尽きる確率(x, 蓄え=3_000_000))
    NUM[x] = dict(N=n, P=p, red=赤字確率(x), ruin=r)

# CPO の計算例（第1章）：x=3000 の月
T["CPO_EX_BUDGET"] = man(新規客数(3000) * 3000, 1)
T["CPO_EX_N"] = T["N3000"]
T["CPO_EX"] = yen(round(float(新規客数(3000) * 3000) / round(float(新規客数(3000))), -2))

# 追加の1人の値段（第4・5章）
for a in range(1000, 8000, 1000):
    b = a + 1000
    dn = float(新規客数(b) - 新規客数(a))
    db = float(新規客数(b) * b - 新規客数(a) * a)
    T[f"DN{a}"] = f"{dn:.1f}"
    T[f"MC{a}"] = yen(round(db / dn, -2))
    NUM[f"mc{a}"] = db / dn
T["RATIO2to4"] = f"{float(新規客数(4000)/新規客数(2000)):.1f}"

# 第6章
T["RED_RATIO"] = f"{赤字確率(5000)/赤字確率(3000):.1f}"
T["P_UP"] = f"{(float(平均利益(5000))/float(平均利益(3000))-1)*100:.0f}"

# 第7章：蓄えが減る月の割合と深さ
rng = np.random.default_rng(1)
for x in [3000, 5000]:
    m = 月の利益をたくさん作る(x, 12, 50_000, rng) - 生活費
    neg = m < 0
    T[f"NEG{x}"] = f"{neg.mean()*100:.0f}"
    T[f"DEPTH{x}"] = man(-m[neg].mean())
    NUM[f"neg{x}"] = float(neg.mean()); NUM[f"depth{x}"] = float(-m[neg].mean())
T["RUIN_RATIO"] = f"{資金が尽きる確率(5000)/資金が尽きる確率(3000):.0f}"


# 安全圏（スクリプトと同じく100円刻み・2万回）
def 安全圏(S, D=0):
    xs = np.arange(0, 8_001, 100)
    ps = np.array([資金が尽きる確率(x, 蓄え=S, 先取り額=D, 回数=20_000) for x in xs])
    ok = xs[ps <= 安全ライン]
    return (int(ok.min()), int(ok.max())) if len(ok) else None, float(ps.min()), xs, ps


SAFE = {}
for S in [1_000_000, 1_500_000, 2_000_000, 3_000_000]:
    rngx, pmin, xs_s, ps_s = 安全圏(S)
    SAFE[S] = dict(range=rngx, pmin=pmin, xs=xs_s, ps=ps_s)
    key = f"SAFE{S//10_000}"
    T[key] = f"{yen(rngx[0])}〜{yen(rngx[1])}円" if rngx else "なし"
    if rngx:
        T[key + "_HI"] = yen(rngx[1])
T["SAFE100_MIN"] = f"{SAFE[1_000_000]['pmin']*100:.0f}"
sd5 = 安全圏(1_500_000, 50_000)[0]
T["SAFED5_HI"] = yen(sd5[1])
NUM["safe"] = {S: v["range"] for S, v in SAFE.items()}
NUM["safe150_hi"] = SAFE[1_500_000]["range"][1]

# 半年プラン：x=3000で6か月、余りは全部蓄えへ → その後頂上
_, 推移 = 資金が尽きる確率(3000, 先取り額=1e12, 月数=6, 蓄えの推移を返す=True)
S6 = float(np.median(推移[-1]))
T["PLAN_S6"] = man(S6)
T["PLAN_RUIN"] = pct(資金が尽きる確率(5000, 蓄え=S6))
NUM["plan_S6"] = S6

# 第9章
CH9 = [
    ("何もしない", 資金が尽きる確率(5000)),
    ("① 毎月5万円を先に取り分ける", 資金が尽きる確率(5000, 先取り額=50_000)),
    ("② 固定費を月3万円減らす", 資金が尽きる確率(5000, 固定費=570_000)),
    ("③ 客単価を60円上げる", 資金が尽きる確率(5000, 客単価=1260)),
    ("④ 外にダム（融資枠100万円）", 資金が尽きる確率(5000, 蓄え=2_500_000)),
]
for i, (_, p) in enumerate(CH9):
    T[f"M{i}"] = pct(p)
T["NEAGE_P"] = man(平均利益(5000, 客単価=1260))

# 第12章：頂上と安全圏の端
hi = NUM["safe150_hi"]
T["END_X"] = yen(hi)
T["END_P"] = man(平均利益(hi), 1)
T["END_RUIN"] = pct(資金が尽きる確率(hi))
T["END_SHARE"] = f"{float(平均利益(hi)/P_all.max())*100:.1f}"

# ------------------------------------------------------------------ SVG
C1, C2, C3, CRIT, MUTED = "var(--s1)", "var(--s2)", "var(--s3)", "var(--crit)", "var(--muted)"


class Plot:
    """とても小さなSVGの折れ線・棒グラフ用ヘルパー"""

    def __init__(self, w, h, x0, x1, y0, y1, ml=90, mr=30, mt=30, mb=70):
        self.w, self.h = w, h
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.ml, self.mr, self.mt, self.mb = ml, mr, mt, mb
        self.out = []

    def X(self, x):
        return self.ml + (x - self.x0) / (self.x1 - self.x0) * (self.w - self.ml - self.mr)

    def Y(self, y):
        return self.h - self.mb - (y - self.y0) / (self.y1 - self.y0) * (self.h - self.mt - self.mb)

    def axes(self, xticks, yticks, xfmt, yfmt, xlabel, ylabel):
        o = self.out
        for t in yticks:
            o.append(f'<line x1="{self.ml}" x2="{self.w-self.mr}" y1="{self.Y(t):.1f}" y2="{self.Y(t):.1f}" class="grid"/>')
            o.append(f'<text x="{self.ml-10}" y="{self.Y(t)+7:.1f}" text-anchor="end" class="tick">{yfmt(t)}</text>')
        for t in xticks:
            o.append(f'<text x="{self.X(t):.1f}" y="{self.h-self.mb+30}" text-anchor="middle" class="tick">{xfmt(t)}</text>')
        o.append(f'<line x1="{self.ml}" x2="{self.w-self.mr}" y1="{self.Y(self.y0):.1f}" y2="{self.Y(self.y0):.1f}" class="axis"/>')
        o.append(f'<text x="{(self.ml+self.w-self.mr)/2:.0f}" y="{self.h-8}" text-anchor="middle" class="lab">{xlabel}</text>')
        o.append(f'<text x="4" y="{self.mt-26}" text-anchor="start" class="lab">{ylabel}</text>' if ylabel else "")

    def line(self, xs, ys, color, width=3, dash=None):
        d = " ".join(f"{'M' if i == 0 else 'L'}{self.X(x):.1f},{self.Y(y):.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{da}/>')

    def dot(self, x, y, color, r=8, title=None):
        t = f"<title>{title}</title>" if title else ""
        self.out.append(f'<circle cx="{self.X(x):.1f}" cy="{self.Y(y):.1f}" r="{r}" fill="{color}" stroke="var(--bg)" stroke-width="2">{t}</circle>')

    def text(self, x, y, s, anchor="middle", cls="ann", dx=0, dy=0):
        self.out.append(f'<text x="{self.X(x)+dx:.1f}" y="{self.Y(y)+dy:.1f}" text-anchor="{anchor}" class="{cls}">{s}</text>')

    def svg(self, label):
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{label}" class="chart">'
                + "".join(self.out) + "</svg>")


def k(v):
    return f"{v/10_000:.0f}"


def svg_mountain(mode):
    xs = np.arange(0, 12_001, 100)
    ys = 平均利益(xs) / 10_000
    p = Plot(1100, 470, 0, 12_000, 0, 45, mt=60)
    p.axes(range(0, 12_001, 2000), range(0, 46, 10), lambda t: f"{t:,}", lambda t: f"{t}",
           "お客さん1人を呼ぶのにかける広告費（円）", "月の平均利益（万円）")
    p.line(xs, ys, C1)
    if mode == "basic":
        for x in [0, 3000, 5000, 12000]:
            y = float(平均利益(x)) / 10_000
            p.dot(x, y, C1, title=f"{x:,}円 → {y:.1f}万円")
            lbl = "頂上" if x == 5000 else ""
            p.text(x, y, f"{lbl} {x:,}円：{y:.0f}万円" if x else f"0円：{y:.1f}万円",
                   anchor="start" if x == 0 else ("end" if x == 12000 else "middle"), dy=-18, dx=8 if x == 0 else 0)
    if mode == "tangent":
        for x0, lab in [(2000, "登り坂：進めば上がる"), (5000, "頂上：平ら（傾きゼロ）"), (8000, "下り坂：進むと下がる")]:
            h = 1
            sl = (float(平均利益(x0 + h)) - float(平均利益(x0 - h))) / (2 * h) / 10_000
            y0 = float(平均利益(x0)) / 10_000
            seg = np.array([x0 - 1300, x0 + 1300])
            p.line(seg, y0 + sl * (seg - x0), CRIT, 3, "8 6")
            p.dot(x0, y0, CRIT)
            if x0 == 5000:
                p.text(x0, y0, lab, dy=-22)
            else:
                p.text(x0, y0, lab, anchor="start" if x0 == 2000 else "end", dx=24 if x0 == 2000 else -24, dy=44)
    if mode == "grid":
        for x in range(0, 12_001, 500):
            y = float(平均利益(x)) / 10_000
            p.dot(x, y, CRIT if x == 5000 else C1, r=9 if x == 5000 else 6, title=f"{x:,}円 → {y:.1f}万円")
        p.text(5000, float(平均利益(5000)) / 10_000, "一番高い点 5,000円", dy=-22)
    if mode == "marks":
        for x in [3000, 4000, 5000]:
            y = float(平均利益(x)) / 10_000
            p.dot(x, y, C1, title=f"{x:,}円 → {y:.1f}万円")
            p.text(x, y, f"{x:,}円：{y:.0f}万円", dy=-20 if x != 4000 else 40)
    return p.svg("利益の山のグラフ")


def svg_tug():
    xs = np.arange(0, 12_001, 100)
    a = Plot(540, 400, 0, 12_000, 0, 120, ml=70, mr=45, mt=60)
    a.axes(range(0, 12_001, 4000), range(0, 121, 40), lambda t: f"{t:,}", lambda t: f"{t}", "1人あたり広告費（円）", "新規客（人／月）")
    a.line(xs, 新規客数(xs), C1)
    a.text(8000, float(新規客数(8000)), "客の数 ↑", dy=-20)
    b = Plot(540, 400, 0, 12_000, 0, 12_000, ml=90, mr=45, mt=60)
    b.axes(range(0, 12_001, 4000), range(0, 12_001, 4000), lambda t: f"{t:,}", lambda t: f"{t:,}", "1人あたり広告費（円）", "1人あたりの儲け（円）")
    b.line(xs, LTV - xs, C2)
    b.text(3500, LTV - 3500, "1人あたりの儲け ↓", anchor="start", dx=10, dy=-10)
    return f'<div class="two">{a.svg("客の数のグラフ")}{b.svg("1人あたりの儲けのグラフ")}</div>'


def svg_innovator():
    w, h = 1100, 400
    xs = np.linspace(-3.2, 3.2, 400)
    X = lambda z: 60 + (z + 3.2) / 6.4 * (w - 120)
    Y = lambda d: h - 80 - d / 0.42 * (h - 140)
    cuts = [-3.2, -2, -1, 0, 1, 3.2]
    names = [("新しもの好き", "2.5%"), ("早めに乗る人", "13.5%"), ("前のほうの多数派", "34%"),
             ("後ろのほうの多数派", "34%"), ("最後まで慎重な人", "16%")]
    shades = ["var(--q1)", "var(--q2)", "var(--q3)", "var(--q4)", "var(--q5)"]
    o = []
    for i in range(5):
        zz = xs[(xs >= cuts[i]) & (xs <= cuts[i + 1])]
        d = f"M{X(zz[0]):.1f},{Y(0):.1f} " + " ".join(f"L{X(z):.1f},{Y(norm.pdf(z)):.1f}" for z in zz) + f" L{X(zz[-1]):.1f},{Y(0):.1f} Z"
        o.append(f'<path d="{d}" fill="{shades[i]}" stroke="var(--bg)" stroke-width="3"><title>{names[i][0]} {names[i][1]}</title></path>')
        cx = X([-2.55, -1.5, -0.5, 0.5, 2.0][i])
        o.append(f'<text x="{cx:.0f}" y="{h-50 if i % 2 == 0 else h-16}" text-anchor="middle" class="tick">{names[i][0]} {names[i][1]}</text>')
    o.append(f'<text x="{X(-3.1):.0f}" y="40" class="ann" text-anchor="start">← 先に来る（呼ぶのが安い）</text>')
    o.append(f'<text x="{X(3.1):.0f}" y="40" class="ann" text-anchor="end">後から来る（呼ぶのが高い）→</text>')
    return f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="5つの層の図">{"".join(o)}</svg>'


def svg_hist():
    rng = np.random.default_rng(3)
    out = []
    bins = np.arange(-40, 121, 8)
    for x in [3000, 5000]:
        m = 月の利益をたくさん作る(x, 1, 1000, rng)[:, 0] / 10_000
        cnt, _ = np.histogram(np.clip(m, -39.9, 119.9), bins)
        p = Plot(540, 400, -40, 120, 0, 260, ml=70, mr=20, mb=70, mt=60)
        p.axes(range(-40, 121, 40), range(0, 261, 100), lambda t: f"{t}", lambda t: f"{t}", "その月の利益（万円）", "月の数")
        bw = p.X(bins[1]) - p.X(bins[0])
        for c, b0 in zip(cnt, bins[:-1]):
            if c == 0:
                continue
            col = CRIT if b0 < 0 else C1
            p.out.append(f'<rect x="{p.X(b0)+1:.1f}" y="{p.Y(c):.1f}" width="{bw-2:.1f}" height="{p.Y(0)-p.Y(c):.1f}" rx="3" fill="{col}"><title>{b0}〜{b0+8}万円：{c}か月</title></rect>')
        p.out.append(f'<line x1="{p.X(0):.1f}" x2="{p.X(0):.1f}" y1="{p.mt}" y2="{p.Y(0):.1f}" stroke="{CRIT}" stroke-width="2" stroke-dasharray="6 5"/>')
        p.out.append(f'<text x="{p.X(0)-8:.1f}" y="{p.mt+20}" text-anchor="end" class="ann crit">赤字</text>')
        p.out.append(f'<text x="{p.w-p.mr}" y="{p.mt+20}" text-anchor="end" class="ann">広告 {x:,}円の1,000か月</text>')
        out.append(p.svg(f"広告{x}円の月の利益の分布"))
    return f'<div class="two">{"".join(out)}</div>'


def svg_ruin():
    v = SAFE[1_500_000]
    p = Plot(1100, 440, 0, 8000, 0, 100, mt=60)
    lo, hi = v["range"]
    p.out.append(f'<rect x="{p.X(lo):.1f}" y="{p.mt}" width="{p.X(hi)-p.X(lo):.1f}" height="{p.Y(0)-p.mt:.1f}" fill="var(--safe)"/>')
    p.axes(range(0, 8001, 1000), range(0, 101, 25), lambda t: f"{t:,}", lambda t: f"{t}", "お客さん1人を呼ぶのにかける広告費（円）", "1年以内に資金が尽きる確率（%）")
    p.line(v["xs"], v["ps"] * 100, C2)
    p.line([0, 8000], [5, 5], CRIT, 2, "8 6")
    p.text(8000, 5, "5%の線", anchor="end", dy=-10, cls="ann crit")
    p.text((lo + hi) / 2, 60, f"安全圏 {lo:,}〜{hi:,}円")
    p.text(60, 50, "少なすぎ：", anchor="start", cls="tick")
    p.text(60, 41, "生活費に", anchor="start", cls="tick")
    p.text(60, 32, "届かない", anchor="start", cls="tick")
    p.text(5900, 75, "多すぎ：外れ月が深い", cls="tick")
    p.dot(5000, float(資金が尽きる確率(5000)) * 100, CRIT, title="頂上5,000円")
    p.text(5000, float(資金が尽きる確率(5000)) * 100, f"頂上 {資金が尽きる確率(5000)*100:.1f}%", dy=-18)
    return p.svg("資金が尽きる確率のグラフ")


def svg_band():
    w, h = 1100, 400
    ml, mr = 160, 200
    X = lambda x: ml + x / 8000 * (w - ml - mr)
    o = []
    rows = [1_000_000, 1_500_000, 2_000_000, 3_000_000]
    for i, S in enumerate(rows):
        y = 56 + i * 75
        o.append(f'<text x="{ml-16}" y="{y+33}" text-anchor="end" class="tick">蓄え{S//10_000}万円</text>')
        r = SAFE[S]["range"]
        if r:
            o.append(f'<rect x="{X(r[0]):.1f}" y="{y}" width="{X(r[1])-X(r[0]):.1f}" height="48" rx="4" fill="{C3 if S > 1_500_000 else C1}"><title>{r[0]:,}〜{r[1]:,}円</title></rect>')
            o.append(f'<text x="{X(8000)+16:.1f}" y="{y+33}" class="tick">{r[0]:,}〜{r[1]:,}円</text>')
        else:
            o.append(f'<text x="{X(0)+10:.1f}" y="{y+33}" class="tick">安全圏なし（一番ましな所でも{SAFE[S]["pmin"]*100:.0f}%）</text>')
    o.append(f'<line x1="{X(5000):.1f}" x2="{X(5000):.1f}" y1="40" y2="{56+4*75-20}" stroke="{CRIT}" stroke-width="2" stroke-dasharray="8 6"/>')
    o.append(f'<text x="{X(5000):.1f}" y="28" text-anchor="middle" class="ann crit">利益の頂上 5,000円</text>')
    for t in range(0, 8001, 2000):
        o.append(f'<text x="{X(t):.1f}" y="{h-8}" text-anchor="middle" class="tick">{t:,}円</text>')
    return f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="蓄えごとの安全圏">{"".join(o)}</svg>'


def svg_measures():
    w, h = 1100, 400
    ml, mr = 430, 110
    mx = 8
    X = lambda v: ml + v / mx * (w - ml - mr)
    o = []
    for i, (name, pr) in enumerate(CH9):
        y = 20 + i * 72
        o.append(f'<text x="{ml-16}" y="{y+32}" text-anchor="end" class="tick">{name}</text>')
        col = MUTED if i == 0 else C1
        o.append(f'<rect x="{ml}" y="{y}" width="{max(X(pr*100)-ml,3):.1f}" height="46" rx="4" fill="{col}"/>')
        o.append(f'<text x="{max(X(pr*100), ml+3)+10:.1f}" y="{y+32}" class="tick">{pr*100:.1f}%</text>')
    o.append(f'<line x1="{X(5):.1f}" x2="{X(5):.1f}" y1="10" y2="{h-30}" stroke="{CRIT}" stroke-width="2" stroke-dasharray="8 6"/>')
    o.append(f'<text x="{X(5):.1f}" y="{h-6}" text-anchor="middle" class="ann crit">5%の線</text>')
    return f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="4つの方策の効き目">{"".join(o)}</svg>'


def svg_dam():
    """崖とダムの概念図：左＝ダムが浅い店、右＝ダムが深い店"""
    def panel(ox, depth, label, ruin):
        o = []
        g = 300
        # 地面と崖
        o.append(f'<path d="M{ox},{g} L{ox+380},{g} L{ox+380},{g+90} L{ox+470},{g+90}" fill="none" stroke="var(--fg)" stroke-width="3"/>')
        o.append(f'<text x="{ox+425}" y="{g+80}" text-anchor="middle" class="ann crit">崖</text>')
        # ダム（水）
        top = g - depth
        o.append(f'<rect x="{ox+20}" y="{top}" width="120" height="{depth}" fill="var(--water)" rx="4"/>')
        o.append(f'<rect x="{ox+140}" y="{top-10}" width="14" height="{depth+10}" fill="var(--muted)"/>')
        o.append(f'<text x="{ox+80}" y="{g+40}" text-anchor="middle" class="tick">ダム（蓄え）</text>')
        # 店主（歩く人）と崖までの距離
        sx = ox + 380 - (60 if depth < 100 else 190)
        o.append(f'<circle cx="{sx}" cy="{g-46}" r="12" fill="var(--fg)"/><line x1="{sx}" y1="{g-34}" x2="{sx}" y2="{g-8}" stroke="var(--fg)" stroke-width="4"/>')
        o.append(f'<line x1="{sx}" y1="{g+24}" x2="{ox+380}" y2="{g+24}" stroke="{CRIT}" stroke-width="2"/>')
        o.append(f'<text x="{(sx+ox+380)/2}" y="{g+54}" text-anchor="middle" class="tick">崖まで</text>')
        o.append(f'<text x="{ox+235}" y="30" text-anchor="middle" class="ann">{label}</text>')
        o.append(f'<text x="{ox+235}" y="62" text-anchor="middle" class="tick">{ruin}</text>')
        return "".join(o)
    body = panel(30, 70, "ダムが浅い店", f"頂上5,000円で、尽きる確率 {T['RUIN5000']}%") + \
        panel(590, 180, "ダムが深い店", f"頂上5,000円で、尽きる確率 {T['RUIN300_5000']}%")
    return f'<svg viewBox="0 0 1100 420" class="chart" role="img" aria-label="ダムと崖の図">{body}</svg>'


SVG = {
    "SVG_MOUNTAIN": svg_mountain("basic"),
    "SVG_TANGENT": svg_mountain("tangent"),
    "SVG_GRID": svg_mountain("grid"),
    "SVG_MARKS": svg_mountain("marks"),
    "SVG_TUG": svg_tug(),
    "SVG_INNOV": svg_innovator(),
    "SVG_HIST": svg_hist(),
    "SVG_RUIN": svg_ruin(),
    "SVG_BAND": svg_band(),
    "SVG_MEASURES": svg_measures(),
    "SVG_DAM": svg_dam(),
}


def render(name, out):
    src = (HERE / name).read_text(encoding="utf-8")

    def rep(m):
        key = m.group(1)
        if key in SVG:
            return SVG[key]
        if key not in T:
            raise KeyError(f"{name}: 未定義の {{{{{key}}}}}")
        return T[key]

    html = re.sub(r"\{\{([A-Za-z0-9_]+)\}\}", rep, src)
    (ROOT / out).write_text(html, encoding="utf-8")
    print("書き出し:", out)


if __name__ == "__main__":
    render("slides_template.html", "slides.html")
    render("summary_template.html", "summary_a4.html")
    (HERE / "numbers.json").write_text(json.dumps({"tokens": T}, ensure_ascii=False, indent=1), encoding="utf-8")
