"""字数を、改行・空白・記号込みと、それらを除いた数の両方で出す。使い方: python3 scripts/length.py <回の組 (medium・high・long のどれか)>"""

import re
import statistics
import sys

from common import MODELS, load_tasks, outputs, read_json

batch = sys.argv[1]
for name, task in load_tasks().items():
    for model in MODELS:
        texts = [read_json(path)["text"] for path in outputs(batch, name, model)]
        counts = {"記号込み": [len(t) for t in texts], "記号抜き": [len(re.sub(r"[\s|*#]|-{3,}|^- ", "", t, flags=re.M)) for t in texts]}
        shown = [f"{label} 中央 {statistics.median(n):.0f} ({min(n)}〜{max(n)}) 超え {sum(x > task['limit'] for x in n)}/{len(n)}" for label, n in counts.items()]
        print(name, model[-3:], f"上限 {task['limit']} | " + " | ".join(shown))
