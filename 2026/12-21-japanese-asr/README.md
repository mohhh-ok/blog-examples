# Chrome、ElevenLabs、chibi-asr の日本語音声認識を比べる

[日本語の音声認識を40本で比較した記事を読む](https://mohhh-ok.github.io/blog/posts/2026/12-21-aielevenlabschromechibi-asrで日本語の音声認識を比べた/)

[40本の集計と文ごとの比較表](results.md)で、正解文と3方式の出力を見比べられます。2026年12月21日に、[10月21日の比較](../10-21-stt-realtime-japanese/)と同じ日本語の朗読音声を使い、どの方式にも固有名詞などのヒントを与えずに測りました。

[ID 1644](results.md#id-1644) では、Chrome と ElevenLabs が正解の「しゃべる」を「喋る」と書いたため、文全体の編集距離はどちらも3です。[ID 1657](results.md#id-1657) では、chibi-asr の出力が「まず旅行代でなくしてください」となり、正解文で指示している連絡先の「旅行代理店」が分かりません。

## 保存した結果を採点する

このディレクトリで Node.js 24 以上を使います。音声や API キーは不要です。

```sh
node score.mjs
```

`manifest.tsv` の正解文と各方式の JSONL を ID で照合します。40本のうち1本でも行が抜けたり重複したりすると、採点を中止します。

- [10月と共通の処理](../10-21-stt-realtime-japanese/src/normalize.ts)で、正解文と出力を NFKC で正規化し、小文字に変換して句読点・記号・空白を除きます。見た目の1文字（書記素）を単位に数えます。
- 文字誤り率は、文ごとの編集距離（挿入・削除・置換の最小回数）の合計を、正解の総文字数で割った値です。全文一致は正規化後に編集距離がゼロになった本数です。「2人」と「二人」のような表記の違いも誤りに含みます。
- エラーが出た音声も、得られた文字列を採点します。正規化後に空なら正解の文字数分を削除として数えます。エラーと空は重複する場合があります。

## 音声から測り直す

次の手順は保存済みの JSONL と比較表を上書きするので、再計測用のコピーで実行してください。Chrome、ffmpeg、npm と、環境変数 `ELEVENLABS_API_KEY` が必要です。ElevenLabs の API 利用には料金がかかる場合があります。

FLEURS の [dev.tsv](https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/dev.tsv) と [dev.tar.gz](https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/audio/dev.tar.gz) をこのディレクトリに保存します。音声を展開すれば、同梱の `manifest.tsv` がそのまま使えます。

```sh
tar -xzf dev.tar.gz
npm install --prefix . --no-save --ignore-scripts chibi-runtime@0.1.0 playwright-core@1.66.0
node chibi.mjs manifest.tsv > chibi.jsonl
node chrome.mjs manifest.tsv > chrome.jsonl
node ../10-21-stt-realtime-japanese/src/run.ts --manifest manifest.tsv --language ja --provider elevenlabs --hints none --out-dir run
node elevenlabs.mjs run/elevenlabs-none.jsonl > elevenlabs.jsonl
node score.mjs > results.md
```

- Chrome 159.0.8154.108 の SpeechRecognition に、Web Audio で再生した音声トラックを渡しました。言語は ja-JP、連続認識を有効にし、quality を指定できる場合は dictation を使いました。確定した第1候補をつなげています。
- ElevenLabs Scribe v2 Realtime には日本語（ja）を指定し、16 kHz のモノラル音声を実時間で送りました。`run.ts` は出力先にある計測済みの ID を飛ばすため、毎回新しい出力先を使ってください。`elevenlabs.mjs` は確定文を順につなぎ、ID・本文・エラーを残します。
- chibi-asr は chibi-runtime 0.1.0 の int8 モデルを使いました。ElevenLabs と同じ変換処理で作った16 kHz、16 bit のモノラル PCM を1本ずつまとめて `recognize` に渡し、返り値の `sel` を採点しました。

音声の選び方も確認するには、次のコマンドで一覧を作り直せます。各文からファイル名が辞書順で先頭の録音を残し、seed 1 で40本を選びます。同梱の一覧では音声のパスを相対パスにしています。

```sh
node ../10-21-stt-realtime-japanese/src/prepare-fleurs.ts --tsv dev.tsv --audio-dir dev --count 40 --seed 1 --out selected.tsv
```

## 出典

音声と正解文は Google の [FLEURS](https://huggingface.co/datasets/google/fleurs)（ja_jp、dev、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）から抽出しました。比較表には元の正解文と各方式の認識結果を並べています。
