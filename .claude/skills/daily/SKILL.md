---
name: daily
description: このリポの毎日の確認。記事ごとの検証コードの依存に脆弱性が無いかを見て、あれば直して確かめ、main に入れるところまで進める。「daily」「デイリー」「脆弱性を見て」などと言われたとき、または `/daily` で発火する。
---

# daily

## 1. 脆弱性を見る

lock は記事のディレクトリごとに分かれている。GitHub のアラートは `bun.lock` の中を見ないので、アラートが 0 件でも脆弱性が無いとは扱わない。次を全部見る。取れなかった物（403・通信の失敗）は当たりなしと扱わず、報告する。

- `git ls-files '*bun.lock'` で出る全部のディレクトリで `bun audit`
- `gh api --paginate "repos/mohhh-ok/blog-examples/dependabot/alerts?state=open"`（Python の `uv.lock` はここで見る）

どちらも、`2026/07-04-serverless-gpu-cold-start-benchmark/docker/` の Dockerfile に書いた pip の版は見ない。

当たりが下の「直せないと確かめた物」だけなら、その「確かめ方」を流して、変わっていなければ 2 と 3 は飛ばす。

## 2. 直す

1. 上げる前に、当たったディレクトリの「確かめ」を流して結果を取る
2. 当たったパッケージだけを上げる
   - Bun: `bun audit fix --dry-run` で中身を見てから `bun audit fix`。親の指定で止まる物は `bun why <パッケージ>` で親を見て、親を上げる。親の最新版も脆弱性のある版に固定しているときは、`package.json` の `overrides` で上げ、下の表に足す
   - uv: `uv lock --upgrade-package <パッケージ>`。親の指定で止まる物は `pyproject.toml` の `[tool.uv]` の `override-dependencies` で上げ、下の表に足す
3. lock の差分を読む。同じパッケージの版が新しく分かれていないか、組で使う物の片方だけが上がっていないか（`remotion` と `@remotion/*`、`react` と `react-dom`、`torch` と `torchaudio`）を見る
4. 「確かめ」と 1 をもう一度流す
5. 記事の計測に使った版と変わるときは、`results/` は書き換えず、README に計測したときの版を残す

### `override-dependencies`・`overrides` で上げている物

| 物 | 理由 | 外せるかの確かめ方 |
|---|---|---|
| `2026/07-01-chatterbox-multilingual-benchmark` の `torch`・`torchaudio`・`transformers`・`safetensors`・`diffusers`・`gradio` | `chatterbox-tts` 0.1.7 が、脆弱性のある版に `==` で固定している（https://github.com/advisories/GHSA-63cw-57p8-fm3p 、https://github.com/advisories/GHSA-p9cj-vqc4-6qf6 、https://github.com/advisories/GHSA-98h9-4798-4q5v ）。`gradio` は Pillow 13 と、`transformers` が求める `huggingface-hub` 2 を受け入れる版にするため。`safetensors` は、上げた `transformers`・`diffusers` が 0.8 以上を求めるため | `curl -s https://pypi.org/pypi/chatterbox-tts/json` の `info.requires_dist` で、`torch` が 2.10 以上、`transformers` が 5.25 以上、`diffusers` が 0.38 以上になる |
| `2026/09-21-remotion-subtitle-overlay` の `ws` | `@remotion/renderer` が、4.0.552 まで脆弱性のある 8.23.0 に固定している（https://github.com/advisories/GHSA-rx28-c24h-x234 、https://github.com/advisories/GHSA-w7p6-25gg-jppr 、https://github.com/advisories/GHSA-8862-65x6-997w 、https://github.com/advisories/GHSA-25qv-j4h4-x525 ） | `npm view @remotion/renderer dependencies.ws` が 8.23.4 以上になったら、`remotion` と `@remotion/*` をその版にそろえて上げ、`overrides` を消す |

`2026/07-01-chatterbox-multilingual-benchmark` の `scripts/pkg_resources.py` は、`resemble-perth` 1.0.1 が使う `pkg_resources` の代わり。`setuptools` 82 で無くなり、82 より前には脆弱性がある。`resemble-perth` の新しい版が `pkg_resources` を使わなくなったら消す。

### 直せないと確かめた物

| 物 | 理由 | 確かめ方 |
|---|---|---|
| `2025/04-24-pgvector-drizzle` の esbuild 0.18.20（https://github.com/advisories/GHSA-67mh-4wv8-2f99 、moderate、開発用） | drizzle-kit が引く `@esbuild-kit/core-utils` が `~0.18.20` に固定している。esbuild の開発サーバーの脆弱性で、このコードは esbuild のサーバーを使わない | `npm view drizzle-kit dependencies --json` から `@esbuild-kit/esm-loader` が消えたら、drizzle-kit を上げる |
| `2026/07-01-chatterbox-multilingual-benchmark` の Pillow 13.0.0（https://github.com/advisories/GHSA-rr9w-vmjp-9cg9 、medium） | 修正の入った版が出ていない。ImageMath の割り算で落ちる件で、このコードは画像を扱わない | `gh api /advisories/GHSA-rr9w-vmjp-9cg9 --jq '.vulnerabilities[].first_patched_version'` に版が出たら（空の行なら修正版は無い）、その版へ上げる |

## 3. 確かめ

当たったディレクトリの分だけ流す。先に `bun install --frozen-lockfile` か `uv sync` を流す。

- `2025/04-24-pgvector-drizzle`: `bun run typecheck`。`src/main.ts` の `unknown` の型エラー（TS18046）は前からあるので、増えていないことを見る
- `2026/09-13-fish-ref-denoise-ab`・`2026/09-17-jev-character`: `bunx tsc --noEmit`
- `2026/09-18-pageindex-jev`: `bunx tsc --noEmit` と `bun test`
- `2026/09-21-remotion-subtitle-overlay`: `bun run type-check` と、5 秒ぶんの描画 `DURATION_SEC=5 REPS=1 CONCURRENCIES=default OUT_DIR=/tmp/blog-examples/out RENDER_DIR=/tmp/blog-examples/render bun run measure`。全条件が `error=none` で終わり、`/tmp/blog-examples/out/frames/` の画像で、字幕の位置と背景・円の色が条件の間でそろっていることを見る。`OUT_DIR` を付けないと、記事の `results/` を上書きする
- `2026/07-01-chatterbox-multilingual-benchmark`: `uv run python scripts/generate_chatterbox.py` で 7 言語の音声を作り、`uv run python scripts/pitch_compare.py` の声の高さが参照音声から ±15 Hz に収まることを見る。モデルの取得に約 3 GB 要る。`pitch_compare.py` は `results/pitch.json` を上書きするので、見た後に `git checkout` で戻す

## 4. 出し方

コミットして `main` に push し、GitHub Actions の `gitleaks` が通るまで見る。デプロイや配る物は無い。

## 5. 報告

直した物・`main` に入ったか・`override-dependencies`・`overrides` と直せない物の変化だけを報告する。当たりも変化も無い日は「脆弱性なし」の 1 行にする。
