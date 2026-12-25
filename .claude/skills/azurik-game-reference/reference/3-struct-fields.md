## 3. Struct fields

**Entity** (ESI/EBP/EDI depending on the function):

| Offset | Meaning |
|---|---|
| +0x20 | Start of the armor chain (the critter; see below) |
| +0x24/+0x28/+0x2C | Velocity x/y/z [spike]. Against an obstacle the x/y field overstates motion (0.376-0.387 m/s read while 0.095 m/s was realized; at a face its y sign flips every tick): measure realized motion from the bbox or the position over windows [xemu s6 §9(e)] |
| +0x30 | A pointer 0x150 bytes into an object with a vtable, not a type (`azurik.h` keeps the misleading name `AZURIK_ENT_TYPE`). The player tick 0x8CCC0 calls the object's vtable+0x88, and with no object it zeroes input+0x60..+0x74 instead (+0x74 is the support vz jump_init adds), so probably the object underfoot [inferred]. 0 or 0x150 (no object) takes jump_init's straight-up path; jump_init never dereferences it |
| +0x38/+0x3C/+0x40 | Position. **It doesn't follow the body in the air:** with no contact it doesn't change at all (also while swimming), and on a contact it jumps to the contact point (a ledge edge, a wall); it holds the last contact point [inferred]. On the ground z = bbox min + 0.5 [xemu s1, s6 §9(b)] |
| +0x60 | Flags (bit0 forces the slope-projection path) |
| +0x68 | Charged-jump height (copied into +0x144) |
| +0x94 | State (§2's jump table). The setter 0x8BDB0's six callers each pass an attack-move state, 0x100 or 0x101; the ground, air and slope changes, the hit handler's 0x102 (13 ticks, then 6 of state 2, then 0) and the death check's 7 are written elsewhere, so a breakpoint on 0x8BDB0 misses them [xemu s6 §5, §6] |
| +0x98 | The previous tick's state [xemu s6] |
| +0x9C | State timer; += dt each tick: 1/30 per tick in vanilla. 0 at takeoff and at landing, not at a flap [xemu s1, s6 §1(d)] |
| +0xB8..+0xC0 | Ground normal. jump_init's slope test uses only nz (+0xC0); the projection then scales v0 by all three |
| +0xD8 | Flap counter. +1 at 0x8937B; zeroed at 0x892E0 (jump), 0x8C182 (landing) and 0x84DF2 (the reset block that also clears peak_z). In game 0 → 5 over a 5-flap jump and 0 at landing; armor_mgr keeps no counter [xemu s6 §1(a)] |
| +0x140 | Air control (9.0, or 12.0 with air power) |
| +0x144 | Jump/flap height h (1.1, or 1.2 with air power) |
| +0x148/+0x14C | Hold-jump timer and its vz [spike]. **+0x148 counts −1/30 per held airborne tick; released in the air it reads 0.0 on the next row; released on the ground it keeps its value** (S1 stands at a stale −0.5667 with air power); after each flap it reads −0.0333 for one held tick, then 0. +0x14C stayed 0.0 in every s6 capture, and without air power holding Y changed nothing in the arc; the cause is [inferred] (the airborne tick clears it on a release; no ground tick does), so REORG_PLAN N3's cause stays open. 0x83F90 zeroes them only without air power; the airborne tick 0x89480 reads +0x148 first [xemu s6 §9(a)] |
| +0x150 | 0 → 1 on the jump tick and stays 1; a level change's new entity starts at 0 (with h 1.1 and air control 9.0) until its first jump. Meaning unknown [xemu s6 §1(d), §2] |
| +0x164 | peak_z. Written only at 0x8915A (z0 + h) and the reset at 0x84E16, so in play **only on the jump tick**: flaps don't re-latch it and landing doesn't reset it. jump_init returns at 0x89078 unless input flag 0x04 or entity+0x60 bit 2 is set, so a standing value is stale (S1 stands at −17.5038). z0 is input+0x5C, which wing_flap also subtracts (0x89381), so both use the input position's frame, the bounding-box centre (z + 1.0 = +0x1A4 + 1.5): 1.3734 = 0.2734 + h at the level-1 start, with jump ×1.5 too [xemu s1, s2, s6 §1(d)] |
| +0x168 | The fall reference (was labelled prev_z): the z a fall counts from. Each floor contact sets it to the floor's z (0x8C17C), so it changes on ground ticks only (19 of 20 ground rows, 0 of 50 airborne) [xemu s6 §1(d)]; −FLT_MAX while no fall counts (0x84E1C, 0x856D8, 0x8972F); `fall_death_dispatch` 0x8BE00 reads it [verified static, Step TD.0; RE_MOVEMENT.md § "Fall damage"]. `obs.Obs.fall_ref` |
| +0x16C | Flags byte; bit 2 rides into gravity_integrate_raw's move request |
| +0x1A4 | Bounding box: the usable position proxy in xemu. +0x19C..+0x1B0 is a 3 m cube, min (x−1.5, y−1.5, z−0.5) to max (x+1.5, y+1.5, z+2.5), centred on z + 1.0; in vanilla at 30 fps it changed on all 28 airborne ticks of s1's jump. Caveats [xemu s6 §9(c)]: it can repeat the previous tick (take the arc's maximum, and check the apex row isn't stale), and in some entities it isn't a box (`vanilla-exit`'s w1 entity, town, and every save-loaded entity hold constants or denormals): check that it moves before using it. In the Training Arena the box doesn't move and position can freeze for 7–15 ticks, then jump, so measure an apex or a roll distance on level 1 or a D98 field state |

**Input struct** (EAX/EDI/stack) [spike]: +0x00 body pointer (the input
builder's copy of entity+0x20) and +0x3C..+0x44 a second copy of the
position, both handed to the move code by 0x85700; +0x04 dt; +0x20 flags
(0x04 jump edge, 0x02 jump held, 0x20 BLACK = the roll, 0x40 the developer
cheat-buttons turbo: R3 or WHITE, built only while the cvar `enable cheat
buttons` is on, 0 in retail; bit 0 = RT, which with the stick pulled back
makes walk_state's full-speed backpedal [xemu s6 §4]; the low byte read
0x80 with Y up, 0x86 on a fresh press and 0x82 while held with the latch
set [xemu s6 §1(d)]); +0xD0 heading quaternion; +0x34 `CritterData*`
(CritterData+0x40 = base walk speed = garret4 `runSpeed` 7.0 from
`config.xbr`, filled by the loader 0x49480; +0x38 = `walkSpeed` 5.0, the
walk→run animation threshold, and more, see below); +0x54..+0x5C position,
the bounding-box centre (x, y, z + 1.0) [xemu s1]; +0x74 support-surface
vz; +0x124 stick magnitude (the keyboard pad's diagonal gives √2, not
clamped [xemu s6]); +0x128..+0x130 direction; +0x134 & 8 selects the slow
air-blend rate. In the swim tick: +0x135 & 1 is the swim gate (an input
flag, not an entity one: 0x8B700 gets the input in EAX), +0x140/+0x144 a
horizontal and +0x148 a vertical offset added to the desired velocity, and
+0x14C reads like a depth [inferred]. Flag 0x04 means "Y held AND latch
ControllerState+0x4B == 0"; wing_flap sets the latch through
`mark_armor_feature_used` 0x846D0, and jump_init sets it itself
(0x890AB–0x890B2) when ControllerState[idx]+0x24, the analog Y, is ≠ 0.
Jump is the **Y** button; A puts the player in state 0x100.

CritterData+0x38 (`walkSpeed`) has five known readers (no complete sweep):
walk_state's walk→run animation threshold (0x86474, 0x864AA); a
horizontal-speed threshold that picks jump_init's animation (0x89216: 0xF
above it, 0x10 below, 0x14 from state 1); a speed test in the ground attack
starter 0x88A80 (0x88C14); the **vertical swim speed**, the FMUL at 0x8B8C5
in player_swim_tick (its up/down term, max X/Y/WHITE − max A/B/BLACK, times
walkSpeed), which `swim_speed_scale` (the stroke FMUL at 0x8B7BF) doesn't
touch; and AI code at 0x361F7 (`docs/RE_MOVEMENT.md` "`CritterData.walkSpeed`
and `runSpeed` are live, not dead data"). s6 read CritterData +0x38 = 5.0
and +0x40 = 7.0 on all 940 rows of its V11 captures [xemu s6 §7].
walk_state's animation choice [xemu s6 §4]: idle 1 at or below
0.1·`walkSpeed` with no stick, walk 8 at or below `walkSpeed`, run 9 above
it (so 5.0 is the walk/run threshold at stick 5/7), and 13/14 the same with
the RT flag and the stick back; the index is critter+0x200. Poking
`walkSpeed` 5.0 → 10.0 changed only the animation, not the speed.

**Critter** = `[entity+0x20]`: +0x178 species (`CritterData*`, the same
pointer as input+0x34); +0x200 the animation index [xemu s6]; **+0x210
current HP, +0x214 max HP** (int32). The player's come from the inventory
`hlth` slot (inv+0x88/+0x8C), set from `settings_foo` `initial hp` at a new
game (0x57B70) and on every game start/continue (0x532A7); the HUD bar's
length is max / `settings_foo` `max hp` (400) and its fill current / `max
hp`, so vanilla's 200/200 is a half-length bar, full [xemu s3]. A
`starting_hp` 777 build starts a new game at (777, 777) [xemu s3];
`starting_hp` 1 starts at (1, 1), and the player stays alive and
controllable; `health_bar_full_scale` 50 (200/50 = 4.0) draws a full tube
that doesn't overflow [xemu s4]. `docs/RE_MOVEMENT.md` "Player HP comes from
settings_foo `initial hp`, not garret4 `hitPoints`". What s6 measured
(REPORT §2, §6):
- **A level change** carries current and max HP over unchanged (185/400
  both ways; 321/456, above `max hp`, too): at the exit 0x54327 (in
  0x542E0) copies critter+0x210/+0x214 into the slot, the next spawn
  copies the slot into its params (0x53F05–0x53F1E) and critter init
  0x409C0 writes them (0x409F1/0x40A0D); 0x532A7 and 0x52AAE don't run
  (0x52AAE is in 0x52A50, whose only direct caller is 0x5620D; the event
  that takes it is unmeasured). **The slot is stale mid-level** (200/400
  while the critter had 185/400) until an exit syncs it. armor_mgr and the
  slot outlive a level; the entity and the critter are rebuilt.
- **A continue or a menu load sets current HP to `initial hp`**:
  `game_start_setup` 0x52F50 (the CALL at 0x55C9E for the continue,
  0x56672 for the menu load) runs the save load 0x58BD0 (at 0x530A6), then
  0x532A7 writes round(`initial hp`) = 200 over the save's value, and
  critter init writes 200 (captured for the menu load; for the continue
  seen live, not captured). Critter init doesn't clamp current to max (a
  negative param takes species+0x14), so a max below `initial hp` spawns
  over it [inferred].
- **Damage:** a `blaze` hit costs a fixed 25 whatever the current HP or
  max (all 14 player `apply_damage` calls across 9 captures pass HP − 25);
  the type is index 41 of the table at `[0x38C364]` (that it is `blaze`'s
  Damage 25.0 row is [inferred]). A hit knocks the player back (v =
  (5.777, 2.414, 3.130)) in state 0x102 (§2's 0x8D600).
- **Death needs no hit:** any tick with HP ≤ 0 sets state 7 (§2's
  0x8CE77). So `starting_hp` 0 (−0.5…0.5) gives 0 HP and death at once (a
  build at 0: its third tick, xemu p9); only values below −0.5 fall back to
  garret4 `hitPoints` (a build at −5 played at 200/400, p9). After a death
  a dialog offers "Continue (A)", and the continue sets HP to `initial hp`
  again, so a `starting_hp` that rounds to 0 dies on every continue (p9:
  0.24 s after it; Q253: documented, no warning).
- **The HUD's `max hp` cache** is the f64 at 0x1AAA50, with its flag byte
  at 0x1AAA4C; 0x1AAA48 is the lookup record naming `max hp` (read 400.0,
  flag 1). The bar is recomputed only when max HP rises (0x1A596–0x1A5A1).
  Writing 0.0 there drew a full-length, all-red tube and −400.0 drew no
  tube (s6, a RAM stand-in); builds of `health_bar_full_scale` 0 and −400
  did the same (p9).

**Armor chain**: entity+0x20 → +0x154 → +0xCC = `armor_mgr`;
armor_mgr+0x20 → level struct (the equipped armor slot), armor_mgr+0x24 =
fuel (float); level+0x08 = the slot's Level (no_armor_1 = 1); level+0x38 =
Flaps (also the fuel divisor; no_armor_1 = 0). Air power needs Level 1–3
**and** Flaps ≠ 0 (§4 "Air control"). `azurik.h`'s ArmorMgr-chain comment
and `AZURIK_LVL_*` offsets are correct (0x83F90 first loads [eax+0x20]).
Per-slot array at 0x38C4D4 (`RE_MOVEMENT.md` "Flap count lives in
armor_properties[level][0xE]").

**Globals:**

| VA | Meaning |
|---|---|
| 0x1980A0 | f32 1/30, the player dt source. fps_unlock rewrites it to 1/60 (entry `character_fsm`). Shims read dt from input+0x04 and never hard-code `AZURIK_SIM_DT_SECONDS_F32` |
| 0x1980A8 | f32 9.8 gravity. 16 raw refs in .text. 0x85700 does NOT read it: g arrives as an argument |
| 0x198704, 0x198740 | Two more 9.8 floats. Not what jump, flap or the airborne tick read |
| 0x198598 | 0.70709997, the jump-slope threshold |
| 0x37BE98 | ControllerState[4], stride 0x54 (snapshot label `g_controller_state`) |
| 0x1A7AE4 | Active controller index (0–3, 4 = none; 4 is its value in the XBE, and 4 reads ControllerState[0]). NOT the air-power level |
| 0x1A25B4 | f32 10.0, the swim stroke's target speed (the FMUL at 0x8B7BF, `swim_speed_scale`'s site). 11 disp32 readers: 10 in `.text` (0x2F136, 0x2F166, 0x2FF5E, 0x47B51 inside the move code 0x47380, 0x71424, 0x814F4, 0x81598, 0x8297D, 0x85CB6, 0x8B7BF) and 1 in DSOUND (0x13A84B), so the slider redirects its FMUL instead of editing the constant |
| 0x1A25B8 | f32 6.0, the descent-flap threshold (`FCOMP` at 0x893C0; snapshot label `g_flap_subsequent_threshold_6m`) |
| 0x1AAA48 / 0x1AAA4C / 0x1AAA50 | The HUD's `max hp` lookup record (it points at the name) / the cache's flag byte / the cached f64 (400.0 in vanilla) [xemu s6 §6] |
| 0x1989C8 | f32 1/30, Balthazar's AI tick time (readers 0x273B6 and 0x27407, both in his think 0x273B0); fps_unlock's `balthazar_ai_tick` entry rewrites it to 1/60 |
| 0x38CA80 / 0x38CA70 / 0x38CA68 | The cvar records `enable cheat buttons` / `enable debug camera` / `enable snapshot`, all default 0, value at record+4 (`RE_XBE.md` § "CVar layout"). 0xFFFC0/0xFFFD0/0xFFFE0 are atexit thunks, not getters |

**x87 control word: 0x023F** (53-bit precision, round-to-nearest, all exceptions masked).
- The game calls `_controlfp(_PC_53, _MCW_PC)` at 0x59684 (helper 0xEBE3E), and the CRT does the same at 0xF0E1F.
- Every xemu dump read 0x023F [xemu s1, s4].
- The CRT math helpers compare against 0x27F (0xED713) and take a reload path otherwise. Results are identical [spike].
