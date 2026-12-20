"""漢字の語は辞書に足せない（英字の語と句だけ）ので、文の中でかなに書き換えて渡すと読みが直るかを確かめる。"""
import sys

import chibi_yomi

r = chibi_yomi.load(sys.argv[1])
r.set_dictionary(chibi_yomi.WORDS)
for text in (
    "秋葉原から日暮里を経て、御徒町へ向かった。",
    "秋葉原から日暮里を経て、おかちまちへ向かった。",
    "生物は早めに冷蔵庫へ入れてください。",
    "なまものは早めに冷蔵庫へ入れてください。",
):
    print(text, r.read(text).tokens)
