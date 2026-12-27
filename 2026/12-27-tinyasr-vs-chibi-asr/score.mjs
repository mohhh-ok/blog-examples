// node score.mjs > results.md  保存した認識結果を採点する。正規化と編集距離は前の比較と同じ物を使う
import { readFileSync } from "node:fs";
import { editDistance, normalizeText, splitGraphemes } from "../10-21-stt-realtime-japanese/src/normalize.ts";

const chars = (text) => splitGraphemes(normalizeText(text, "ja"), "ja");
const lines = (path) => readFileSync(path, "utf8").trim().split("\n");
const SETS = { "fleurs-test": "FLEURS test の朗読 650 本", "fleurs-dev40": "前の記事と同じ朗読 40 本", questions: "短い質問 60 本（合成音声）" };
const MODELS = { tiny: "TinyASR", chibi: "chibi-asr" };
const details = [];

console.log("# 認識結果\n\n| 音声 | 方式 | 文字誤り率 | 修正回数 | 正解の文字数 | 全文一致 | 空 | 速さ |\n| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |");
for (const [set, title] of Object.entries(SETS)) {
  const items = lines(`manifests/${set}.tsv`).map((l) => l.split("\t"));
  const distances = {};
  const texts = {};
  for (const [model, name] of Object.entries(MODELS)) {
    const rows = new Map(lines(`results/${set}-${model}.jsonl`).map((l) => JSON.parse(l)).map((r) => [r.id, r]));
    if (rows.size !== items.length) throw new Error(`${set} ${model}: ${rows.size}/${items.length} 本`);
    let total = 0;
    distances[model] = items.map(([id, , ref]) => {
      const r = chars(ref);
      total += r.length;
      return editDistance(r, chars(rows.get(id).text));
    });
    texts[model] = items.map(([id]) => rows.get(id).text);
    const edits = distances[model].reduce((a, b) => a + b, 0);
    const all = [...rows.values()];
    const speed = (all.reduce((n, r) => n + r.seconds, 0) * 1000) / all.reduce((n, r) => n + r.ms, 0);
    console.log(`| ${title} | ${name} | ${((100 * edits) / total).toFixed(2)}% | ${edits} | ${total} | ${distances[model].filter((d) => d === 0).length} | ${all.filter((r) => !r.text).length} | ${speed.toFixed(1)} 倍速 |`);
  }
  const wins = (a, b) => items.filter((_, i) => distances[a][i] < distances[b][i]).length;
  details.push(`\n## ${title}\n\n修正が少なかったのは TinyASR ${wins("tiny", "chibi")} 本、chibi-asr ${wins("chibi", "tiny")} 本。同じ回数は ${items.length - wins("tiny", "chibi") - wins("chibi", "tiny")} 本。\n\n| ID | 正解 | TinyASR | 修正 | chibi-asr | 修正 |\n| --- | --- | --- | ---: | --- | ---: |`);
  items.forEach(([id, , ref], i) => details.push(`| ${id} | ${ref} | ${texts.tiny[i]} | ${distances.tiny[i]} | ${texts.chibi[i]} | ${distances.chibi[i]} |`));
}
console.log("\nFLEURS test の速さは 3 本を同時に動かして測った値です。\n" + details.join("\n"));
