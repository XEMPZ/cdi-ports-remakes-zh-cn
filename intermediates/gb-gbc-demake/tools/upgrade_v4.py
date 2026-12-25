"""Upgrade a v4 Chinese DX ROM without moving code, script pointers or save data."""
from pathlib import Path
import sys
import hashlib
import json
from gen_cjk import EXTRA_ROWS

BASES = {
    "195d80c11dd49646dae801a955da3c14ce9d92dfed3dd5e4f4a14d596e71d59b",
    "280f0a83b4bd11644f4930426c0e85d2520aac88c4f92f3a0aa0e6392caefe62",
}
INDEX = json.loads(Path(__file__).with_name("cjk_index.json").read_text(encoding="utf8"))


def safe(value):
    for n in (0, 10, 36, 37, 92):
        if value >= n:
            value += 1
    return value


def encode(text):
    return b"".join(bytes((12, safe(INDEX[ch] >> 5), safe(INDEX[ch] & 31))) for ch in text)


def upgrade(src, dst):
    data = bytearray(src.read_bytes())
    if src.resolve() == dst.resolve() or hashlib.sha256(data).hexdigest() not in BASES:
        raise ValueError("请用 v4 中文版作为输入，另存为新文件")
    if INDEX["辘"] != 1034:
        raise ValueError("字表与 v4 不匹配")
    start = 5 * 16384 + (INDEX["辘"] % 512) * 32
    data[start:start+24] = b"".join((r << 4).to_bytes(2, "big") for r in EXTRA_ROWS["辘"])
    for old, new in [
        ("可怜一个被逐出大", "请可怜可怜我吧！"),
        ("在北边的温比奇！", "我被逐出了北方的"),
        ("我只要够我吃一顿", "大温比奇。请给我"),
        ("饭的钱就孩子们，", "孩子们一顿饭钱。"),
    ]:
        if len(old) != len(new) or data.count(encode(old)) != 1:
            raise ValueError(old)
        data = data.replace(encode(old), encode(new))
    data[0x14e:0x150] = bytes(2)
    data[0x14e:0x150] = (sum(data) & 65535).to_bytes(2, "big")
    dst.write_bytes(data)
    print(dst, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    upgrade(Path(sys.argv[1]), Path(sys.argv[2]))
