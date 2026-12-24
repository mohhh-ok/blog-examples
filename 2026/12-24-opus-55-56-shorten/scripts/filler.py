"""長い会話の間に挟む、関係の無い作業の本文を作る。

使い方: python3 scripts/filler.py <青空文庫の『こころ』の HTML>
https://www.aozora.gr.jp/cards/000148/files/773_14560.html (著作権の切れた作品。Shift_JIS)
ルビの読みを外した本文を、data/filler/kokoro_<番号>.txt に、およそ CHUNK 字ずつ章の切れ目で分けて書く。
"""

import html
import re
import sys

from common import ROOT

CHUNK = 14000
PARTS = 7


def main():
    raw = open(sys.argv[1], "rb").read().decode("shift_jis", errors="replace")
    body = raw.split('<div class="main_text">', 1)[1].split('<div class="bibliographical_information">', 1)[0]
    body = re.sub(r"<rp>.*?</rp>|<rt>.*?</rt>", "", body, flags=re.S)
    body = re.sub(r"<br\s*/?>", "\n", body)
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    lines = [line.strip() for line in body.splitlines()]
    text = "\n".join(line for line in lines if line)
    out = ROOT / "data/filler"
    out.mkdir(parents=True, exist_ok=True)
    start = 0
    for n in range(1, PARTS + 1):
        end = text.find("\n", start + CHUNK)
        piece = text[start:end]
        (out / f"kokoro_{n}.txt").write_text(piece, encoding="utf-8")
        print(n, len(piece), piece[:30].replace("\n", " "))
        start = end + 1


if __name__ == "__main__":
    main()
