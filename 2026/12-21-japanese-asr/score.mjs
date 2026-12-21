import { readFileSync } from "node:fs";
import { readManifest } from "../10-21-stt-realtime-japanese/src/manifest.ts";
import { editDistance, normalizeText, splitGraphemes } from "../10-21-stt-realtime-japanese/src/normalize.ts";

const chars = text => splitGraphemes(normalizeText(text, "ja"), "ja");
const items = readManifest({ path: "manifest.tsv" });
const ids = new Set(items.map(item => item.id));
if (items.length !== 40 || ids.size !== items.length) throw new Error("Expected 40 distinct IDs");

function readResults(path) {
  const rows = new Map();
  for (const line of readFileSync(path, "utf8").trim().split("\n")) {
    const { id, text, error } = JSON.parse(line);
    if (!ids.has(id) || rows.has(id) || typeof text !== "string" ||
        !(error === null || typeof error === "string")) throw new Error(`${path}: invalid or duplicate row ${id}`);
    rows.set(id, { text, error });
  }
  for (const id of ids) if (!rows.has(id)) throw new Error(`${path}: missing ${id}`);
  return rows;
}

const files = { Chrome: "chrome.jsonl", ElevenLabs: "elevenlabs.jsonl", "chibi-asr": "chibi.jsonl" };
const names = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(files);
const details = [];
const summary = [];
for (const name of names) {
  const rows = readResults(files[name]);
  let edits = 0, total = 0, exact = 0, errors = 0, empty = 0;
  for (const { id, text: reference } of items) {
    const { text, error } = rows.get(id);
    const ref = chars(reference);
    const hyp = chars(text);
    const distance = editDistance(ref, hyp);
    edits += distance;
    total += ref.length;
    if (distance === 0) exact++;
    if (error !== null) errors++;
    if (!hyp.length) empty++;
    details.push({ id, name, length: hyp.length, distance, error, text });
  }
  summary.push([name, (100 * edits / total).toFixed(2) + "%", edits, total, exact, errors, empty]);
}

function row(...cells) {
  console.log("| " + cells.map(x => String(x).replaceAll("|", "&#124;").replace(/\r?\n/g, "<br>")).join(" | ") + " |");
}

console.log("# 日本語音声40本の認識結果\n");
row("方式", "文字誤り率", "編集距離の合計", "正解の総文字数", "全文一致（本）", "エラー（本）", "空（本）");
row("---", "---:", "---:", "---:", "---:", "---:", "---:");
for (const values of summary) row(...values);
console.log("\n文字数と編集距離は正規化後の値です。各文の表には正規化前の文字列を載せています。[採点方法と出典](README.md)");
for (const { id, text } of items) {
  console.log(`\n## ID ${id}\n`);
  row("方式", "文字数", "編集距離", "エラー", "本文");
  row("---", "---:", "---:", "---", "---");
  row("正解", chars(text).length, "—", "—", text);
  for (const result of details.filter(d => d.id === id)) {
    row(result.name, result.length, result.distance, result.error ?? "—", result.text);
  }
}
