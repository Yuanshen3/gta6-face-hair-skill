#!/usr/bin/env python3
"""Build a patched 0DRP catalogue (inflated bytes) from the vanilla one.

Modes:
  hair    give every swim-ped head preset Mandy's three head-feature values
          (the face stays the ped's own)
  face    give every head preset Mandy's head drawable and face textures, and
          every eye preset Mandy's eye drawable and albedo
  both    face + hair
  list    print the head presets and their current feature values
  custom  apply a JSON edit list (see --edits)

The output is the inflated catalogue. Write it into packs.rpf with
apply_stream.py. Every edit is checked against the old value found in the
input catalogue, so a wrong build is rejected instead of corrupted.

Examples:
  python -I build_patch.py hair --catalogue swim.bin --out target.bin
  python -I build_patch.py list --catalogue swim.bin
"""

import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import catlib as C
import constants as K


def head_presets(b):
    return [p for p in b.presets()
            if p["cat"] in K.HEAD_CATS
            and p["id"] != K.HEAD_ROOT
            and p["states_cnt"] > 0
            and K.HEAD_TAG in p["tags"]]


def eye_presets(b):
    return [p for p in b.presets()
            if p["cat"] == K.EYES_CAT
            and p["id"] != K.EYES_ROOT
            and p["states_cnt"] > 0
            and b.u64(p["states_off"] + 0x08) != 0]


def hair_edits(b):
    """Feature-tag edits only: original face, Mandy's hair/head features."""
    edits = []
    for p in head_presets(b):
        for key, new in K.MANDY_FEATURES.items():
            if key not in p["tags"]:
                continue
            voff, vcnt = p["tags"][key]
            for j in range(vcnt):
                edits.append((voff + 4 * j, 4, b.u32(voff + 4 * j), new,
                              f"head {p['id']:#010x} feature {key:#010x}"))
    return edits


def face_edits(b):
    """Full Mandy face: head drawable tags, face textures, eyes."""
    edits = []
    for p in head_presets(b):
        for key in (K.HEAD_TAG, K.HEAD_DRAWABLE_TAG):
            if key not in p["tags"]:
                continue
            voff, vcnt = p["tags"][key]
            for j in range(vcnt):
                edits.append((voff + 4 * j, 4, b.u32(voff + 4 * j),
                              K.MANDY_HEAD_DRAWABLE,
                              f"head {p['id']:#010x} drawable tag {key:#010x}"))
        for j in range(p["states_cnt"]):
            st = p["states_off"] + K.STATE_SIZE * j
            edits.append((st + 0x10, 8, b.u64(st + 0x10), K.MANDY_FACE_ALBEDO,
                          f"head {p['id']:#010x} state{j} albedo"))
            edits.append((st + 0x18, 8, b.u64(st + 0x18), K.MANDY_FACE_NORMAL,
                          f"head {p['id']:#010x} state{j} normal"))
    for p in eye_presets(b):
        for j in range(p["states_cnt"]):
            st = p["states_off"] + K.STATE_SIZE * j
            edits.append((st + 0x08, 8, b.u64(st + 0x08), K.MANDY_EYES_DRAWABLE,
                          f"eyes {p['id']:#010x} state{j} drawable"))
            edits.append((st + 0x10, 8, b.u64(st + 0x10), K.MANDY_EYES_ALBEDO,
                          f"eyes {p['id']:#010x} state{j} albedo"))
    return edits


def _int(value):
    if isinstance(value, str):
        return int(value, 0)
    return int(value)


def load_custom(path):
    raw = json.load(open(path, encoding="utf-8"))
    edits = []
    for i, e in enumerate(raw):
        off = _int(e["offset"])
        width = int(e.get("width", 4))
        old = _int(e["old"])
        new = _int(e["new"])
        edits.append((off, width, old, new, e.get("label", f"edit {i}")))
    return edits


