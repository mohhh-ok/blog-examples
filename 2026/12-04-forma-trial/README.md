# forma v0.4.5 で作った形の .forma

記事: [Rust製の3Dモデリングエンジン forma をソースからビルドして試した](https://mohhh-ok.github.io/blog/posts/2026/12-04-airust製の3dモデリングエンジンformaをソースからビルドして試した/)

[forma](https://github.com/wrong-nebula/forma) v0.4.5 をソースからビルドし（`cargo build --release`）、次の 5 本を書き出した。

- `flange.forma` — README の例。4×2×0.4 の板に中央の大穴と四隅の小穴
- `mug.forma` — 円柱の底を面取りし、上を開けた殻に取っ手を付けたマグ
- `bolt.forma` — mm 単位の六角ボルト（頭の面取り・ねじ山）
- `text.forma` — 板の上に `text3d("FORMA")` を載せた看板
- `vase.forma` — 8 角の断面を 4 段、少しずつ回して loft し、肉厚 0.04 を付けた花瓶（底は開く）

forma の CLI に .forma を渡すと、4 方向の PNG・SVG の図面・GLB などが出る。引数は版によって変わるので、forma のリポジトリの README と `forma spec` を見ること。
