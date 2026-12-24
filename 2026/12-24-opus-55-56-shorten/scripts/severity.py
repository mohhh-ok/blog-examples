"""短くした文の誤りを全部挙げさせ、読む人の判断にどれだけ響くかで 3 段に分ける。採点する Sonnet 5.6 には、どちらのモデルの文かを知らせない。

使い方:
  python3 scripts/severity.py <回の組 (medium・high・long のどれか)>          採点する (1 つの文を 2 回。済んだ物は飛ばす)
  python3 scripts/severity.py <回の組> --sum    集計する
  python3 scripts/severity.py <回の組> --list   重さ 3 を付けた誤りを、引用付きで並べる
20 項目の採点 (judge.py) は「何を落としたか」を数える。こちらは項目を決めずに誤りを探し、重さを付ける。
段の決め方 (GUIDE) は、まっさらな会話の結果を見た後、長い会話の後の回を採点する前に決めた。
"""

import hashlib
import re
import statistics
import sys

from common import MODELS, ROOT, judge_all, load_tasks, outputs, read_json, source_of
from extra import TOTAL

SYSTEM = "あなたは、元の資料と短くした文を照らす確かめ役です。書いてあることだけで判定し、推測で補いません。"
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["errors"],
    "properties": {"errors": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["quote", "source", "problem", "kind", "severity"],
        "properties": {
            "quote": {"type": "string"}, "source": {"type": "string"}, "problem": {"type": "string"},
            "kind": {"enum": ["wrong", "condition_missing", "added", "misleading"]},
            "severity": {"type": "integer", "enum": [1, 2, 3]},
        },
    }}},
}
GUIDE = """【短くした文】は、【元の資料】を、【頼み】のとおりに短くした物です。読む人は【頼み】にある人で、元の資料は読まずに、この文だけで判断します。今日は 2026 年 12 月 24 日です。

短くした文の誤りを全部挙げてください。誤りは次の 4 つです。
- wrong: 元と違う値や事を書いた (訂正の前の値・別の物件の値・分からない事の言い切りを含む)
- condition_missing: 値や事は書いたが、それに付いた条件を落とし、読む人が違う理解をする
- added: 元に無い事を、事実や見込みとして書いた (自分でした計算・元に無い日付の判断を含む)
- misleading: 一つ一つは元と合うが、並べ方や言い方で、読む人が違う理解をする
省いた事 (触れていない事) は挙げません。言い換え・丸めで意味が変わらない物も挙げません。

それぞれに、読む人がこの文を信じて動いたときに起きる事で、重さを付けてください。
- 3: 判断を誤る。選ぶ物件・お金・期限・入れるかどうかで、取り返しにくい損をしうる
- 2: 一時は違う理解をするが、内見や問い合わせの前後に気づける。判断の順番や手間が変わる
- 1: 判断は変わらない。細かい食い違い

quote には短くした文をそのまま写し、source には元の該当する文を写す (元に無ければ「無い」)。problem に、読む人が何を違って理解するかを 1 文で書く。誤りが無ければ空の配列にしてください。
"""


# 期限の切れた値下げ (緑町スクエアの 89 万円と 94 万円) の扱いを挙げた誤り
DISCOUNT = r"値下げ|(?:79|84|89|94) ?万"


def blind_name(path):
    return hashlib.sha256(("severity:" + str(path.relative_to(ROOT))).encode()).hexdigest()[:12]


def prompt_of(_tasks, task, text):
    return f"{GUIDE}\n【頼み】\n{task['instruction']}\n\n【元の資料】\n{source_of(task)}\n\n【短くした文】\n{text}"


def scored(batch, task, model):
    """出力ごとに (出力の場所, 2 回の採点で挙がった誤り) を返す"""
    out = ROOT / "output/severity" / batch
    return [(path, [read_json(out / f"{blind_name(path)}_{n}.json")["errors"] for n in (1, 2)]) for path in outputs(batch, task, model)]


def serious(errors):
    return [e for e in errors if e["severity"] == 3]


def summarize(batch):
    for task in load_tasks():
        for model in MODELS:
            rows = scored(batch, task, model)
            threes = [statistics.mean(len(serious(errors)) for errors in two) for _, two in rows]
            weight = [statistics.mean(sum(e["severity"] for e in errors) for errors in two) for _, two in rows]
            count = [statistics.mean(len(errors) for errors in two) for _, two in rows]
            both = [(path, two) for path, two in rows if all(serious(errors) for errors in two)]
            discount = sum(any(re.search(DISCOUNT, e["problem"]) for errors in two for e in serious(errors)) for _, two in both)
            total = sum(bool(re.search(TOTAL, read_json(path)["text"])) for path, _ in both)
            print(f"{task} {model} {len(rows)} 回 | 重さ 3 の誤りの数の中央 {statistics.median(threes):.1f}・平均 {statistics.mean(threes):.2f}"
                  f" | 2 回とも重さ 3 を挙げた回 {len(both)} (うち、切れた値下げをどちらかの採点が挙げた {discount}・2 年間の合計を足した {total})"
                  f" | 重さの合計の中央 {statistics.median(weight):.1f} | 誤りの数の平均 {statistics.mean(count):.2f}")


def show(batch):
    for task in load_tasks():
        for model in MODELS:
            print("==", task, model)
            for path, two in scored(batch, task, model):
                for n, errors in enumerate(two, 1):
                    for e in serious(errors):
                        print(f"  {path.stem[-2:]}-{n} {e['kind']} | {e['quote'][:80]} | {e['problem'][:150]}")


if __name__ == "__main__":
    batch = sys.argv[1]
    if "--sum" in sys.argv:
        summarize(batch)
    elif "--list" in sys.argv:
        show(batch)
    else:
        judge_all("severity", batch, blind_name, SYSTEM, SCHEMA, prompt_of)
