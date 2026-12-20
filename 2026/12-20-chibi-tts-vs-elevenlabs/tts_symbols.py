"""chibi_tts.speak が実際に音声にした記号（音素）を、読み違えたと判定した文について出す。"""
import csv
import sys
from pathlib import Path

import chibi_tts
from chibi_tts.text import reader, reading

root = Path(sys.argv[1])
ids = sys.argv[2:]
rows = {r["id"]: r for r in csv.DictReader(open(root / "sentences.tsv"), delimiter="\t")}
model = chibi_tts.load(str(root / "chibi-tts"))
yomi = reader(str(root / "chibi-yomi"), str(root / "chibi-yomi/words.tsv"))

for i in ids:
    text = rows[i]["text"]
    print(i, "reading:", reading(yomi, text))
    _, utterances = chibi_tts.speak(model, yomi, text, "yamato")
    for u in utterances:
        print(i, "symbols:", " ".join(map(str, u[1])))
