# Current configuration

This is the state this skill was built and verified against. Different game
builds, Larp versions or other mods will change the offsets, sizes and hashes.

## Tested environment

| Item | Value |
|---|---|
| Game | GTA VI Xbox build v1.0.2.1 |
| Runtime | Larp v1.2.2 (Xbox → Windows D3D12 layer) |
| Launcher | `Start-Larp.cmd` → `Larp-v1.2.2\Larp\series-s.cmd` → `bin\launch.ps1 -SeriesS` |
| Game process | `larp` |
| Python | 3.14 (3.10+ should work) |
| Compressor | `zopfli` (pip), 15 iterations |
| Archive | `packs.rpf`, 4,798,213,264 B |

Larp has no mod loader. All changes are in-place edits inside `packs.rpf`.

## Archive hashes

| File | sha256 |
|---|---|
| Installed archive after the swim-ped hair patch | `d2c478026dfd8761e26a4f48daed302d0bfcfec1afb0e27fc02c9fad78c9919b` |
| Backup before the swim patch (original mod installed) | `e425aa3340bb07e90406640ca0f1888b14bc77be5c832bea8c2cbedb46c7c952` |
| Vanilla backup (untouched) | `ed6c55c60112704f7e551cfbb2446f7f069bfd7caa1c257bc427595cf7434651` |

The vanilla backup must never be overwritten. See [RESTORE.md](RESTORE.md).

## Stream facts

| Item | Value |
|---|---|
| File offset | `0xA0F010` |
| Slot (compressed length) | 37,178 B |
| Inflated size | 327,680 B |
| Magic at `+0x10` | `0DRP` |

| Variant | Edits | Changed bytes | zopfli | Padding | sha256 (inflated) |
|---|---|---|---|---|---|
| Vanilla | — | — | 37,178 (slot) | 0 | `56f8a4279f15266e3e8ca8c04ddbce656372c8fe26c7400fb496f81d64904f07` |
| Hair (installed) | 54 | 216 | 36,392 | 786 | `9bd23b6ef6dc97dd888678e2849f89550dcdb56780d209874cb20374ac9bd089` |
| Face (archived) | 72 | 503 | 36,112 | 1,066 | `37a479d4c48ef51ff141c115597959a114a9e90a61df6504fcc9d00467dc6198` |

`face` here means the swim-ped head drawable and textures replaced with
Mandy's. It is kept as a variant; it is **not** the installed state.

## Installed patch

The swim-ped catalogue (resource at `0xA0F010`) has **original faces and
Mandy's head features**:

- Every one of the 18 head presets has the three feature tags
  `0x2138FD87` / `0xEFE31ADC` / `0xFCB53480` set to
  `0x635D14DB` / `0x19FF0220` / `0xE89DFD0F`.
- Head drawables, face albedo/normal and eyes are the ped's own (vanilla).
- Result: the ped's face stays, the hair and head features are Mandy's.

This is `build_patch.py hair` on the vanilla catalogue, then
`apply_stream.py` into `packs.rpf`.

## Mandy constants

| Constant | Value |
|---|---|
| Head preset | `0xFA6697A9` |
| Head drawable | `0x66306975` |
| Face albedo | `0xDD22D536FB38B8A8` |
| Face normal | `0x1E15A50629E7A7FE` |
| Eye drawable | `0x7C7874C4C84D6015` |
| Eye albedo | `0x307EEDD0F1687FBC` |
| Eye normal | `0x010A3A958F93AF6E` |
| Feature `0x2138FD87` | `0x635D14DB` |
| Feature `0xEFE31ADC` | `0x19FF0220` |
| Feature `0xFCB53480` | `0xE89DFD0F` |

## Caveats

- The catalogue was located for this exact build. Another build may move it;
  use `find_streams.py`.
- The feature-tag values are opaque references. If a future build changes the
  donor values, copy them again from a Mandy catalogue.
- The patch was written and verified at the file level; in-game visual
  confirmation was not part of the automated test.
- The game must be closed before writing `packs.rpf`, or the running process
  may keep the old data and the write may conflict.
