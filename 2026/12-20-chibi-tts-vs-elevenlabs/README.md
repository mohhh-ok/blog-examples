# chibi-tts と ElevenLabs eleven_v4 の日本語の読みの比較

記事: https://mohhh-ok.github.io/blog/posts/2026/12-20-aichibi-ttsとelevenlabs-v4の漢字の読みを30文で比べた/

読み分けが要る 30 文（`sentences.tsv`）を chibi-tts（声 yamato）と ElevenLabs `eleven_v4`（`language_code: ja`）で読ませ、両方の音声を同じ音素認識モデル（prj-beatrice/japanese-hubert-base-phoneme-ctc-v4）でかなに起こして、判定する語の読みを比べました。判定は `verdict.json`。

## ファイル

- `sentences.tsv` — 30 文と、判定する語の正しい読み
- `run_chibi.py` — chibi-tts で合成し、chibi-yomi の読みを `output/chibi_yomi.json` に出す
- `run_eleven.py` — ElevenLabs で合成する（引数: このフォルダ、model_id、voice_id。鍵は環境変数 `XI_KEY`）
- `recognize.py` — 音声を音素認識でかなに起こし `output/phonemes.json` に出す。頭に 1 秒の無音を足さないと、このモデルは文頭の 1〜2 語を落とす
- `tts_symbols.py` — chibi-tts が実際に音声にした音素を出す
- `try_kana.py` — 読み違えた語を文の中でかなに書き換えると chibi-yomi の読みが直るかを見る（chibi-yomi の辞書に足せるのは英字 4 文字以上の語と英語の句だけで、漢字の語は足せない）
- `output/chibi/*.wav`・`output/eleven_v4/*.mp3` — 生成した音声
- `kana/` — ElevenLabs が読み違えた語をかなに書き換えた 6 文と、その音声・書き起こし（`run_eleven.py kana eleven_v4 <voice_id>`、`recognize.py kana eleven_v4` で作った）

## 動かし方

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python git+https://github.com/simulacra-inc/chibi-yomi git+https://github.com/simulacra-inc/chibi-tts soundfile transformers librosa "huggingface_hub[cli]"
.venv/bin/hf download simulacra-inc/chibi-tts model.safetensors config.json --local-dir chibi-tts
.venv/bin/hf download simulacra-inc/chibi-yomi model.safetensors config.json words.tsv --local-dir chibi-yomi
.venv/bin/python run_chibi.py .
XI_KEY=... python3 run_eleven.py . eleven_v4 <日本語の voice_id>
.venv/bin/python recognize.py . chibi eleven_v4   # 渡したフォルダの分だけで phonemes.json を書き直す
.venv/bin/python tts_symbols.py . 06 12 17        # 文の id を並べる
.venv/bin/python try_kana.py chibi-yomi
```
