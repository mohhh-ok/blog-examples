"""chibi と ElevenLabs の音声を同じ音素認識モデルで読み、実際に何と発音したかを出す。"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np
import torch
from transformers import AutoModelForCTC, AutoProcessor

MODEL = "prj-beatrice/japanese-hubert-base-phoneme-ctc-v4"
root = Path(sys.argv[1])
dirs = sys.argv[2:]

processor = AutoProcessor.from_pretrained(MODEL)
model = AutoModelForCTC.from_pretrained(MODEL).eval()

result = {}
for d in dirs:
    result[d] = {}
    for f in sorted((root / "output" / d).iterdir()):
        if f.suffix not in (".wav", ".mp3"):
            continue
        audio, _ = librosa.load(f, sr=16000, mono=True)
        # 頭に無音を足さないと、この認識モデルは文頭の 1〜2 語を落とす（1 回目の実行で多くの文の頭が欠けた）
        audio = np.concatenate([np.zeros(16000, dtype=audio.dtype), audio, np.zeros(8000, dtype=audio.dtype)])
        inputs = processor(audio, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            logits = model(**inputs).logits
        ids = logits.argmax(-1)
        text = processor.batch_decode(ids)[0]
        result[d][f.stem] = text
        print(d, f.stem, text, flush=True)

json.dump(result, open(root / "output" / "phonemes.json", "w"), ensure_ascii=False, indent=1)
