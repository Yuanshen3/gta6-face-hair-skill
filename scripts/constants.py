"""Build-specific constants for the GTA VI v1.0.2.1 swim-ped catalogue.

Everything here was derived from a personal copy of the game (Xbox Series
package v1.0.2.1) with the "Lucia -> Mandy" appearance mod installed.
Offsets and hashes are specific to that build; see docs/CONFIG.md.
"""

# --- packs.rpf / stream -----------------------------------------------------
ARCHIVE_SIZE = 4_798_213_264        # bytes, v1.0.2.1 packs.rpf
STREAM_OFFSET = 0xA0F010            # "Ped Local General Swim (F)" catalogue
STREAM_SLOT = 37_178                # vanilla zlib stream length == slot
STREAM_INFLATED = 327_680           # inflated catalogue size

# --- 0DRP catalogue ---------------------------------------------------------
BASE = 0x50000000
PRESET_TYPE = 0xF795E8BA
STATE_SIZE = 184

# --- head presets -----------------------------------------------------------
HEAD_ROOT = 0xA3BFA046
HEAD_CATS = (0x378AD10C, 0x00000000)
HEAD_TAG = 0x4BFD27DD               # carries the head name hash
HEAD_DRAWABLE_TAG = 0x1C114E61      # also carries the head hash
HEAD_FEATURE_TAGS = (0x2138FD87, 0xEFE31ADC, 0xFCB53480)

# --- eyes -------------------------------------------------------------------
EYES_ROOT = 0xC850C527
EYES_CAT = 0xEA24B45E

# --- Mandy (head preset 0xFA6697A9 in her catalogue) ------------------------
MANDY_HEAD_PRESET = 0xFA6697A9
MANDY_FEATURES = {
    0x2138FD87: 0x635D14DB,
    0xEFE31ADC: 0x19FF0220,
    0xFCB53480: 0xE89DFD0F,
}
MANDY_HEAD_DRAWABLE = 0x66306975      # joaat("head_fr1_cau_150_y_full")
MANDY_FACE_ALBEDO = 0xDD22D536FB38B8A8
MANDY_FACE_NORMAL = 0x1E15A50629E7A7FE
MANDY_EYES_DRAWABLE = 0x7C7874C4C84D6015
MANDY_EYES_ALBEDO = 0x307EEDD0F1687FBC
MANDY_EYES_NORMAL = 0x010A3A958F93AF6E

# --- known stream states (sha256 of the inflated catalogue) -----------------
VANILLA_CATALOGUE_SHA256 = "56f8a4279f15266e3e8ca8c04ddbce656372c8fe26c7400fb496f81d64904f07"
FACE_TARGET_SHA256 = "37a479d4c48ef51ff141c115597959a114a9e90a61df6504fcc9d00467dc6198"
HAIR_TARGET_SHA256 = "9bd23b6ef6dc97dd888678e2849f89550dcdb56780d209874cb20374ac9bd089"
