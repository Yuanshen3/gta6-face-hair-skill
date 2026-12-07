#!/usr/bin/env python3
"""Scan a window of packs.rpf for zlib streams and describe them.

Use this to re-locate a stream when a different game build or another mod has
moved it: scan around the known offset, then pick the candidate whose
inflated length and magic match the catalogue you expect.

Example:
  python -I find_streams.py --archive packs.rpf --start 0xA00000 --end 0xB00000
  python -I find_streams.py --archive packs.rpf --start 0xA0F000 --end 0xA10000 --magic 0DRP
"""

import argparse
import mmap
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import catlib as C
import constants as K


def scan(mm, start, end, lookahead=4 << 20):
    """Yield (offset, end_offset, inflated) for zlib streams whose header
    starts inside [start, end). Each candidate may inflate past `end`."""
    p = start
    while p < end:
        if mm[p] == 0x78 and (p + 1 < end) and mm[p + 1] in (0x01, 0x5E, 0x9C, 0xDA):
            r = C.inflate_at(mm, p, min(len(mm), p + lookahead))
            if r is not None and len(r[0]) >= 0x60:
                yield p, r[1], r[0]
                p = r[1]
                continue
        p += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", required=True)
    ap.add_argument("--start", type=lambda s: int(s, 0), default=K.STREAM_OFFSET - 0x10000)
    ap.add_argument("--end", type=lambda s: int(s, 0), default=K.STREAM_OFFSET + 0x20000)
    ap.add_argument("--magic", help="only show streams whose bytes at +0x10 are this ASCII, e.g. 0DRP")
    ap.add_argument("--min-inflated", type=int, default=0x1000)
    args = ap.parse_args()

    magic = args.magic.encode() if args.magic else None
    with open(args.archive, "rb") as fh:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            for off, end, data in scan(mm, args.start, min(args.end, len(mm))):
                if len(data) < args.min_inflated:
                    continue
                m = data[0x10:0x10 + len(magic)] if magic else b""
                if magic and m != magic:
                    continue
                tag = f" magic {m.decode('ascii', 'replace')}" if magic else ""
                print(f"{off:#010x} comp {end - off:8d} infl {len(data):8d} "
                      f"sha256 {C.sha256_bytes(data)}{tag}")
        finally:
            mm.close()


if __name__ == "__main__":
    main()
