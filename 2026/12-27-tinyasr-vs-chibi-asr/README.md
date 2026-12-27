# TinyASR と chibi-asr の日本語の聞き取りを比べる

端末の中で動く小さな音声認識モデル 2 つに同じ音声を渡し、文字誤り率と速さを比べました。2026年12月27日に測っています。

[集計と全 750 本の認識結果](results.md)

## 比べた物

- [TinyASR](https://github.com/dkaraush/tinyasr): `web/tinyasr-relaxed.wasm` と `ja.tzf`。録音全体を渡す認識（`tinyasr_file_*`）、beam 4
- [chibi-asr](https://github.com/simulacra-inc/chibi-asr): chibi-runtime 0.4.0 の int8。録音全体を渡す `recognize` の `sel`

どちらも Node.js の WebAssembly で動かし、優先する語は渡していません。

chibi-runtime は `recognize` に渡す長さを20秒までと案内しています。FLEURS test の30本と、40本のうち3本はこれを超えています。20秒以下だけの文字誤り率は、test の620本で TinyASR 7.13%・chibi-asr 9.42%、40本のうちの37本で7.45%・8.81%です。

## 保存した結果を採点する

Node.js 24 以上で動きます。正規化と編集距離は[前の比較](../12-21-japanese-asr/)と同じ物を使います。

```sh
node score.mjs
```

## 音声から測り直す

`prepare.mjs` は短い質問の読み上げに macOS の `say`（Kyoko と Reed）と ffmpeg を使います。保存済みの一覧と結果を上書きするので、写しを作って動かしてください。

1. FLEURS の [ja_jp](https://huggingface.co/datasets/google/fleurs/tree/main/data/ja_jp) から `test.tsv`、`audio/test.tar.gz`、`audio/dev.tar.gz` を取得し、このディレクトリに展開する
2. `model/` に、TinyASR の [`web/tinyasr-relaxed.wasm`](https://github.com/dkaraush/tinyasr/tree/main/web)、[`models/silero_vad.onnx.gz`](https://github.com/dkaraush/tinyasr/tree/main/models)、[`models/ja.tzf.gz`](https://huggingface.co/TelegramMessenger/TinyASR/tree/main/models) を置き、`.gz` を展開する
3. 次を実行する。`fleurs-dev40` と `questions` も同じ形で動かす

```sh
npm install --prefix . --no-save --ignore-scripts chibi-runtime@0.4.0
node prepare.mjs . questions
node recognize.mjs tiny manifests/fleurs-test.tsv results/fleurs-test-tiny.jsonl
node recognize.mjs chibi manifests/fleurs-test.tsv results/fleurs-test-chibi.jsonl
```

650 本の結果は、同じモデルと同じ渡し方で、3 本に分けて同時に動かして測りました。

## 速さ

`fleurs-dev40` の40本（約8分40秒）を Apple M5 Pro の Mac で、ほかの計測と同時に動かさずに測りました。値は、音声の長さを認識にかかった時間で割ったものです。

| 渡し方 | TinyASR | chibi-asr |
| --- | ---: | ---: |
| 1本ずつ（2回） | 17.1、17.5 | 32.2、30.2 |
| 1本ずつ、後ろに1秒の無音を追加（`TAIL=1`） | 23.8 | 測っていない |
| 40本をつないだ1本（`join.mjs`） | 26.4 | 測っていない |

無音を足しても、TinyASR の修正回数の合計は159回から160回で、ほぼ同じでした。

```sh
TAIL=1 node recognize.mjs tiny manifests/fleurs-dev40.tsv tail.jsonl
node join.mjs manifests/fleurs-dev40.tsv joined.wav
node recognize.mjs tiny manifests/joined.tsv joined.jsonl
```

## 出典

朗読の音声と正解文は Google の [FLEURS](https://huggingface.co/datasets/google/fleurs)（ja_jp、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）です。
