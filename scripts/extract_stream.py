#!/usr/bin/env python3
"""Inflate one zlib stream from packs.rpf and write it to a .bin file.

Prints the compressed length, inflated length, sha256, and (for 0DRP
catalogues) the magic check. Use --slot to also assert that the compressed
length matches the known slot, which catches a wrong offset.

Example:
  python -I extract_stream.py --archive packs.rpf --offset 0xA0F010 --out swim.bin
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import catlib as C
import constants as K


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", required=True)
    ap.add_argument("--offset", type=lambda s: int(s, 0), default=K.STREAM_OFFSET)
    ap.add_argument("--slot", type=lambda s: int(s, 0), default=None)
    ap.add_argument("--out")
    ap.add_argument("--expect-sha256")
    args = ap.parse_args()

    data, end = C.read_stream(args.archive, args.offset)
    comp = end - args.offset
    h = C.sha256_bytes(data)
    print(f"offset {args.offset:#x}: compressed {comp} B, inflated {len(data)} B")
    print(f"sha256 {h}")
    if data[0x10:0x14] == b"0DRP":
        print("magic: 0DRP catalogue")
    else:
        print(f"magic: {data[0x10:0x14]!r} (not a 0DRP catalogue)")
    if args.slot is not None and comp != args.slot:
        raise SystemExit(f"compressed length {comp} != expected slot {args.slot}")
    if args.expect_sha256 and h != args.expect_sha256.lower():
        raise SystemExit(f"sha256 {h} != expected {args.expect_sha256.lower()}")
    if args.out:
        open(args.out, "wb").write(data)
        print(f"wrote {args.out} ({len(data)} B)")


if __name__ == "__main__":
    main()
