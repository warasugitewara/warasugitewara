"""部屋の絵を切り抜くための、必要な分だけの PNG の読み書き。"""
import base64
import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read(data):
    """(幅, 高さ, 行ごとの RGB の並び) を返す。8bit・インターレース無しだけを読む。"""
    if data[:8] != SIGNATURE:
        raise ValueError("PNG ではありません")
    at, packed, palette = 8, b"", b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = body
        elif kind == b"IDAT":
            packed += body
        at += size + 12
    if depth != 8 or interlace or color not in (2, 3, 6):
        raise ValueError(f"読めない形式の PNG です (depth={depth}, color={color}, interlace={interlace})")
    step = {2: 3, 3: 1, 6: 4}[color]
    raw, stride = zlib.decompress(packed), width * step
    rows, above = [], bytes(stride)
    for y in range(height):
        start = y * (stride + 1)
        rule, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride if rule else 0):
            left = line[i - step] if i >= step else 0
            up, corner = above[i], above[i - step] if i >= step else 0
            if rule == 1:
                guess = left
            elif rule == 2:
                guess = up
            elif rule == 3:
                guess = (left + up) // 2
            else:
                p = left + up - corner
                a, b, c = abs(p - left), abs(p - up), abs(p - corner)
                guess = left if a <= b and a <= c else up if b <= c else corner
            line[i] = (line[i] + guess) & 255
        above = bytes(line)
        if color == 2:
            rows.append(above)
        elif color == 6:
            rows.append(b"".join(above[i:i + 3] for i in range(0, stride, 4)))
        else:
            rows.append(b"".join(palette[3 * i:3 * i + 3] for i in above))
    return width, height, rows


def shrink(image, factor):
    """拡大済みのドット絵を、もとの 1 ドット = 1 画素に戻す。"""
    width, height, rows = image
    middle = factor // 2
    small = [
        b"".join(row[3 * x:3 * x + 3] for x in range(middle, width, factor))
        for row in rows[middle::factor]
    ]
    return width // factor, height // factor, small


def crop(image, box, scale=1):
    """box = (x, y, 幅, 高さ) を切り出し、各ドットを scale 倍にする。"""
    x, y, w, h = box
    out = []
    for row in image[2][y:y + h]:
        line = b"".join(row[3 * i:3 * i + 3] * scale for i in range(x, x + w))
        out.extend([line] * scale)
    return w * scale, h * scale, out


def data_uri(image):
    width, height, rows = image

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    packed = zlib.compress(b"".join(b"\0" + row for row in rows), 9)
    data = (
        SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", packed) + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(data).decode()
