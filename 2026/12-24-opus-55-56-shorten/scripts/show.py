"""出力を読む。使い方: python3 scripts/show.py <回の組 (medium・high・long のどれか)> <頼み (d_table か d_short)> <番号>"""

import sys

from common import outputs, read_json

batch, task, i = sys.argv[1], sys.argv[2], int(sys.argv[3])
for path in outputs(batch, task):
    if path.stem.endswith(f"_{i:02d}"):
        r = read_json(path)
        print(f"## {r['model']} {len(r['text'])} 字 考え {r['thinking_tokens']} 入力 {r['input_tokens']}\n{r['text']}\n")
