#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 BPS 补丁（原版 ROM → 简体中文 ROM）并做独立回放校验。

BPS 格式（byuu 规范）：
  "BPS1" + u32le 源大小 + u32le 目标大小 + u32le 元数据长度 + 元数据
  + 动作流 + u32le(源CRC32) + u32le(目标CRC32) + u32le(补丁CRC32)

动作字节低 2 位既表示动作，也决定长度编码：
  0 = SourceRead ，长度 = (字节>>2) + 1                        （最多 64，超长分片）
  1 = TargetRead ，长度 = ((字节>>2)<<8) + 次字节 + 1          （最多 16384，超长分片）
  2 = SourceCopy ，长度 = ((字节>>2)<<16) + 次两字节 + 1
  3 = TargetCopy ，长度 = ((字节>>2)<<24) + 次三字节 + 1
本编码器只使用 0 与 1 两种动作（不做相对偏移拷贝）。

用法: python3 make_bps.py <原版rom> <中文rom> [输出.bps]
"""
import sys, struct, zlib

MIN_RUN = 4            # 连续相同字节达到该长度才用 SourceRead，否则并入 TargetRead
SR_CHUNK = 64          # SourceRead 单片上限
TR_CHUNK = 0x4000      # TargetRead 单片上限


def src_read_cmd(length):
    assert 1 <= length <= SR_CHUNK
    return bytes([((length - 1) << 2) | 0])


def tgt_read_cmd(length):
    assert 1 <= length <= TR_CHUNK
    n = length - 1
    return bytes([((n >> 8) << 2) | 1, n & 0xFF])


def make_bps(src, dst):
    a = open(src, "rb").read()
    b = open(dst, "rb").read()
    n = len(b)
    same = bytearray(n)
    for i in range(n):
        same[i] = 1 if (i < len(a) and a[i] == b[i]) else 0
    runs = []
    i = 0
    while i < n:
        if same[i]:
            j = i
            while j < n and same[j]:
                j += 1
            if j - i >= MIN_RUN:
                runs.append((i, j))
            i = j
        else:
            i += 1
    out = bytearray(b"BPS1")
    out += struct.pack("<I", len(a))
    out += struct.pack("<I", len(b))
    out += struct.pack("<I", 0)
    pos = 0
    for (s, e) in runs:
        if pos < s:
            k = pos
            while k < s:
                take = min(TR_CHUNK, s - k)
                out += tgt_read_cmd(take) + b[k:k + take]
                k += take
            pos = s
        k = s
        while k < e:
            take = min(SR_CHUNK, e - k)
            out += src_read_cmd(take)
            k += take
        pos = e
    if pos < n:
        k = pos
        while k < n:
            take = min(TR_CHUNK, n - k)
            out += tgt_read_cmd(take) + b[k:k + take]
            k += take
    blob = bytes(out) + struct.pack("<I", zlib.crc32(a) & 0xFFFFFFFF) \
                       + struct.pack("<I", zlib.crc32(b) & 0xFFFFFFFF)
    blob += struct.pack("<I", zlib.crc32(blob) & 0xFFFFFFFF)
    return blob, runs


def apply_bps(src_path, patch):
    a = open(src_path, "rb").read()
    data = patch
    assert data[:4] == b"BPS1", "magic 不符"
    p = 4
    srcSize = struct.unpack("<I", data[p:p + 4])[0]; p += 4
    tgtSize = struct.unpack("<I", data[p:p + 4])[0]; p += 4
    metaSize = struct.unpack("<I", data[p:p + 4])[0]; p += 4
    p += metaSize
    out = bytearray()
    while len(out) < tgtSize:
        d = data[p]; p += 1
        mode = d & 3
        length = d >> 2
        if mode == 0:
            length += 1
        elif mode == 1:
            length = (length << 8) + data[p] + 1; p += 1
        elif mode == 2:
            length = (length << 16) + (data[p] << 8) + data[p + 1] + 1; p += 2
        else:
            length = (length << 24) + (data[p] << 16) + (data[p + 1] << 8) + data[p + 2] + 1; p += 3
        if mode == 0:
            out += a[len(out):len(out) + length]
        elif mode == 1:
            out += data[p:p + length]; p += length
        else:
            raise NotImplementedError("未支持的 BPS 动作 %d" % mode)
    sC = struct.unpack("<I", data[-12:-8])[0]
    tC = struct.unpack("<I", data[-8:-4])[0]
    pC = struct.unpack("<I", data[-4:])[0]
    assert sC == zlib.crc32(a) & 0xFFFFFFFF, "源 CRC 不符"
    assert tC == zlib.crc32(out) & 0xFFFFFFFF, "目标 CRC 不符"
    assert pC == zlib.crc32(data[:-4]) & 0xFFFFFFFF, "补丁 CRC 不符"
    return bytes(out)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else dst.rsplit(".", 1)[0] + ".bps"
    blob, runs = make_bps(src, dst)
    open(out, "wb").write(blob)
    print("BPS 写出 %s  %d 字节；SourceRead 段 %d 个" % (out, len(blob), len(runs)))
    back = apply_bps(src, blob)
    ref = open(dst, "rb").read()
    print("回放校验：%d / %d 字节，完全一致 = %s" % (len(back), len(ref), back == ref))
