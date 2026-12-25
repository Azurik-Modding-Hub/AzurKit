## 6. Bytes landed, no in-game effect: the catalogue

Common lesson: test the value where the game **consumes** it, not where you patched it.

For XBR-side results there is a second suspect: the game plays its HDD-cached copy of a file whose `filelist.txt` line is unchanged (`docs/RE_DATA.md` § "filelist.txt — the integrity manifest and the HDD-cache key"). Every build now rewrites the line of each file it changes; an XBR null result tested before 2026-10-09 may have been that cache [inferred]; re-test it with a current build.

| # | Attempt | Why it did nothing | Status |
|---|---|---|---|
| 1 | Jump v1: five 9.0 imm32 writes (0x84ED3, 0x856D4, 0x890EA, 0x89126, 0x8D322) | Those set air control (+0x140), not jump speed | Fixed by the FLD at 0x89160 |
| 2 | Flap v1: `FADD [0x1A25C0]` at 0x896EA | A boost in the airborne tick behind input flag 0x40, the cheat-buttons flag never built in retail. wing_flap never reads 0x1A25C0 | Fixed by the FLD at 0x893AE |
| 3 | config.xbr `walkSpeed`/`runSpeed` | Thought dead; **both are live**. `runSpeed` (CritterData+0x40) is the walk base; `walkSpeed` (+0x38) is the walk→run animation threshold, two more speed tests and the vertical swim speed (§3). The old null result: the slider wrote the mislabelled table (AZ-113), or wrote `walkSpeed`, or a warm HDD cache (AZ-112) | The walk slider sets `runSpeed` (D53); seen in game at k = 2 and 0.5 [xemu s3, s4] |
| 4 | Air control v1 (the five static sites only) | 0x83F90 rewrites +0x140 on every jump and flap | Fixed (`RE_MOVEMENT.md` "Air-control speed has TWO dominant writer sites") |
| 5 | Roll v1–v4 (FMUL at 0x849E4, v2 forcing flag 0x40, v3's slope-slide constant 0x1AAB68), `root_motion_roll` shim at 0x866D9 | The roll is BLACK's attack move `roll forward` (state 0x100), driven by root motion in 0x8C630. The 0x849E4 FMUL is the cheat-buttons turbo and scales stick magnitude, which the roll never reads; 0x866D9 wraps walk_state, which state 0x100 never runs | Fixed (D29): a 36-byte shim at the CALL at 0x8C745, ×k on the desired velocity's x/y when entity+0x134 == 20; seen in game [xemu s2] |
| 6 | Climb: constant 0x1980E4, shim at 0x883FF | Cause not established; the 2.0 does move the body on the rungs (2.0 × dt a tick, xemu sitting 2.185), so the old test likely missed it | Back since Step 2.185: `climb_speed_scale` hooks the 2.0's two readers and the 1.5's (0x1980E0) five, seen in game |
| 7 | `flap_at_peak` v1 0x89381, v2 0x8939F, v3 shim 0x89409 | The patch only changes vz when z > peak_z, i.e. on the 2nd and later flaps; a 1-flap shield with no gauge refill never gets a 2nd flap, so the null result is plausibly a test-condition artifact [spike] | **Unresolved**; deleted (D18) |
| 8 | Slope slide: 0x1AAB68, shim at 0x8A095 | The runtime value at 0x3902A0 is a turn rate (500·π/180), not a speed [inferred] | Deleted (D18) |
| 9 | `animation_root_motion_scale` hook at 0x43066 | No effect at any scale; the real commit site is unknown | Deleted (D18) |
| 10 | XBR Editor edits to `armor_properties.Flaps` | They targeted 0x4000, which is `attacks_anims` (no `air_shield_N` column or `Flaps` row), so they matched no cell | Fixed: 0x2000 is labelled `armor_properties` (AZ-113) |
| 11 | Every non-`player_physics` slider (GUI) | The backend forwarded only `pack_params["player_physics"]` | Fixed |
| 12 | `walk_scale=0.0` | The allocator reused its own all-zero output, cross-linking two sliders | Fixed: the carve floor is `.text`'s raw end (AZ-001); explicit 0.0 scales reach the patcher (AZ-025) |
| 13 | Walk patch injecting a raw value | It wasn't vanilla × scale (3.0 became 43% speed) | Fixed |
| 14 | `player_max_hp` writing `critters_damage` garret4 `hitPoints` | The player never uses it: critter init 0x409C0 reads species+0x14 only when a spawn passes a negative HP, and the player's spawn passes the inventory `hlth` slot (from `settings_foo` `initial hp`) | Retargeted to `initial hp` (Starting HP) + `max hp` (HUD scale), D44/D45; seen in game [xemu s3, s4] |

**Open:** `flap_entry_fuel_cost=0` (D17). The per-jump cap stays at Flaps (1/2/5), and flaps within it leave the gauge at 1.0, so a second jump flaps as often as the first (`test_flap_fuel_cost_semantics`). "Infinite" is wrong per jump, and two things still drop the shield [xemu s6 §1(b), §1(c)]: **a press past the cap** (0x89330 → 0x837A0; L2 stubs it and reports the call) and **a descent flap** (d > 6.0, §4) at the vanilla `flap_descent_fuel_cost`. At entry cost 0 a descent flap would still drop it, because its cost is a separate PUSH (0x893CE) [inferred]. So "unlimited across jumps" holds only while every jump stays within its cap and above the descent threshold; the user-facing texts say so.
