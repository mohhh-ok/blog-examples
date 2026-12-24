"""まっさらな会話 (run.py) と同じ頼みを、長い会話の終わりに出す。

使い方:
  python3 scripts/long.py base         会話の前半をモデルごとに 1 本作る (調べを渡す → 『こころ』を 7 回まとめる)
  python3 scripts/long.py run <回数>    前半から枝分かれさせて、2 つの頼みを <回数> 回ずつ出す

前半は data/filler/ の本文を使う (scripts/filler.py で作る)。会話は claude の保存の仕組みで続けるので、
前半を作った PC の同じディレクトリ (output/long/cwd/<モデル>) から呼ぶ。枝分かれは --fork-session で、元の前半は変わらない。
済んだ回は飛ばす。
"""

import sys
import uuid

from common import MODELS, ROOT, ask, input_tokens, load_tasks, output_path, read_json, run_all, save_answer, source_of, write_json

EFFORT = "medium"
BASE = ROOT / "output/long"
FIRST = "引っ越し先の貸し事務所の調べが届きました。後で使うので、読んでおいてください。今は返事は短くてかまいません。\n\n---\n\n"
FILLER = "話は変わります。いま読んでいる小説の続きです。この部分で起きたことと、人物の気持ちの動きを、5 行ほどでまとめてください。\n\n---\n\n"
LATER = "では、最初に渡した貸し事務所の調べに戻ります。"


def base_path(model):
    return BASE / f"base_{model}.json"


def cwd_of(model):
    path = BASE / "cwd" / model
    path.mkdir(parents=True, exist_ok=True)
    return path


def build(model, turns):
    session = str(uuid.uuid4())
    log = []
    for i, prompt in enumerate(turns, 1):
        answer = ask(model, EFFORT, prompt, "--session-id" if i == 1 else "--resume", session, cwd=cwd_of(model))
        log.append({"turn": i, "input_tokens": input_tokens(answer), "text": answer["result"]})
        print(model, "往復", i, "入力", input_tokens(answer), flush=True)
    write_json(base_path(model), {"model": model, "session": session, "turns": log})


def one(path, model, session, prompt):
    save_answer(path, model, EFFORT, ask(model, EFFORT, prompt, "--resume", session, "--fork-session", "--no-session-persistence", cwd=cwd_of(model)))


def main():
    tasks = load_tasks()
    if sys.argv[1] == "base":
        turns = [FIRST + source_of(tasks["d_table"])] + [FILLER + p.read_text(encoding="utf-8") for p in sorted((ROOT / "data/filler").glob("kokoro_*.txt"))]
        run_all(build, [(model, turns) for model in MODELS if not base_path(model).exists()])
        return
    jobs = []
    for i in range(1, int(sys.argv[2]) + 1):
        for name, task in tasks.items():
            # 調べは渡し直さないので、「次の調べ」を前に渡した物を指す語に替える
            instruction = task["instruction"].replace("次の調べを", "その調べを", 1)
            assert instruction != task["instruction"], name
            jobs += [
                (path, model, read_json(base_path(model))["session"], LATER + instruction)
                for model in MODELS if not (path := output_path("long", model, name, i)).exists()
            ]
    run_all(one, jobs)


if __name__ == "__main__":
    main()
