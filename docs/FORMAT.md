# File format notes

Everything here was derived by comparing the vanilla archive with the
original mod's output. It is enough to repeat the edit, not a full
specification of the game's data.

## 1. packs.rpf stream slots

`packs.rpf` is an RPF9 archive with an encrypted table of contents. This
skill never touches the TOC. Instead it rewrites one already-compressed
resource **in place**, at the same file offset and with the same compressed
length as the original.

- The resource is a single zlib stream. The game inflates it and stops at the
  zlib end marker; bytes after that marker inside the slot are ignored.
- The **slot** is the compressed length of the vanilla stream (here 37,178 B).
  The replacement stream must be **no longer** than the slot, and the slot is
  completed with zero bytes.
- Python's `zlib.compress(data, 9)` is slightly too large for these
  catalogues. `zopfli` at 15 iterations fits with room to spare. The build and
  apply scripts refuse to write if the compressed size exceeds the slot.
- The next resource starts exactly at `offset + slot`. Rewriting a slot never
  moves it, so no other offsets in the TOC change.

`extract_stream.py` reads a stream, `apply_stream.py` writes one with guards,
`restore_stream.py` copies the original slot back, and `find_streams.py`
re-locates streams when the layout differs.

## 2. The 0DRP appearance catalogue

The swim-ped appearance catalogue is a 327,680-byte inflated blob.

| Offset | Meaning |
|---|---|
| `+0x10` | magic `0DRP` |
| `+0x28` | `u64` block-directory virtual pointer (third `u64` of a triple) |
| `+0x38` | same pointer, read as `u64` at `+0x28+0x10` |
| `+0x48` | `u16` ns, `u16` ne, `u16` nb (nb = number of blocks) |

A **virtual pointer** is a `u64`: the low 20 bits are a byte offset inside a
block, the upper bits are a **1-based** block number. The blob is based at
`0x50000000`, so file offset = block file offset + low 20 bits.

The block directory is `nb` entries of 16 bytes: `u32 type`, `u32 size`,
`u64 virtual pointer` to the block's data.

### Presets (type `0xF795E8BA`)

Each block of this type is an array of 88-byte preset records:

| Offset | Meaning |
|---|---|
| `+0x00` | preset id (`u32`) |
| `+0x04` | parent id (`u32`) |
| `+0x08` | state count (`u32`) |
| `+0x0C` | state capacity (`u32`) |
| `+0x10` | virtual pointer to the state array |
| `+0x18` | category (`u32`) |
| `+0x1C` | secondary (`u32`) |
| `+0x28` | tag map |

### States (184 bytes each)

| Offset | Meaning |
|---|---|
| `+0x00` | state id (`u32`) |
| `+0x04` | flags (`u32`) |
| `+0x08` | `h0` — drawable hash (`u64`) |
| `+0x10` | albedo texture hash (`u64`) |
| `+0x18` | normal texture hash (`u64`) |
| `+0x20` | extra hash (`u64`) |
| `+0xA0` | per-state tag map |

### Tag maps

A tag map at some offset has a count (`u16` at `+0x10`) and a pointer (`u64`
at `+0x08`) to an array of 24-byte slots:

| Offset | Meaning |
|---|---|
| `+0x00` | tag key (`u32`) |
| `+0x08` | value count (`u32`) |
| `+0x0C` | value capacity (`u32`) |
| `+0x10` | virtual pointer to a `u32` value array |

`catlib.Blob` implements all of the above; `inspect_catalogue.py` prints it.

## 3. Head and eye groups

### Heads

- Root preset `0xA3BFA046`. It is never edited.
- Children: presets whose category is `0x378AD10C` (15) or `0` (3) and whose
  id is not the root, with at least one state and the tag `0x4BFD27DD`.
  There are 18 children covering 10 distinct heads.
- `0x4BFD27DD` holds `joaat(head name)` — one `u32` per state.
- Each head preset also carries three feature tags:

| Tag | Meaning (observed) |
|---|---|
| `0x2138FD87` | head feature / hair slot |
| `0xEFE31ADC` | head feature |
| `0xFCB53480` | head feature |

The values are opaque appearance references. They are **not** `joaat`,
FNV-1a-32, CRC-32 or murmur3-32 of any head name; treat them as constants
read from a donor catalogue.

Mandy's head preset is `0xFA6697A9` (in her own catalogue). It carries
`0x635D14DB` / `0x19FF0220` / `0xE89DFD0F` for those three tags, plus her
head drawable `0x66306975` and face textures
`0xDD22D536FB38B8A8` (albedo) / `0x1E15A50629E7A7FE` (normal).

### Eyes

- Root preset `0xC850C527`. It is never edited.
- Children: category `0xEA24B45E`, id not the root, at least one state whose
  `h0` (`u64` at `+0x08`) is non-zero. There are 10.
- Their state `normal` is already Mandy's `0x010A3A958F93AF6E`; the face patch
  only needs to set `h0` to `0x7C7874C4C84D6015` and albedo to
  `0x307EEDD0F1687FBC`.

## 4. What each mode changes

| Mode | Edits | Bytes |
|---|---|---|
| `hair` | the three feature tags in all 18 head presets | 54 edits / 216 B |
| `face` | head drawable tags, face albedo + normal in every head state, eye drawable + albedo | 72 edits / 503 B |
| `both` | `face` then `hair` | 126 edits / 719 B |

`hair` keeps each ped's own face and only swaps the head features (hair,
brows, lashes, makeup). `face` replaces the whole face with Mandy's.

## 5. Re-locating a stream

If the archive is a different build, the catalogue will not be at `0xA0F010`.
Scan for it:

```
python -I find_streams.py --archive packs.rpf --start 0x900000 --end 0xC00000 --magic 0DRP
```

Pick the candidate that inflates to the catalogue size you expect, then pass
its offset and compressed length to the other scripts as `--offset` and
`--slot`. The scripts always assert `slot == compressed length` of the backup
stream, so a wrong guess fails before anything is written.
