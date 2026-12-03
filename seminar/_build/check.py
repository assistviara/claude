# -*- coding: utf-8 -*-
"""
渡す前のチェック（指示書 6-4 の4項目）を自動で確かめる。

1. 章をまたいで数字が矛盾していないか
   - 3本の体験用スクリプトを実際に動かし、表示された数字がスライドの数字と一致するかを見る
   - スライドとA4まとめに、同じ数字が入っているかを見る
2. 各章に「橋渡しの1文」「一言でいうと」「確認クイズ」「答え」があるか
3. 数式が主役になっているスライドがないか（数式は第5章の参考枠1か所だけ）
4. 専門用語が、初めて出てくるスライドまでに言いかえられているか

使い方:  python _build/check.py   （先に python _build/build.py を実行しておく）
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
T = json.loads((ROOT / "_build" / "numbers.json").read_text(encoding="utf-8"))["tokens"]
NG = []


def ok(cond, msg):
    print(("  OK  " if cond else "  NG  ") + msg)
    if not cond:
        NG.append(msg)


# ---------------------------------------------------------------- 1. 数字
print("■1 数字の整合性（スクリプトの出力 ⇔ スライド）")
out = {}
for f in ["01_grid_search.py", "02_monte_carlo.py", "03_dam.py"]:
    r = subprocess.run([sys.executable, f], cwd=ROOT / "python", capture_output=True, text=True,
                       env={"MPLBACKEND": "Agg", "PATH": "/usr/bin:/bin"})
    ok(r.returncode == 0, f"{f} が最後まで動く")
    out[f] = r.stdout

o1, o2, o3 = out["01_grid_search.py"], out["02_monte_carlo.py"], out["03_dam.py"]
ok(f"1人あたり広告費 {T['PEAKX']} 円 → 月の平均利益 {T['PEAKPd']} 万円" in o1, f"01：頂上 {T['PEAKX']}円・{T['PEAKPd']}万円")
for x in ["1000", "2000", "3000", "4000", "5000", "6000"]:
    ok(re.search(rf"{int(x):,}円\s+{T['N'+x]}人\s+{re.escape(T['B'+x])}万円\s+{re.escape(T['P'+x+'d'])}万円", o1) is not None,
       f"01：{x}円の行（{T['N'+x]}人・{T['B'+x]}万円・{T['P'+x+'d']}万円）")
for a in ["2000", "3000", "4000", "5000"]:
    v = T["MC" + a]
    m = re.search(rf"{int(a):,}→{int(a)+1000:,}円: 客 \+{re.escape(T['DN'+a])}人、1人あたり ([\d,]+)円", o1)
    ok(m is not None and abs(int(m.group(1).replace(",", "")) - int(v.replace(",", ""))) <= 50, f"01：追加の1人 {a}→ 約{v}円")
for x in ["2000", "3000", "4000", "5000", "6000"]:
    ok(f"広告費 {int(x):,}円: 平均利益 {T['P'+x+'d']}万円、資金が尽きる確率 {T['RUIN'+x]}%" in o2, f"02：{x}円の尽きる確率 {T['RUIN'+x]}%")
lo, hi = T["SAFE150"].replace("円", "").split("〜")
ok(f"安全圏）: {lo}円 〜 {hi}円" in o2, f"02：安全圏 {T['SAFE150']}")
for x in ["3000", "5000"]:
    m = re.search(rf"広告費 {int(x):,}円: 赤字月の割合 ([\d.]+)%", o2)
    ok(m is not None and abs(float(m.group(1)) - float(T["RED" + x])) <= 0.3, f"02：赤字月 {x}円 ≈ {T['RED'+x]}%（スライドは理論値、スクリプトは数えた値）")
for S in ["150", "200", "300"]:
    lo, hi = T["SAFE" + S].replace("円", "").split("〜")
    ok(f"蓄え {S}万円: 安全圏は {lo}円 〜 {hi}円" in o3, f"03：蓄え{S}万円の安全圏 {T['SAFE'+S]}")
ok(f"いちばん低くて {T['SAFE100_MIN']}%" in o3, f"03：蓄え100万円は安全圏なし（最低{T['SAFE100_MIN']}%）")
for i, key in enumerate(["何もしない", "① 毎月5万円", "② 固定費", "③ 客単価", "④ 外にダム"]):
    ok(re.search(rf"{key}[^\n]*: {re.escape(T['M'+str(i)])}%", o3) is not None, f"03：方策 {key} {T['M'+str(i)]}%")

# 本文中の手書きの数字が、モデルと一致しているか
slides_html = (ROOT / "slides.html").read_text(encoding="utf-8")
summary_html = (ROOT / "summary_a4.html").read_text(encoding="utf-8")
ok(T["CPO_EX"] == "3,000", "第1章の CPO 例が 3,000円（第2章の「12,000円−3,000円」と一致）")
ok(T["LTV"] == "12,000", "LTV が 12,000円（第2章の手書き例と一致）")
ok(T["PEAKX"] == "5,000", "頂上が 5,000円（第4・6・8・9章の手書き「5,000円」と一致）")
ok(T["P5000"] == "41" and T["PEAKP"] == "41", "頂上の利益 41万円（第6章クイズの「平均41万円」と一致）")
ok(int(T["LTV"].replace(",", "")) - 3000 == 9000 and int(T["LTV"].replace(",", "")) - 5000 == 7000, "1人あたりの儲け 9,000円／7,000円（第6章）")
ok(int(T["MC5000"].replace(",", "")) > 12000 > int(T["MC4000"].replace(",", "")), "追加の1人の値段が 5,000〜6,000円の間で LTV を超える（第4章の注記）")
ok(T["P3000"] == "35" and T["P4000"] == "39", "第6章の例（3,000円→35万円、4,000円→39万円）")
ok(T["RED3000"] == "3.0", "第6章の例（3,000円で赤字月3%）")
for k in ["RUIN5000", "END_RUIN", "SAFE150", "PLAN_S6", "P3000", "RED5000"]:
    ok(T[k] in summary_html, f"A4まとめにも {k}={T[k]} が入っている")
ok("{{" not in slides_html and "{{" not in summary_html, "置きかえ忘れの {{…}} がない")

# ---------------------------------------------------------------- 2. 章の部品
print("■2 各章の部品（橋渡し・一言でいうと・確認クイズ・答え）")
soup = BeautifulSoup(slides_html, "html.parser")
slides = soup.select("section.slide")
for ch in [str(i) for i in range(13)]:
    ss = [s for s in slides if s.get("data-ch") == ch]
    has = lambda c: any(s.select_one("." + c) for s in ss)
    first_ok = ch == "0" or (ss and ss[0].select_one(".bridge") is not None)
    ok(first_ok, f"第{ch}章：冒頭に橋渡しの1文" + ("（第0章は最初の章なので不要）" if ch == "0" else ""))
    ok(has("ichigen"), f"第{ch}章：一言でいうと")
    qi = [i for i, s in enumerate(ss) if s.select_one(".quiz")]
    ai = [i for i, s in enumerate(ss) if s.select_one(".answer")]
    ok(bool(qi) and bool(ai) and ai[0] == qi[0] + 1, f"第{ch}章：確認クイズ → 次のスライドに答え")
    nq = len(ss[qi[0]].select(".quiz li")) if qi else 0
    ok(1 <= nq <= 2, f"第{ch}章：クイズは1〜2問（{nq}問）")

# ---------------------------------------------------------------- 3. 数式
print("■3 数式が主役になっていないか")
formula_slides = [i for i, s in enumerate(slides) if re.search(r"[A-Z]\(x\)|P′|N′", s.get_text())]
ok(len(formula_slides) == 1 and slides[formula_slides[0]].select_one(".formula") is not None,
   "数式（P(x) など）は第5章の「参考（読み飛ばしてよい）」枠の1枚だけ")

# ---------------------------------------------------------------- 4. 用語
print("■4 専門用語の言いかえ（初めて出る所までに説明があるか）")
TERMS = ["CPO", "LTV", "イノベーター理論", "利益逓減", "微分", "最適化", "グリッドサーチ", "モンテカルロ法",
         "無収入耐性", "確率制約付き最適化", "融資枠", "共済", "機械学習", "シナリオ分析", "解釈統計", "原価率",
         "固定費", "アセスメント", "利益率"]
# 章の扉の見出し・道のり・まとめの流れ図・付録は「予告」なので数えない
def body_text(s):
    s2 = BeautifulSoup(str(s), "html.parser")
    for el in s2.select("h2, .flow, .chap"):
        el.decompose()
    return s2.get_text()

for term in TERMS:
    first = next((i for i, s in enumerate(slides) if s.get("data-ch") != "付録" and term in body_text(s)), None)
    defined = None
    for i, s in enumerate(slides):
        t = s.get_text()
        if any(term in sp.get_text() and sp.find("small") for sp in s.select(".term")) or \
           re.search(rf"{term}（[^）]+）", t) or (term == "固定費" and "固定費（家賃" in t) or \
           (term == "アセスメント" and "アセスメント（情報を集めて" in t) or (term == "利益率" and "利益率の高いメニュー（" in t):
            defined = i
            break
    ok(first is not None and defined is not None and defined <= first,
       f"{term}：初出 {first+1 if first is not None else '-'}枚目、言いかえ {defined+1 if defined is not None else '-'}枚目")

print()
print("結果：", "すべてOK" if not NG else f"{len(NG)}件のNG")
sys.exit(1 if NG else 0)
