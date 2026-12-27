// node prepare.mjs <FLEURS の test.tsv と test/、dev/ がある場所> <作る音声の置き場>
// manifests/ に、測る音声の一覧 (id, wav, 正解文) を 3 つ作る。短い質問は macOS の say で読み上げる
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const [data, audio] = process.argv.slice(2).map((p) => resolve(p));
if (!audio) throw new Error("使い方: prepare.mjs <FLEURS の場所> <作る音声の置き場>");
const VOICES = ["Kyoko", "Reed (日本語（日本）)"];
const lines = (path) => readFileSync(path, "utf8").trim().split("\n");
mkdirSync("manifests", { recursive: true });
mkdirSync(audio, { recursive: true });
const save = (name, rows) => writeFileSync(`manifests/${name}.tsv`, rows.map((r) => r.join("\t")).join("\n") + "\n");

save("fleurs-test", lines(`${data}/test.tsv`).map((l) => l.split("\t")).map(([, file, text]) => [file.replace(".wav", ""), `${data}/test/${file}`, text]));
save("fleurs-dev40", lines("../12-21-japanese-asr/manifest.tsv").slice(1).map((l) => l.split("\t")).map(([id, text, , file]) => [id, `${data}/${file}`, text]));
save("questions", VOICES.flatMap((voice, v) => lines("questions.txt").map((text, i) => {
  const base = `${audio}/${v}-${i}`;
  execFileSync("say", ["-v", voice, "-o", `${base}.aiff`, text]);
  // 語の頭が欠けないように、前後へ無音を足す
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", `${base}.aiff`, "-af", "adelay=400:all=1,apad=pad_dur=0.5", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", `${base}.wav`]);
  return [`${voice.split(" ")[0]}-${i + 1}`, `${base}.wav`, text];
})));
