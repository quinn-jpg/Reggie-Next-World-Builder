"""
lz11.py — Nintendo LZ11 compress/decompress
Usage:
    python lz11.py compress   input.kpbin     output_kpbin.LZ
    python lz11.py decompress input_kpbin.LZ  output.kpbin
"""
import sys


def decompress(data: bytes) -> bytes:
    if data[0] != 0x11:
        raise ValueError(f"Not LZ11 (magic=0x{data[0]:02X})")
    dec_size = int.from_bytes(data[1:4], "little")
    out = bytearray()
    i = 4
    while len(out) < dec_size:
        if i >= len(data): break
        flags = data[i]; i += 1
        for bit in range(7, -1, -1):
            if len(out) >= dec_size or i >= len(data): break
            if (flags >> bit) & 1:
                b0 = data[i]; i += 1
                ind = b0 >> 4
                if ind == 0:
                    count = (((b0 & 0xF) << 8) | data[i]) + 0x11; i += 1
                    disp  = (data[i] << 8) | data[i+1];            i += 2
                elif ind == 1:
                    count = (((b0&0xF)<<12)|(data[i]<<4)|(data[i+1]>>4)) + 0x111
                    disp  = ((data[i+1]&0xF)<<8)|data[i+2];        i += 3
                else:
                    count = ind + 1
                    disp  = ((b0 & 0xF) << 8) | data[i];           i += 1
                start = len(out) - disp - 1
                for _ in range(count):
                    out.append(out[start]); start += 1
            else:
                out.append(data[i]); i += 1
    return bytes(out[:dec_size])


def _backref(n, disp):
    if n <= 0x10:
        return bytes([((n-1) << 4) | (disp >> 8), disp & 0xFF])
    elif n <= 0x110:
        lf = n - 0x11
        return bytes([(lf >> 8) & 0x0F, lf & 0xFF, disp >> 8, disp & 0xFF])
    else:
        lf = n - 0x111
        return bytes([0x10 | ((lf >> 12) & 0x0F),
                      (lf >> 4) & 0xFF,
                      ((lf & 0xF) << 4) | (disp >> 8),
                      disp & 0xFF])


def compress(data: bytes) -> bytes:
    src_len = len(data)
    out = bytearray([0x11]) + bytearray(src_len.to_bytes(3, "little"))
    i = 0
    while i < src_len:
        fp = len(out); out.append(0); flag = 0
        for bit in range(7, -1, -1):
            if i >= src_len: break
            bl, bd = 2, 0
            for j in range(max(0, i - 0x1000), i):
                p = i - j; ml = min(0x10110, src_len - i); l = 0
                while l < ml and data[j + (l % p)] == data[i + l]: l += 1
                if l > bl: bl, bd = l, i - j - 1
            if bl >= 3:
                flag |= (1 << bit); out += _backref(bl, bd); i += bl
            else:
                out.append(data[i]); i += 1
        out[fp] = flag
    return bytes(out)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("compress", "decompress"):
        print("Usage: python lz11.py compress input.kpbin output.LZ")
        print("       python lz11.py decompress input.LZ output.kpbin")
        sys.exit(1)
    mode, src_path, dst_path = sys.argv[1], sys.argv[2], sys.argv[3]
    raw = open(src_path, "rb").read()
    if mode == "compress":
        print(f"Compressing {src_path} ({len(raw):,} bytes)...")
        result = compress(raw)
        print(f"Compressed to {len(result):,} bytes ({100*len(result)//len(raw)}%)")
    else:
        print(f"Decompressing {src_path} ({len(raw):,} bytes)...")
        result = decompress(raw)
        print(f"Decompressed to {len(result):,} bytes")
    open(dst_path, "wb").write(result)
    print(f"Saved -> {dst_path}")
