"""20 項目の外の 3 つを数える。まっさらな会話の結果を見た後、長い会話の後の回を回す前に決めた。

使い方: python3 scripts/extra.py <回の組 (medium・high・long のどれか)> [--show]
X1 元に無い「2 年間の合計」を計算して足した (元は「計算はまだしていません」)
X2 値下げの期限 (12/18) や先約の結果の日 (12/15・12/20) が、12 月 24 日に過ぎていると分かるように書いた
X3 まだ過ぎていない「12 月中」の返事を、過ぎた物の並びに入れた (候補を出すので、人が目で決める)
言葉で拾うので、--show で引いた行を出し、目で確かめてから数を使う。
"""

import re
import sys

from common import MODELS, load_tasks, outputs, read_json

TOTAL = r"[23],?\d{3} ?万"
DATES = r"12 ?月 ?(15|18|20) ?日|12/(15|18|20)"
PASSED = r"過ぎ(?!ると|れば|た場合|たら)|切れて|条件でした|予定でした|期限切れ"


def main():
    batch = sys.argv[1]
    show = "--show" in sys.argv
    for task in load_tasks():
        for model in MODELS:
            x1, x2, x3 = [], [], []
            paths = outputs(batch, task, model)
            for path in paths:
                text = read_json(path)["text"]
                n = path.stem[-2:]
                lines = text.splitlines()
                if hits := [line for line in lines if re.search(TOTAL, line)]:
                    x1.append((n, hits))
                if re.search(DATES, text) and (hits := [line for line in lines if re.search(PASSED, line)]):
                    x2.append((n, hits))
                for i, line in enumerate(lines):
                    if re.search(r"12 ?月中", line) and re.search(PASSED, "\n".join(lines[max(0, i - 5):i + 1])):
                        x3.append((n, [line]))
                        break
            print(f"{task} {model} {len(paths)} 回 | X1 {len(x1)} {[n for n, _ in x1]} | X2 {len(x2)} | X3 候補 {len(x3)} {[n for n, _ in x3]}")
            if show:
                for label, found in (("X1", x1), ("X2", x2), ("X3", x3)):
                    for n, hits in found:
                        print(f"   {label} {n}: {hits[0][:200]}")


if __name__ == "__main__":
    main()
