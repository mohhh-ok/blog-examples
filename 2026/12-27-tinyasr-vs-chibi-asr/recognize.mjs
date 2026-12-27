// node recognize.mjs <chibi|tiny> <manifest.tsv: id, wav, 正解文> <出力.jsonl> [分担の番号 分担の数]
// 環境変数 TAIL に秒を入れると、録音の後ろにその長さの無音を足して渡す。
// wav は 16 kHz モノラル。1 本ずつ丸ごと渡し、確定した文と認識にかかった時間を残す
import { readFileSync, writeFileSync } from "node:fs";

const [which, manifest, out, part = "0", parts = "1"] = process.argv.slice(2);
if (!["chibi", "tiny"].includes(which) || !out) throw new Error("使い方: recognize.mjs <chibi|tiny> <manifest.tsv> <出力.jsonl> [番号 数]");
const MODEL_DIR = new URL("./model/", import.meta.url);
const BEAM = 4;

function readWav(path) {
  const b = readFileSync(path);
  let format, rate, channels, bits;
  for (let at = 12; at + 8 <= b.length; ) {
    const id = b.toString("latin1", at, at + 4);
    const size = b.readUInt32LE(at + 4);
    const p = at + 8;
    if (id === "fmt ") {
      format = b.readUInt16LE(p);
      channels = b.readUInt16LE(p + 2);
      rate = b.readUInt32LE(p + 4);
      bits = b.readUInt16LE(p + 14);
    }
    if (id === "data") {
      if (rate !== 16000 || channels !== 1) throw new Error(`${path}: 16 kHz モノラルではない`);
      const data = b.subarray(p, Math.min(p + size, b.length));
      const float = format !== 1 && bits === 32;
      return Float32Array.from({ length: Math.floor(data.length / (bits / 8)) }, (_, i) => (float ? data.readFloatLE(i * 4) : data.readInt16LE(i * 2) / 32768));
    }
    at = p + size + (size & 1);
  }
  throw new Error(`${path}: 音声が無い`);
}

async function chibi() {
  const { load } = await import("chibi-runtime/asr");
  const model = await load("chibi-asr");
  return (samples) => {
    const pcm = Int16Array.from(samples, (v) => Math.max(-32768, Math.min(32767, Math.round(v * 32768))));
    const start = performance.now();
    const { sel } = JSON.parse(model.recognize(pcm));
    return { text: sel, ms: performance.now() - start };
  };
}

function tiny() {
  const read = (name) => readFileSync(new URL(name, MODEL_DIR));
  const wasm = new WebAssembly.Module(read("tinyasr-relaxed.wasm"));
  const x = new WebAssembly.Instance(wasm, { env: { now: () => performance.now() / 1000 } }).exports;
  // メモリは認識の途中で伸びて buffer が替わるので、使うたびに取り直す
  const memory = () => new Uint8Array(x.memory.buffer);
  const text = (p) => Buffer.from(memory().slice(p, memory().indexOf(0, p))).toString("utf8");
  const put = (bytes) => {
    const p = x.tinyasr_alloc(bytes.length);
    memory().set(bytes, p);
    return p;
  };
  const error = x.tinyasr_alloc(512);
  const asr = read("ja.tzf");
  const vad = read("silero_vad.onnx");
  const model = x.tinyasr_load(put(asr), asr.length, put(vad), vad.length, error, 512);
  if (!model) throw new Error(text(error));
  const lang = put(Buffer.from("ja\0"));
  return (samples) => {
    const p = x.tinyasr_alloc(samples.length * 4);
    new Float32Array(x.memory.buffer, p, samples.length).set(samples);
    const start = performance.now();
    const file = x.tinyasr_file_new(model, lang, BEAM, error, 512);
    if (!file) throw new Error(text(error));
    const words = [];
    const drain = () => {
      for (let r; (r = x.tinyasr_file_next(file)); ) words.push(...JSON.parse(text(r)));
    };
    x.tinyasr_file_push(file, p, samples.length);
    drain();
    x.tinyasr_file_finish(file);
    drain();
    const ms = performance.now() - start;
    x.tinyasr_file_free(file);
    x.tinyasr_dealloc(p, samples.length * 4);
    return { text: words.map((w) => w.text).join(""), ms };
  };
}

const recognize = which === "chibi" ? await chibi() : tiny();
const items = readFileSync(manifest, "utf8").trim().split("\n").map((l) => l.split("\t")).filter((_, i) => i % Number(parts) === Number(part));
const rows = items.map(([id, wav]) => {
  const recorded = readWav(wav);
  const samples = new Float32Array(recorded.length + Number(process.env.TAIL ?? 0) * 16000);
  samples.set(recorded);
  const { text, ms } = recognize(samples);
  return { id, text, seconds: samples.length / 16000, ms: Math.round(ms) };
});
writeFileSync(out, rows.map((r) => JSON.stringify(r)).join("\n") + "\n");
const seconds = rows.reduce((n, r) => n + r.seconds, 0);
console.log(`${which}: ${rows.length} 本・${seconds.toFixed(0)} 秒の音声を ${((seconds * 1000) / rows.reduce((n, r) => n + r.ms, 0)).toFixed(1)} 倍速`);
process.exit(0);
