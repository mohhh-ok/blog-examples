"""まっさらな会話で、長文を短くする頼みを、claude -p で 2 つのモデルに同じ回数だけ出す。

使い方: python3 scripts/run.py <1 組あたりの回数> [effort (既定は medium)]
済んだ回は飛ばすので、途中で止まっても同じコマンドで続きから回る。
"""

import sys

from common import MODELS, ask, load_tasks, output_path, run_all, save_answer, source_of


def main():
    times = int(sys.argv[1])
    effort = sys.argv[2] if len(sys.argv) > 2 else "medium"

    def one(path, model, prompt):
        save_answer(path, model, effort, ask(model, effort, prompt))

    # モデルを交互に並べ、時間帯の差が片方に寄らないようにする
    jobs = [
        (path, model, task["instruction"] + "\n\n---\n\n" + source_of(task))
        for i in range(1, times + 1) for name, task in load_tasks().items() for model in MODELS
        if not (path := output_path(effort, model, name, i)).exists()
    ]
    run_all(one, jobs)


if __name__ == "__main__":
    main()
