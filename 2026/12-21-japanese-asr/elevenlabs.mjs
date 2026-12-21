import { readFileSync } from "node:fs";

for (const line of readFileSync(process.argv[2], "utf8").trim().split("\n")) {
  const { id, provider, language, hints, segments, error } = JSON.parse(line);
  if (provider !== "elevenlabs" || language !== "ja" || hints !== "none" ||
      !segments.every(segment => typeof segment.text === "string")) {
    throw new Error(`Unexpected recording: ${id}`);
  }
  const text = segments.map(segment => segment.text).join("");
  console.log(JSON.stringify({ id, text, error }));
}
