"""glyphs.json.gz を作り直す（使う文字を増やすときだけ使う）。

    pip install fonttools
    python3 generator/build_glyphs.py HackGen-Regular.ttf HackGen-Bold.ttf

HackGen: https://github.com/yuru7/HackGen/releases
"""
import gzip
import json
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

LATIN = {chr(c) for c in (*range(0x20, 0x7F), *range(0xA1, 0x100))} | set("–—‘’“”…•→×")


def japanese():
    """About に何が来てもいいように、JIS X 0208 の全部。"""
    found = set()
    for high in range(0xA1, 0xFF):
        for low in range(0xA1, 0xFF):
            try:
                found.add(bytes((high, low)).decode("euc_jp"))
            except UnicodeDecodeError:
                pass
    return found


def outlines(path, chars):
    font = TTFont(path)
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    scale = 1000 / font["head"].unitsPerEm
    table = {}
    for char in sorted(chars):
        if ord(char) not in cmap:
            continue
        glyph = glyphs[cmap[ord(char)]]
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyph.draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        table[char] = [round(glyph.width * scale), pen.getCommands()]
    return table


fonts = {"400": outlines(sys.argv[1], LATIN | japanese()), "700": outlines(sys.argv[2], LATIN)}
text = json.dumps(fonts, ensure_ascii=False, separators=(",", ":"))
(Path(__file__).parent / "glyphs.json.gz").write_bytes(gzip.compress(text.encode(), 9, mtime=0))
print({name: len(table) for name, table in fonts.items()})
