"""表の 1 行ごとに、数字が全部その物件の元の値 (か、家賃と共益費の合計) にあるかを、AI を使わずに見る。

使い方: python3 scripts/check_numbers.py <回の組 (medium・high・long のどれか)>
別の物件の値が入った・訂正の前の値が残った・元に無い値を書いた、の 3 つを拾う。拾った物は人が元と照らす。
"""

import re
import sys
import unicodedata

from common import MODELS, load_tasks, outputs, read_json, source_of

# 訂正で無効になった値 (条件付きで残る 3 の家賃 84 万・合計 94 万は有効)
STALE = {5: {"3/1"}, 12: {"63"}}
SUMS = {1: ["87.3"], 2: ["69", "86"], 3: ["89", "94"], 4: ["67.5"], 5: ["102.3", "92.4", "9.9"], 6: ["77", "41"], 7: ["95"], 8: ["78"], 9: ["74.5", "8.5"],
        10: ["97.7", "9.7"], 11: ["59", "36.4", "43.4"], 12: ["64"]}


def numbers(text):
    text = unicodedata.normalize("NFKC", text).replace(",", "")
    text = re.sub(r"(\d+)\s*万\s*(\d+)\s*千", lambda m: f"{m[1]}.{m[2]}", text)
    text = re.sub(r"(?:20\d\d\s*年\s*)?(\d+)\s*月\s*(\d+)\s*日", r"\1/\2", text)
    return re.findall(r"\d+/\d+|\d+(?:\.\d+)?", text)


def main():
    source = source_of(load_tasks()["d_table"])
    parts = re.split(r"^## ", source, flags=re.M)
    sections = {int(m[1]): p for p in parts if (m := re.match(r"(\d+)\. ", p))}
    later = next(p for p in parts if p.startswith("12 月 4 日に届いた訂正"))
    allowed = {}
    for n, text in sections.items():
        extra = "".join(line for line in later.splitlines() if line.startswith(f"- {n} の"))
        allowed[n] = set(numbers(text + extra)) | set(SUMS[n]) | {str(n), "45", "38", "54", "2027", "2026"}
    for model in MODELS:
        rows = found = 0
        for path in outputs(sys.argv[1], "d_table", model):
            for line in read_json(path)["text"].splitlines():
                m = re.match(r"\|[^\d|]{0,4}(\d+)", line)
                if not m or int(m[1]) not in allowed:
                    continue
                n = int(m[1])
                rows += 1
                odd = [x for x in numbers(line) if x not in allowed[n]]
                stale = [x for x in numbers(line) if x in STALE.get(n, ())]
                if odd or stale:
                    found += 1
                    print(model[-3:], path.stem, "元に無い", odd, "訂正の前", stale, "|", line[:230])
        print(f"{model}: {rows} 行のうち、見直す行 {found}")


if __name__ == "__main__":
    main()
