## 2. Player-movement function map

Isolation ratings are [spike]. "—" means unnamed in `ghidra_snapshot.json`.

| VA | Snapshot name | Calling convention / notes | Isolation [spike] |
|---|---|---|---|
| 0x8C230 | — (per-frame player tick, vtable slot .rdata 0x19BC6C) | ECX = entity; builds a 0x150-byte input struct on its stack; plain RET | HARD as a whole (379 reachable fns, 110 indirect calls) |
| 0x84F90 | `player_input_build` | Reads ControllerState 0x37BE98 + idx·0x54 (idx at 0x1A7AE4). Copies dt from 0x1980A0 into input+0x04 (load 0x85041, store 0x85049) | MEDIUM |
| 0x84940 | `player_input_tick` | plain RET, no callees | EASY |
| 0x8CCC0 | `player_physics_state_machine` | [esp+4] = entity, EAX = input (held in EBP / EDI inside); RET 4. Only direct caller is 0x8C37D | — |
| 0x89060 | `player_jump_init` | ESI = entity, EAX = input; result in AL; plain RET | EASY (4 stubs) |
| 0x83F90 | `player_airborne_reinit` | EAX = armor_mgr in, ECX = &entity+0x140 out; plain RET. Runs once per jump and per flap: its only direct callers are 0x89147 (jump) and 0x89348 (flap) | EASY |
| 0x89300 | `wing_flap` | ESI = entity, [esp+4] = input; RET 4. Only direct caller is 0x8D37A, in the state machine's air case | EASY |
| 0x842D0 | `consume_fuel` | thiscall: ECX = armor_mgr, float cost on the stack; RET 4. Callers 0x89354 (cost 1.0) and 0x893D4 (cost 100.0) | EASY |
| 0x85F50 | `player_walk_state` | EAX = entity, [esp+4] = input; RET 4 | MEDIUM up to its 0x860C8 call, HARD after |
| 0x85700 | `gravity_integrate_raw` | ESI = entity, ECX = input, EDX = &desired velocity, EAX = RVO output, [esp+4] = g; RET 4. Full note in its `vanilla_symbols.py` entry | EASY itself, but calls 0x47380 at 0x857FE |
| 0x88990 / 0x8C7D0 → 0x8C630 | `player_attack_enter` / `player_ground_attack_tick` → `player_attack_root_motion` (the attack-move entry and tick; the roll) | 0x88990: EDI = entity, [esp+4] = input, [esp+8] = new state (0x100 ground, 0x102 air); RET 8; runs the first tick. 0x8C7D0: EDI = input, [esp+4] = entity; RET 4; calls 0x8C630 (entity, input, &heading quaternion; RET 0xC), which hands the root-motion velocity to 0x85700 at 0x8C745 | EASY with 5 stubs (`PlayerSim.roll()`) |
| 0x47380 | — (collide/move) | 836 insns; sweep calls 0x94210/0x944B0. Also holds the ground-acceleration ramp and the landing result, plus 3 fps_unlock sites | HARD |
| 0x89480 | `player_airborne_tick` | EDI = entity, [esp+4] = input; RET 4; reads gravity at 0x8950B | MEDIUM-HARD |
| 0x89A70 / 0x87F80 / 0x8B700 | `player_slope_slide_tick` / `player_climb_tick` / `player_swim_tick` | 0x87F80: EAX = entity, [esp+4] = input; RET 4. 0x8B700 the other way round: **EAX = input, [esp+4] = entity**; RET 4. Its 6 callers: the ground, swim (0x8D1CB), slope, zipline and air cases and the hit's 0x102 (0x8D118, 0x8D1CB, 0x8D221, 0x8D26B, 0x8D2B5, 0x8D35F), not climb (0x8D3A9) or the attack moves (0x100, 0x101). It writes state 6 at 0x8BD35 while the swim gate (input+0x135 & 1) is set and either the depth input+0x14C is at least 0.25 m (0x198110) or the player already swims (`docs/RE_XBE.md`, 0x60BD0's row). State 1 (climb) is written only inside 0x87F80 and 0x88490, and 0x88490's only caller is 0x87F80 (0x88473) | HARD |
| 0x8BDB0 | — (the move-state setter) | EAX = entity, ECX = state, EDI = input (its +0x1C tested at 0x870E1 and 0x8B6C1 [inferred]), [esp+4] = animation, 8 stack dwords in all; RET 0x20; writes +0x94 and +0x16C. Six callers: 0x86920, 0x86DD0, 0x87120, 0x87470, 0x87950, 0x8B1D0 | — |
| 0x8B1D0 | — (the step-up check) | `player_walk_state` calls it at 0x8613E only after a walk-move contact with f32 `[esp+0x1A8]` < 0.8 (`[0x1980CC]`) and the stick pushed (input+0x1C ≠ 0). A return of 1 sets, through 0x8B6C1, state 0x100 with animation 0x35 for 5 rows [xemu s6 §5: only on S4's lip, contact 0.7922; at the vertical face 0.0, returned 0] | — |
| 0x8D600 | — (the player's hit handler, virtual) | ECX = entity, [esp+4] = the message. amount = 0x83FE0(armor_mgr, damage type); then knockback 0x30BD0, animation 0x42750, state **0x102** written directly at 0x8D693, and `apply_damage(critter, HP − amount, 0)` at 0x8D6AF | — |
| 0x44640 | `apply_damage` | stdcall(critter, new absolute HP, flag): clamps to [0, critter+0x214] and writes +0x210; on a > 0 → ≤ 0 change it calls 0x61360 and 0x43FA0 | — |
| 0x8CE77–0x8CF35 | (inside `player_physics_state_machine`) | The per-tick death check: HP ≤ 0 and state ∉ {7, 8} → a death animation and state 7. HP poked to 0 dies on the next tick with no `apply_damage` call [xemu s6 §6] | — |
| 0x42E40 | `anim_apply_translation` | ECX = four floats it copies to anim_obj+0x18C and normalises, 16 stack bytes (RET 0x10), plus EAX (`player_walk_state` sets it at 0x866D2; forwarded to 0x61100), probably a hidden output buffer [inferred] | HARD (needs animation assets) |
| 0x3C700 | `load_armor_properties_config` | Reads `config/armor_properties` through 0xD1420/0xD1520/0xD1630; float→int 0xF5A40. Ran with 7 stubs, including asset lookup 0xA67A0 [spike] | HARD unstubbed |
| 0xA9000 | — (assert handler) | [esp+4] = source file, [esp+8] = line, EDI = expression, EAX = message or 0 (all 125 direct call sites). Never returns: spins Sleep → KeDelayExecutionThread | L2 hooks it (`ProbeError` with file and line) |
| 0x58E40 | — (main loop) | main dt 0x1983E8, rate double 30.0 at 0x1A28C8 | — |

- **State dispatch:** jump table at 0x8D4BC indexed by entity+0x94: 0
  ground 0x8D10C, 1 climb 0x8D3A9, 2 air 0x8D335, 3/4 slope
  0x8D202/0x8D25F, 5 zipline ride 0x8D2A9 (the ride 0x8A510, which it
  calls at 0x8D2E4, is state 5's only writer, at 0x8AB4B; Step 2.121),
  not a prejump, 6 swim 0x8D179, 7/8 dead 0x8D0A9/0x8CFC3. A `true`
  return from a handler ends the frame, so the tick that jumps or flaps
  skips that frame's airborne integration [spike].
- **Stub pop counts** (first-RET scan): 0x42910 `anim_change` 12, 0x42E40
  16, 0x8BE00 `fall_death_dispatch` 4, 0xA5CA0 8, 0xA1C70 16, 0x837A0
  `armor_reset_out_of_fuel` 4, 0x8D4E0 8. The scan fails on noreturn
  0xA9000 (it picks up a neighbour's `ret`).
