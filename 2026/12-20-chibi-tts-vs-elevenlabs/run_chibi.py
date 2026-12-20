import csv
import json
import sys
from pathlib import Path

import soundfile
import chibi_tts
import chibi_yomi
from chibi_tts.text import reader

root = Path(sys.argv[1])
out = root / "output" / "chibi"
out.mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader(open(root / "sentences.tsv"), delimiter="\t"))
model = chibi_tts.load(str(root / "chibi-tts"))
yomi = reader(str(root / "chibi-yomi"), str(root / "chibi-yomi/words.tsv"))
yreader = chibi_yomi.load(str(root / "chibi-yomi"))
yreader.set_dictionary(chibi_yomi.WORDS)

result = {}
for r in rows:
    tokens = yreader.read(r["text"]).tokens
    wave, _ = chibi_tts.speak(model, yomi, r["text"], "yamato")
    soundfile.write(out / f"{r['id']}.wav", wave.numpy(), 24000)
    result[r["id"]] = tokens
    print(r["id"], tokens, flush=True)

json.dump(result, open(root / "output" / "chibi_yomi.json", "w"), ensure_ascii=False, indent=1)
