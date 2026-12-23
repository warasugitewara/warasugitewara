"""glyphs.json を作り直す（使う文字を増やすときだけ使う）。

    pip install fonttools
    python3 generator/build_glyphs.py DotGothic16-Regular.ttf HackGen-Regular.ttf

DotGothic16: https://github.com/fontworks-fonts/DotGothic16
HackGen:     https://github.com/yuru7/HackGen/releases
"""
import json
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# 英語表示に要る文字だけ。絵文字や日本語は持たない
CHARS = [chr(c) for c in (*range(0x20, 0x7F), *range(0xA1, 0x100))] + list("–—‘’“”…•→×")


def outlines(path):
    font = TTFont(path)
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    scale = 1000 / font["head"].unitsPerEm
    table = {}
    for char in CHARS:
        if ord(char) not in cmap:
            continue
        glyph = glyphs[cmap[ord(char)]]
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyph.draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        table[char] = [round(glyph.width * scale), pen.getCommands()]
    return table


fonts = {"pixel": outlines(sys.argv[1]), "body": outlines(sys.argv[2])}
rows = ",\n".join(
    f'"{name}":{{\n' + ",\n".join(f"{json.dumps(k, ensure_ascii=False)}:{json.dumps(v)}" for k, v in table.items()) + "\n}"
    for name, table in fonts.items()
)
(Path(__file__).parent / "glyphs.json").write_text("{" + rows + "}\n", encoding="utf-8")
print({name: len(table) for name, table in fonts.items()})
