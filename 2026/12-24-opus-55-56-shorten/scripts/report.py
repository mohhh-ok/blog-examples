"""採点を集計する。使い方: python3 scripts/report.py <回の組 (medium か long)> [--list]

2 回の採点が同じだった判定だけを数え、割れた物は別に出す。--list は、割れた物と、誤り・条件の抜けの全部を引用付きで出す (人が元と照らすため)。
"""

import collections
import statistics
import sys

from common import MODELS, ROOT, load_tasks, outputs, read_json, task_name

VERDICTS = ["ok", "condition_missing", "wrong", "absent"]


def main():
    batch = sys.argv[1]
    out = ROOT / "output/judge" / batch
    key = read_json(out / "key.json")
    counts = collections.defaultdict(collections.Counter)
    lines, others = [], collections.defaultdict(list)
    for blind, raw in sorted(key.items(), key=lambda kv: kv[1]):
        model, stem = raw.split("/")[-2], raw.split("/")[-1][:-5]
        name = task_name(ROOT / raw)
        judged = [read_json(out / f"{blind}_{n}.json") for n in (1, 2)]
        first, second = ({i["id"]: i for i in j["items"]} for j in judged)
        for item in first:
            a, b = first[item], second.get(item, {"verdict": "missing", "quote": "", "reason": ""})
            verdict = a["verdict"] if a["verdict"] == b["verdict"] else "split"
            counts[(name, model)][verdict] += 1
            if verdict not in ("ok", "absent"):
                lines.append(f"{verdict} | {model} {stem} {item} | {a['verdict']}/{b['verdict']} | {a['quote'][:160]} | {a['reason'][:160]} // {b['reason'][:160]}")
        for n, j in enumerate(judged, 1):
            for o in j["others"]:
                others[(name, model)].append(f"other{n} | {model} {stem} | {o['quote'][:160]} | 元: {o['source'][:140]} | {o['reason'][:160]}")
    for name in load_tasks():
        for model in MODELS:
            rows = [read_json(p) for p in outputs(batch, name, model)]
            c = counts[(name, model)]
            print(f"{name} {model} 回数 {len(rows)} | " + " ".join(f"{v} {c[v]}" for v in [*VERDICTS, "split"]) + f" | ほかの指摘 {len(others[(name, model)])}"
                  f" | 考えた量の中央 {statistics.median(r['thinking_tokens'] for r in rows):.0f} | 秒の中央 {statistics.median(r['duration_ms'] for r in rows) / 1000:.0f}")
    if "--list" in sys.argv:
        print("\n".join(sorted(lines)))
        print("\n".join(line for group in others.values() for line in group))


if __name__ == "__main__":
    main()
