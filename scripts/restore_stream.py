#!/usr/bin/env python3
"""Restore one stream slot in packs.rpf from a backup, byte for byte.

This is the fast rollback: it copies the original slot (the vanilla zlib
stream plus its padding) back over the modified one. The backup must have the
same size as the archive and its stream at --offset must end exactly at
--slot. Close the game first.

The result is the backup's state for this resource. To restore the whole
archive, copy the backup over packs.rpf instead (see docs/RESTORE.md).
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
    ap.add_argument("--archive", required=True, help="installed packs.rpf")
    ap.add_argument("--backup", required=True, help="backup to restore from")
    ap.add_argument("--offset", type=lambda s: int(s, 0), default=K.STREAM_OFFSET)
    ap.add_argument("--slot", type=lambda s: int(s, 0), default=K.STREAM_SLOT)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    asz = os.path.getsize(args.archive)
    bsz = os.path.getsize(args.backup)
    if asz != bsz:
        raise SystemExit(f"archive ({asz} B) and backup ({bsz} B) sizes differ")

    bdata, bend = C.read_stream(args.backup, args.offset)
    if bend - args.offset != args.slot:
        raise SystemExit(f"backup stream comp={bend - args.offset} B, expected slot {args.slot} B")

    bslot = C.read_slot(args.backup, args.offset, args.slot)
    cur_slot = C.read_slot(args.archive, args.offset, args.slot)
    if cur_slot == bslot:
        print("already restored: archive slot equals backup slot")
        return

    print(f"backup stream: {len(bdata)} B inflated, {args.slot} B slot, "
          f"sha256 {C.sha256_bytes(bdata)}")
    if args.dry_run:
        print("dry run: nothing written")
        return

    with open(args.archive, "r+b") as fh:
        fh.seek(args.offset)
        fh.write(bslot)
        fh.flush()
        os.fsync(fh.fileno())
    print("written; verifying...")

    if C.read_slot(args.archive, args.offset, args.slot) != bslot:
        raise SystemExit("POST-WRITE FAILURE: slot bytes mismatch")
    with open(args.archive, "rb") as fa, open(args.backup, "rb") as fb:
        fa.seek(args.offset + args.slot)
        fb.seek(args.offset + args.slot)
        if fa.read(64) != fb.read(64):
            raise SystemExit("POST-WRITE FAILURE: next stream head changed")

    got, gend = C.read_stream(args.archive, args.offset)
    if got != bdata:
        raise SystemExit("POST-WRITE FAILURE: inflated stream != backup stream")
    print(f"OK: restored {len(got)} B catalogue (sha256 {C.sha256_bytes(got)})")


if __name__ == "__main__":
    main()
