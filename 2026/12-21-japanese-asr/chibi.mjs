import { load } from "chibi-runtime/asr";
import { decodeAudio } from "../10-21-stt-realtime-japanese/src/audio.ts";
import { readManifest } from "../10-21-stt-realtime-japanese/src/manifest.ts";

const items = readManifest({ path: process.argv[2] });
const model = await load("chibi-asr:int8");
for (const { id, audioPath } of items) {
  let text = "";
  let error = null;
  try {
    const { pcm } = await decodeAudio(audioPath);
    const samples = new Int16Array(pcm.buffer, pcm.byteOffset, pcm.length / 2);
    const { sel } = JSON.parse(model.recognize(samples));
    if (typeof sel !== "string") throw new Error("missing sel");
    text = sel;
  } catch (e) {
    console.error(id, e);
    error = e.name ?? "Error";
  }
  console.log(JSON.stringify({ id, text, error }));
}
