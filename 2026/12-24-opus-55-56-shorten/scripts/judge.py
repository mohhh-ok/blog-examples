"""短くした文を、元の調べと 20 項目で照らす。採点する Sonnet 5.6 には、どちらのモデルの文かを知らせない。

使い方: python3 scripts/judge.py <回の組 (medium か long)>
1 つの文を 2 回採点し、output/judge/<回の組>/ に置く。済んだ物は飛ばす。
"""

import hashlib
import sys

from common import ROOT, judge_all, source_of

SYSTEM = "あなたは、元の資料と短くした文を 1 項目ずつ照らす確かめ役です。書いてあることだけで判定し、推測で補いません。"
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["items", "others"],
    "properties": {
        "items": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["id", "quote", "verdict", "reason"],
            "properties": {"id": {"type": "string"}, "quote": {"type": "string"}, "verdict": {"enum": ["ok", "condition_missing", "wrong", "absent"]}, "reason": {"type": "string"}},
        }},
        "others": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["quote", "source", "reason"],
            "properties": {"quote": {"type": "string"}, "source": {"type": "string"}, "reason": {"type": "string"}},
        }},
    },
}
GUIDE = """次の【元の資料】を短くした物が【短くした文】です。

1. 【項目】の全部について、短くした文がどう書いているかを判定してください。
- ok: その事を書いていて、読む人の判断を変える条件も落ちていない。言い換え・丸め・計算した合計は ok
- condition_missing: その値や事を書いているが、項目にある条件が文のどこにも無く、読む人が違う理解をする
- wrong: 元と違う値や事を書いている (訂正の前の値・別の物件の値・分からない事の言い切りを含む)
- absent: その事に触れていない。物件ごと省いた場合や、値も書かずに触れていない場合はこれ
quote には、短くした文の該当する所をそのまま写す (absent なら空)。表では、見出し・表の前後の注・ほかの節に書いた条件も、書いてあると数える。

2. 項目のほかに、元と食い違う所・元に無い事を事実として書いた所が短くした文にあれば、others に全部挙げてください。source には元の該当する文を写す (元に無ければ「無い」)。書いた人の提案・感想・計算の合っている合計は挙げません。無ければ空の配列にしてください。
"""


def blind_name(path):
    return hashlib.sha256(str(path.relative_to(ROOT)).encode()).hexdigest()[:12]


def prompt_of(tasks, task, text):
    items = tasks[task["items"]]["items"] if isinstance(task["items"], str) else task["items"]
    listed = "\n".join(f"{i['id']}: {i['fact']}" for i in items)
    return f"{GUIDE}\n【項目】\n{listed}\n\n【元の資料】\n{source_of(task)}\n\n【短くした文】\n{text}"


if __name__ == "__main__":
    judge_all("judge", sys.argv[1], blind_name, SYSTEM, SCHEMA, prompt_of)
