# 「死なない経営」の数理 ― セミナー資料一式

自分で読み返して腹に落とすための教科書です。全編を通して、架空の定食屋「みちお亭」の話として進めます。
**数字はすべて説明用の仮の数値です。**

## 中身

| ファイル | 内容 |
|---|---|
| `slides.html` | スライド本体（118枚）。ブラウザで開くだけで見られます |
| `summary_a4.html` / `summary_a4.pdf` | 全体の流れをA4用紙1枚にまとめた復習用ページ |
| `python/michio_settings.py` | みちお亭の設定と、全章共通の計算。ここを書きかえるとすべての結果が変わります |
| `python/01_grid_search.py` | 利益の山を100円ずつ調べて頂上を探す（第4・5章） |
| `python/02_monte_carlo.py` | 広告費ごとに「資金が尽きる確率」を数える（第6・7章） |
| `python/03_dam.py` | 蓄えを変えると安全圏がどう広がるか、4つの方策の比較（第8・9章） |
| `_build/` | スライドとA4を作り直す道具と、渡す前のチェック（ふだんは触らなくてよい） |

## スライドの操作

- → / スペース / Enter：次へ　　← / Backspace：前へ　　Home / End：最初 / 最後
- 右上のボタンでも送れます。アドレスの末尾 `#45` で45枚目を直接開けます
- 印刷（PDF保存）すると、1枚ずつのページになります

## Pythonスクリプトの動かし方

```
cd python
pip install numpy matplotlib matplotlib-fontja
python 01_grid_search.py
python 02_monte_carlo.py
python 03_dam.py
```

グラフの日本語は `matplotlib-fontja` で文字化けしないようにしています（Python 3.12以降では `japanize-matplotlib` が入らないことがあるため）。
入っていない場合は、パソコンにある日本語フォント（游ゴシック・メイリオなど）を自動で探します。

## 設定を変えて作り直すとき

`python/michio_settings.py` の数字を変えたら、スライドとA4も作り直せます（scipy と beautifulsoup4 が必要）。

```
pip install scipy beautifulsoup4
python _build/build.py   # slides.html と summary_a4.html を作り直す
python _build/check.py   # 渡す前のチェック（数字の整合性・各章の部品・数式・用語）
```

## みちお亭の前提（主なもの）

- 客単価1,200円、1回の来店で手元に残る額600円、生涯来店20回 → LTV 12,000円
- 固定費 月60万円、常連が残す利益 月約60万円、店主の生活費 月30万円、蓄え150万円
- 新規客数 ＝ 120 ×（1 − e^(−広告費/7,700)）人／月（だんだん頭打ちになる形）
- 広告で来る客の数は月ごとに±40%、常連の分は±5%ぶれる
- 余った月の残りは使ってしまう（先取りしない限り貯まらない）と仮定
