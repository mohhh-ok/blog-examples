import csv
import json
import os
import sys
import urllib.request
from pathlib import Path

root = Path(sys.argv[1])
model_id = sys.argv[2]
voice_id = sys.argv[3]
out = root / "output" / model_id
out.mkdir(parents=True, exist_ok=True)
key = os.environ["XI_KEY"]

rows = list(csv.DictReader(open(root / "sentences.tsv"), delimiter="\t"))
for r in rows:
    dest = out / f"{r['id']}.mp3"
    if dest.exists():
        continue
    body = json.dumps({"text": r["text"], "model_id": model_id, "language_code": "ja"}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    try:
        dest.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    except urllib.error.HTTPError as e:
        print(r["id"], e.code, e.read()[:300])
        raise SystemExit(1)
    print(r["id"], "ok", flush=True)
