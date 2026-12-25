---
name: azurik-game-reference
description: >-
  Reverse-engineering index for Azurik's player movement and armor: the
  function map with ABIs and VAs, entity offsets, the jump, flap and gravity
  math with measured vanilla numbers, config.xbr's armor tables, and patches
  whose bytes landed with no in-game effect. Load before writing or
  debugging a mod, shim, slider or behavior test on jump, gravity, flaps,
  air control, walk or swim speed, roll, fuel, shields, HP, damage, death,
  ledges or dt. Triggers: "what VA / offset", "entity +0x field",
  PlayerInputState, armor_mgr, peak_z, "dt 1/30 vs 1/60", "my patch landed
  but nothing changed in game".
---

# Azurik game reference: player movement, armor, and patches that did nothing

The reverse-engineering facts you need before a movement mod or a behavior
test. Ground truth is the vanilla USA `default.xbe` (md5
`ae67bd444260be00be48ee3567997baa`, read from the USA image); every VA
here is the USA build's (Europe's are its facts' address map, `addresses`
in `src/azurkit/core/facts.europe.json`).

Source tags: **[spike]** = the 2026-10-08 Unicorn/xemu spike; **[xemu sN]**
= measured in game by sandboxed xemu session N (its report is in the
private evidence folder; s6's REPORT section where named);
**[inferred]** = reasoning only. Untagged facts are static reads (capstone
over the vanilla XBE) or L2 runs. A call site is the CALL instruction
(`python -m devkit re xbe calls --to <VA>`); s6's captures name a breakpoint's caller
by its return address, the instruction after the CALL.

**Paths.** This reference came from Modkit, the toolkit AzurKit was ported
from and replaced (its history is the private archived repository, AGENTS.md
§ Porting from Modkit). A test, header or module it names that AzurKit lacks
(`vanilla_symbols.py`, `shims/include/…`, a `tests/test_*.py` not in
`tests/`) names Modkit's tree, where the finding was made: Modkit's
`azurik.h` is `devkit/re/data/structs.h` and `anchors.toml`, its
`azurik_vanilla.h` the one shimkit writes from the facts, and its verbs
`python -m devkit AREA VERB` (`devkit/README.md`).
AzurKit's homes today: the callable functions, their ABIs and every patch
site are the facts (`src/azurkit/core/facts.<release>.json`, whose
`functions` shimkit writes into `azurik_vanilla.h`); the packs are
`src/azurkit/tools/mods/packs/` (`player_physics.py`, `fps_unlock.py`,
`air_shield_flaps.py`, `player_max_hp.py`); config.xbr's tables are read
by `src/azurkit/core/xbr/keyed.py`; the prologue drift guard is
`tests/test_shims.py`.

D961 (Modkit's D153): game assets and snippets may go in the repo; the ISO
may not, and game bytes are never printed in logs or chat.

## The sections: read only the one you need

A "§N" anywhere in this skill, or citing it, is the section of that number. Look one fact up with
`grep -rn '0x8CE77\|+0x164' .claude/skills/azurik-game-reference/`, then read the lines round the hit.

| § | File | Size | Read it for |
|---|---|---|---|
| §2 | [`reference/2-function-map.md`](reference/2-function-map.md) | 6 KB | a VA or ABI: which function does what in player movement |
| §3 | [`reference/3-struct-fields.md`](reference/3-struct-fields.md) | 13 KB | an entity, input, CritterData or armor_mgr offset |
| §4 | [`reference/4-movement-math.md`](reference/4-movement-math.md) | 14 KB | jump, flap, gravity, air control, roll, walk, swim and ledge formulas with measured vanilla numbers |
| §5 | [`reference/5-armor-tables.md`](reference/5-armor-tables.md) | 4 KB | config.xbr's armor tables |
| §6 | [`reference/6-no-effect-catalogue.md`](reference/6-no-effect-catalogue.md) | 5 KB | a patch whose bytes landed and nothing changed in game; read before a new movement or armor patch |
| §7 | [`reference/7-open-errors.md`](reference/7-open-errors.md) | 5 KB | a doc, header or macro name that is known to be wrong |
| §8 | [`reference/8-test-hazards.md`](reference/8-test-hazards.md) | 5 KB | a behavior test, the simulator levels, xemu capture quirks |

§1 (where the depth lives) and §9 (read-only verification commands) are below.

## When NOT to use this skill

- Writing, applying or verifying a pack, slider or C shim: AGENTS.md's Packs (its "Patching and shims: what binds") and `docs/SHIMS.md`.
- Measuring in xemu (gdbstub, input pipe, snapshots): `azurik-xemu-oracle`.
- Ghidra or the MCP server: `azurik-ghidra-mcp`. Setup and Python version: `azurik-dev-environment`.
- The `.xbr` byte format or authoring an XBR pack: `docs/XBR_FORMAT.md` (its § "Packs and mods files that edit `.xbr` files").
- Fixing a confirmed bug: the issue ledger (`$EV/tools/ledger`) and AGENTS.md § Commits and landing.
- Test tiers, the simulator design or the edit contract: AGENTS.md (§ Setup and tests, § The engine's contracts) and `docs/SIMULATOR.md`.
- Fps-unlock internals: `docs/RE_XBE.md` § "FPS unlock" and § "60 FPS patch re-audit (April 2026)", and `src/azurkit/tools/mods/packs/fps_unlock.py`.

## 1. Where the depth lives

| Need | Go to |
|---|---|
| RE narrative per subsystem | `docs/RE_MOVEMENT.md` (movement, armor, fuel, HP, roll, tick rate, gravity, ControllerState), `docs/RE_DATA.md` (config.xbr, prefetch lists, `filelist.txt` and the HDD cache, level loading), `docs/RE_XBE.md` (boot, kernel imports, XBE and COFF layout, cvars, FPS unlock); superseded findings in Modkit's archived `Finished/LEARNINGS_HISTORY.md` (its private repository, read-only; AzurKit keeps no copy). Anchors: `grep -n '^#' docs/RE_*.md`. |
| Section map, main loop, fps constants | `docs/RE_XBE.md` § "Decompilation & Analysis" |
| Field and VA `#define`s for shims | `devkit/re/data/structs.h` (Modkit's `azurik.h`): the `AZURIK_ENT_*`, `AZURIK_ARMOR_*` and `AZURIK_LVL_*` macros, the ArmorMgr-chain comment and `ControllerState`; the VA anchors are `devkit/re/data/anchors.toml` |
| Callable vanilla functions and their ABI notes | the facts' `functions` (`src/azurkit/core/facts.usa.json`; the `azurik_vanilla.h` shimkit writes from them) and their notes in `devkit/re/data/function_notes.toml`, under the same names (`player_jump_init`, `wing_flap`, `consume_fuel`, `player_walk_state`, `gravity_integrate_raw`, …) |
| Function and label names (525 / 1,083; no ABIs or bounds), plus 10 structs with sizes and fields | `devkit/re/data/ghidra_snapshot.json` |
| Slider and pack catalogue | `docs/GUIDE.md` § Patches and sliders; code in `src/azurkit/tools/mods/packs/` (`player_physics.py` for movement) |

## 9. Read-only verification commands

AzurKit's verbs, from the checkout's root; every one reads the image in
place (no extracted tree), the USA one by default (`AZURKIT_ISO`, else the
user data folder's).

```bash
uv run --locked python -c 'import hashlib; from azurkit.core import gate, iso; r = iso.Reader(gate.find(gate.USA)); print(hashlib.md5(r.read("default.xbe")).hexdigest())'   # expect ae67bd444260be00be48ee3567997baa
uv run --locked python -m devkit builds inspect-physics --iso BUILT.iso      # each slider site's value in a build
uv run --locked python -m devkit re xbe addr 0x1980A0                       # VA -> file offset + section (file 0x190D00, .rdata)
uv run --locked python -m devkit re xbe find-floats 9.7 9.9                 # expect 3 hits: 0x1980A8, 0x198704, 0x198740
uv run --locked azurkit data armor_properties air_shield_3                  # Flaps = 5.0
uv run --locked python -c "import json;d=json.load(open('devkit/re/data/ghidra_snapshot.json'));print([f['name'] for f in d['functions'] if f['address']=='0x00089300'])"   # ['wing_flap']
```

- Callers and references: `python -m devkit re xbe calls --to <VA>`, `xbe find-refs --va <VA>`, `xbe fn <VA>`, `xbe dis <VA>:<n>`.
- For RET forms and operands, write a throwaway capstone script under a `mktemp -d`. Report conclusions in the repo; a short excerpt of the listing may back them (D87), never the whole dump.
- Header lines: `grep -n 'AZURIK_ENT_INPUT_STATE_PTR\|AZURIK_LVL_\|frame_dt_fixed' devkit/re/data/structs.h` and `grep -n PATCH_FLAP_ENTRY devkit/re/data/anchors.toml`.
