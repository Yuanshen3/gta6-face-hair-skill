#!/usr/bin/env python3
"""Print the structure of a 0DRP appearance catalogue.

Shows block counts, every preset (id, parent, category, state count), and for
the head and eye groups the state pointers and the feature-tag values that
build_patch.py edits. Use it to confirm a catalogue before and after a patch.

Example:
  python -I inspect_catalogue.py --catalogue swim.bin
  python -I inspect_catalogue.py --catalogue swim.bin --presets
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
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--presets", action="store_true", help="list every preset")
    args = ap.parse_args()

    data = open(args.catalogue, "rb").read()
    b = C.Blob(data)
    print(f"file: {args.catalogue} ({len(data)} B, sha256 {C.sha256_bytes(data)})")
    print(f"blocks: {b.nb}  sections: ns={b.ns} ne={b.ne}")
    for i, (typ, off, size) in enumerate(b.blocks, 1):
        n = size // 88 if typ == K.PRESET_TYPE else ""
        print(f"  block {i:2d}: type {typ:#010x} offset {off:#08x} size {size} "
              f"{f'({n} presets)' if n != '' else ''}")

    presets = b.presets()
    print(f"presets: {len(presets)}")
    if args.presets:
        for p in presets:
            print(f"  {p['id']:#010x} parent {p['parent']:#010x} "
                  f"cat {p['cat']:#010x} states {p['states_cnt']} "
                  f"tags {len(p['tags'])}")

    heads = [p for p in presets
             if p["cat"] in K.HEAD_CATS and p["id"] != K.HEAD_ROOT
             and p["states_cnt"] > 0 and K.HEAD_TAG in p["tags"]]
    print(f"\nhead presets: {len(heads)}")
    for p in heads:
        vals = {f"{k:#010x}": b.tag_values(p, k) for k in K.HEAD_FEATURE_TAGS}
        print(f"  {p['id']:#010x} parent {p['parent']:#010x} "
              f"head={['%#010x' % v for v in (b.tag_values(p, K.HEAD_TAG) or [])]}")
        print(f"      features {vals}")
        for j in range(p["states_cnt"]):
            st = p["states_off"] + K.STATE_SIZE * j
            print(f"      state{j} @{st:#08x} h0={b.u64(st + 0x08):#018x} "
                  f"albedo={b.u64(st + 0x10):#018x} normal={b.u64(st + 0x18):#018x}")

    eyes = [p for p in presets
            if p["cat"] == K.EYES_CAT and p["id"] != K.EYES_ROOT
            and p["states_cnt"] > 0 and b.u64(p["states_off"] + 0x08) != 0]
    print(f"\neye presets: {len(eyes)}")
    for p in eyes:
        for j in range(p["states_cnt"]):
            st = p["states_off"] + K.STATE_SIZE * j
            print(f"  {p['id']:#010x} state{j} @{st:#08x} "
                  f"drawable={b.u64(st + 0x08):#018x} "
                  f"albedo={b.u64(st + 0x10):#018x} "
                  f"normal={b.u64(st + 0x18):#018x}")


if __name__ == "__main__":
    main()
