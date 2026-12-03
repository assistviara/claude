# -*- coding: utf-8 -*-
"""
みちお亭（架空の裏通りの定食屋）の設定と、全章で共通に使う計算。
数字はすべて「説明用の仮の数値」です。

01_grid_search.py / 02_monte_carlo.py / 03_dam.py は、すべてこのファイルを読み込みます。
ここの数字を書きかえると、すべてのスクリプトの結果が一緒に変わります。
"""
import numpy as np

# ---- お店の基本 --------------------------------------------------------
客単価 = 1200                  # 1回の来店で払ってくれる金額（円）
変動費率 = 0.5                 # 食材費など、売上に比例して出ていく割合
一回の利益 = 客単価 * (1 - 変動費率)   # 1回の来店で手元に残る額 = 600円
生涯来店回数 = 20              # 1人のお客さんが、通わなくなるまでに来る回数
LTV = 一回の利益 * 生涯来店回数       # 1人が生涯で残してくれる利益 = 12,000円

固定費 = 600_000               # 家賃・パート代・光熱費の基本分（円／月）
常連の利益 = 605_000           # 広告なしでも来る客（常連・通りがかり）が残す利益（円／月）
生活費 = 300_000               # 店主が店から持ち出す生活費（円／月）
蓄え = 1_500_000               # 手元の蓄え（円）

# ---- 広告の効き方（利益逓減） ------------------------------------------
# x = お客さん1人を呼ぶのにかける広告費（CPO）
# 高く払うほど慎重な層まで届くが、増え方はだんだん鈍る
客数の上限 = 120               # どれだけ広告しても、新規客は月120人に近づくだけ
効きの幅 = 7700                # 大きいほど、ゆっくり頭打ちになる


def 新規客数(x):
    """1人あたり広告費 x 円のときの、1か月の新規客数（平均）"""
    return 客数の上限 * (1 - np.exp(-np.asarray(x, dtype=float) / 効きの幅))


def 平均利益(x, 客単価=客単価, 固定費=固定費):
    """1か月の店の利益（平均）。店主の生活費を払う前。
    落ち着いた状態では、毎月の新規客が LTV ぶんの利益を残すと考える。"""
    一回 = 客単価 * (1 - 変動費率)
    ltv = 一回 * 生涯来店回数
    常連 = 常連の利益 * 一回 / 一回の利益
    return 常連 + 新規客数(x) * (ltv - x) - 固定費


# ---- ぶれ（当たり月・外れ月） -------------------------------------------
広告のぶれ = 0.40              # 広告で来る客の数が、月ごとに±40%ほどぶれる
常連のぶれ = 0.05              # 常連の利益は±5%ほどぶれる


def 月の利益をたくさん作る(x, 月数, 回数, rng, 客単価=客単価, 固定費=固定費):
    """「起こりうる月」を 回数×月数 だけ作る（モンテカルロ法）"""
    一回 = 客単価 * (1 - 変動費率)
    ltv = 一回 * 生涯来店回数
    常連 = 常連の利益 * 一回 / 一回の利益
    広告の当たり = rng.normal(1, 広告のぶれ, (回数, 月数))
    常連の当たり = rng.normal(1, 常連のぶれ, (回数, 月数))
    n = 新規客数(x)
    return 常連 * 常連の当たり + n * ltv * 広告の当たり - n * x - 固定費


def 資金が尽きる確率(x, 蓄え=蓄え, 先取り額=0, 月数=12, 回数=50_000, seed=0,
               客単価=客単価, 固定費=固定費, 蓄えの推移を返す=False):
    """月数のあいだに、蓄えが0を割る確率。
    先取り額：毎月まず蓄えに回す額。足りない月は蓄えから取りくずす。
    「余った分は、先取り額を超えたら使ってしまう」と仮定する（先取り額=0なら貯まらない）。"""
    rng = np.random.default_rng(seed)
    利益 = 月の利益をたくさん作る(x, 月数, 回数, rng, 客単価, 固定費)
    残高 = np.full(回数, float(蓄え))
    尽きた = np.zeros(回数, dtype=bool)
    推移 = []
    for 月 in range(月数):
        残り = 利益[:, 月] - 生活費
        残高 += np.minimum(残り, 先取り額)
        尽きた |= 残高 < 0
        推移.append(残高.copy())
    if 蓄えの推移を返す:
        return 尽きた.mean(), np.array(推移)
    return 尽きた.mean()


安全ライン = 0.05              # 「資金が尽きる確率を5%以下に抑える」


# ---- グラフの日本語を文字化けさせないための準備 ---------------------------
def 日本語フォントを使えるようにする():
    """matplotlib-fontja（新しい版）→ japanize-matplotlib（古い版）→ パソコンに入っている
    日本語フォント、の順に試す。どれもなければ、入れ方を表示する。"""
    import matplotlib
    matplotlib.use("Agg") if not _画面に出せる() else None
    try:
        import matplotlib_fontja  # noqa: F401  pip install matplotlib-fontja
        return
    except ImportError:
        pass
    try:
        import japanize_matplotlib  # noqa: F401  Python 3.11以前なら入ることが多い
        return
    except ImportError:
        pass
    from matplotlib import font_manager, rcParams
    候補 = ["Yu Gothic", "Meiryo", "Hiragino Sans", "Noto Sans CJK JP", "IPAexGothic",
            "BIZ UDGothic", "TakaoGothic", "WenQuanYi Zen Hei"]
    入っている = {f.name for f in font_manager.fontManager.ttflist}
    for 名前 in 候補:
        if 名前 in 入っている:
            rcParams["font.family"] = 名前
            return
    print("※日本語フォントが見つかりません。 pip install matplotlib-fontja を実行してください。")


def _画面に出せる():
    import os, sys
    return sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY"))
