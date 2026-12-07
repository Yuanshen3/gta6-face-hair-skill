---
name: gta6-face-hair-patch
description: Patch GTA VI (Xbox-on-Windows port such as Larp or Leonida) character faces and hair inside packs.rpf. Use when swapping a ped's face to another character (e.g. Lucia -> Mandy), changing hair/head-feature tags, or restoring the original archive. Works by same-size zlib stream replacement of a 0DRP appearance catalogue, with guarded apply and restore scripts.
---

# GTA VI face / hair patch (packs.rpf, 0DRP catalogues)

This skill edits character appearance presets inside a GTA VI Xbox-package
`packs.rpf` without repacking it. The game reads each resource as an
independent zlib stream; the RPF9 TOC is encrypted, so the only safe edit is an
**in-place, same-size** rewrite of one stream slot.

Developed and verified on **GTA VI v1.0.2.1 (Xbox Series) running through
Larp v1.2.2** on Windows. Offsets are build-specific; re-discover them for
other builds (see `docs/FORMAT.md`).

## Non-negotiable rules

1. Close the game before writing; verify no `larp` / `leonida` process is running.
2. Make a full backup of `packs.rpf` first. Never overwrite the vanilla backup.
3. Never touch the TOC. Only rewrite a stream slot at its known offset.
4. The replacement zlib stream must be <= the vanilla compressed length (the
   slot), then zero-padded to exactly the slot length. The game inflates to the
   zlib EOF and ignores the padding.
5. Verify after every write: re-inflate == target, slot bytes correct, the next
   stream's head unchanged.

## Workflow

All scripts are standalone Python 3.10+ (no third-party imports except optional
`zopfli`). Run them with `python -I`.

1. **Extract the catalogue**

   ```bash
   python -I scripts/extract_stream.py --archive <packs.rpf> --offset 0xA0F010 --out swim.bin
   ```

2. **Inspect it**

   ```bash
   python -I scripts/inspect_catalogue.py --catalogue swim.bin
   ```

3. **Build the target (inflated bytes)**

   ```bash
   python -I scripts/build_patch.py hair  --catalogue swim.bin --out target.bin
   python -I scripts/build_patch.py face  --catalogue swim.bin --out target.bin
   python -I scripts/build_patch.py both  --catalogue swim.bin --out target.bin
   python -I scripts/build_patch.py custom --catalogue swim.bin --edits edits.json --out target.bin
   ```

   `hair` changes only the three head-feature tags (the face stays the ped's
   own). `face` swaps the head drawable + face textures and the eyes. `both`
   combines them. `custom` applies a JSON edit list and verifies every old value.

4. **Apply (dry run first)**

   ```bash
   python -I scripts/apply_stream.py --archive <packs.rpf> --backup <backup.rpf> \
       --offset 0xA0F010 --slot 37178 --target target.bin --vanilla swim.bin --dry-run
   ```

   Drop `--dry-run` to write. The script refuses an unknown current state,
   compresses with zopfli (falls back to zlib-9 if zopfli is absent), refuses if
   the result exceeds the slot, and verifies the whole slot after writing.

5. **Launch the game** and verify the result in game. Changes apply to the
   archetype: every instance of that ped changes.

6. **Restore**

   ```bash
   python -I scripts/restore_stream.py --archive <packs.rpf> --backup <backup.rpf> \
       --offset 0xA0F010 --slot 37178
   ```

## Scripts

| script | purpose |
| --- | --- |
| `scripts/extract_stream.py` | inflate a stream from the archive, hash it, write `.bin` |
| `scripts/inspect_catalogue.py` | list blocks, presets, head/eye presets, feature values |
| `scripts/build_patch.py` | build a patched inflated catalogue (`hair` / `face` / `both` / `custom` / `list`) |
| `scripts/apply_stream.py` | guarded same-size write of an inflated catalogue into a slot |
| `scripts/restore_stream.py` | copy the original slot bytes back from a backup |
| `scripts/find_streams.py` | scan an archive window for zlib streams (relocate offsets) |
| `scripts/catlib.py` | shared 0DRP parser and stream helpers |
| `scripts/constants.py` | build-specific constants (offset, slot, Mandy hashes) |

## Key facts for this build

- Catalogue: "Ped Local General Swim (F)", stream offset `0xA0F010`,
  inflated 327,680 B, slot 37,178 B (vanilla compressed length).
- 18 head presets (10 distinct heads), 10 eye presets.
- Head feature tags `0x2138FD87` / `0xEFE31ADC` / `0xFCB53480`; Mandy's values
  `0x635D14DB` / `0x19FF0220` / `0xE89DFD0F`.
- Full constants: `scripts/constants.py` and `docs/CONFIG.md`.
- Format details: `docs/FORMAT.md`. Restore methods: `docs/RESTORE.md`.

## Cautions

- The three feature tags are opaque 32-bit appearance references. They may cover
  hair, brows, lashes and makeup together; verify in game before assuming only
  hair changed.
- This repository contains no game assets and no mod files. You need your own
  copy of the game. The original face mod is not redistributed here.
