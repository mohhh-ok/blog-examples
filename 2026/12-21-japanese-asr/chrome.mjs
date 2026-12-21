// npm install playwright-core@1.66.0
// node chrome.mjs manifest.tsv > chrome.jsonl
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { readManifest } from "../10-21-stt-realtime-japanese/src/manifest.ts";

const { chromium } = createRequire(import.meta.url)("playwright-core");
const items = readManifest({ path: process.argv[2] });
const browser = await chromium.launch({ channel: "chrome", headless: true,
  args: ["--autoplay-policy=no-user-gesture-required", "--use-fake-device-for-media-stream"] });
try {
  console.error("Chrome", browser.version());
  const page = await browser.newPage({ permissions: ["microphone"] });
  await page.route("http://localhost/", route => route.fulfill({ contentType: "text/html", body: "<title>ASR</title>" }));
  await page.goto("http://localhost/");
  for (const { id, audioPath } of items) {
    const wav = readFileSync(audioPath).toString("base64");
    const result = await page.evaluate(recognize, wav);
    console.log(JSON.stringify({ id, ...result }));
    console.error(new Date().toISOString(), id, result.error ?? result.text.length);
  }
} finally {
  await browser.close();
}

async function recognize(wav) {
  const context = new AudioContext({ sampleRate: 16000 });
  try {
    await context.resume();
    const source = context.createBufferSource();
    source.buffer = await context.decodeAudioData(Uint8Array.fromBase64(wav).buffer);
    const output = context.createMediaStreamDestination();
    output.channelCount = 1;
    source.connect(output);
    const rec = new (window.SpeechRecognition ?? window.webkitSpeechRecognition)();
    rec.lang = "ja-JP";
    rec.continuous = true;
    if ("quality" in rec) rec.quality = "dictation";
    return await new Promise(resolve => {
      let text = "";
      let error = null;
      let played = false;
      let stop;
      const timeout = setTimeout(() => {
        resolve({ text, error: error ?? "timeout" });
        rec.abort();
      }, source.buffer.duration * 1000 + 15000);
      rec.onresult = event => {
        text = Array.from(event.results).filter(r => r.isFinal).map(r => r[0].transcript).join("");
      };
      rec.onerror = event => { error = event.error; };
      rec.onend = () => {
        clearTimeout(timeout);
        clearTimeout(stop);
        resolve({ text, error: error ?? (played ? null : "early-end") });
      };
      rec.onstart = () => source.start(context.currentTime + 0.5);
      source.onended = () => {
        played = true;
        stop = setTimeout(() => rec.stop(), 1500);
      };
      rec.start(output.stream.getAudioTracks()[0]);
    });
  } finally {
    await context.close();
  }
}
