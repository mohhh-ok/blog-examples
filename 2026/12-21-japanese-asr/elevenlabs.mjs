import { readFileSync } from "node:fs";
import { transcriptText } from "../10-21-stt-realtime-japanese/src/normalize.ts";

for (const line of readFileSync(process.argv[2], "utf8").trim().split("\n")) {
  const { id, provider, language, hints, segments, error } = JSON.parse(line);
  if (provider !== "elevenlabs" || language !== "ja" || hints !== "none" ||
      !segments.every(segment => typeof segment.text === "string")) {
    throw new Error(`Unexpected recording: ${id}`);
  }
  const text = transcriptText(segments);
  console.log(JSON.stringify({ id, text, error }));
}
