# 撮った動画から生成 AI なしでループを作り、継ぎ目を測る

ブログ記事「撮った動画から生成AIなしでループ動画を作り、継ぎ目の不自然さを数値で測る」の道具 (`selfie_loop.py`)。

撮った動画から似たコマの組を探して最初と最後にし、待機・話す姿のループを作る。継ぎ目は、動く所だけを RIFE の flow で測り、動きの変わり方をすぐ前後 0.5 秒と比べて判定する。

## 要るもの

- ffmpeg・ffprobe
- [uv](https://docs.astral.sh/uv/)
- `make`・`measure` には Practical-RIFE 4.25 の `train_log` (`IFNet_HDv3.py`・`flownet.pkl`)。[Practical-RIFE](https://github.com/hzwer/Practical-RIFE) の README から 4.25 を落として展開する。読み込む前に SHA-256 を確かめる

## つなぎ方

- 往復 (`pingpong`): a..b を順に流し、b-1..a+1 を逆に流す。継ぎ目が無く、折り返しで人が止まっていれば向きが変わっても目立たない
- 溶かす (`xfade`): a..b-1 の最後の L コマを、a の手前 (a-L..a-1) の流れへ RIFE で少しずつ寄せる。組のあいだで立つ位置がずれていると体ごと滑る

## 使い方

```sh
R="uv run --python 3.11 --no-project --with numpy==2.3.4 python -I selfie_loop.py"
T="uv run --python 3.11 --no-project --with numpy==2.3.4 --with torch==2.14.1 python -I selfie_loop.py"
W=<Practical-RIFE 4.25 の train_log>
# 1. 0.5 秒ごとの明るさと動きの量を見て区間を選ぶ。露出の揺れは exposure で
$R scan <動画>
$R exposure <動画> --ref 242
# 2. 組を探す (54×96 に縮めて比べる)。待機は腕を下ろした区間に絞る (止まっている所を選ぶので、手を上げて止まった所も拾う)
$R pair <動画> --start 7.8 --end 9.3 --mode pingpong --min-len 0.6
$R pair <動画> --start 8.0 --end 16.5 --mode xfade --min-len 4 --blend 12
# 3. ループを作って測る。<name>.mp4 (1 周)・<name>-x4.mp4 (4 回つないだ確かめ用)・<name>.json (数値)
$T make <動画> --start 8.0 --end 16.5 --mode pingpong --a 253 --b 278 --weights $W --out <出力先> --name idle-pingpong
# 4. ほかの道具で作ったループも測れる。--zone はつなぎ目の step の番号 (始め:終わり)
$T measure <動画> --start 8.0 --end 16.5 --loop <ループ.mp4> --zone 210:214 --weights $W --out <数値.json>
```

- `--start`・`--end` は、組を探す区間と、動く所の印を作る区間を兼ねる。測るときは同じ区間にそろえる
- 数値 (step i はコマ i → i+1、最後 → 最初も含む。270×480 で測る):
  - `speed`: 動く所の動きの大きさの平均 (px/コマ)。`jerk`: 前の step との動きの違い (px/コマ。向き・速さが急に変わると大きい)
  - `body_speed`・`body_jerk`: 同じものの中央値。手の動きに埋もれない、体ごとずれる動きを見る
  - `diff`: 動く所の明るさの差 (0〜255)
  - それぞれ `zone_max` (つなぎ目の区間の最大)・`local_median` (すぐ前後 0.5 秒の中央値)・`ratio` (その比)・`inner_median`・`inner_p95` (ループ全体)
  - `pass`: `jerk` と `body_jerk` の `ratio` がどちらも 2 以下
- 切り抜き (背景の除去) と HDR (HLG) → SDR の変換はしない

## 確かめたこと

- 記事の数値 (2026-11-05) は、RIFE の網の読み込みを別のファイルに置いていた版で測った。このファイルに読み込みを移した版は、合成の動画 (灰色の背景の上を絵が左右に動く 6 秒) で `scan`・`exposure`・`pair`・`make`・`measure` が最後まで動くことを確かめた (2026-12-18)。記事の動画では測り直していない
