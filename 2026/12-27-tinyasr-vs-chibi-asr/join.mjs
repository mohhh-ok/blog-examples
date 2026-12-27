// node join.mjs <manifest.tsv> <出力.wav>  一覧の音声を 1 本につなぐ。長い録音での速さを測るのに使う
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";

const [manifest, out] = process.argv.slice(2);
const files = readFileSync(manifest, "utf8").trim().split("\n").map((l) => l.split("\t")[1]);
execFileSync("ffmpeg", ["-v", "error", "-y", ...files.flatMap((f) => ["-i", f]), "-filter_complex", `concat=n=${files.length}:v=0:a=1`, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", out]);
writeFileSync("manifests/joined.tsv", `joined\t${out}\t\n`);