def apply_edits(data, edits):
    """Verify every old value, check overlaps, drop no-ops, return patched bytes."""
    edits = [e for e in edits if e[2] != e[3]]
    seen = {}
    for off, w, old, new, label in edits:
        if w not in (4, 8):
            raise SystemExit(f"{label}: bad width {w} (must be 4 or 8)")
        if off < 0 or off + w > len(data):
            raise SystemExit(f"{label}: offset {off:#x} out of range")
        for k in range(off, off + w):
            if k in seen:
                raise SystemExit(f"overlap at {k:#x}: {seen[k]} / {label}")
            seen[k] = label
    out = bytearray(data)
    for off, w, old, new, label in edits:
        fmt = "<I" if w == 4 else "<Q"
        got = struct.unpack_from(fmt, out, off)[0]
        if got != old:
            raise SystemExit(f"{label}: expected {old:#x}, found {got:#x}")
        struct.pack_into(fmt, out, off, new)
    return bytes(out), edits


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["hair", "face", "both", "list", "custom"])
    ap.add_argument("--catalogue", required=True, help="inflated 0DRP catalogue (.bin)")
    ap.add_argument("--out", help="write the patched inflated catalogue here")
    ap.add_argument("--edits", help="custom mode: JSON edit list")
    ap.add_argument("--zopfli-path", help="extra sys.path entry containing zopfli")
    ap.add_argument("--iterations", type=int, default=15)
    ap.add_argument("--slot", type=lambda s: int(s, 0), default=K.STREAM_SLOT)
    args = ap.parse_args()

    data = open(args.catalogue, "rb").read()
    if len(data) != K.STREAM_INFLATED:
        print(f"warning: catalogue is {len(data)} B, expected {K.STREAM_INFLATED} B",
              file=sys.stderr)
    b = C.Blob(data)
    heads = head_presets(b)
    eyes = eye_presets(b)
    print(f"catalogue {args.catalogue}: {len(data)} B, {len(b.presets())} presets, "
          f"{len(heads)} head presets, {len(eyes)} eye presets")

    if args.mode == "list":
        for p in heads:
            feats = {f"{k:#010x}": b.tag_values(p, k) for k in K.HEAD_FEATURE_TAGS}
            print(f"  head {p['id']:#010x} parent {p['parent']:#010x} "
                  f"cat {p['cat']:#010x} states {p['states_cnt']} "
                  f"head={['%#010x' % v for v in (b.tag_values(p, K.HEAD_TAG) or [])]} "
                  f"features={feats}")
        return

    if args.mode == "hair":
        edits = hair_edits(b)
    elif args.mode == "face":
        edits = face_edits(b)
    elif args.mode == "both":
        edits = face_edits(b) + hair_edits(b)
    else:
        if not args.edits:
            raise SystemExit("custom mode needs --edits FILE")
        edits = load_custom(args.edits)

    patched, kept = apply_edits(data, edits)
    diff = sum(1 for a, c in zip(data, patched) if a != c)
    print(f"edits kept: {len(kept)} (no-ops dropped: {len(edits) - len(kept)}), "
          f"bytes: {sum(e[1] for e in kept)}, changed bytes: {diff}")
    for off, w, old, new, label in kept[:10]:
        print(f"  {off:#08x} w{w} {old:#0{2 * w + 2}x} -> {new:#0{2 * w + 2}x}  {label}")
    if len(kept) > 10:
        print(f"  ... {len(kept) - 10} more")

    z, how = C.compress_stream(patched, args.zopfli_path, args.iterations)
    fit = "fits" if len(z) <= args.slot else "DOES NOT FIT"
    print(f"{how}: {len(z)} B, slot {args.slot} B, pad {args.slot - len(z)} B ({fit})")
    if len(z) > args.slot:
        raise SystemExit("compressed stream exceeds the slot; not writing output")

    if not args.out:
        raise SystemExit("--out is required")
    open(args.out, "wb").write(patched)
    print(f"wrote {args.out} ({len(patched)} B, sha256 {C.sha256_bytes(patched)})")


if __name__ == "__main__":
    main()
