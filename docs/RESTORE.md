# Restore / rollback

There are three levels. Pick the smallest one that fixes your problem. Close
the game first in every case.

## 1. Fast stream restore (undo just this patch)

Copies the original 37,178-byte slot back from a same-size backup. Everything
else in the archive, including the original mod's other changes, stays as it
is.

```powershell
python -I scripts/restore_stream.py --archive <packs.rpf> --backup <pre-swim-backup.rpf>
```

If your backup is the pre-swim archive (original mod, no swim patch), the
result is the original mod's swim ped. The script verifies that the backup's
stream is exactly one slot long and re-inflates the result.

## 2. Full pre-swim restore (undo the swim patch and anything after it)

Copy the pre-swim backup over the installed archive. This is byte-for-byte
the original mod state.

```powershell
Copy-Item -LiteralPath <pre-swim-backup.rpf> -Destination <packs.rpf> -Force
```

## 3. Full vanilla restore (remove the original mod too)

Copy the vanilla backup over the installed archive. This returns the game to
its shipped appearance.

```powershell
Copy-Item -LiteralPath <vanilla-backup.rpf> -Destination <packs.rpf> -Force
```

Never write to the vanilla backup itself. Keep it read-only.

## Verify a restore

Check the stream and the whole file:

```powershell
python -I scripts/extract_stream.py --archive <packs.rpf> --offset 0xA0F010 --slot 37178 --expect-sha256 56f8a4279f15266e3e8ca8c04ddbce656372c8fe26c7400fb496f81d64904f07
```

For a full-archive restore, compare the whole file's sha256 with the backup
you copied from (`Get-FileHash <packs.rpf> -Algorithm SHA256`).

## Uninstall the skill

The skill is only scripts and docs. Delete its folder; nothing was installed
into the game or into Claude beyond the skill directory.

## If something looks wrong

- The scripts refuse to write when the slot or the current stream does not
  match expectations. That is a guard, not a bug: re-check `--archive`,
  `--backup` and `--offset`.
- If the game shows the old appearance after a successful write, make sure
  the game was fully closed before writing, then relaunch with
  `Start-Larp.cmd`.
- If the archive will not load at all, use level 2 or 3 above. The TOC is
  never modified by this skill, so a bad slot write is fully recoverable from
  a backup.
