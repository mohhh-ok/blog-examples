"""ほかのスクリプトが使う部品。claude の呼び出し・出力の読み書き・採点の回し方を 1 か所に置く。

出力は output/raw/<回の組>/<モデル>/<頼み>_<番号>.json。回の組は、まっさらな会話なら effort の名前 (medium など)、長い会話の後なら long。
"""

import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ["claude-opus-5-5", "claude-opus-5-6"]
SYSTEM = "あなたは文章を扱うアシスタントです。"
JUDGE = "claude-sonnet-5-6"
PARALLEL = 3


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def load_tasks():
    return read_json(ROOT / "data/tasks.json")


def source_of(task):
    return (ROOT / "data" / task["source"]).read_text(encoding="utf-8")


def task_name(path):
    return path.stem.rsplit("_", 1)[0]


def outputs(batch, task="*", model="*"):
    return sorted((ROOT / "output/raw" / batch).glob(f"{model}/{task}_*.json"))


def output_path(batch, model, task, i):
    folder = ROOT / "output/raw" / batch / model
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{task}_{i:02d}.json"


def ask(model, effort, prompt, *extra, system=SYSTEM, cwd=None):
    """CLAUDE.md・スキル・hook・MCP・道具を全部外して claude -p を 1 回呼ぶ。cwd が無ければ空のディレクトリから呼び、会話を保存しない"""
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY があると API の請求になるので止めた")
    if cwd is None:
        with tempfile.TemporaryDirectory() as empty:
            return ask(model, effort, prompt, "--no-session-persistence", *extra, system=system, cwd=empty)
    done = subprocess.run(
        ["claude", "-p", "--model", model, "--effort", effort, "--safe-mode", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
         "--disable-slash-commands", "--system-prompt", system, "--output-format", "json", *extra],
        input=prompt, capture_output=True, text=True, cwd=cwd, timeout=900,
    )
    if done.returncode != 0:
        raise RuntimeError(done.stderr[-500:] or done.stdout[-500:])
    answer = json.loads(done.stdout)
    used = list(answer["modelUsage"])
    if used != [model]:
        raise RuntimeError(f"別のモデルが答えた: {used}")
    return answer


def input_tokens(answer):
    usage = answer["usage"]
    return usage["input_tokens"] + usage["cache_creation_input_tokens"] + usage["cache_read_input_tokens"]


def save_answer(path, model, effort, answer):
    usage = answer["usage"]
    write_json(path, {
        "model": model, "effort": effort, "text": answer["result"], "stop_reason": answer.get("stop_reason"), "duration_ms": answer["duration_ms"],
        "output_tokens": usage["output_tokens"], "thinking_tokens": usage.get("output_tokens_details", {}).get("thinking_tokens"),
        "input_tokens": input_tokens(answer),
    })


def run_all(work, jobs):
    """jobs の 1 つずつを work(*job) で並列に回す。失敗は数えて続ける"""
    failed = 0
    with ThreadPoolExecutor(PARALLEL) as pool:
        for future in [pool.submit(work, *job) for job in jobs]:
            try:
                future.result()
            except Exception as error:
                failed += 1
                print("失敗:", str(error)[:300], flush=True)
    print(f"呼んだ {len(jobs)} 回・失敗 {failed} 回")


def judge_all(kind, batch, blind_name, system, schema, prompt_of):
    """出力 1 つを 2 回ずつ採点し、output/<kind>/<回の組>/<伏せた名前>_<1 か 2>.json に置く。済んだ物は飛ばす"""
    out = ROOT / "output" / kind / batch
    out.mkdir(parents=True, exist_ok=True)
    tasks, key, jobs = load_tasks(), {}, []
    for path in outputs(batch):
        blind = blind_name(path)
        key[blind] = str(path.relative_to(ROOT))
        prompt = prompt_of(tasks, tasks[task_name(path)], read_json(path)["text"])
        jobs += [(out / f"{blind}_{n}.json", prompt) for n in (1, 2) if not (out / f"{blind}_{n}.json").exists()]
    write_json(out / "key.json", key)

    def judge(path, prompt):
        write_json(path, ask(JUDGE, "medium", prompt, "--json-schema", json.dumps(schema), system=system)["structured_output"])

    # 伏せた名前の順に回し、モデルの順にしない
    run_all(judge, sorted(jobs, key=lambda job: job[0].name))
