## 5. config.xbr armor tables

Section labels are config.xbr's own table names (`KEYED_SECTION_OFFSETS` in
`src/azurkit/core/xbr/keyed.py`; full list in `docs/XBR_FORMAT.md` § "Table
names"; all 18 checked by `tests/test_xbr_sections.py`). Old labels (before
AZ-113 every label was shifted one table) aren't aliased and have no
migrator (D43). Every TOC reader uses the engine's layout (entry k at 0x3C +
16k: offset from `header[0x10]`, size, fourcc, flags;
`src/azurkit/core/xbr/nodes.py`), so `attacks_anims` is entry 2 and
`critters_critter_data` entry 4.

| Section | TOC offset (payload) | Engine use |
|---|---|---|
| `armor_properties` | 0x2000 (0x3000; `RE_MOVEMENT.md`'s "0x3000 table") | Loaded by 0x3C700 as `config/armor_properties` |
| `attacks_anims` | 0x4000 (0x5000) | The attack animations (`roll forward` is entry 20); `config/attacks_anims` is referenced at 0x7E301 (§4 Roll) |

- **Rows** (`load_all_tables`): Name, Type, Level, Strong/Weak vs, Strong/Normal protection, Strong/Normal protection hp, Cost, Hits, Time, Flaps, Features; each armor (`no_armor_1`, …, `air_shield_1..3`, …) is a column. There is no `fuel_max` row.
- **Flaps conversion**: the cell is a double. 0xF5A40 truncates it toward zero (2.7 gives 2, -2.7 gives -2) into slot+0x38, which wing_flap reads at 0x89321; a value int32 can't hold wraps (3e9 gave -1294967296), so `air_shield_flaps` refuses one (D73; `tests/test_flaps.py`).
- **Vanilla air shields 1/2/3**: Level 1/2/3, Flaps 1/2/5. Shield 3 also has Cost 4.0, protections 0.25 and hp 40.
- **Editing hazards:**
  - Duplicate column names: an edit without a column index (`col`) lands on the last match.
  - Interned strings: the three earth armors share one `Type` string, so a text `set` refuses to rewrite it in place (it may point the cell at another string its table holds; `docs/XBR_FORMAT.md`).
  - config-mod refuses any cell but a type-1 (double). Every config-mod shape names cells by config.xbr's own table / column (row-0 name) / row names through `Table.find` (`src/azurkit/core/xbr/keyed.py`; aliases: case, `_` = space, `color_r/g/b` = R/G/B); the old registry's names fail by name (`src/azurkit/edits/modkit_retired.json`, D50, D72).
- **Edits are planned writes**: an `xbr` operation or a config.xbr slider is the writes `[(offset, bytes)]` that make it, planned against the vanilla file as parsed (`src/azurkit/core/xbr/edits.py`), and a layer applies them; nothing edits a file in place (Modkit's pipeline swapped a new bytearray into its `xbr_files` dict instead).
- **Balthazar's adaptive armor is AI code, not an `armor_properties` row** (the Balthazar armor study of 2026-10-12: a static read and 13 xemu runs). His `critters_engine` row has `ai` = `balthazar`: vtable 0x1A0C3C (think 0x273B0, hit handler 0x279B0, state machine 0x27530); the AI object is `[critter+0x180]`, and its +0x20 points back at the critter.
  - **AI fields:** +0x164 the current armor and +0x168 the desired one (−1 none, 0 air, 1 water, 2 fire, 3 earth); +0x16C the switch timer in seconds (3.0 at first; the think subtracts 0x1989C8 each AI tick); +0x158 the armor fx handle.
  - **Armor groups** (mapper 0x272E0, on the fourcc of the staff power the player has *selected*, `armor_mgr`+0x18, polled every AI tick): `wind` and `litn` air; `watr` and `ice` water; `fire` and `stem` fire; `smsh` and `acid` earth; anything else (`norm`, `elem`, …) none.
  - **The switch and the block:** a damaging hit zeroes the timer; he then takes the desired group (the shield clip, the fx and the commit at 58 % of it) and blocks every hit of that group with no damage and a laugh. In xemu he switched about 2.0–2.8 s after a damaging hit and blocked 19 of 19 same-group contacts while the other groups landed 74 of 74; plain staff and EAFW (`elem`) are never blocked.
  - An empty `critters_damage` cell takes the damage type's base `Damage` (the default `config_cell_value` returns). The final boss, spideyzar, uses the same scheme (vtable 0x1A08C4) [partial].
