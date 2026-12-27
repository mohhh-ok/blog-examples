# blog-examples

ブログ記事 ([mohhh-ok.github.io/blog](https://mohhh-ok.github.io/blog/)) で扱った検証コードの集約リポジトリ。

記事ごとに `YYYY/MM-DD-スラッグ/` のディレクトリで分けています。各ディレクトリの README に記事URLとセットアップ手順があります。

## 一覧

- [2025/04-24-pgvector-drizzle](./2025/04-24-pgvector-drizzle/) — Postgres + pgvector + Drizzle + OpenAI embedding で意味検索（cosine / L1）
- [2026/07-24-web-speech-quality-chrome150](./2026/07-24-web-speech-quality-chrome150/) — Chrome 150 の `SpeechRecognitionOptions.quality`(デフォルト "command")で onresult が返らなくなる問題の最小再現

- [2026/09-13-fish-ref-denoise-ab](./2026/09-13-fish-ref-denoise-ab/) — Fish Audio S2 の zero-shot voice clone で、参照音声に DeepFilterNet 3 の denoise を通すと出力が崩れるかの A/B（N/D/R 3 条件 × ref 8 変種 × 台本 2 種 × n=20、Fisher 正確検定）
- [2026/09-17-jev-character](./2026/09-17-jev-character/) — TypeSafe の System One モデル Jev に自由入力の性格文・状況・来客を渡し、反応（近寄る／様子見／隠れる）の確率分布を受け取ってコード側でサイコロを振る
- [2026/09-18-pageindex-jev](./2026/09-18-pageindex-jev/) — PageIndex 風の「目次の木を降りる検索」を TypeSafe の Jev で。4 つの docs サイトを 1 本の木にし、Haiku が書いた目録を Choice で降り、BM25 で固有文字列を拾い、Noul で答えの段落を確認（48 問で top1 94%、1 問 1.8 秒・$0.002）
- [2026/09-21-remotion-subtitle-overlay](./2026/09-21-remotion-subtitle-overlay/) — Remotion で字幕の ON/OFF だけを切り替えるとき、背景+webm+字幕を毎回全部描く（X）か、webm 焼き込み済み動画に字幕だけ重ねる（Y: Remotion 描画 / Z: 透過 webm を ffmpeg overlay）かの速度比較
- [2026/09-24-gemini-tts-vs-fish-clone](./2026/09-24-gemini-tts-vs-fish-clone/) — 自分の声を参照音声に、Fish Audio s2.1-pro（書き起こしあり／なし）と Gemini 3.8 Flash TTS の voice replication を聴き比べ、読みをカタカナ音写で判定
- [2026/10-09-capacitor-ios-web-audio](./2026/10-09-capacitor-ios-web-audio/) — Capacitor の iOS アプリで、同梱の mp3 の fetch が status 0 になる件と、画面ロックから戻ると AudioContext が running のまま時計だけ止まる件の診断ページと修正例
- [2026/10-18-sarashina-opus-japanese](./2026/10-18-sarashina-opus-japanese/) — Sarashina3 mini と Claude Opus 5.5 に同じ日本語の問題 40 問（書き直し・敬語・自由作文・要約・ニュアンス・漢字の読み）を出し、GPT の一対比較（左右入替 2 回）と本人の盲検で判定
- [2026/10-21-stt-realtime-japanese](./2026/10-21-stt-realtime-japanese/) — FLEURS の日本語 40 本を ElevenLabs Scribe v2 Realtime と Soniox stt-rt-v5（max_endpoint_delay_ms 500 / 2000）に実時間で流し、文字誤り率・文の途中での区切れ・話し終わりから確定までの時間を比較
- [2026/10-24-turnstile-cross-site-iframe](./2026/10-24-turnstile-cross-site-iframe/) — 他社サイト（lvh.me）に置いた自前ドメインの iframe の中で Cloudflare Turnstile を描画し、Chrome 156・Safari 27 で token の取得と Siteverify の hostname（iframe 側になる）を確認。設置先に直接出すと 110200、Playwright で動かすと 600010
- [2026/11-05-elevenlabs-question-mark](./2026/11-05-elevenlabs-question-mark/) — ElevenLabs eleven_v4_turbo の日本語 TTS で、言い切りの形の問いの文末が全角「？」では上がらず半角「?」では上がる件。送る直前の置き換えの関数と、最後の有声区間の F0 の上がり（半音）の測り方
- [2026/12-04-forma-trial](./2026/12-04-forma-trial/) — Rust 製の 3D モデリングエンジン forma v0.4.5 で作った板の部品・マグ・ボルト・文字の板・花瓶の .forma 5 本
- [2026/12-20-chibi-tts-vs-elevenlabs](./2026/12-20-chibi-tts-vs-elevenlabs/) — 読み分けが要る 30 文を chibi-tts と ElevenLabs eleven_v4 に読ませ、音素認識でかなに起こして漢字の読みを比較（22 文と 24 文）
- [2026/12-24-opus-55-56-shorten](./2026/12-24-opus-55-56-shorten/) — Claude Opus 5.5 と 5.6 に架空の調査メモ（4,604 字）を 600 字の要約と 12 件の表にさせ、判断を誤らせる重い誤りがあった回を比較（まっさらな会話で各 20 回、約 10 万 5 千トークンの会話の後で各 10 回）
- [2026/12-27-tinyasr-vs-chibi-asr](./2026/12-27-tinyasr-vs-chibi-asr/) — 端末の中で動く TinyASR と chibi-asr に FLEURS の日本語 690 本と合成音声 60 本を聞かせ、文字誤り率と速さを比較

## 依存の脆弱性

`.claude/skills/daily/SKILL.md` に、毎日の確認と直し方、直せないと確かめた物を置いています。

## Secret スキャン

[gitleaks](https://github.com/gitleaks/gitleaks) を設定済み。

- GitHub Actions: push / PR で自動実行（`.github/workflows/gitleaks.yml`）
- ローカル: [pre-commit](https://pre-commit.com/) を入れて `pre-commit install` すると `.pre-commit-config.yaml` の hook が走ります

手動スキャン:

```bash
brew install gitleaks
gitleaks detect --source . --verbose
```
