#!/usr/bin/env python3
"""Write an inflated catalogue into a packs.rpf stream slot, same size.

Guards, in order:
  * archive and backup are the same size
  * the backup stream at --offset inflates and its compressed length is
    exactly --slot (so the slot boundaries are right)
  * the current stream is vanilla, the target (already applied), or an
    explicitly allowed sha256 (--expect-current-sha256)
  * the replacement compresses (zopfli preferred) to <= --slot bytes

Post-write verification:
  * re-inflate the archive == target
  * compressed length == the stream actually written
  * slot bytes == stream + zero padding
  * the 64 bytes after the slot are unchanged from the backup

The TOC is never touched. Close the game first.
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
    ap.add_argument("--archive", required=True, help="installed packs.rpf to modify")
    ap.add_argument("--backup", required=True, help="same-size backup of packs.rpf")
    ap.add_argument("--offset", type=lambda s: int(s, 0), default=K.STREAM_OFFSET)
    ap.add_argument("--slot", type=lambda s: int(s, 0), default=K.STREAM_SLOT)
    ap.add_argument("--target", required=True, help="inflated catalogue to write")
    ap.add_argument("--vanilla", help="inflated vanilla catalogue (extra guard + diff)")
    ap.add_argument("--expect-current-sha256", action="append", default=[],
                    help="allow this sha256 of the current inflated stream (repeatable)")
    ap.add_argument("--zopfli-path", help="extra sys.path entry containing zopfli")
    ap.add_argument("--iterations", type=int, default=15)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    asz = os.path.getsize(args.archive)
    bsz = os.path.getsize(args.backup)
    if asz != bsz:
        raise SystemExit(f"archive ({asz} B) and backup ({bsz} B) sizes differ")
    if asz != K.ARCHIVE_SIZE:
        print(f"warning: archive is {asz} B, known build is {K.ARCHIVE_SIZE} B",
              file=sys.stderr)

    target = open(args.target, "rb").read()
    vanilla = open(args.vanilla, "rb").read() if args.vanilla else None
    if vanilla is not None and len(vanilla) != len(target):
        raise SystemExit(f"vanilla ({len(vanilla)} B) and target ({len(target)} B) differ in size")

    bdata, bend = C.read_stream(args.backup, args.offset)
    if bend - args.offset != args.slot:
        raise SystemExit(f"backup stream comp={bend - args.offset} B, expected slot {args.slot} B")
    if vanilla is not None and bdata != vanilla:
        raise SystemExit("backup stream != --vanilla catalogue (wrong backup or build)")

    cur, cend = C.read_stream(args.archive, args.offset)
    cur_h = C.sha256_bytes(cur)
    if cur == target:
        print("already applied: current stream equals target; nothing to do")
        return

    allowed = {C.sha256_bytes(target)}
    if vanilla is not None:
        allowed.add(C.sha256_bytes(vanilla))
    allowed.update(h.strip().lower() for h in args.expect_current_sha256)
    if cur_h not in allowed:
        raise SystemExit(
            "refusing: current stream sha256 "
            f"{cur_h} is not vanilla, not the target, and not an allowed "
            "--expect-current-sha256 value")

    z, how = C.compress_stream(target, args.zopfli_path, args.iterations)
    if len(z) > args.slot:
        raise SystemExit(f"{how} stream is {len(z)} B, exceeds slot {args.slot} B")
    pad = args.slot - len(z)
    print(f"current: {len(cur)} B inflated, {cend - args.offset} B compressed, sha256 {cur_h}")
    print(f"target:  {len(target)} B -> {how} {len(z)} B, slot {args.slot} B, pad {pad} B")
    if args.dry_run:
        print("dry run: nothing written")
        return

    blob = z + b"\x00" * pad
    with open(args.archive, "r+b") as fh:
        fh.seek(args.offset)
        fh.write(blob)
        fh.flush()
        os.fsync(fh.fileno())
    print("written; verifying...")

    got, gend = C.read_stream(args.archive, args.offset)
    if got != target:
        raise SystemExit("POST-WRITE FAILURE: inflated stream != target")
    if gend - args.offset != len(z):
        raise SystemExit("POST-WRITE FAILURE: compressed length mismatch")
    if C.read_slot(args.archive, args.offset, args.slot) != blob:
        raise SystemExit("POST-WRITE FAILURE: slot bytes mismatch")
    with open(args.archive, "rb") as fa, open(args.backup, "rb") as fb:
        fa.seek(args.offset + args.slot)
        fb.seek(args.offset + args.slot)
        if fa.read(64) != fb.read(64):
            raise SystemExit("POST-WRITE FAILURE: next stream head changed")

    if vanilla is not None:
        diff = sum(1 for a, c in zip(vanilla, target) if a != c)
        print(f"diff vs vanilla: {diff} bytes")
    print(f"OK: catalogue verified ({len(target)} B), slot filled, next stream intact")


if __name__ == "__main__":
    main()
