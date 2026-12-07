"""Shared helpers: 0DRP v122 appearance-catalogue parsing and zlib stream IO.

No third-party dependencies. The catalogue is a "0DRP" blob: a table of typed
blocks addressed by virtual pointers based at 0x50000000. Presets of type
0xF795E8BA (88 bytes) reference state records of 184 bytes and tag maps whose
slots are 24 bytes. See docs/FORMAT.md.
"""

import hashlib
import mmap
import struct
import zlib

BASE = 0x50000000
PRESET_TYPE = 0xF795E8BA
STATE_SIZE = 184


def inflate_at(mm, start, end=None):
    """Inflate one zlib stream at `start`; return (data, end_offset) or None."""
    if end is None:
        end = len(mm)
    d = zlib.decompressobj()
    p = start
    parts = []
    while p < end:
        chunk = mm[p:min(end, p + (1 << 20))]
        try:
            out = d.decompress(chunk)
        except zlib.error:
            return None
        if out:
            parts.append(out)
        if d.eof:
            return b"".join(parts), p + len(chunk) - len(d.unused_data)
        p += len(chunk)
    return None


def read_stream(path, offset):
    """Return (inflated_data, end_offset) for the zlib stream at `offset`."""
    with open(path, "rb") as fh:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            r = inflate_at(mm, offset)
        finally:
            mm.close()
    if r is None:
        raise ValueError(f"no valid zlib stream at {offset:#x} in {path}")
    return r


def read_slot(path, offset, slot):
    """Return the raw `slot` bytes at `offset`."""
    with open(path, "rb") as fh:
        fh.seek(offset)
        data = fh.read(slot)
    if len(data) != slot:
        raise ValueError(f"short read at {offset:#x}: {len(data)} < {slot}")
    return data


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compress_stream(data, zopfli_path=None, iterations=15):
    """Compress `data`, preferring zopfli. Returns (bytes, algorithm_name).

    zopfli is optional: install it with `pip install zopfli`. Python's zlib
    level 9 often produces a stream larger than the original slot, so zopfli
    is required in practice for these catalogues.
    """
    import sys

    if zopfli_path:
        sys.path.append(zopfli_path)
    try:
        import zopfli.zlib as zz
    except ImportError:
        z = zlib.compress(data, 9)
        if zlib.decompress(z) != data:
            raise RuntimeError("zlib round-trip failed")
        return z, "zlib-9"
    z = zz.compress(data, numiterations=iterations)
    if zlib.decompress(z) != data:
        raise RuntimeError("zopfli round-trip failed")
    return z, "zopfli"


def joaat(name):
    h = 0
    for c in name.encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    h = (h + (h << 15)) & 0xFFFFFFFF
    return h


class Blob:
    """A 0DRP v122 catalogue blob (the inflated stream)."""

    def __init__(self, data):
        if len(data) < 0x60:
            raise ValueError("catalogue too small")
        if data[0x10:0x14] != b"0DRP":
            raise ValueError(f"not a 0DRP blob: magic {data[0x10:0x14]!r}")
        self.d = data
        _, _, bd = struct.unpack_from("<QQQ", data, 0x28)
        self.ns, self.ne, self.nb, _ = struct.unpack_from("<4H", data, 0x48)
        self.blocks = []
        for i in range(self.nb):
            typ, size, ptr = struct.unpack_from("<IIQ", data, bd - BASE + 16 * i)
            self.blocks.append((typ, ptr - BASE, size))

    def u32(self, off):
        return struct.unpack_from("<I", self.d, off)[0]

    def u64(self, off):
        return struct.unpack_from("<Q", self.d, off)[0]

    def ptr(self, off):
        p = self.u64(off)
        return p & 0xFFFFF, p >> 20

    def addr(self, block1, off):
        return self.blocks[block1 - 1][1] + off

    def tag_slots(self, off):
        """Return {key: (value_file_offset, count)} for a tag map at `off`."""
        block, o = self.ptr(off + 8)
        cnt = struct.unpack_from("<H", self.d, off + 0x10)[0]
        base = self.addr(block, o)
        out = {}
        for i in range(cnt):
            slot = base + 24 * i
            key = self.u32(slot)
            vcnt = self.u32(slot + 8)
            vb, vo = self.ptr(slot + 0x10)
            out[key] = (self.addr(vb, vo), vcnt)
        return out

    def presets(self):
        out = []
        for bi, off, size in [(i, b[1], b[2]) for i, b in enumerate(self.blocks, 1)
                              if b[0] == PRESET_TYPE]:
            for k in range(size // 88):
                rec = off + 88 * k
                cnt = self.u32(rec + 8)
                pb, po = self.ptr(rec + 0x10)
                out.append({
                    "off": rec,
                    "id": self.u32(rec),
                    "parent": self.u32(rec + 4),
                    "states_off": self.addr(pb, po),
                    "states_cnt": cnt,
                    "cat": self.u32(rec + 0x18),
                    "tags": self.tag_slots(rec + 0x28),
                })
        return out

    def state_off(self, preset, index):
        return preset["states_off"] + STATE_SIZE * index

    def tag_values(self, preset, key):
        if key not in preset["tags"]:
            return None
        voff, vcnt = preset["tags"][key]
        return [self.u32(voff + 4 * j) for j in range(vcnt)]
