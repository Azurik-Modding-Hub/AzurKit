# Pending work

Every task still open when the 2026-11-08 session ended (Step 4.32, which
rewrites Step 4.23's list). When it was written (2026-11-09, about 04:00
PST), `main` was 6a99347f: stack 2 had landed (the Variants editor, the
whole Modkit port and its test-port lanes 4.27-4.29). v1.0.1 was the last
release, and stack 3 (4.31, then 4.30) was queued on `main`. Modkit's
checkout was deleted that session (D1171). Everything Modkit had is now
AzurKit's or is retired by name in group 13.

Step, D, AZ and Q ids are the private ledger's. When an item is done, drop
it in the commit that does it, and add new items to the group they fit.
Nothing waits on the owner except the owner-only acts in group 12 (D115).

Step 4.47c brought it up to date on 2026-11-11, against the landing
queue's tail (09564439, behind 1.0.3's release commit 7a4bab60), after
the 11-10 session's steps 4.37-4.47. A done item is struck to one line
naming what closed it, so the numbers that tests and decisions cite still
point; a new item takes the next free number in its group. Step 4.47g
added the 2026-11-12 session's items (2.5, 9.43, 10.14) and brought 10.12
up to date. Step 4.59a brought groups 2-6 and 11 up to date on 2026-11-14
against `main` d1823858, after 1.2.0 (D1264's sweep). Step 4.63b brought
group 9 up to date on 2026-11-14 against `main` dd5f925a (1.3.0), D1264's
last sweep: each item still open names the lane that closes it
(4.64a-4.64g), and group 12 holds its questions' defaults. Step 4.74a
brought it up to date at the 2026-11-15 session's wrap-up (D1304), against
`main` ffa5f9ba: the death realm unlock (4.71a-e, 9.49) and 4.73a had
landed, 1.3.1 was out, and 1.4.0 was cut in the same lane (2.9). Step
4.81a brought it up to date at the wrap-up of the 2026-11-23/24 research
session (D1304, D1307-D1334), against `main` aeb97a72: 4.75a-f, 4.76d,
4.77a, 4.78a, 4.79a-c and 4.80a had landed, and rounds 1 and 2 of the
research were part run (group 6's arc, 6.9-6.14). Step 4.86a brought it up
to date at the wrap-up of the 2026-11-25/27 research session (D1335-D1357),
against `main` 1b75e22d: round 2 had landed and gone out as 1.5.0 (2.10),
round 3's engine half (4.83a-c) and 4.83j's fill fix had landed, 1.5.1 was
cut in the same lane (2.11), and round 3 and the simulator area's round 2
were part run (6.15). The 2026-11-30/12-02 session stayed on the owner's
asks instead (D1367): 1.5.2 and 1.5.3 went out (2.12, 2.13), and then it
worked through this list (D1373, D1374). Step 4.91f brought it up to date
against `main` 6237e9dc (1.5.3) with that batch's first stack (4.91a-d)
and its gait sitting (4.91e). Step 4.92e cut 1.5.4 (2.14) against `main`
ca2fc2b6 with batch 4.92 (4.92a-d) and brought its rows up to date. Step
4.93d cut 1.5.5 (2.15) against `main` cdc19ecc with batch 4.93 (4.93a-c,
4.93e, 4.93f) and brought its rows up to date. Step 4.95a brought it up to
date at that session's wrap-up (D1381), against `main` 7fb64668: 1.5.4 and
1.5.5 were out, and batch 4.94 had landed for the next release (2.16). The
next work is what players notice: visible bugs and rough edges first
(D1382). Round 3 (6.15) waits for a research session.

## 1. The Variants editor's first Check (D1181, D1192)

1.1 is out (2.3), and every path holds its line. What is left here is
polish, after the next session's research (group 6, D1304).

1. **The target** (D1244, amending D1194 and D1201; D1204): tiered by how
   often players meet it. A Check players meet often (her own copy's first,
   after her copy's first edit, after Scale, a Jiggle stiffness or a colour,
   and by default, as Step 4.55a's rows start, after a sound, Import PNG,
   Moves, Attacks or Effects edit) takes 30 s at most in each
   of WebKit, Chromium and Firefox and 15 s in the app; a rare one (after a
   Shape edit, one with no shipped parts) and a reshape's first build and
   pictures 90 s and 45 s. The perf gate holds each op to its tier's line,
   one past it a debt row (Step 4.49a; INTERNALS.md's tiers). It is
   measured on this Mac, busy, beside other projects' load (D1107): no idle
   rerun and no line change but the owner's; on CI's runners the tests keep
   their bounds. Rounds go on until every path holds its line with margin.
   ~~Then one real-Safari first Check, in one window (D1089, D1202)~~:
   done on 11-15 on 1.3.1's site in Safari 27.2 (the session's Safari
   read). Her copy's first Check S78 took 15.9 s, the same Check again S79
   1.9 s, a let go S81 4.9 s and the Check after it S84 41.3 s, each within
   its line with a moving bar, and the tab survived (one WebContent
   process, 2.77 GiB peak footprint). What it left is 1.5's, now 12's.
2. **Where it stands** (main's `--all` run of 11-14 on e2881d3e, 1.3.0's
   parent, medians on this Mac): her own copy's first Check reads S78 3.9 s
   in WebKit, 3.7 s in Chromium and 5.9 s in Firefox, A92 2.2 s in the app.
   A Check after a Shape edit reads S84 37.6, 40.0 and 52.0 s, A98 14.1 s
   in the app; one with no parts S88 49.7, 53.0 and 75.8 s; a reshape's
   first pictures S52 59.5, 60.0 and 83.8 s, A60 28.4 s; its first build
   A31 22.4 s; the quick preview A95 1.3 s. The same run's release
   reference (1.1.1's) read S84 107.7 s in WebKit, A98 45.3 s, A60 50.5 s,
   A31 41.1 s and A95 10.4 s. Natively and serially a Shape-edit Check
   takes 20.7-20.8 s, from 24.0-26.7 s on the stack below the
   subdivision's kernel.
3. **The plan** (4.37e's design): round 6's A (4.37e1), C (4.37e3), F
   (4.37e4) and B2 (4.37m1) landed. D1, E and D2 landed in 1.2.0 (Steps
   4.55b-4.55d: the mesh plan's position steps, the rig and the
   subdivision compiled, bit for bit their twins, and the quick preview's
   moving bar), with their parts re-recorded (4.55e: booblord's content
   v11).
   Open: G (the paint for wasm), H (the Check ahead), K (the clip import),
   round 5's pictures-first (r5g) and R7b (later by reference). 4.37e's
   forecasts are superseded by item 2's numbers; round 7 is undesigned.
4. **Levers named so far:**
   - ~~a narrower key for a texture or colour edit~~: done by 4.93a
     (f0fb16c7). Since 4.37m1 a colour edit redid only the size's scratch
     dress, no longer the restyles and LODs 4.6n found. The size is now
     kept by what its dress reads, so a colour, PNG, sound, LOD distance or
     Scale edit takes the kept one. A colour edit's Check of her copy went
     from 6.64 to 5.04 CPU-s on the efficiency cores and from 2.55 to 1.91
     on the performance cores (a quarter, native). A `textures` row's edit
     still redoes both restyles and the LODs: their parts hold painted
     texels, and the page has no control for it (9);
   - beamlord has no Check parts: her Check reaches only `size`, so D1197
     published nothing (4.37m). Her own copy's first Check does the whole
     work: 2.2 s native, 5.3 s on the site's engine (4.37a). Her size parts
     are 10's;
   - ~~perf rows that time a Check after a Shape, Scale, Jiggle or colour
     edit and one with no parts~~: done by 4.37e0 (A98, A99, A104-A106,
     S84-S88), on `main` since 1.1.
5. ~~The parts' download~~: done by 4.93b (fb51a678, 9db1f446), as
   designed, not the label-only fallback. A first Check's parts (48 files,
   21.8 MB, for her copy) came one request after another with no line. Now
   they download before the dress, six at a time on the site and four in
   the app, under "Downloading its parts" with bytes received of the
   total, and a browser test drives it in all three browsers. A source that
   gives no answer costs one wait, as before. What is left is 12's.
6. ~~Parts keyed by their inputs~~ (D1195): landed in 1.1 (4.37m1;
   e6e28279, 3683263c). Each Check part is keyed on its stage's inputs
   alone, so every app takes the recording host's parts, close enough off
   it (D1016).
7. ~~A variant's pictures, dressed~~: fixed by 4.46a1, carried in 4.55e
   (keyed on `parts.VERSION` and the drawing's files).
8. **The Firefox Shape-edit gap** (D1209, D1244): its line is a rare
   Check's 90 s (S84). On main's 11-14 `--all` it reads 37.6 s in WebKit,
   40.0 s in Chromium and 52.0 s in Firefox (one sample each; 11-11:
   113-117, 180 and 256 s), each under 90 s with a moving bar, so no
   browser's goes under group 9's known flaws. The rare Check with the
   least margin is now Firefox's S52, a reshape's first pictures, at
   83.8 s (6.2 s), then its S63 at 79.3 s and S62 at 77.2 s.
9. **Paths with no perf row** (4.49a's design): Step 4.55a timed the
   page's. A107/S89 (a sound edit: the Sound line), A108/S90 (Import PNG),
   A109/S91 (a Moves pick), A114/S92 (the Attacks tab's Damage) and A115/S93
   (an Effects row added, then its first number) time a Check of booblord's
   copy after each, at the frequent tier: `perf.check_tiers` starts a new
   heavy op frequent, and a rare line for those after Import PNG or the
   Moves, Attacks and Effects tabs is the owner's call. On 11-13 (load
   5-10) their medians were 3.0-7.4 s in the app, 5.9-17.7 s in WebKit,
   5.3-15.9 s in Chromium and 6.9-26.3 s in Firefox, each within its line;
   the closest is Firefox's Check after an Effects edit (S93: 22.0 and
   30.7 s). What is left:
   - ~~The first Check after any edit of her copy~~ worked out her whole
     dress: fixed by Step 4.60b (D1273). The page hands a recipe back
     with its numbers as JavaScript writes them (1.0 as 1, -0.0 as 0),
     and the parts' keys read a spec by its `repr`, so the first edited
     Check asked other keys than her own Check had kept. The sdk now gives
     an edit, its sha and its Save, Save as and New from this the number
     forms the saved recipe holds wherever the numbers are equal. On its
     gate A116 read 6.7 s (22-33 s before) and S94 17.2 s in WebKit (51-55
     s), her own Check unchanged (A92 4.1 s, S78 7.3 s). Left: a copy
     saved from the page under 1.2.0 or before keeps the page's forms, so
     its first Check works the dress out once more (not migrated, D115);
     ~~an edited community-only character (sent "unsaved") still checks in
     the page's forms~~: fixed by Step 4.70a (D1288), its first Check after
     an edit missing 1 part (the edit's own stage) where it missed 10.
   - **A texture row** (the recipe's `textures`) has no control on the page
     (JSON only, 4.37e's F4), so no row times it: about 21 s natively and
     37 s on the site's engine (4.37a's P5). Import PNG is a `colours` op on
     the dressed body, 2.7 s natively.
10. **beamlord's size parts don't ship** (4.93a): she reads no content
    entry's file, so `record_shipped.py` has no entry to put them in. Her
    copy's first Check would save 18-27 % of its CPU (native). A small
    lane that gives her entry a parts folder (D1197).
11. **A Scale edit seems to cut the same LOD again** (batch 4.93's design,
    read in the code, not proven): its Check still works out two bakes, both restyles and the
    shadow LOD with its cut (22.3 CPU-s, 11.7 of it the restyles). The cut
    looks to be kept under the file's name where the recipe has a mesh
    (`apply_player_model`'s `lods_mesh` and `shadow_mesh`), so each Scale
    cuts the same LOD 0 again. Round 7's to read.
12. **The parts' download, not yet measured on a real network** (4.93b):
    one real-Safari first Check (D1089) on 1.5.5's site. On 1.3.1's it
    took 15.9 s (Playwright WebKit's 7.7 s from a local clone), and its
    first 6.6 s showed a bar with no percentage: likely the fetch, never
    shown to be. If "Downloading its parts" lasts under about 1.5 s, the
    wait was something else. Also left: every site Check asks the engine
    for the list first (35 ms native; no perf run has timed it yet), and a
    copy edited in Scale before its first Check downloads up to 12.5 MB it
    then can't use, once.

## 2. Releases and content

1. ~~1.0.2~~: out on 2026-11-09 (tag `v1.0.2`, 15c16383).
2. ~~The content push~~: the hub's `main` is booblord v16 (7d6dcdf, which
   needs 1.5.3) since 1.5.3's publish (2.13), after v15 (9a44e50) from
   1.5.2's (2.12), v14 (b5ba4c9) from 1.5.1's (2.11), v13 (db880f7) from
   1.4.0's, v12 (baef191) from 1.3.1's and v11 (a3bf5e7) from 1.2.0's
   (D1266); it moves to v17's needs commit (a72b4c9, which needs 1.5.4)
   at 1.5.4's publish (2.14), and to v18's (d0daefb, which needs 1.5.5) at
   1.5.5's (2.15). CI's `CONTENT_COMMIT` pins v18 (bb8e4da, the needs
   commit's parent) since 4.93c (her Check parts re-recorded for 1.5.5,
   from v17), after v17 (dda7d5f) from 4.92d (the same for 1.5.4, from
   v16) and v16 (c8664d8) from 4.90k (her Check parts
   re-recorded for 1.5.3, made again from v15: 4.90h's v16, 26e3822, and
   4.90i's v17, 19f0543, were never published), after v15 (c4922ee) from
   4.87c (her Axion fix and the Check parts re-recorded for 1.5.2, 2.12).
3. ~~1.1~~: out on 2026-11-13 (tag `v1.1.0`, d226ddad), with 4.38a and
   4.38b.
4. ~~1.0.3~~: out on 2026-11-11 (tag `v1.0.3`, 7a4bab60), with 4.37r and
   4.37h; 4.37t went out in 1.1.0.
5. ~~booblord's rework~~: content v10 with 1.1.1 (tag `v1.1.1`, 719cfba5;
   Step 4.48b); v11 keeps her v10 recipe.
6. ~~Content that fits the app it reaches~~: done in Step 4.59b. The
   manifest's top-level `needs` (`{id: "1.3.0"}`) greys an entry too new
   for the app with "update AzurKit", and Install and Update refuse it
   before any fetch; `content.py` reads it since 4.92c (the sdk did
   until then, so that moving it waited for a parts re-record, 10.18).
   The content repo's `scripts/check.py` takes `needs`
   and `description` (its commit c096e10, pushed when 4.59b lands). It
   helps the apps after 1.2.0: the hub sets `needs` when its `main` moves
   at a release's publish, and an app up to 1.2.0 still refuses a moved
   recipe after the fetch, its line unchanged.
7. ~~1.3.0~~: out on 2026-11-15 (tag `v1.3.0`, dd5f925a; published
   12:18Z, D1275, D1291), the last Intel Mac app (D1290).
8. ~~1.3.1~~: out on 2026-11-15 (tag `v1.3.1`, a794cee5; published
   17:27Z; D1282, D1300). It drops Intel Macs (D1290) and carries group
   9's fixes and the polish batch 4.70a-c: the community-only forms, the
   pool's quiet stop, and the lock's cryptography cap lifted as cleanup
   (D1299), which closed the three Dependabot cryptography alerts. Content
   `main` moved to booblord v12 (baef191), which needs it. Its CI passed
   Linux's three parts at the first try (run 43730247885); main's run
   before it lost Linux's runner once (43713171050, green on its rerun;
   8.37).
9. ~~1.4.0~~: out on 2026-11-15 (tag `v1.4.0`, 74c0e943; published
   21:25Z), cut by Step 4.74a with the death realm unlock (4.71a-e, 9.49;
   D1301-D1306) and 4.73a's test guard (8.18). Content `main` moved to
   db880f7 (v13, needing 1.4.0) at its publish, so the apps up to 1.3.1
   keep v12.
10. ~~1.5.0~~: out on 2026-11-26 (tag `v1.5.0`, f91ecd75; published
    20:22Z), round 2's logic checked in xemu (4.79d: seeds change; toD1's
    door from the sewer, d1's floor 10 asks the death keylock, the refused
    moves out), without AZ-373 (D1346), with 4.82b's Shape drag fix.
11. ~~1.5.1~~: out on 2026-11-27 (tag `v1.5.1`, ec3ad771; published
    16:20Z; D1356), cut by Step 4.86a: 4.83j's fill fix (9.56: an item
    held more than once stays out of a container whose hold its touch
    exceeds; level > 0 seeds at fill 4, D1355, so 1.5.0's Easy, Hard and
    Expert links are refused by name) with round 3's engine half (4.83a-c)
    and 4.86c's parts re-record (its native libraries moved
    `parts.VERSION`, 10.18). Content `main` moved to b5ba4c9 (v14, needing
    1.5.1) at its publish.
12. ~~1.5.2~~: out on 2026-12-01 (tag `v1.5.2`, e9a9e1d8; published
    21:53Z; D1365, amending D1362, which had the Windows fix ship
    alone): 4.87a's Windows start fix (AZ-860, D1361: the app clears the
    download mark from its own files, and says what to do where Windows
    still refuses .NET) with booblord's Axion (4.87b, D1359-D1363,
    D1369-D1371: her Axion attacks jab forward and root her as Garret's
    do, her spin weapon still moves, all four booblords), 4.88a's joint
    moves (D1364, D1366), 4.88b's model-tool gaps (D1368) and 4.87c's
    parts re-record (content v15, which needs 1.5.2), and 4.89a's two
    devkit fixes (the kit's live-critter target, the harness selftest on a
    busy box), landed before its tag. Cut by Step 4.87d. Content `main`
    moved to 9a44e50 (v15, needing 1.5.2) at its publish.
13. **Round 3's release** (D1356; D1362 and D1365 move it past 1.5.2,
    and 1.5.3, 1.5.4 and 1.5.5, 14 and 15, went first): round 3's derive batch
    (`DERIVE_VERSION` 9), the four-level witness gate and round 3's
    sitting (6.12, 6.15), its notes saying seeds changed. ~~1.5.3~~: out on 2026-12-02 (tag
    `v1.5.3`, 6237e9dc; published 05:39Z), cut by Step 4.90l. The
    2026-11-30/12-02 session left round 3 alone (D1367) and after 1.5.2
    shipped D1373's small fixes and the walk-rate lane first (D1372,
    D1374, D1375, D1377-D1379): a walk or run W7 can't calibrate timed by
    the played clip's feet on the floor (4.90b, D1379; 4.90i fixed the
    sleeths' run and the noreht's hooves after the batch's xemu sitting
    failed them, and 4.90k left the rider's feet out of "overlord and
    golem"'s run, 9.57), Garret's run for a body with none of its own
    (4.90f, D1377), the reverse clip (4.90c, AZ-870), the glTF import's
    mesh note (4.90d, AZ-866), the unplaced rule's other loads (4.90e,
    AZ-872), the Check's count of a body the player's copy serves alone
    (4.90a, AZ-863; 4.90g, AZ-874), the kit's floor-cast guard (4.89b;
    AZ-865, AZ-871), the jiggle preview test on the new run (4.90j,
    AZ-875) and booblord's parts re-record (content v16). Content `main`
    moved to 7d6dcdf (v16, needing 1.5.3) at its publish. The batch's
    rows are 9.54-9.60 and 10.22-10.26.
14. ~~1.5.4~~: out on 2026-12-02 (tag `v1.5.4`, c15b635f, which holds
    4.92h's line-end fix, AZ-885, on cdc19ecc; D1374, D1380): a walk or run timed by
    the feet that reach the floor, any foot over 0.1 of the height left
    out (4.92a, AZ-880: the skrits' run 3.575 to 4.726, their walk 0.900
    to 1.079, catalisk's run 1.362 to 1.418), and a backward walk or run
    with no clip of its own played as its forward twin's clip run back
    (4.92b, AZ-881; D1378's twin rule kept: 50 species under anims
    garret4 and 52 under own, town_female_2 and "overlord and golem"
    among them), both passed by batch 4.92's xemu sitting and its skeptic
    (9.55-9.57); `parts.VERSION` on the dress kernels' sources and a pin
    of the facts rows (4.92c, AZ-882, 10.18), with `needs` read in
    `content.py`; booblord's parts re-record (4.92d: `parts.VERSION`
    2-0924ab382d04, content v17, booblord v17, which needs 1.5.4 at the
    publish). With batch 4.91 (4.91a-d): plain runs install the content
    CI pins (AZ-876), the Ghidra apply test on a busy box (AZ-877),
    `model import`'s part file and moved count (AZ-878) and an edited
    community-only character's sha (AZ-879). Content `main`
    moved to v17's needs commit (a72b4c9) at its publish. The batch's rows are 9.55-9.57,
    9.62, 9.67, 10.18, 10.27, 10.28 and 10.31. It landed as cdc19ecc, with
    4.92f's and 4.92g's test fixes on top of its version commit.
15. ~~1.5.5~~: out on 2026-12-02 (tag `v1.5.5`, 6c1d4c8b; cut by Step
    4.93d; D1374, D1380): a dress's size kept by
    what its dress reads, so a colour, PNG, sound, LOD distance or Scale
    edit's Check takes it (4.93a, 1.4), a Check's shipped parts downloaded
    first under their own bar (4.93b, 1.5) and booblord's parts re-record
    (4.93c: `parts.VERSION` 2-9bf0572ce457, 111 part rows, 6 of them the
    copies' sizes, and 10 rows that list what a Check downloads; content
    v18, booblord v18, which needs 1.5.5 at the publish). Tests only: a
    backward slot's copy (4.93e, 10.31) and every player-model shim's data
    span (4.93f, 10.8). No golden and no built byte moves, so no xemu
    sitting. Content `main` moved to v18's needs commit (d0daefb) at its
    publish. The batch's rows are 1.4, 1.5, 1.10-1.12, 8.42, 9.68, 10.8
    and 10.31-10.34.
16. **Batch 4.94, unreleased** (7fb64668; D1384): it ships with the next
    release that has something players notice, with no release of its own.
    4.94a: an edited community character read after a sibling's Check
    (9.66). 4.94b: line ends (AZ-885), Europe's vtables (10.27), `oracle
    down` (10.28) and the tests of 10.32 and 10.34. Its change notes wait
    in `docs/devlog/`.

## 3. Stack 3 and 4.31's outcome

1. ~~Stack 3~~: landed (5a3b0954); 4.31 and 4.30 are in 1.0.2.
2. ~~A31 and A60 were load, not code~~: stale (2026-11-14). The reference
   is 1.1.1's run (41.1 s, 50.5 s), and group 1's kernels halved them
   (4.55e's gate: 21.9 s, 27.5 s). A60 reads 28.4 s on main's 11-14
   `--all`, with a bar, under its 45 s line, and no debt row.
3. ~~4.30's perf watch~~: read 2026-11-14: `world()`'s size doesn't show.
   On stack 3's gate S19 read 0.069 s, S21 1.27 s, S70 0.357 s and A25
   0.351 s, against stack 2's 0.068, 1.40, 0.318 and 0.521; flat since.
4. **4.30's prose nits:** `characters/draw.py:299` and
   `randomizer/art/draw.py`'s module docstring and `:289` still name the
   deleted `body_preview` and `draw_previews`, and `draft/tiers.toml`'s
   comment names `tier_gap`. Each edit moves a recorded digest: the
   built-ins' picture keys (record_goldens' `DRAWN`), `ART_VERSION`, and
   with tiers.toml every level's derive stamp. So they ride on the next lane
   that re-records art and the characters' pictures, or restacks:
   tiers.toml's rides round 3's derive batch (`DERIVE_VERSION` 9: 4.79d's
   re-derive went to round 3 with AZ-373, 6.11); the art's two
   wait for the next art re-record.

## 4. Modkit's delete and the switch (done 2026-11-09, D1171)

1. ~~ModelKit's re-point~~: pushed over SSH (17637b2 on ModelKit's `main`,
   D1183); its leak guard names AzurKit's two manifests, the skill is
   installed and the content install is gone. Its own nits: group 10.
2. ~~Memory~~: AzurKit's project slug holds it, both `autoMemoryDirectory`
   settings point there, the old folder is kept (D1187).
3. ~~The xemu fixtures~~: sums 8 of 8 (2026-11-14); every sitting since
   11-09 boots from them.
4. ~~Tags~~: Modkit's archived repo holds `main` (f482ea041) and 14 tags,
   `reach-freeze` among them. `oracle-rando-6` and `modkit-final` were
   never pushed; the cites carry 8bfef0ca6, `main`'s parent, by sha.
5. ~~The delete~~: done 2026-11-09 (D1171, D1189); the empty folder is gone.
6. ~~Modkit's `$EV` tools~~: its halves are out (Step 4.59c, swapped
   2026-11-14): the modkit profile, fullsuite's Modkit gate with
   `suite_rules.py` and `suite_graph.py`, landq's Modkit queue and
   self-test and the Modkit branches of prune, ledger, brief and land;
   waitfor still reads `suite-receipts`. Every tool's self-test passed on
   the live set. The `.before-*` copies were thinned to the newest each at
   the 11-15 wrap-up.
7. ~~The archive~~: archived and private (D1185).
8. ~~Checks that needed Modkit~~: retired by name under D1171 (4.6i's
   end-to-end build, 4.6r's full build, 4.6j's plan, 4.13b's soak).
9. ~~Residue~~: in the evidence folder (G9).
10. ~~The xemu fork drive's discs~~: the drive is deleted (D1190); its zips
    stay in the evidence folder.

## 5. The 2026-11-09 session's wrap-up (done)

1. ~~The handoff log~~: its 11-09 summary.
2. ~~Memory~~: D1171-D1193 and the delete.
3. ~~A next-session prompt~~: 11-09's; session 05d17dd5 started from it.
4. ~~The whole run on `main`~~: G1's full receipts up to 15c16383.
5. ~~prune and the orphan sweep~~: nothing to delete (11-11).
6. ~~The lanes and branches~~: deleted 2026-11-10 (D1200).

## 6. Reach and the randomizer's research (D1304; the arc since 2026-11-23)

The 2026-11-23/24 session opened the reach engine for research again
(6.6), ran 6.5's resume steps and the research arc's first two rounds,
part run at its end (6.9-6.14). The next session starts at the arc: 6.10's
census and 6.11's lanes first, in 6.9's order. Group 7's reach and derive
ids, 9.26, 6.7, 6.8, 9.49's next steps, 9.54 and 9.55 are its rows; 10.11's
P7(b) is the reach rounds' yardstick. Then 8.29, with 3.4's art nits on the
first lane that re-records the art. Beside it: D1075's read at its start
(12.7) and a whole run on `main`'s head (the wrap-up skipped it while the
owner played, D1334); the parts' narrower key (10.18) is done by 4.92c.

1. ~~x7's route graphs~~ (D1172): 4.13f built all 44 (35.4 GiB) from
   5a3b0954 on 2026-11-09. They are stale again: the 11-10 reboot moved
   `router_key`'s device number, and 4.52b's `physics.py` edit (e9d55a12)
   moved every key. Nothing but the reach research reads them, and
   `load_router` rebuilds one on first use (0.7-54 s). The 11-15 wrap-up
   kept them (D1305); the rest is 5's.
2. ~~The 21 retired proof records~~ (D1175): 4.13f's reading stands
   (675f3e2b): records stay as history, their marks resolve and plans don't
   move (24 shipped marks rest on 18 of them). Re-proving them is 5's.
3. ~~Frozen reach data~~: stale since D1175 (675f3e2b). `recheck` passes
   over every retired record, so no level stops at the teleport. The 1,337
   conformance snapshots are 5's.
4. ~~4.13e's last re-points~~: done by 4.59d (INTERNALS' "Not ported"
   drops `db-extract`, the loader's `contact_stale` issue names `python -m
   devkit reach l3-contact`, `docs/REACH.md` points at group 7, and a
   contract test holds the engine's messages to scripts the checkout has).
   9.48's message, the last owed, is fixed by 4.64e (63837c32).
5. **The reach backlog** lives in the private plan: R1.23-R1.25, TD.2,
   TD.2b, TD.5-TD.7, R2.19a-j, the improvement rounds, the all-level run and
   R2.16g. D1048 paused it, D1143 froze it (no budget, answering D977),
   D1212 and D1278 kept it frozen, and D1304 resumed it: the research arc
   (6.9-6.14) carries it now (v2, D609). Its four resume steps:
   - ~~drop `st_dev` from `router_key`~~: done by 4.75b (b8c71cd1);
   - ~~rebuild x7's graphs~~: all 44 rebuilt from c316a9b0 on 11-23 (362 s,
     35.39 GiB). They are stale again: 4.76d's `author.py` is in
     `ROUTER_CODE`, as 4.79d's draft code will be, and `load_router`
     rebuilds one on first use;
   - ~~re-prove the retired records' marks~~: narrowed by the session's
     resume read to three marked edge walks (town, e7, e2), done on demand;
   - ~~re-take the 1,337 conformance snapshots~~: replaced by the compact
     corpus (4.77a's hold and reruns, 4.77b's sitting: 6.13), held before
     any change to L3's emulation.
6. ~~The unfreeze edits~~ (D1304): done by 4.75a, but for the brief's
   annex A1, the orchestrator's.
7. ~~toD1's door is in the sewer, not the temple~~ (sitting 4.71c-R1a's
   skeptic): moved by 4.79d. The logic leaves toD1 from town_z003 (the
   sewer, Z003) and puts D1_Town's arrival there (`authoring/town.toml`,
   `d1.toml`; the realm test reads `town_z003`), the sewer left with air 1
   as before; its xemu check is 4.79e's (D1329; 6.11).
8. ~~Town's plaza-to-sewer drops~~ (the same skeptic; Step 4.76d and its
   review): held by 4.79d B. 4.79e's T rows flew the derive's two drops
   into town.Z003 at kit 0 and the game refused both: from Z617 the body
   stops at the rim 12.68 m over the sewer (walled); from Z1116 it stands
   on a roof with no graph floor 12.27 m over it (roofed). So
   `authoring/town.toml` holds town.Z617 > Z003 and town.Z1116 > Z003 by
   name: town_z612's `true` row into town_z003 went, and `town_central ->
   town_z003` (physics) stands, beside the `assumed` row it shows now
   (its term the sweep jump town.Z004 > Z003 at kit 0; the same reach).
   That row and town_z009's, town_z045's and town_z152's `air>=3` rows
   into the sewer still rest on `sweep` edges; town's witness gate takes
   them (6.12).
9. **The research arc** (D1307-D1317, D1325, D1326): four areas run rounds
   until each is dry, two rounds in a row under its bar, the others going
   on (D1316): the reach engine (accuracy first: witnesses that hold in the
   game, and recall, D1315), the logic's soundness (D1308), the simulator's
   fidelity to xemu (6.13) and the xemu check automation (6.14); no
   seed-quality rounds (D1314). Each round's design, reports and kept
   numbers are in the private evidence folder, by step. The order: round 1
   (6.10), then round 2 with its release, 1.5.0 (6.11, 2.10), then round 3:
   the gate switched on, the audit's re-key batch, the derive batch, a
   fresh baseline, the all-level run once on the final zones, then the
   intake (6.12; D1325, D1326). Each round's logic changes ship as one
   1.5.x release once green, its notes saying seeds changed (D1310,
   D1324). How the research uses this Mac: 11.11.
10. **Round 1** (reach and the logic's soundness; 4.76a-f):
    - ~~4.76a, the sweep class in the logic~~: measured. 863 of the 1,078
      assumed rows rest on `sweep` edges; with a level's sweep off, 12
      levels lose vanilla's victory or cut locations, and 49 rows on those
      12, all difficulty 1, kept by name restore each. Its loader findings are
      fixed by 4.79c (AZ-846, AZ-847), and its census order is round 3's:
      f3, w2, e5, e2, f4, f1, a1, d1, town, e6, a6, d2, a3.
    - ~~4.76b, the fresh baseline at `main` (e7, a5, f2, w1)~~: closed on
      11-24 (20.0 CPU-h counted). f2 and w1 equal the g3 graphs, the audits
      read 0 differences and no witness is the kernel's alone; e7's and
      a5's derived finds and nd recall equal 4.13d1's edge for edge; 4.71
      CPU-s a find against 4.69. It loses zone ranks to 4.13d1 (e7's
      Z114>Z002 at 1; on a5 4 at 0 from the pair stage on, 12 at rt), and
      its aims plans run 5 and 7 more jobs. The root cause is the reach
      models, not the engine: 4.13d1 copied Modkit's plans drawn on its
      October models, while 4.76b sampled on 11-08's, whose certificates
      rank those jobs a tier higher, so the old below-tier finds aren't
      flown. The baseline stands as rounds 2's and 3's A side with those
      losses named, and later bars compare against its own graphs (the
      model key: 10.21, in by 4.83a). A pass one rank below each dm edge (about 280
      CPU-s) is a recall idea for round 3.
    - **4.76c, the probe-needed deep census** (e7, a5; f2 and w1 if their
      cost fits): its sample and run finished on e7 and a5 (their records
      are in the user cache), and it stopped in `graph-dp` at 20:58 on 11-24
      for the owner's game (D1334). Resume: re-arm its driver, detached and
      by its full path, in the pinned lane 4.76b; a kept stage whose exit
      isn't 0 runs again, and finished jobs come from the cache.
    - **Owed once 4.76c ends:** the measure seats' re-runs (4.76b's sample
      and an interleaved timing slice; 4.76c's measure) and 4.76f again on
      4.76c's graphs. 4.76f's first run, on 4.13d1's graphs, found the gate
      on e7 and a5 holds 12 rows and keeps 3 by name (a5_z052<->a5_z012:
      three vanilla diamonds), cuts 0 locations and moves 0 of 400 plans at
      each difficulty, while `db_digest` moves (987078469867 to
      4da79f302a96). 4.76c's yield decides 4.79f (6.11).
    - **4.79g fixed the share cap (AZ-848):** what a share's 3 tries push out
      is the rank's spill, so a graph of more plans keeps the ranks a smaller
      graph held. Its re-read (both sides on its code): 0 zone ranks lost on
      f2 and w1 (w1's lost edge back), 1 on e7 that is AZ-840's third-zone
      credit, not monotone in records (it rested on which confirms a hold
      reads: AZ-849, fixed by 4.79h, each plan walking its own kernel
      candidates of a rank until one's confirm stays). 4.79h's e7 re-read
      (both sides on its code): 0 zone ranks lost (Z106>Z181@0 back),
      third-zone credits 23 to 61 on the 10 m graph and 22 to 66 on the
      deep one, the kernel-confirmed witnesses unchanged; the walks' one-time
      replays about 38,800 on e7, cached after. f2's and w1's credits are
      owed (4.79f's A side pays their replays first). The census's
      probe-needed yield, its 10 m graph
      to the deep census: e7 972 to 1,104, f2 1,994 to 2,225, w1 2,330 to
      2,565. A level's first graph after it replays each rank's whole spill
      once where none stays (f2 43,436 replays, 1.1 CPU-h), cached after.
    - ~~4.76d, the witness gate~~: on `main`, off (bb41ed53, 61f338c1): a
      level whose authoring says `sweep_gate = "witnessed"` admits a sweep
      edge only at the least air rank its zone pair's engine witness needs.
      No level is gated yet (6.12).
    - **4.76e, the death realm's sitting** (9.49): R2 passed, and R7's d1
      r1104 there and back (its take unread), both confirmed by the
      skeptic. R7's d2 rows (r3660, r3662) weren't reached and show
      nothing: the air shield was never worn (the flights left at a plain
      jump's v0), so no flap flew; r3664 and the lens-door way back have no
      graph way. R6 wasn't run. R7 goes again in 4.79e with the shield.
11. **Round 2** (D1323, D1325, D1329; 4.79a-f):
    - ~~4.79a and 4.79b, the reach audit's lanes 1 and 2~~: landed (group
      7's audit rows). ~~4.79c, the loader's keys~~: landed (AZ-846,
      AZ-847).
    - **4.79d, the round's logic** (lane 4.79d, branch
      `p2/4.79d-logic-round2`): its A build commit holds 6.7's door and
      d1's floor 10 (9.55) on `main`'s derive. AZ-373 went to round 3
      (the design's own default when it fails): its minimum cut
      (`DERIVE_VERSION` 8) kept zoning on all 22 levels and released 1,510
      in-logic edges, but weighed confidence first it cuts the admitted
      probe-class moves (climbs, rides, sweeps) on any way round a gate, so
      it held vanilla ways across the game (w2's face climb above
      WaterfallView, FireWall_02's direction Z006 > Z033, first: the
      vanilla route stopped at power_water, and with a stand-in for it
      about 20 more, on e5, e6, f1, f2, f3, f6 and w1), and 53 of the three
      randomizer test files' tests failed (no plan). A weighting fix
      re-derives all 22 levels, past the step's CPU cap on the efficiency
      cores (D1336). The attempt, with its stand-ins and the w3 contact
      row its re-derive staled, is the local branch
      `p2/4.79d-az373-attempt` (the private evidence has its numbers). B,
      on 4.79e's skeptic and the review: the sitting's refusals held
      (town's two drops, 6.8; d2's smashers, rows 18, 32 and 34; d1 row 12,
      floor 9 to floor 1; w3 row 105; and, after their re-runs with the
      toggle worked, e5 row 14's SealShape ride and a6 row 29's tree lift),
      and the round-3 leftovers (6.12). Vanilla's victory, 0 locations cut
      and plans 100/100 at Normal, Easy, Hard and Expert held; `db_digest`
      987078469867 (main) to af336aab8460. Then 1.5.0 (2.10).
    - ~~4.79e, round 2's xemu sitting~~ (on 4.79d's A build commit, with
      its skeptic; 4.79d B re-ran 9 rows): no R rows (AZ-373 went to round
      3). T 0 of 2 (6.8). C 3 of 3: 6.7's door both ways, and d1's floor
      10, which the car refuses without death_keylock and, once the
      keylock is opened and switch4 pressed by pad, gives (B's re-run).
      R7: d2's two flap edges fail with the shield worn, walled and roofed
      at their own takeoff (9.49); d1's r1104 take read passes. L: of the
      33 loose rows only w3 row 103 passes (from two starts); the rest are
      tightened or left for round 3 (9.55).
    - **4.79f, the `aim.py` batch** (9.26's twin cells; aims round the
      solid a straight track hits), decided by 4.76c's yield: aims round
      the solid if the census witnessed under 5 % more probe-needed edges
      at over 7 CPU-s an edge, the census as a standing stage if it
      witnessed most carriers, else skipped. Its bench runs after 4.76c and
      beside no other reach bench; it moves the aim key, so it lands only
      once the gated levels' witness files are made.
12. **Round 3** (round 2's design, its entry conditions; it starts once
    1.5.0 is out, 4.79e's rates are read and 4.78d's and 4.77c's tables
    are in):
    - the witness gate switched on for e7 and a5 (f2 and w1 if censused
      whole), with the gate's held and kept rows sat in xemu first (D1329
      moved it here);
    - ~~the audit's lane 3, the re-key batch (group 7), with 9.26 and 4.79f's
      aims folded in if 4.79f didn't land: every key moves once~~: 4.83a,
      4.79f's aims with it;
    - the derive batch, `DERIVE_VERSION` 9: AZ-342, 373 (its weighting
      fixed, 6.11's 4.79d row), 374, 376, 395, 723 and 745 with their hunts'
      fixes (group 7), the rig-guess travel filter (9.55) and 3.4's tiers
      nit. It renumbers zones, so it owes a truth re-zone tool, 22 model
      rebuilds (on 10.21's key, in by 4.83a), new plans, each gated level's witness
      file thinned again from an engine run on the new zoning, and its keep
      rows checked again;
    - one fresh baseline at the final keys and zones on e7, a5, f2 and w1
      (lane 3's A/B doubling as it), every plan sampled anew on the rebuilt
      models, none copied from an older cache (4.76b's root cause), then
      the witness files and the batch's restack (D1326);
    - ~~the rig decodes' rules (9.54)~~: 4.83c (AZ-858), with the rig
      trip judged by the world hold's zone rule (AZ-859);
    - then the all-level run (D1309), once, on the final zones (D1326), in
      4.76a's order after a 2-level pilot, the gate on each censused
      level, one restack and one 1.5.x release a round;
    - then the intake (R2.16g), only after the audit's three lanes
      (D1325): new links whose witnesses pass xemu checks ship with the
      agents' tiers (D1311), the owner's list one row a link with its tier
      and a short clip (D1312).
    - 4.79d B's leftovers, each failed in xemu (4.79e, 9.55): a5's 15
      Chain_Bob rows, out once new links C1 and C2 (a5_z012 > a5_z048 >
      a5_z021) are in (D1325); f6 row 41, re-gated by new link C3 (the
      deck never rises over f6.Z013: B's re-run); e6 row 0, out once a
      ring-free way to Light6's pad is in logic; f6 rows 2 and 37
      (refused: the deck rests 21.9 m under boss2 and only goes down;
      held, vanilla's victory went), f4 row 15 (frame-perfect cuts the
      fuel r1540), f4 rows 30 and 37 (hard, the vanilla route's f4
      obsidians r1531 and r1542 leave the default tier) and w4 row 23 (hard
      cuts the four cave emeralds), each kept until another way in is in
      logic; e6 row 80 (refused: TShape1 never moved; its hold moves the
      seed difficulty test's order, Hard's key-item steps over Expert's on
      seeds 0-3); w3 row 150 (walk-offs from 2 real standing starts
      refused it again, and its one run+Y try from +1 m never pressed Y:
      round 3 re-runs a real run+Y there; out loses victory and 7 spots)
      until the real way back is found; and round 3's authoring batch words
      d2.toml's and town.toml's why strings to the tries that ran (d2 rows
      18 and 34 had fewer than 3; town's 5 counted 2 superseded reads).
    Waiting with them: the realm's tick-only marks (9.49), R6's gem
    reader, 4.76e's kit fixes, and the audit's two efficiency rows (D1315).
13. **The simulator's fidelity to xemu** (4.77a-f): its bar is a 1.0-point
    fall in the witnesses that fail the xemu check's first try, or a
    divergence class closed or found.
    - ~~4.77a, the corpus's hold and reruns~~: landed (fd1ba2d3, 3e5e8775):
      `l3-hold` holds `conformance-live/`, a rerun names a re-taken snapshot
      missing, and `sim conformance` takes `--l3 fast`.
    - ~~4.77b, the compact corpus on `main`~~: done 11-25 (no commit; its
      second phase ended at its 9,005 s budget; the owner had the corpus
      deleted on 12-09, D1386, so re-take it before a rerun). `conformance-live/` held
      38 records on 16 levels (13 whole-step, 25 player-tick) and 60 held
      snapshots (38 with a record), 8.5 GB, mode 700. All 13 whole-step
      records are exact; 4 of 25 player-tick records pass and the other 21
      part where the world explains it (both modes); both reruns (base and
      FastL3) read 17 passing, 0 regressions, 0 changed. The bar isn't met
      as worded: 13 of 22 whole-step records. Not taken: e7-s and both rows
      of f2, f4, life, w2 and w4 (the budget; their starts held,
      re-takeable); a1 (both modes), a3-t, a5-t and d2-t (no safe segment
      at seeds 1-3, mostly hurt and airborne); f3-s and e6-s (level exits,
      then counted as L3 errors; e6-s by its signature). 4.77d replays the
      held snapshots, not re-takes (13 of 22 re-takes didn't match their
      held start), and keys a record on its own `string_sha12` (it hashes
      the rows too, so it isn't the build's).
    - ~~4.77g, the corpus's two tooling faults~~: done by 4.77g. A build
      refuses a draw that reaches a level exit as a `level exit`, not an
      `l3 error`, and a rerun a wall-clock cap cut short is `starved`,
      counted on its own and never a pass or a regression.
    - ~~4.77c, the witnesses that lean on the snapshot's gates and rigs~~:
      measured: exposed zone pairs e7 6.56 % (249 of 3,795; the drills'
      bits lead) and a5 9.49 % (167 of 1,760; Big_Float_Fan1 leads), over
      the 1 % line, so the area's round 2 builds a second-state replay (a
      later save's arrival a level, with 6.14's round 2).
    - ~~4.77d, 4.77e, 4.77f~~: done. Whole steps agree with the game on
      320 of 322 control rows (4.77d) and 1,547 of 1,555 class rows
      (4.77f); the world hold, `--world`, landed (4.77e). Round 2 of the
      area: 6.15.
14. **The xemu check automation** (4.78a-d; check v1: one deterministic try
    from the witness's recipe, its start within 0.75 m, alive in the
    to-zone and held 60 ticks):
    - ~~4.78a, `devkit reach witness-check`~~: landed (5863fccc,
      22bf8aff).
    - ~~4.78b, 4.78c, 4.78d~~: done. The control set is frozen (4.78b),
      a link's clip landed (4.78c), and the class rates read 1,492 of
      1,555 PASS (4.78d; the recipe start, D1352); its round 2 (4.84a-d)
      and check v2: 6.15. The check replays a witness at its own
      kit, snapshot, clock and rig phase, so a PASS says nothing of the
      audit's false-link classes 1-5 (group 7): their engine-side fixes
      come first.

15. **Round 3 and the simulator area's round 2, at the 11-27 wrap-up**
    (D1335-D1357; each step's design, reports and kept numbers are in the
    private evidence folder):
    - ~~4.83a, 4.83c, 4.83b, 4.83j~~: landed. The re-key batch (AZ-850 to
      855 and 857; AZ-856 was taken in error and names nothing), the rig
      decodes and the trip's zone rule (AZ-858, 859), the slope patch
      nodes, the slide launch and ice starts, and 9.56's fill rule.
    - **4.83d, the derive batch** (`DERIVE_VERSION` 9, for round 3's
      release, 2.13): D0
      dropped AZ-373 (its cut holds the one move past a gate the game goes
      round by easy moves; vanilla lost); D1's eight members are on
      `p2/4.83d-derive-batch`, reviewed. D2 stopped at the vanilla bar (758
      of 1,418 locations): AZ-374's `slope` class widens a barrier's far
      side in the cut (e5's AcidBlock_02, f1), and f3 loses two kit-0
      edges, one proven in xemu. A hunt and D2's re-run carry on from their
      notes; then the 22 reach models (after 4.85b's core key) and the
      review.
    - **4.83e**: phase A is done (99.501 % of sampled jobs equal, just over
      its bar; 99.485 % counting shared records once; each of the 31
      differences named). Phase B after D2, 4.85b and 4.85c, its `--world`
      stage held to a 12 CPU-h stop until 4.85c's counter is read.
    - **4.83f-i and 4.84c**: as 6.12 and the round's design.
    - **A load-posed rig's pose box** (4.83c's review): a witness that
      crosses the summoned airship's other pose stays in logic; give such a
      rig a pose-1 box and take out the witnesses whose path meets it,
      before 4.83h.
    - **The simulator area's round 2** (4.85a-g): 4.85a (the arrival
      pinned after the hop, check v2) is built, sat and checked: the pinned
      arrival explains every e7 miss whole steps didn't predict (no 4.85e);
      it lands next. 4.85b (L3's early pad; its item 1 refuted, so
      `unmapped@0xdf6ae` stays a named stop; two test nits: the FastL3
      variant under `FASTL3_STEP=c`, and the early pad checked before the
      latch write) and 4.85c (the world hold's rules, with 4.83c's
      count of outs by cause) go before 4.83e's phase B. Then 4.85d
      (presses by guest ticks, every level's arrival twice), 4.85f and
      4.85g.
    - **The xemu area's round 2** (4.84a-d): done. The rig rows (4.84a:
      the trip's `END_M` was wrong, fixed by 4.83c), the misses read and
      sat (4.84b: WORLD:hit's bar not met on either reading at the old
      arrival, sweep e7 still review first; 4.85a re-sat e7 since), and
      every level's arrival identity (4.84d; re-takes of e5, f3 and w2
      held).
    - **4.86b** (D1357): the reach and L3 pools wait between tasks while a
      gate runs (a pause file the orchestrator's loop sets), never mid-step.
    - Loose ends: a pool builds a level's reach model once a worker (two
      2 GB builds raced): build it in the parent first; 4.84d's e5 re-take
      reproduces at 27 pages (4.85d reads it again).
    - **12-09 (D1386, D1387):** 4.85a, 4.85b, 4.85c and 4.86b landed as one
      stack, Step 4.97c. It also fixed 4.85b's two review nits and 4.85c's
      N1-N3, and moved the reach core key to 3764f78b9974.
      - The owner had round 3's inputs deleted: the L3 store's `reach-live/`
        and its clone, `conformance-live/`, `x7/reach/` (the reach models)
        and the user cache's `reach-engine/`. Before round 3 or 4.83e's
        phase B resumes, re-take the per-level start snapshots and the
        compact corpus in xemu, then rebuild the reach models.
      - Still owed: ecores' side of 4.86b (no loop sets the gate's pause
        file yet); 4.85a's skeptic's optional re-sit of 314 e7 rows and
        4.85b's breakpoint row; 4.97c's review O3 (two world-try count
        branches unpinned) and O4 (`world.py:168` under-counts a try
        stopped in the idle wait), both diagnostic counts only.

## 7. The open issues from Modkit's ledger

The private ledger (D952) holds Modkit's 29 open issues. After 1.1 the
work comes here and to group 9's known flaws and editor leftovers, reach
staying frozen (D1212) until D1304 opened it again; 4.40b's triage readies
their lanes. The reach and derive ids are the research arc's (group 6). On
11-24 a root-cause hunt read seven of the derive's (each its own report in
the session's research folder; AZ-376's and AZ-723's with a skeptic): AZ-373
rides round 2 (6.11), the other six round 3's derive batch (6.12). The reach
engine's soundness audit and the loader's two keys are below.

- Inherited by AzurKit (3):
  - ~~AZ-009: level patches address entities by their current name, not
    their vanilla identity~~: fixed by 4.41b (a move by the vanilla
    level's name or id; a rename stays refused).
  - ~~AZ-234: the D-pad field names in the struct header are swapped~~:
    fixed by 4.41a.
  - ~~AZ-247: the index structs describe 20-byte records~~: fixed by
    4.41a.
- Reach, derive and L3 (20, now in devkit; v2, D609):
  - AZ-342: a touch teleport whose landing hangs in the air is dropped.
    The hunt (its AZ-342 report): half stale; 8 of the 36 derived
    teleports have no logic edge, 6 of them broken three ways in
    `devkit/rando/draft/reach.py`: the lethal-fall rule applied to a
    teleport's placement (the game resets the fall's reference at
    0x856D8), a fallback that falls through any face that isn't a walk
    sample, and no pad node for a pad the body enters by a drop. Fix: a
    teleport's landing as the game places it (no renumber), and a1's
    flowers (renumbers a1). Looser; no a1 seed moves until its authoring
    drops the conservative kit's members.
  - AZ-373: a gate's sides are misread around a sliver zone. The hunt:
    `gates.barrier_cut`'s far rounds take a far side from a sliver or
    pocket zone. Fix: a minimum cut between the near side with its strict
    ridge and the far side, renumbering no zone. 4.79d's attempt
    (`DERIVE_VERSION` 8, 6.11) cut the admitted probe-class moves first
    and held vanilla ways, so it goes to round 3 with a weighting that
    keeps them (a probe class the authoring admits weighed as the modelled
    move of its air, or a cut kept to the barrier's own crossings), with
    the derive batch's one re-derive.
  - AZ-374: no takeoff or landing on slippery slopes. The hunt: the derive
    has no state for a body on a slope, so AZ-359's walk rule (no floor
    under nz 0.998) also means no takeoff or landing, while the game jumps
    off any slippery face along its normal (`player_jump_init` 0x8917F).
    Fix: a slide from every slope patch (logic, looser), slope takeoffs and
    landings as a probe-needed class `slope`, and a slide-jump launch in
    the reach engine to witness them; renumbers.
  - AZ-376: life's critter blocker is taken for a wall. The hunt: wider
    than life: the derive ignores a platform's collision mask (its record's
    +0x28 string, tested against the mover's +0x168 at 0x798B7), so 145 of
    the 148 platform collisions on 20 levels whose mask the player (0x24)
    doesn't pass are taken for solids. Fix: `collision.owners` reads the
    mask and an owner the player passes through gets a category of its
    own; looser and stricter, renumbers 20 levels. Its skeptic: holds with
    changes (no kernel-record trap: kernel records re-key themselves).
  - AZ-382: an L3 search can't start in another room.
  - AZ-395: w2's rope-bridge decks have no floor. The hunt: four bridges,
    not two (`floors.py`'s `rig_floor: False` gives every link-moved solid
    no floor), and bridge06, between the arrival ledge and save point w2_2,
    has no hand edge, so the logic asks air 3 for that walk; `Level._turns`
    also swaps the curve modes 3 and 4. Fix: a deck its timers only tip (1
    m of travel at most) is a logic floor at rest, `_turns` by the game's
    modes; looser, renumbers w2. Interim: one hand edge pair across
    bridge06 behind one xemu leg.
  - AZ-487: town's r1617 exhausts L3.
  - AZ-498: d1's elevator approach finds no route.
  - AZ-527: a w2 search read high pages as zeros.
  - AZ-531: l3_certify's start for an off-graph spot.
  - AZ-538: e5's gear deck and its dock.
  - AZ-579: five e2 edges that no explorer seed makes.
  - AZ-581: e5's jump #3701.
  - AZ-582: hop 5 stands over e6.Z043.
  - AZ-583: town.Z340 is never reached.
  - AZ-626: e2.Z643>e2.Z027 with no logic edge.
  - AZ-723: derived edges on columns with no floor face. The hunt: three
    causes. Slippery near-flat floors (nz 0.998 or more) stay floor and
    their flights are rated modelled, though the tier table lets no tier
    take them (the engine finds 18 of the bench's 353, 5 %, against 96 %
    for the rest); the raster's sample point stands at its column's centre,
    up to 0.354 m off the face; and the engine's face list is a strict
    point-in-triangle test. Fix in three stages: aims from a start at rest
    on ice, the slip flights a gated class, and in the derive batch the
    tier table's `slippery` enforced with on-face witness samples. Its
    skeptic: holds with changes (landings on ice fail too; the second and
    third stages would reverse D719 and drop slip edges the engine already
    witnesses).
  - AZ-745: no climb out of water. The hunt: `climb_edges` is stricter
    (no climb out of water; feet and tops only at a network's ends) and
    looser than the game: it climbs slippery-climbable and non-vertical
    faces the game never latches (the latch takes only faces of |nz| 0.2588
    or less), 6 of the 74 derived climbs, kit-0 false links on e6, a1, f2
    and f3. Fix: the game's face class, with feet and tops per column and
    feet from the water, each pair probe-needed; alone it renumbers no
    zone.
  - AZ-826: R2.19f+ loses 2-3 finds.
  - AZ-827: the crossfade model's last gaps.
  - ~~AZ-846, AZ-847: the loader's movement-row key and the authoring's
    contact text (4.76a's findings)~~: fixed by 4.79c (6c50e03f).
- The reach engine's soundness audit (11-24: 16 confirmed findings, 13
  defects, numbered here as the audit numbers them). Its lanes: 1, the
  graph-side guards (4.79a); 2, the rig router (4.79b); 3, one re-key
  batch, owed before the all-level run (D1325, D1326).
  - ~~Audit 1: a toggled solid that moves from load is never routed (a
    false link)~~: AZ-842, fixed by 4.79b.
  - ~~Audit 2: walk-off flaps fly on the snapshot's stale flap latch
    (+0x164)~~: AZ-838, fixed by 4.79a.
  - ~~Audit 3: a FastL3 confirm can turn a kernel flap into a ground jump,
    so `claim.min_air` undercounts (a false air rank)~~: AZ-852, fixed by
    4.83a (AZ-839, 4.79a's interim guard, gone).
  - ~~Audit 4: a hold answer with no route skips D847's rig check under
    `--rigs`~~: AZ-843, fixed by 4.79b (its sweep keyed on the kernel's
    code by 82b2130c).
  - ~~Audit 5: the mover router sees only floor contact (a false link under
    `--rigs`)~~: AZ-854, fixed by 4.83a.
  - ~~Audit 6: a rig link's whole-step trip never checks its start
    stood~~: AZ-845, fixed by 4.79b.
  - ~~Audit 7: a confirm that holds in another zone isn't credited
    there~~: AZ-840, fixed by 4.79a (routed under `--rigs` first).
  - ~~Audit 8: a confirmed witness is filed at the kernel's rank key (lost
    finds)~~: AZ-853, fixed by 4.83a.
  - ~~Audit 9: the rig recording's key misses the derive's exported
    rigs~~: AZ-844, fixed by 4.79b.
  - ~~Audit 10: a graph-confirmed witness's proof record carries the
    kernel's outcome~~: AZ-841, fixed by 4.79a.
  - ~~Audit 11: `CORE_FILES` misses `devkit/sim/snapshot.py` and `ports.py`,
    and hold answers are keyed by outcome index (stale, latent)~~: AZ-855,
    fixed by 4.83a.
  - Audit 12: duplicate derived edge strings add aim jobs; audit 13: gc and
    ea jobs fly their twin's pass 1 again. CPU only: an efficiency round
    (D1315).
  - Lane 3 (3's real fix, 5, 8, 11) moves every job and hold key, so its
    16-20 CPU-h re-bench of e7, a5, f2 and w1 is its own A/B and doubles
    as round 3's baseline (6.12). Not read by any lens: the snapshot's
    other fields that movement reads (one `devkit re xbe insns` read), the
    intake's requires terms, L3's and FastL3's own physics (6.13) and
    Europe.
- Models, named flaws under D801 (4, no fix owed): AZ-771, AZ-773, AZ-775
  and AZ-776, clipping at big Bust, Hip and shape-slider sizes.
- Modkit's own, closed as moot with its delete (2): AZ-274 (a Windows CI
  leg hung at 99 %) and AZ-310 (a child forked from a Tk-loaded xdist
  worker spun).

## 8. Flaky tests and perf debt

D1170: a test that passes its one rerun is a logged flake and gets a fix
lane; a repeat or a product failure blocks. A perf op over its budget is a
debt row, and only a regression against the last release's run blocks;
memory peaks stay strict. The gate writes both kinds of row to
`flakes.jsonl` and `perf-debt.jsonl` beside the receipts.

### Flakes, each owed a fix lane

1. `test_characters.py::test_each_variant_case_is_its_goldens_file_for_file_and_resource_for_resource[usa]`:
   "usa.iso: it changed after it was checked (D27)", in the 11-08 20:08
   run. Cause shown (4.37f): the images' move to their own folder, at
   19:44:08, fell inside the test, and D27 refused rightly. An outside
   event: no lane, unless an image moves during a run again.
2. ~~The shaped fills' cancel test~~: fixed by 4.37h (e74be8b2).
3. ~~The Variants Sounds and Effects tabs test `[webkit]`'s KeyError~~:
   fixed by 4.37g (09547c20); its other error is 35.
4. ~~The two-engine-workers test~~: fixed by 4.54a (it failed three times
   after 4.37g's fix).
5. ~~The WebKit-ending test's stand-in ids~~: fixed by 4.37k (3cd387c5).
6. ~~The Variants test's second page in Chromium~~: fixed by 4.6d
   (e7ef87a0).
7. The frozen app's page saves CPython's image `[firefox]` (the Windows
   frozen app's first load, ci30's B): it failed twice on 11-12's Windows
   CI, its rerun on a browser that had stopped answering. Since 4.54b that
   browser is launched again for the rerun and the next test, and CI's log
   prints a twice-failed test's first try, so its next hit names its cause.
   The same shape as 10.
8. Chromium site tests that stalled with no error (ci36's slowed sweep):
   4.37f's slowed rerun and six "no answer in 237-238 s: azurkit.ready"
   flakes in 4.37d's gate met a macOS privacy (TCC) prompt, not starvation
   (4.37o). Another project's headless Chromium asked for the Documents
   folder on the owner's screen, and every Chromium GPU helper launched
   while the prompt stood waited behind it. Step 4.37p, on `main` since
   11-12, runs Chromium's GPU in the browser's process and names a standing
   prompt in a stalled call: look for that line at the next Chromium stall
   (CI's one since is an arm64 `azurkit.ready` miss in test_service_worker,
   11-13). ci36's own run can't be rechecked
   (the privacy log isn't kept that long). Also unfinished: saving while
   the rest of the image is being hashed.
9. ~~The pure-tier tests that failed only when slowed (ci27)~~: fixed by
   4.4ci36 (625c2878, ede40526, 537eeb47, 0511ce67, 1bc9e663).
10. Windows Firefox holds its first request for about 37 s (4.5l, 4.5w),
    and 7 is likely the same: DIRECT isn't shown to prevent it. Windows
    CI's Firefox now logs its requests and loads, and a stalled call prints
    the log's end (4.37k, 34f9e248). The 11-12 hit's first try kept that
    end only in the failed tries' file, which nothing printed; since 4.54b
    CI's log prints a twice-failed test's first try, so the next hold names
    its cause.
11. ~~test_dev_tools' flake-stage tests on Windows~~: fixed by 4.5c
    (e9f137bb) and 4.5i (f9cddb6a).

### The watch list: name the cause the next time each one fails

12. arm64: the Europe golden `[webkit]`'s five failure modes; SIGBUS;
    WebKit's reload; the WebKit engine trap (ci44); WebKit's JSC fault on
    macOS 15 (4.5p; a newer Playwright was the lever, D1133: 4.56b takes
    1.65.1; arm64 WebKit's "Target crashed" had passed its rerun 9 times in
    33 CI runs from 11-11 to 11-13; counted again from 4.56b: 2 in 12 arm64
    vanilla jobs over main's six runs to 11-14, both in run 43617501572, a
    worker thread's SIGSEGV at 0x50 and one with no crash report, neither
    JSC's StackVisitor assertion; the `Error.stackTraceLimit = 0` lever in
    WebKit's engine worker covers only that assertion, ci47's, and run
    43713171050's report named it again, so 4.75f set it (633ba49b, 9.12).
    Read on 11-25 (4 `main` runs, 12 arm64 jobs): the lever moved the
    walk, not the crash. Run 45486377243's job 138799356536 hit the
    assertion again, passing its rerun: a wasm trap's throw from the fault
    handler in a WebCore Worker, VM::throwException walking the stack for
    a catch clause, which `stackTraceLimit = 0` doesn't cover. Two more
    ended with a crash and no report (its `[webkit-europe]`, passing its
    rerun, and lane run 45501860434's `[webkit-usa]`, failing twice). A
    lever must avoid that throw path or the walk itself; keep watching).
    ~~Firefox's timer that lost once~~: fixed by 4.54a (the word-list Undo
    was pressed before it was enabled); a lost edit still waits 600 s with
    no Data tab state in `hang()` (4.5g).
13. ~~Intel: page-load stalls; ci19's extra 2 h; WebKit's drawing threads
    outranked (ci21)~~: retired by 4.67a, no Intel runner from 1.3.1 (D1290).
14. Windows: ci34's cause; ci39's load failure; Firefox's temp disk
    (9.13): it dips 4-7 GiB through a vanilla shard and is mostly given
    back (main's runs to 11-14: lowest 21.2-26.2 GiB of 27.4-30.4, at most
    4.3 GiB held at a shard's end), and the pack golden's 60-minute hang
    hasn't come back since 4.4ci18; if a shard runs short, a
    diagnostics-only commit names what holds it (the 1.0.1 survey's 4.5d).
15. WebKit: network-process endings (ci41: a RequestedByNetworkProcess
    ending still costs 120 s); why WebKit leaves the page's process (ci18);
    what triggers the zero-headed message (4.5s: if it recurs, the call
    fails at once naming it and D1170's rerun records it; 4.37k retired
    `_page.past_refusal`'s unrecorded redo); the pool's cut mode at S62 on
    the capped site (9.11: B's stale build ahead dropped at a heavy ask,
    `web/workers.mjs:358`; never sampled, 4.3r4s's review), self-reporting
    since a peak past 6 GiB blocks (the capped site read 5.76 GiB on main's
    --all run of 11-14); ci31's Characters stall; the
    parts test's closed page `[webkit]` on macOS arm64 (4.37f's C.13).
16. Others: ci17's three; what held ci27's GIL; ci37's CI ValueError;
    4.5m's second failure; 4.5n's frozen capped A32; S59 under 20 extra
    threads (4.4bf; its "bimodal" WebKit samples of 11-24, 0.17-113 s, were
    our efficiency-core loop starving WebKit's helper processes, not noise:
    no row, 11.11); WebKit's GPU threads on a 4-core runner; ps under
    `taskpolicy -b` taking 8-12 s while the efficiency cores are busy
    (ci36); the app's Live marks test `[webkit]` on Windows (C.14: a
    flake's first try's error lines are kept now, 4.37k); the collected-spot
    test's hand click `[firefox]` on Windows (8a3128b; its failure now names
    Show collected and the fresh pickups, 4.37k).
39. test_hosts' Variants view test
    (`test_the_apps_variants_view_keeps_your_variants_where_modkit_does_and_checks_one_on_your_image`):
    120 s timeouts `[chromium]` (11-10) and `[webkit]` (11-11), each
    passing its rerun; quiet since, with no fix named.
40. The frozen app's page `[webkit]`
    (`test_hosts.py::test_the_frozen_apps_page_builds_each_ported_packs_g1_golden_and_saves_cpythons_image`):
    600 s in `_page.until`, waiting for host.json's `setup.ticked` to
    hold 18 packs while the status already read "18 packs" (4.83b's full
    run, 11-27, load 44.5); passed its rerun. Cause unread: the remembered
    setup's write, or its read in WebKit.
41. The image's rest `[chromium]`
    (`test_site.py::test_the_images_rest_is_walked_by_the_worker_that_hashes_it_and_the_other_reads_nothing_of_the_image_for_it`):
    300 s with the vouched set short of 1,195 files and F resting (4.75f's
    gate, 11-24 07:10Z, load 77.0); passed its rerun. Likely the night
    11.11 names, our efficiency-core loop starving the gates (it dates
    that from 23:20 PST; this hit is 23:10 PST), not shown.
42. **Two tests that time out only in a lane's run** (4.87c, 4.88a,
    4.89b's review, 4.90b, 4.90d, 4.90f): the Pyodide shipped-parts test
    (`test_characters.py::test_a_fresh_dress_under_pyodide_asks_every_key_its_shipped_parts_are_kept_under`,
    `tests/_pyodide.py`'s 1200 s cap) failed both tries at load 70-85, at
    nice 20 on the efficiency cores, and takes 238-440 s alone there; the
    gates of 8e57448c, 42f8ca4f and 6237e9dc timed it at 81, 168 and
    87 s. 4.93c's run passed it with 1,078 s in its call (287 s in 4.92d),
    beside the shipped check's 4 workers on a box ModMG had filled: a slower
    box would reach the cap. The contracts import test
    (`test_each_azurkit_module_imports_first_in_a_fresh_interpreter`, its
    300 s cap) failed both tries in four lane runs at load 76-90 (286 s
    alone on the efficiency cores, 10.7 s at nice 15, a scratch venv with
    no `.pyc`); no gate lists it among its slowest. No gate has failed
    either: a lane only if one does.

### Test-harness follow-ups

17. ~~`_page`'s load, ending and redo gaps (N1-N3, 4.5p)~~: fixed by 4.37k
    (062dac4e, 3540afb1, 6aac6518; 2d1f3ebf retired the redo).
18. Silent waits:
    - ~~Four bare `browser.new_context()` calls (test_hosts, test_site and
      two in test_service_worker) (ci14)~~ and ~~`_bare_page` callers'
      unbounded `context.close()`, two in test_site (ci15)~~: fixed by
      4.73a (2d6a3379: each takes `_perf.new_context` and `_perf.shut`).
    - ~~test_hosts' app-page tests left their `browser.new_page()` open
      (nine) or closed it only on success, and `Site` and `_bare_page` left
      their context open when a later setup step failed~~: fixed by 4.73a
      (0c653205, 67705df4); conftest's `_nothing_left_behind` now fails and
      closes any context or process a test leaves (dcf47935, 2b2146a7).
    - Direct `route`, `add_init_script` and `new_page` calls (about 40,
      30 and 50 grep hits) and the direct evaluates (ci14).
    - Two `page.goto` calls that keep Playwright's 30 s, in test_hosts and
      `_perf.py` (ci16).
    - App tests that fetch through an in-process server (37 uses, ci31); a
      call past its timeout now fails naming the call (4.37i, 323414cf).
    test_hosts' 24 bare `page.goto(server.url)` calls load through
    `_page.load` now (4.37k, 41e39159), and `Site.__init__`'s and
    `_bare_page`'s new context, init script, routes and new page are
    bounded (4.54d).
19. ~~test_site's two fresh-page loads at ACT~~: fixed by 4.37k (1f016297).
20. ~~`tests/ci_durations.json`'s old test id and stale shard table~~:
    fixed by 4.54d (measured from six CI runs' vanilla jobs).
37. ~~Linux's vanilla part with test_site.py's Chromium tests runs short of
    memory~~ (D1293): a watch since step 2's read (11-25), no lever. The
    row's numbers were the pre-4.73a job of 11-15: 2.2 GiB free (job
    132838907070, a floor that built through the Chromium minutes), its
    first try's runner lost (run 43713171050), and 1.3.0's two-part run
    shut down at 0.9 GiB (run 43675884120).
    - ~~Step 1, Linux's minute line names Shmem and the tier's memory by
      kind~~: done by 4.75e (e91ffb12).
    - ~~Step 2, the lever~~: read, none built. In `main`'s four runs since
      4.75e and 4.75f, part 3's least was 7.7-8.6 GiB free (runs
      45563922263 7.7, 45475027891 8.0, 45511239401 8.5, 45486377243 8.6),
      in the Firefox (or WebKit-to-Firefox) block (other processes
      4.3-4.6 GiB, no Chromium up). In the two runs read by the minute
      (45511239401, 45563922263), through the Chromium block the browser
      held 0.1-0.3 GiB, Shmem 0.1 GiB and free memory 10.2-12.2 GiB at
      every minute line, its dips the tests' own peaks (least 8.8 GiB).
      Neither lever (a Chromium relaunch, a fourth part splitting the
      Chromium tests 34/19) reaches the Firefox block.
    - Parts 1 and 2 now hold the tier's least: 5.1-6.5 GiB free (Python
      7.8-9.6 GiB, no browser). Reopen if part 3's least falls under about
      4 GiB, or a Linux part runs short again (most likely 1 or 2).

### Perf debt

21. Rows the gate recorded:
    - ~~A95 in the app (a warm quick preview after a Shape let-go), 9.1-10.8
      s with a bar moving only sometimes~~: fixed by 4.55b's bar and group
      1's kernels (1.2.0): 1.3 s, a pass, on main's 11-14 `--all`.
    - ~~S79, a Check asked again unchanged, no progress for up to 3.4 s~~:
      fixed by 4.54e (it now shows a bar).
    - Stale: S64's 423 ms freeze (seen once, 11-09; it passes at
      0.003-0.007 s); A02 (0.61-0.91 s, with progress) and A73 (0.06 s)
      pass; Firefox's S81 is under the rare tier's line with a moving bar
      (unmeasured since 4.37b's 42.3 s). A110 is fixed (4.37d: 0.17 s).
22. **Round 5's levers** (D1103, ROUND-5-PLAN's r5a-r5j): r5a (the SND
    resampler) is done (4.6c); r5c (the mesh kernels) is done in part by
    round 6's springs and body writes, the rest being group 1's compiled
    kernels (4.55b-4.55d); r5g (a reshape's pictures ahead of the rest of
    its dress) is open; r5b, r5d-r5f and r5h-r5j weren't checked lane by
    lane. Their bar on main's 11-14 `--all`, after group 1's kernels
    (1.2.0): A31 22.4 s, A60 28.4 s, A92 2.2 s, A95 1.3 s, and in WebKit
    S52 59.5 s, S62 54.5 s, S63 51.6 s, S78 3.9 s and S81 2.0 s, each
    within its line. 1.1.1's full gate had read A31 41-43 s, A60 43-50 s
    and S52, S62 and S63 71-76 s, and stack 2's run A31 166.5 s, A60
    199.5 s and S52 140.7 s.
23. Saves (S06, S49, S50): WebKit's are a parked known flaw (9.45), though
    main's 11-14 `--all` read them at 1.03, 1.03 and 1.18 s. Chromium's
    pass (1.73, 1.90 and 1.86 s there; 2.13, 2.29 and 2.09 s medians in
    group 8's frequent-ops measurement, 11-13) on a thin margin: its
    browser process spends 2.5-3.2 CPU-s on a Save, so D1109 keeps it in
    research. A busy disk, not a full one, put them over (reproduced at
    184-198 GiB free). S72's freeze isn't in the latest receipts.
24. Firefox's Saves on their bar (D1053): S06 3.57 s, S49 3.53 s and S50
    3.42 s on main's 11-14 `--all` (6.54, 4.34 and 4.51 s medians in group
    8's frequent-ops measurement, 11-13). Its bare
    download takes 3.3-4.6 s, three to four times a plain copy, and its
    check hashes all 1,195 files each Save.
25. ~~A71 and A80 never read on a busy box~~: read since, 0.06 s and
    0.02-0.06 s (1.1.1's full gate and 4.52a's run).
26. Not debt (A01 passes at 0.66-0.79 s in 1.1.1's full gate and 4.52a's
    run), ideas for the fill (ci56, ci57):
    - A beside attempt's stop or priority takes effect only at its end.
    - The setup before attempt 0 is serial.
    - `fill.roll` (the GUI's first seed) still runs the twin.
    - A01 shows only its first stage honestly, and 75aa632 has no test of
      its own.
    - `fill.c`'s constants (MAX_REPAIRS and its kin) should come from the
      blob (a later pass).
27. ~~The Characters tab's Reset waits on the engine~~: stale, A81 and S66
    pass at 0.007-0.008 s (1.1.1's full gate and 4.52a's run).
28. `gc.freeze` of the kept Logic: measure gen-2 pauses first (the 1.0.1
    survey's 4.5j; ci27).
29. The site's Expert seeds: the costliest plan for about 3 s on Pyodide,
    and no site op times them (4.20).
30. Not debt (no op over its line), the fill's quality: Easy at Hard/Hard
    with the powers kept: more of its own attempts fail
    (0.74 s median, 1.68 s max native), and it does 5-9 % more fill work
    (4.20's Q1, kept: 12.3).
31. ~~The Data tab's pickers fetch `characters/index.json` on open~~: not
    debt, A39 (0.07-0.09 s) and S32 (0.14-0.19 s) pass (1.1.1's full gate
    and 4.52a's run).
32. CI: about 60 SSH sessions per vanilla job, an unmeasured 1-2 min
    (4.5e). ci19's CI times were inferred, not measured.
33. ~~The perf gate reads RSS, not footprint~~ (4.4n's Q2, kept for
    1.0.0): accepted, no lane (D115's default at the 11-15 wrap-up). The
    9.35 it waited on, INTERNALS' perf paragraph, was fixed by 4.56a with
    no change to what the gate reads, so nothing is left to revisit it
    with.
36. S21 (the tracker, a reopen) went from 0.45 s to 1.2-1.6 s within
    stack 2 (fe61354c -> aecdedf9). Cause unread; it passes its 3 s line.
38. ~~**S82 in Firefox** (a Shape slider's drag on the checked copy): "no
    progress" at 1.27 s~~: fixed by 4.82b (each input event sorted her
    117 KB recipe's keys about 20 times; the sorted text is now kept by
    its plain text: a clean sample 1.23 s to 0.55 s).

### Flakes found since, each owed a triage

34. ~~The Variants Shape tab's drag test `[chromium]`~~: fixed by 4.54a
    (a product race: a built-in's late shipped pictures wrote over the
    drag's Preview note).
35. ~~The Variants Sounds and Effects tabs test's Effects read, and its
    Sounds line read as `[[], []]` (group 8's most frequent flake: six
    times in three days, all three browsers)~~: fixed by 4.54a.
43. ~~The Ghidra apply test
    (`test_ghidra.py::test_an_apply_ends_its_whole_ghidra_and_never_restores_under_one_that_holds_the_project`)~~:
    fixed by Step 4.91b (5e79b8ae, AZ-877). On 4.86a's release run (11-27)
    its stand-in Ghidra's Python hadn't started within the apply's 2 s,
    so the kill found nothing written; the 2 s now count from the
    stand-in's first write.
44. ~~The untrusted-content test
    (`test_characters.py::test_untrusted_content_is_refused_quickly_by_name`)~~:
    three hits over its quick bound (11-12, 11-13 twice), each on a tree
    before 4.54d timed its rows with the collector held (ab36fce1); none
    since.
45. ~~The unanswered-call test `[webkit]`
    (`test_site.py::test_a_call_a_page_leaves_unanswered_fails_by_name_with_its_state_within_its_bound`)~~:
    held 20.4 s past its 16.0 s sum on 11-12, before 4.54d made its bounds
    the sums of the reads each failure allows (738832e1); none since.
46. ~~The openers test
    (`test_randomizer.py::test_a_plan_with_another_answer_ends_the_openers_ahead_of_the_last_and_keeps_what_they_compiled_for_the_drop`)~~:
    lost its compiled set (`{}`) once on 11-11, before 4.52a's openers
    fixes (353274f6, 752b98bd; 9.15); none since.
47. **The quick preview test's 3 s bound** (4.90a's lane run, -n 2):
    `test_variant_editor.py::test_the_quick_preview_puts_each_drawn_vertex_where_a_dress_at_those_values_does`
    took 4.94 s with its workers at about 6 % CPU beside ModMG and passed
    its rerun; a lane run, so `flakes.jsonl` doesn't hold it. Again in
    4.94a's lane run (4.24 s, passed its rerun).
48. **The long seed test `[chromium]` and `[webkit]`**
    (`test_hosts.py::test_a_seed_past_256_characters_leaves_the_rest_of_the_setup_remembered`):
    failed both tries in 4.94a's lane run at load 66-78, a closed app
    server still answering `/api/randomizer` and `/api/setup` after the
    test's 30 s. Alone at the same head it passed (3 passed, 34 s), and
    7fb64668's full gate passed it. Not run on the base under that load, so
    blaming the load isn't shown.
49. **The reload after Clear `[webkit]` on Windows**
    (`test_service_worker.py::test_a_reload_after_clear_runs_the_release_deployed_since_never_a_503`):
    no answer in 120 s to the page's reload on `main`'s CI at cdc19ecc (run
    46917460875), and it passed its rerun. Cause unread.
50. **S72 in WebKit froze 251 ms** in the head start before its first build
    (6c1d4c8b's perf stage, a debt row; the browser ran 5.7 s of CPU in its
    3.0 s). 7fb64668's perf stage passed with no debt row.

## 9. Product follow-ups and known flaws

### Known flaws (named under D835, listed until fixed)

1. ~~Refusals name Modkit's commands~~: fixed by 4.52b.
2. ~~"WHITE cycles" in the build's character note~~: fixed by 4.64e
   (63837c32): X36's clause says "LB cycles its N attack sets",
   `SETS_SAID` reads either word, so a stored answer still counts, and
   the comments under `tools/characters/` name LB.
3. ~~Beamlord's notes show decision ids~~: fixed by 4.52b, and the content
   repo's copy by his v2 (4.55e).
4. ~~Booblord's own four spin picks unwatched on the vase-less body~~: sat
   by 4.48b's record (2026-11-12: 6, 6, 6 and 30 at 1.5 m on all four);
   the irises' re-key carried with no spin build (D1256).
5. **4.20's nits:** ~~an Easy plan that keeps Normal's own records
   Normal's attempt number; the bar sits at "try 3 of 3" while Easy works
   out Normal's plan~~: fixed by 4.64d (the plan's `attempt` is documented
   as the kept candidate's, an Easy or Expert spoiler's summary line says
   so, and the bar says "comparing with Normal's plan"). Left: in the app
   Normal's attempts run serially beside the pending ones (perf only: A77
   times an Easy seed's Track, 0.06 s, but behind its head start, so no op
   times the serial work).
6. ~~The save warp and detours~~: fixed by 4.64d, the narrow way (12.19):
   with the warp counted, each save platform it leaves from is a way out
   of its level and town's platform a way in. Warp-ticked Easy, Hard and
   Expert seeds are Seed difficulty's fill 3 (`SEED_DIFFICULTY_FILL`),
   their fill 2 links and plans refused by name; seeds without the warp
   keep fill 2 (`WARPLESS_FILL`), as their placements didn't move, so
   their links still open.
7. ~~The chain's drain hit gives a light reaction~~: by design (4.3chain):
   D1045's chain on a hit needs the stun, and the game's heavy flinch
   would hold the chain's next hits for 2.58 s (AZ-765).
8. ~~The Live tracker's 'loading' fix~~ (ed1b044f): seen by 4.64g's
   sitting (2026-11-15). Main 6255372e's randomized build (76919fc26491)
   ran in a real-time oracle sandbox, Live on its shared RAM: every poll
   of the rows in w2 read in level (the session's first poll aside, by
   the 2-poll settle), 60 of 60 standing and 60 of 60 moving (swimming,
   up to 32 m), and across a level switch to w1 one "loading" poll, then
   in level. The fixtures have no w2 state, so the switch was the debug
   menu's warp, which posts a levelSwitch's request; it shows the symptom
   gone on main, with no pre-fix control run. The Play and Attach demo
   was dropped (D1306, 12.17).
9. ~~Characters: a pause past REST still starts a build the next move
   drops~~: fixed by 4.53b.
10. ~~A stale first dress caught in a gap of its records takes
    `ahead.GRACE`'s kill~~: accepted as measured by 4.64c (the app on
    this Mac, its wheel and the checkout at 24 cores and the checkout at
    4, booblord's first dress after a Shape edit; the kill's clicks on the
    wheel): the dress takes 22-24 s, its longest record gaps 5.4-5.7 s
    and 4.8-5.3 s, so only a change in a gap's first 0.7 s still kills it;
    a seed's Track clicked at that change answers before the kill, in 1.5 s
    beside the running dress (1.4 s where the dress stops clean), and the
    next new seed's in 0.6 s on the new engine
    (0.1 s on the kept one), all under the 3 s line. No records inside the
    dress, so nothing rides 4.64e.
11. ~~Site builds without OPFS still copy twice~~: fixed by 4.53b; the
    pool's unsampled cut mode is a watch line (8.15).
12. ~~The arm64 WebKit engine trap~~: a watch line (8.12); its
    `Error.stackTraceLimit = 0` lever is set in WebKit's engine worker by
    4.75f, run 43713171050's report having named JSC's StackVisitor again
    (on `main` since 633ba49b; a Python exception still walks the stack,
    10.20).
13. ~~Windows Firefox loses 6-15 GiB of temp disk and hangs~~: the hang
    gone since 4.4ci18, the temp a watch line (8.14).
14. ~~`procpool._peak()` returns 0 on Windows~~: fixed by 4.52a.
15. ~~OPENERS: the stale openers' compiled set leaks~~: fixed by 4.52a,
    but for two calls that end within one thread switch (no lock).
16. ~~A Firefox Save whose `flat.mjs` never loads stays greyed~~: fixed
    by 4.64a (`written()` gives up on a worker silent 20 s after its
    start, and the page makes the old copy, D1164).
17. **A closed Firefox tab leaves its last build's ~835 MB file in OPFS**
    until the next load or a Clear (4.5q; accepted design, no lane: a
    Save's download may still read it, and only an unsaved build's file
    could go at pagehide, at best effort).
18. ~~The site's Update fetches every file of an entry~~: fixed by 4.53b.
19. ~~The HTTPS content clone has no low-speed bound~~: fixed by 4.52a.
20. ~~The Windows and Linux frozen apps are console builds~~: fixed by 4.53c.
21. ~~The app's own server answers over HTTP/1.0~~: fixed by 4.5b
    (fd5f5ec4).
22. ~~A player's image named usa.iso or europe.iso in Downloads~~: fixed by 4.53c.
23. ~~A save edit's output guard doesn't fold case on macOS~~: fixed by 4.52a.
24. **source_hashes** is checked against both releases' vanilla files
    (4.6i; accepted, no lane): a mods file is release-free, so only a pin
    of `index.xbr` can pass on the other release, where its operations'
    own originals still refuse other bytes.
25. ~~A row's "main colour" can be a tinted near-black~~: fixed by 4.64b
    (a value floor of 0.1, which moved 130 of the 564 palettes the bases
    offer, each from a near-black, not her row alone).
26. **The reach aim's string drifts in rare cases** (2 of f2's 8,519 aim
    jobs; `docs/REACH.md`): parked while the reach engine was frozen
    (D1143, D1278), open again (D1304); its fix (skip a twin only where its
    starts stood in the same cells) rides the next change to `aim.py`:
    4.79f's batch, or round 3's re-key batch if 4.79f is skipped (6.11,
    6.12).

### The Variants editor

27. Opening another variant mid-Check drops its answer, but the engine's
    dress runs on, so the new one's Check waits behind it (up to a first
    Check's time). Accepted (D835), no lane: a cancel for one call costs
    about what it saves (the warm engine and its kept dress, 4.40b3).
    (After a drag during the Check, a pictures refusal's "Not drawn"
    giving way to the nearest note is no defect: that note is about the
    values now shown, 4.40b3.)
28. ~~The fits row's sha and `garret4_reference`'s hoe, unpinned~~: pinned
    by 4.27d (0d2873ec) and 4.52c.
29. ~~Old own copies of booblord_high refuse; old reshape-part keys miss
    once~~: accepted (4.6r), no lane: a copy made with New from this works.
30. Looks: ~~the status's "built in" and Live's bar wrapping at 1100
    px~~: fixed by 4.64b. The rest are accepted, no lane: the status leads
    with the recipe hash (the perf gate's Check predicate and the tests
    key on it); the hex box rounds exact ties away from zero, one unit in
    the last place (4.6e's review); the effect colour keeps the browser's
    own picker (native; the Colours tab has the wheel).
31. ~~4.6c's leftovers~~: done, the last (`variant_save`'s `from` checked
    as a name) by 4.38b.
32. ~~Community-only characters~~: fixed by 4.38b.

### Data, mods and the randomizer

33. ~~No page button for mod-template or entity diff~~: CLI only, the
    owner's decision (D1287, 12.15).
34. ~~`docs/RANDOMIZER_DB.md`'s TODOs~~: fixed by 4.56a (D115's defaults:
    no drop offered, the reserved keys with no version planned).
49. **The death realm unlock** (D201, D1301-D1306; AZ-836, AZ-837), in
    1.4.0. The pack (4.71a: 0538efd2, f43c9747, af02e39d,
    fc1f9007) opens d1's seal without the five discs and makes Spideyzar
    far harder until all five; the randomizer's tick (4.71b: 15a9f1b2,
    15a1e81a, f23d18f1), off by default, counts the realm in the logic.
    4.71d set the defaults (a0fb00a6: damage 6, speed 2.5, longest wait
    1 s, movement 2.5) and wrote the outcome (b6f5f659, 2fb8e7b1); 4.71e's
    facts moved `parts.VERSION` (bc814e11, ab7d95ed, cd5ea928, ffa5f9ba;
    10.18). Sittings 4.71c and 4.71c-R1a with their skeptics passed R1 (a,
    b, c), R3 at L3, R4's exact lines and R5; U1 is closed (town's door
    needs nothing at 0 discs, even in vanilla), and 4.71d's defaults build
    the game files the sitting ran.
    - ~~R2 (the bridge drop and d2's six lens keys)~~: passed in 4.76e's
      sitting, its skeptic confirming (6.10).
    - Open: R7. d1's r1104 there and back passed (4.76e), its take read
      in 4.79e (the four fuel gauges 0 to 50, back at d1.Z121 alive). d2's
      two flap edges (d2.Z071 > Z011 and > Z233, to r3660 and r3662) fail
      with the shield worn (v0 4.8497): walled and roofed at their own
      takeoff, so they are named for d2's gating in round 3; r3664 and the
      lens-door way back have no graph way. R6 (d1's moved gems r1056 and r1099, not
      collected) wasn't run: it wants a gem reader. The optional re-runs
      (R3-L3-S1 from 5 or more fight starts, R4's times with 5 or more
      checkpoints a side, the restore path); and the design's R3 attack
      line amended to "attack picks at least 3x R4's".
    - Round 3's (6.12): the realm's four fuel-spot proofs, as tick-only
      marks that keep `db_digest` and unticked seeds as today (no d1 or d2
      spot is a proven non-gem spot, so the tick moves no item yet; 1 of
      the 4 spots is evidenced, and none of d2's can be walked back yet:
      they wait for a machine-route driver for d2); loosening the
      conservative kit in d1 and d2; the maps' settings-free tips.
    - Known flaws (D835): at L3 Spideyzar's attack starts are about 2x
      vanilla's (14.6 against 6.9 a minute), not 3x, as his approach and
      clips bound the rate; his sourceless hits aren't scaled (2.5-5.4 % of
      his damage); a player with the pack alone can drop into d2 without
      the kit (U6), d2's way back needing its six lens keys; with the tick
      on, the maps' tips still name the discs.
54. **The rig decodes** (11-24, read-only, each checked by a skeptic: all
    hold with changes): 262 undecoded rig owners on 8 levels fall in 8
    groups. Routing in `triggers.py`: w1's airship (79, global latches
    behind an AND), e6's mirrors (24, an xor behind a switch's goal) and
    w1's statue (3, a max's index behind a goal and an AND). Transform
    channels the engine sets: the airship thrusters' locators (8 on a5, a3,
    the airship and w1), the water tubes (71: w3 42, f3 29) and d1's
    Floor_handle (36). Feedback loops: d1's elevator (5) and a3's valve
    switch (36). Their `triggers.py` rules matter only under `--rigs` (on
    the bench they hold 38 witnesses out of logic: a5's 13 are the
    thrusters'), so they are a round 3 lane, after 4.79b and before any
    all-level run with `--rigs` (6.12).
55. **The non-sweep assumed rows** (11-24's review of the 226 shipped
    assumed rows that don't rest on the sweep class: 128 backed, 34 loose,
    64 unknown):
    - ~~d1's floor 1 to floor 10 asks only the seal~~: done in 4.79d
      (`authoring/d1.toml`'s elevator row gains `& button:d1.death_keylock`,
      so a seed can't put that lock's battery behind it; D1329, 6.11).
    - ~~The other 33 loose rows~~: sat in 4.79e and tightened in 4.79d B
      where the game refused them (D1333) and no bar broke: d2 rows 18, 32
      and 34 (`rig_held` SmasherShape), d1 row 12 and w3 row 105 (out), e5
      row 14 (`rig_held` SealShape) and a6 row 29 (the tree lift's ride
      held; its modelled jump at fire 3 and water 3 stays). w3 row 103
      passed in xemu (from two starts) and stays standard. The rest wait for
      round 3 (6.12).
    - The 64 unknown rows (31 with a stake: e2's water-1 walks around the
      gear key lead) are xemu rows, or engine targets where they are a
      walk, jump or flap pair at kit 0 or with air: later rounds'.
    - 514 guessed rig rides overshoot their decoded travel: the derive
      batch's rig-guess travel filter (6.12).
56. ~~**An obsidian in an ice block can be taken through it** (found by
    4.79d B's re-pin, AZ-834's class)~~: fixed by 4.83j, in 1.5.1's
    restack: the fill keeps an item the image holds more than once out of
    a contained spot whose vanilla item's touch and containers' holds
    (`fill.HOLDS`) don't hold its touch in (items.toml carries each item's
    touch); w2's IceBlock_02 (w2/g0/r1351) was the only such spot and
    obsidian its only item. Seed 2 holds all_fuel there now.

### Docs

35. ~~The perf paragraph's Safari reason, S73 and 4.4's 6 GiB~~ (in
    INTERNALS.md, not AGENTS.md): fixed by 4.56a.
36. ~~The prose cites of Modkit's `LEARNINGS_HISTORY.md`~~: fixed by 4.56a
    (they name Modkit's archive, as does the game-reference skill's).
37. ~~DEVLOG.md's [Unreleased] link dead after `--remove`~~: fixed by 4.33
    (it is plain text now).

### Ideas the session ranked (after the port, D1131)

38. ~~Support plumbing~~: dropped, not built (D1206).
39. ~~"Play it in xemu" help after a Save~~: added by 4.64b.
40. ~~Play and Attach have never met a real xemu or the real admin
    prompt~~ (4.6k): the owner's demo is dropped (D1306, 12.17); headless
    sittings check them.
41. ~~A headline randomizer mode and a speedrun kit~~: the practice pack,
    race code and Live autosplit are dropped (D1304); the death realm
    unlock came first and landed (49, D1301; 12.16).

### Known flaws found since (D835)

42. **Audit pass 2's hostile-input findings** (4.45): parked, no lane
    (D1219), all still open in 1.3.0: the site's manifest read takes the
    whole reply before the engine's 1 MiB cap (U5); two entries' paths
    that differ only by Unicode form or a trailing dot or space share a
    file in the content folder, and one entry listing both spellings fails
    its install part way (U3); an entry's `variant.json` is parsed with no
    depth guard (U6) and `installed.json` read with no cap or value check
    (U7); and on Windows a zip unpacked into the app's data folder can
    replace the install's key file (store F2). U3, U6 and U7 are in
    `content.py`, a parts source, so a fix there rides a parts re-record.
43. **Covered faces removed** (E1, D1237): parked by the owner's decision
    (D1258), to revisit only if a model needs the last few percent. No
    Shape op removes faces (`docs/VARIANTS.md`), so faces a model's clothes
    always cover are drawn anyway. Measured on booblord v10 (E1's design,
    11-13): the faces covered in every frame of her 48 clips are a safe
    2.6 % (1.479x to 1.458x vanilla's heaviest vertex cost); a shadow LOD
    that keeps only each two-sided layer's outer shell, about 3 % of her
    bytes a flip (20.00 to 19.38 MB, an estimate; 1.479x to 1.433x by
    vertex cost), with no recipe change; and no Check gets faster (a fresh
    dress 69.1 s without, 70.1 s with the faces left out). Faces picked on
    the plan's weights leave holes once the rig re-weights her.
44. ~~booblord_human's eye-edge texel~~ (D1255): cleared by 4.64e
    (afa9f214, ca1225ce; D1281). A swap at the end of her row 1 colours
    takes texel (76,32) alone to her iris rim's brown: her exported page
    differs only there, and DXT1 re-fits that texel's 4x4 block (14 of
    its other 15 texels moved, none farther from its own colour).
    Booblord High Human inherits the swap, which reaches no texel of her
    1024 page. The owner carried Booblord Human's grade with no build;
    Booblord High Human's build is unchanged.
45. **WebKit's Saves past 3 s** (S06, S49, S50): parked (D1263: no more
    research). Main's 11-14 `--all` read them under the line (1.03, 1.03
    and 1.18 s), so no debt row stands now. All but 9-44 ms of a Save is
    WebKit's own download of the 2.75-2.93 GB image, at a plain copy's
    speed. Alone they pass (1.29, 0.90 and 1.67 s medians); beside one
    other process writing to the disk they read 4.43, 4.32 and 4.90 s
    (1.1.1's full gate: 4.41, 4.26 and 4.54 s), and no page lever moves
    them (group 8's frequent-ops measurement, 11-13). Chromium's pass under
    the line, Firefox's on its bar (D1053).
46. ~~A worker's record shown on the newest ask~~: fixed by 4.64f
    (52ffa428, 044be507): the pool passes a worker's records with the
    asks waiting on it (its job's and those queued behind F, never one B
    takes once free), and the page shows them only there (S79 unchanged).
47. **A 4-45 ms flash** (4.54e; accepted, no lane): a Check asked again
    unchanged whose own steps take a few ms flashes its keeping records
    (one to three frames) before its bar hides. A worker-side delay of the
    first keeping record would clear it, at the cost of 4.54e's pinned
    record order and S79's bar.
48. ~~The townsfolk kit's refusal names Modkit's
    `scripts/townsfolk_kit.py`~~: fixed by 4.64e (63837c32): it says to
    reinstall AzurKit, and `OWED_SCRIPTS` is empty.
50. **An Install clicked during a Build fetches only once that Build
    ends, and the pick's build can be dropped young** when changes come in
    a burst within REST of the pick (4.53b).
51. **On Windows with no WebView2 runtime, the app's browser fallback
    can't be seen** (4.53c): Windows 11 and current Windows 10 ship the
    runtime, and the fix (a message box in place of the endless wait) is
    Windows UI that no test here or on CI reaches.
52. **Over a long load Live shows "paused", never "loading"** (4.64g's
    sitting): it reads the old level as held until the new level's first
    read. Cosmetic: a lane only if the owner wants "loading" shown during a
    load.
53. ~~An edited community-only character's recipe sha is the page's
    forms'~~ (4.70a): fixed by Step 4.91d (9e371d7d, AZ-879). The page's
    re-read and its JSON tab's Apply send the entry's folder, and
    `variant_read` reads the edit as the Check does, so the status line,
    the Check and the Save as copy give one sha. Its edge, 66, went with
    Step 4.94a.
54. **The water elemental's walk, timed by its feet** (4.90b, 4.90i):
    its bones disagree in every build (its right toe is carried, its
    foot_2 bones outrun the ground): at the sitting's band it slides 0.22
    (vanilla's cell 0.66), but at the skeptic's relative band 0.1 (0.3 %
    of its height, its feet lift 3-8 %) the foot_2 bones outrun the
    ground by 0.41. Recorded, no lane unless the owner sees it.
55. ~~The skrits' run slides~~ (4.90b's O3, 4.90i; 4.91e's sitting and
    its skeptic): fixed by Step 4.92a (3438923a, AZ-880). W7 times a gait
    by the feet that reach the floor, so the skrits' hocks (0.32 of their
    height up in the run) no longer count: their run 3.575 to 4.726, their
    walk 0.900 to 1.079, and catalisk's run 1.362 to 1.418 (its toes
    alone). Batch 4.92's sitting, its skeptic confirming, on the floor
    feet: skrit_water's run -0.316 / -0.303 / -0.143 / +0.291 by band
    (1.5.3 -0.756 / -0.756 / -0.478 / +0.051), its walk 0.050-0.162 and
    catalisk's run 0.050-0.214, under the 0.37 bar. Its run backward: 56;
    its thin margins: 67.
56. ~~Species town_female_2's walk backwards plays her forward walk~~
    (4.91e's sitting, finding 3): fixed by Step 4.92b (5c76d7e0, AZ-881)
    for every species: a backward slot whose fill is its forward twin's
    very clip, where that clip's feet plant, plays it run back
    (`bw/<clip>`), in 50 species under anims garret4 and 52 under own; a
    recipe's own backward pair still owes D1378's twin rule. Batch 4.92's
    sitting: her walk backward 0.165 / 0.260 / 0.072 / 0.141 (1.5.3 1.844
    / 1.762 / 1.934 / 1.877), town_girlchild_1's run and walk backward
    0.251-0.275 and -0.035 to +0.013 (1.73-2.03), skrit_water's run
    backward -0.315 / -0.304 / -0.081 / +0.364 (1.95-2.76), each within
    0.08 of its forward twin.
57. ~~Garret's baked run_backwards on a run-less body is sat on a town
    woman only~~ (4.90f's fix, row 8): settled by 4.91e's sitting, its
    skeptic confirming. It reads 0.05-0.29 by band on town_female_2,
    0.12-0.29 on town_male_6 and 0.16-0.20 on golem's body, under the 0.37
    bar and better than 1.5.2's walk there (1.45-1.80) at every band and
    in net per contact; town_male_6's right toe is carried at its lowest
    (1.25-1.51), as in garret4's own run_backwards. ~~"overlord and
    golem"'s run backward~~ (4.91e's row 3), its last open part: fixed by
    Step 4.92b (5c76d7e0, AZ-881): slots 13 and 14 play its walk run back
    (the bake still doesn't serve golem_ol), and batch 4.92's sitting read
    its run backward -0.063 / 0.082 / 0.067 / 0.113 (1.5.3 2.105 / 1.935 /
    1.938 / 1.894) and its walk backward 0.139-0.247 (1.75-1.82). "overlord
    and golem"'s run (its
    walk there), which 4.90i's band moved 1.743 to 1.391 by its rider's
    feet, is settled by 4.90k: the golem's own feet time it, 1.763, and its
    sitting passed it by the whole contact against 1.5.2's 2.0 (slide
    0.084, 0.063 and 0.103 at bands 0.02, rel 0.1 and rel 0.2 against
    0.169, 0.168 and 0.211, net per contact +0.007 against +0.115); its
    touchdown is 9.59.
58. ~~A mesh spec with no ops and no glTF gets the note "0 of N vertices
    moved by , up to 0.000 model units"~~: fixed by 4.90d's fix
    (47dc6fbc): `mesh.joints` or `drop` alone reads "none of <body>'s V
    vertices moved".
59. **"overlord and golem"'s run slides at touchdown** (4.90k's sitting):
    at band 0.01 of its height its feet read -0.156 against 1.5.2's -0.028,
    outrunning the ground as they land (-0.387 against -0.166 early in each
    contact), under the 0.37 bar. No cell plants this clip over its whole
    stance (touchdown wants about 2.05, the whole stance 1.58-1.66), so
    none beats 1.5.2's at every band. Recorded, no lane unless the owner
    sees it.
60. **Flicken's run's back toes** (4.90k's review): leaf feet 0.1113 of
    its height up, just over `FOOT_LIFT`. Its run is timed by stride, so
    no cell reads them; a change that routes that clip through `plants()`
    would leave them out.
61. **Walkers left on their species' rate cells** (4.90b): the ice,
    rock and lava shards (their legs end in RightChins and LeftChins,
    whose planted ends move forward), magmar, harvester, the guard_fire
    trio, splinter, the fish, guard_water and the tentacles (no foot or
    leg bone) keep their cells, each named in the build note, so their
    walks may glide. Not sat, and the shards' gait (a hop?) not read. No
    lane unless the owner sees it.
62. **1.5.3's and 1.5.4's cells under `anims` own are not sat** (4.90i's
    review, 4.90b's review): the rule moves 59 slots in 48 species there
    (golem's and kingkong's run 2.142 to 1.948, the town women's run on
    their walk 0.506 to 0.478, town_female_4's and town_female_sleep's
    vasewalk 5.0 to about 0.5), and 1.5.4 moves the same 13 cells as in
    the default and reverses backward slots in 52 species there (4.92a,
    4.92b); the sittings ran the default anims only. Rows for the next
    sitting that reaches W7.
63. **A recolour the player's copy serves alone keeps a texture the
    game never loads** (AZ-864; 4.88b, the batch's design; accepted, no
    lane): W30 writes the paint where only the body's own entry reaches
    it, about 0.7 MB a 1024 px row, disk only (INTERNALS' Characters says
    so). Dropping it means recolouring in place, which leans on nothing
    else loading the body, and AZ-872's nine bodies break that.
64. **Booblord's Axion, as the owner took it** (4.87b, D1371): basic2's
    seam whips the staff 114 degrees in 3 ticks (Garret 27, v14 118; the
    recipe rows that soften it push the staff into her body); basic1
    strikes about 20 degrees right of his line, her left fist by her head
    in its wind-up and the shaft along her bust (4.8 cm in, the line
    5 cm); sweep1 holds her hand over her head 18 of 31 ticks (his 8) and
    back2 a staff end behind her head 4 of 8. Content-side and only if the
    owner asks (attack_9's own rows are the next lever). Asked on 12-02,
    the owner kept it as it is ("It's fine", D1383): no lane.
65. **24hr's and town_male_6B's grades are their twins'** (4.90b): their
    own-body sitting texts left `mode_grades.json`, so `MODE_SHARES` gives
    them good_noreht's and town_male_6's green; their own texts back would
    need another rule in AZ-492's test. Cosmetic.
66. ~~An edited community character read after a Check of its sibling~~
    (4.91d's review and build; since 4.70a): fixed by Step 4.94a. The page
    sends the opened character's name with its entry's folder, and
    `_opened_from` takes that one, so the read, the Check and Save as give
    one sha in any process or worker (the review's repro, 4e8aebd92e7f
    against a55b9e456107, now gives a55b9e456107 for all three).
67. **The skrits' run's thin margins** (batch 4.92's sitting and its
    skeptic; accepted): at 4.726 its run backward (`bw/run`) reads +0.364
    at rel 0.2 against the 0.37 bar, +0.379 on its four fixed-start passes
    alone (the skeptic reads that as the phase grid: the run and its
    reverse are one pose set, +0.311 pooled); its run's band 0.01 rests on
    one foot's bones (foot_right_2, a margin of 0.054); and on all six
    bones, its hocks counted, the run reads +0.401 at rel 0.2 (the floor
    feet decide, as declared before the sitting). Recorded, no lane unless
    the owner sees it.
68. **A quiet copy would win over a rate copy** (4.93e's build; no vanilla
    body reaches it): on a rigged body whose walk serves its walk and run
    slots and switches a scripted effect, W22's `q/walk` would land in the
    run slots over W28's `r/walk`, and those slots would play the walk's
    rate keys W28 exists to split (AZ-648). Only fire_guardian,
    air_guardian and balthazar_airship have such switches, none in a gait
    clip. Recorded, no lane.

## 10. Dev tools, tests and port notes

1. ~~A src import cycle~~: fixed by 4.37l (610da473), its test in
   `test_contracts.py`.
2. **The real Blender:** `python -m devkit models blender-check` (4.15a4)
   passes 7 of 7 on Blender 5.3.0, the machine's since 2026-11-30;
   `model edit`'s Blender session (4.15a5) has no recorded run on it.
   lldb can't attach to the hardened Blender.app, so run it under a
   caught SIGSEGV (no crash dialog), or leave it to a seat allowed to run
   it bare.
3. ~~impact.py's `Ctx.fill` tries only 20 attempts~~: fixed by Step 4.75d.
4. **Modkit names left as provenance:** src and devkit docstrings cite
   Modkit's module paths (about 530 lines name `azurik_mod` or
   `azurik-mod`); the refusals that named them are fixed (9.1, by 4.52b).
   `OWNER_DEMO_WHO` still reads "azurik-modkit" in `devkit/xemu/queue.py`.
5. **The gate's main runs:** AzurKit's `land.py` and `fullsuite.py` have no
   1-in-5 run on `main`, no session-end whole run and no main-red rule
   (4.17a's default; AzurKit's CI covers `main` today).
6. ~~`ledger check`'s three ids allocated twice~~: D973's and D976's
   results and D1033's addendum are annotations of their decisions now.
7. ~~The toydb settings tests in `test_randomizer.py`~~: moved into
   `tests/test_rando_db.py` by 4.52c.
8. ~~4.24c's span lists~~: done by Step 4.93f (d1f2b6f0). The shim data
   test holds each of the 20 shims with writable data to its own object's
   section sizes and to where the swap carved them, by hook name.
9. ~~4.15a2's nits~~: fixed by Step 4.91c (5b0f762f, AZ-878).
   `model import --out` makes a part file of its own (a new name, made
   exclusively), removes it when the write fails and never touches one
   another left; `NO_SPRING`'s spacing is fixed.
10. **Smaller port notes:**
    - qol_alloc_race's 8 sites lost Modkit's per-site labels (4.11d1).
    - drawn_settings drops Modkit's dark_fire draw, so every later draw
      moves (4.13b).
    - 4.13c's nits: an unused kept_logic import in test_reach_model; w3.toml
      in the agent-files HASHED list; the reach-port alias isn't caught by
      the cite lint; a test name that outlives half its claim;
      `derive --svg`'s output guard is narrower than Modkit's; SIMULATOR.md's
      ENGINE_FILES text.
    - The realm cases cache their plans per process, not across xdist
      workers (about 4 CPU-min).
    - The Europe region map can't tell a moved entry in repeating data
      (4.11e).
    - The xemu selftest on CI's macOS legs has never run on a runner
      (4.14a2).
11. **The private plan's other open rows:** P7(b) for v1.1 (D522): its
    hop list predates R1.24, the warp, seed difficulty and the realm, so it
    is made again on today's golden plan and certified hop by hop, the
    reach rounds' yardstick (6.9; multi-session). "0 logic bugs" (D522):
    every item its list named is closed in the ledger (the 11-23 resume
    read), so it is the orchestrator's tick in the plan; its forward part
    is the soundness rounds. R1.26b, Live on Windows and Linux (it needs
    those machines); 4.9's external tools (after v1, D31) and Level
    Studio's onboarding (D107); Q236 (ghidra-sync's variable renames) and
    Q77/V15 (Dependabot for `uv.lock`). V22 (a boot hang) is answered
    (fixed in xemu v0.16.1) and V21 (the HDD cache) answered but for the
    proof that the game hashes the files, kept inferred (D610): ticks in
    the plan, no lane.
12. ~~The suite lock's order~~ (D1222): fixed by Step 4.47a (gates and
    the window poll and take turns); `$EV/tools/window` took its .4.47a
    version, and `land --selftest` passed on `main` (11-14).
13. ~~The gate's P2~~ (D1215, two locks): adopted (D1271: D1215's rule
    reads "no perf verdict turns worse"; its trial pair turned A107/app
    from bar to pass beside, nothing slower, the starved count down) and
    landed as Step 4.58c on an empty queue, the xemu oracle also waiting
    on a gate's `perf.lock`.
14. ~~The landing queue's loose ends~~: fixed by Step 4.58a's
    `$EV/tools/landq.py` and `waitfor.py` (11-14). landq ends a gate whose
    entry it rebases, moves, drops or holds (by its receipt's pid, checked
    first), checks an entry's tip again just before it rebases, gates or
    lands it, keeps git's whole error and retries once with `--onto` a
    rebase that stops with no conflict named (the cause: a run still
    writing in the lane), reads each gate's mode in a child process (its
    runner stays near 44 MB), and holds an entry (`land --queue hold` and
    `unhold`) in place of SIGSTOP; `waitfor` reads a gate in its flake or
    perf stage as running. It also took 4.43b's P1, one perf stage a batch.
15. ~~The content a run tests~~ (Step 4.58b): fixed by Step 4.91a
    (ea017389, 99bbd893, AZ-876). A plain `pytest` run unpacks
    `tests.yml`'s `CONTENT_COMMIT` from the sibling clone through one
    helper (`tests/_content.py`; `AZURKIT_CONTENT_SOURCE` still wins) and
    fails by name when the clone lacks it, and a stack that moves the pin
    plans every test file that reads the content. The pin's code is
    `scripts/content_pin.py`, standard library only, so a perf or app
    change plans no content reader. A killed run leaves its unpack in
    `$TMPDIR` (`azurkit-content-*`).
16. **ModelKit's nits** (4.15a8): its adapter test's runner stand-in still
    handles `--export` (`tests/test_azurik_adapter.py:96`); `model rest`
    through `kit/rest.py` and v4kit's user build cache haven't run on
    AzurKit. ModelKit's next round runs them.
17. ~~No `--all` perf since 11-08~~ (911040d5): main's `--all` ran on
    11-14 on e2881d3e, 1.3.0's parent (Chromium, Firefox, the lag ops and
    the capped profile with D1017's 9 s and 6 GiB), and its perf passed
    with one debt row (8.38). fullsuite still takes `--all` only on main's
    clean whole run.
18. ~~`parts.VERSION` digests `core/facts.*.json` and `core/_native/*`
    whole~~ (4.71e's facts took her to v13, 4.83j's fill kernel to v14):
    fixed by Step 4.92c (1ad181a0, c9ac3a86; AZ-882) and written by 4.92d
    (e115780c: 2-0924ab382d04, content v17). It digests the nine dress
    kernels' C sources and, of each release's facts, the rows
    `tests/parts_facts.json` pins (only `scripts/parts_version.py` writes
    it), so a pack's new facts row, or a fill or reach kernel change that
    leaves `core/native.py` alone, no longer re-keys booblord's parts; the
    swap-only subset this row first named was not safe (eight dresses ask
    Europe's map for addresses outside it). Its waiting lines rode it:
    `parts.py`'s float line and INTERNALS' own-copy line (118a3222), and
    `needs` read in `content.py` (b87e30fb).
19. **The landing queue's loose ends after Step 4.70d**
    (`$EV/tools/landq.py`, swapped live 11-15: a red parent's children
    are held, a plain rebase names each commit it drops, a hold costs no
    perf try and an orphaned perf stage runs again alone): a stopped (not
    red) parent's children still land alone; the entries behind a held
    child wait in order; `stacked` is read at add time only; an orphaned
    flake stage still costs a whole re-gate (`scripts/fullsuite.py` can't
    run it alone); `waitfor`'s docstring and `land.py`'s usage line lag;
    and 4.70d's swap script's `--rollback` checks no process and verifies
    no sha.
20. ~~4.75f's review nit N1~~: fixed by Step 4.91c (12e728f1, AZ-878).
    `web/worker.mjs`'s two comments and the test's docstring say a
    Pyodide `PythonError` still walks the stack in WebKit (it raises
    `Error.stackTraceLimit` while it is made); the test keeps its name.
    Its N2 is fixed by Step 4.81a.
21. ~~**A reach model is keyed by zoning alone:**~~ AZ-857, fixed by
    Step 4.83a (the builder's code in the key). `devkit/reach/models.py`'s
    `reach_path` keeps an old build when the model builder's code changes
    and the zoning doesn't, which is how 4.13d1's copied plans came to
    stand on older certificates (4.76b's root cause, 6.10). The fix: a hash
    of the builder's sources (the derive's router and `draft/flights.py`)
    in the key, as `router_key` holds `ROUTER_CODE`. A small lane before
    round 3's model rebuilds; no CPU until a rebuild.
22. ~~The jiggle preview test after the walk-rate rule~~ (AZ-875): fixed
    by 4.90j (12b51b0e): `test_model_verbs.py`'s booblord v3 preview reads
    her run's rate from her build's own config.xbr (x1.59, garret4's baked
    run) and the test's copy of her back sash has its top link and lower
    two links stiffer, so every target passes; her shipped recipe is
    unchanged. Left: booblord's own recipe (v15's, the same in v16 and
    v17) misses
    `chain` and `rate` in the preview (a content-side tuning lane if
    wanted).
23. **4.90e's unplaced rule leaves out** critters_critter_data's drops
    (none wears one of the 31 bodies left) and XBE names passed other than
    in ECX before species_get_by_name (the other five callers, 0x1401F,
    0x43FEE, 0x45E88, 0x53EA4 and 0x6F7C0, take their names from data,
    none a wearer of the 31 bodies) and references by index; the build
    log's "no level places a
    critter wearing this body" keeps its words (the game brings in none).
24. **4.90g's leftovers:** devkit's `image.vanilla` still finds the
    release's vanilla image where a built image could take its release's
    `placed` from the facts. ~~The facts test's "xbe_half" name~~: fixed by
    Step 4.91c (b00ed264, AZ-878):
    `test_the_shipped_facts_are_what_gen_facts_writes_from_each_image`,
    and `devkit/re/test_for_va.py`'s `FACTS_TEST` follows.
25. ~~`devkit models model import` prints no `moved` count~~ (4.90d):
    fixed by Step 4.91c (6c854aa9, AZ-878): the line reads "C changed (M
    moved)". Left, a nit (its review): the leaf's help text has one
    reflowed 96-column line, which `--help` prints ragged.
26. **4.90k's wording nits** (its review and skeptic; no change owed):
    its commit body's "152 species" counts the bodies with clips
    (species.json has 178 rows, the 26 clipless move nothing); its
    sitting's report gives the rider's feet as carried at 0.74-1.02 (the
    run reads 0.726-0.946, 1.018 is the walk's) and band 0.01 as mostly
    the touchdown pairs (weighted toward them: 43-46 % early pairs).
27. ~~Europe's address map lacks the critter vtable~~: done by Step 4.94b.
    The map holds the critter vtable (USA 0x19FC08, Europe 0x1A1E18) and the
    platform's (0x19C810, 0x19EA38), each read from its two writers in both
    XBEs, so the kit's live-critter check passes a Europe critter.
28. **The xemu kit's small gaps** (4.88a's sitting, 4.89a, 4.89b):
    ~~`oracle slots` still lists a sandbox as held after `oracle down`
    removed it~~ (fixed by Step 4.94b: a down takes the hold's record with
    its slot); the free camera stops about 5 cm short of its height
    target under trigger input; `model_kit._phases` needs the capture's
    `xz` field; the floor cast's armed set is a set, not a multiset
    (over-strict only), and its in-capture path has run only on a
    stand-in gdbstub (no sitting has cast since); 4.87b's own drivers
    still poke a target's +0x168 and +0x1E0 raw, so a re-run of them goes
    through `Kit.poke`; the follow camera locks behind the body while RT
    is held, so no look row sees a backward gait from the side (4.91e's
    finding 6, again in batch 4.92's sitting: its town_female_2 pictures
    show her upright, not her stride's direction) until the kit writes
    the camera. A small devkit lane, or the next sitting that needs one.
29. **4.88a's moved joints on Europe:** no test dresses `mesh.joints` on
    Europe, and devkit's model verbs read USA only. Optional: a picture of
    the moved town girl in levels/town clear of its walls (the sitting's
    was cut by one).
30. **weapon-fit's chest test leaves out the arms** (4.87b's
    candidates): `devkit/models/weapon_fit.py` checks the prop against
    `_player_weapons.Chest`, so a staff through the wearer's own arm
    passes; only the staff table caught it. A small devkit lane when a
    recipe needs it.
31. **Batch 4.92's review notes** (no change owed): ~~a backward slot's
    reverse of W28's rate copy (`bw/r/<clip>`) or of a W22 quiet copy is
    held by no test or golden~~: done by Step 4.93e (f15dd23f), a test of
    both; and catalisk's stalk loses its `plants()` speed under the
    floor-feet rule, which no timed slot reads.
32. **4.93a's review nits** (none can make a wrong build today):
    - `_player_variants.size_reads` leaves out the mesh and jiggle of the
      recipe that places the bones (`placing`), which the old key held. The
      size reads no bone origin unless the posed top is over 8 times the
      mesh's, so no body here can take a stale size, and a build refuses a
      size that isn't its dress's. The fix: add both to the key, or say why
      not in its docstring. It moves `parts.VERSION`, so it rides the next
      re-record.
    - ~~The 4.60b and 4.70a tests could also expect `size` to be heard as
      taken~~: they do since Step 4.94b.
    - ~~The Pyodide shipped-parts test still lets any `size:` key pass~~: its
      exception is gone (Step 4.94b).
33. **The parts re-record takes longer** (4.93b, 4.93c): the recorder asks
    each Check once more to list its parts, and the record and its `--check`
    took 9,175 and 8,545 s on a busy box (4.92d's record: 4,108 s). Two
    window tickets ran out after 100 minutes with the job still running
    (72 s and 10 s outside one, with nobody waiting). Recorded, no lane.
34. ~~The shim data test is now `test_characters.py`'s slowest~~: split by
    Step 4.94b. Booblord's build is a test of its own and the other five
    stay together; each lists the shims it must land (`SHIM_DATA`: all 20
    by name between them). 25 s and 39 s alone on a free core, from 63 s:
    her dress is over half of the work, so the pole is 61 % of what it was.
35. **Batch 4.94's leftovers** (its two reviews, both READY; none blocks):
    - An entry's file altered on disk while a character of another name
      than the entry's is edited: the refusal says the entry "holds no
      character of that name", not that its file isn't the installed one
      (`sdk.py`, `_opened_from`). The fix: raise the refusal on the row
      named for the entry's id.
    - The Attacks tab's kept weapons list is keyed by the recipe, not its
      folder or `opened` (`web/variants/attacks.mjs`, older than 4.94a):
      wrong only for two equal recipes whose files differ.
    - `variant_read` ignores `opened` when no folder is sent; the page
      always sends both.
    - `write_proofs` (`planner/proofs.py`) and `assets/icon/render.py`
      write a tracked file with no `newline`, and the line-end lint's list
      leaves out `devkit/rando/db_extract.py`, whose write names it.
    - `Sandbox.down` takes its hold's record only after xemu quits, so a
      hold that runs out meanwhile could still lose a kept sandbox (read,
      not triggered): take it first.
    - Not traced: in 4.94a's lane run of `test_hosts.py`, `/api/preview`
      logged `KeyError: 'preview'` (`sdk.preview`, off `_dress`). No test
      failed for it, and whether a player could meet it isn't known.
36. **The xemu sandbox root's leftovers** (Step 4.97a, 12-09; its review
    and late review READY): sandboxes now sit beside the fixtures
    (`oracle.sandbox_root()`, `AZURIK_XEMU_SANDBOXES`), so `cp -c` clones.
    - Nothing checks the length of a sandbox's socket paths: 96 of macOS's
      103 characters at the longest name here, so a root longer than about
      42 characters could fail at launch.
    - If the fixtures' real folder is a volume's mount point, the root
      lands on the boot volume.
    - The dev-environment skill's table doesn't list `AZURIK_XEMU_HDD`.
    - The slots folder stays `/tmp/azx-xemu-slots`, and a reboot no
      longer clears a crashed sandbox. Its slot record goes with the
      reboot, so nothing deletes the W itself: `$EV/tools/prune` lists the
      root's idle leftovers (R3), to delete by exact path once no xemu runs.
37. **The credits naming passes** (D1385, D1387): the claude-credits
    session names `default.xbe`'s unnamed functions in batches, about
    3,900 in pass 1.
    - High-confidence names go in through `ghidra-apply` after a read dry
      run; medium and low ones as plate comments.
    - Each pass's snapshot refresh lands as its own lane (4.96c on).
    - It repeats until a pass adds fewer than 50 renames.

## 11. This Mac and infrastructure

1. **Disk:** the owner's Mac-wide rule, at least 100 GB free counting
   purgeable and 50 GB truly free (309 GB and 417 GB on 2026-11-14).
   ModMG's batches in `/private/tmp` are the owner's: never touch them
   (D1140).
2. ~~Ours to remove~~: the landed local branch `p2/4.37e0-held-rows`, the
   content clone's six old `p2/*` branches (main's v8-v11 supersede
   next-stack's and stack2's v6 and v7 parts), the 11-10 session's lanes,
   the content worktrees and ModelKit's 4.15a8 lane are gone (2026-11-14).
3. ~~Our `/tmp` leftovers~~: the 4.6e home folder, the 4.6f take log and
   `/private/tmp/rp411` are gone (2026-11-14).
4. ~~Six landed lane branches on the public AzurKit repo~~: deleted; the
   public repo holds only `main`.
5. **The game-data environment allows `p2/*` branches** (D1123): keep that
   while lanes get CI. Its revert is in the handoff log.
6. ~~nativekit writes each library in place~~: fixed by 4.59e (it writes
   each beside and renames it over, so a rewritten dylib is a new file).
7. ~~Dev-speed levers~~: dx7 is stale (2026-11-14). dx6 is done (Step
   4.60a, D1280): a changed area's perf stage times the heavy Check ops
   only when a characters path changed (the swap, `core/xbr`, its kernels,
   the store, the app's pool, the Characters tab's modules, `parts.mjs`,
   `web_tools.py` and the perf gate's own files); a change to `sdk.py`,
   `worker.mjs`, `workers.mjs` or `app/engine.py` leaves them to main's
   `--all`. ~~dx8, the variant golden as one test per case~~: measured,
   no split (Step 4.59f, 2026-11-14).
   - On run 43647927362 (c0532b6a) it takes 5-12 min a runner. Only
     Apple Silicon's longest part holds it (400 s of 116 min).
   - Split by case, it loses its 4-process pool: the 12 USA builds take
     324 s one at a time against 103 s here, about 1.5-3.5 min more on
     every OS's longest part.
   - Its check that each of USA's 85 shipped part rows is held by a fresh
     dress spans 5 or more builds (10 rows held by one own copy alone),
     so it holds only over the whole test.
   - The stale shard table it found (`tests/ci_durations.json` said
     `[usa]` took Apple Silicon 945 s, where the run took 400) is measured
     again from main's three latest green runs (Step 4.63a: Apple Silicon
     380 s; the Intel runner's table went in 4.67a).
8. **CI risks** (no work unless they recur):
   - setup-uv's own uv download sits outside the cache (its manifest is
     inline since 4.4ci43), so an outage can fail it, and the first run
     after a landing misses the cache on each OS (4.5t).
   - mcp brings in anyio, whose pytest plugin loads in every session
     (4.11f).
   - ~~pypi.org:443 in the harden-runner allow lists~~: security-only,
     dropped (D1162, D1219).
9. **Content size:** shipped parts carry the recording host's floats
   (D1016), so a swap change that moves a part needs a re-record. The hub
   repo is about 216 MB (2026-11-14). A whole re-record of booblord's parts
   adds about 100 MB (v6, v10), a two-part one almost nothing (v9, v11).
10. ~~D1081: revisit the Intel Mac app when GitHub retires its Intel Mac
    runners~~: D1290 drops it at 1.3.1 (4.67a): 1.3.0 is Intel Macs' last
    app, and no CI job runs on `macos-15-intel`. The lock's cryptography<49
    cap went with it in 4.70c (50.0.2; cleanup, D1299), closing its three
    Dependabot alerts.
11. **The efficiency-core watcher** (`$EV/tools/ecores.py`, standing; the
    owner's D1318, D1322, D1328, D1331, D1332 and D1334): run detached, it
    puts every process naming our folders, and its descendants, at
    background QoS (the efficiency cores) every 15 s, never the owner's
    games, ModMG or the owner's own xemu. A gate's and a perf stage's
    trees, and Playwright's browsers while one runs, keep normal QoS; the
    bench class (reach benches and chains, L3 and xemu sittings, `devkit
    rando derive|restack|impact|soak|author`) runs on the performance cores
    at nice 20 at any time (D1332). A running game preempts nothing
    (D1331) unless the owner asks, as for one Civilization 6 session
    (D1334: research CPU work paused). Its lessons:
    - Match a game by its executable path (`ps` comm), never the command
      line: shells whose commands named the game read as a game and
      starved three gates for 15 minutes.
    - WebKit's WebContent, GPU and Networking services are launchd's
      children, not the browser's, so only a match by executable reaches
      them: before that fix they starved in every gate from 11-23 23:20
      (S53's 3600 s timeout, S59's "bimodal" samples, 4.75d's perf block).
    - Stop the loop only with `ecores.py stop` from an exempt shell
      (`ECORES_EXEMPT`), never by killing its uv wrapper (that ends the
      loop).
    - **Open (12-09, 4.97a's smoke sitting):** a sitting's xemu runs at
      nice 20, not D1344's 15. ecores renices a running `oracle up` to 15,
      and the harness then starts xemu at its parent's nice plus 10, capped
      at 20; renice can't lower it back. This predates 4.97a: any `up`
      that overlaps an ecores pass does it.
      - The fix: the harness starts xemu at an absolute nice (15, or the
        parent's when lower).
    - Relaunch a detached driver by its full path and stop one by its
      process tree: a relaunch by a relative path survived a kill that
      matched full paths and wrote a bogus "ALL DONE".
    - zsh doesn't split an unquoted `$VAR` (`kill $ALL` killed nothing):
      write `${=ALL}`.
    - L3's watchdog is wall-clock and inside the cache keys, so a starved
      bench stage fails on the host's load, not the game, with no code fix:
      hence the bench class's performance cores.
12. **Kept lanes** (12-09, D1387): 4.76b (pinned; the user cache's
    `reach-engine/` records its file bytes keyed are gone with that cache,
    D1386) and 4.83d (the derive batch, 12 uncommitted files), each with
    its branch, for a research session (6.15). 4.85a-c and 4.86b landed as
    4.97c and their lanes are gone. Their `.venv`s were removed on 12-09;
    `uv run --locked` rebuilds one. Each lane goes when its work ends.
13. **The work volume** (12-09, after an fseventsd kernel panic): the
    owner moved all project work to an APFS volume with no FSEvents log,
    behind symlinks at the old paths, the user data and cache folders
    too.
    - Scratch goes under `$TMPDIR` (4.97b), and sandboxes beside the
      fixtures (4.97a), because APFS clones can't cross volumes.
    - The owner accepted the volume without FileVault (D1386).

## 12. Owner decisions and standing asks

None is open: nothing waits on the owner (D115). The owner may overrule
these defaults:

1. D1178: Modkit's plugin loader isn't ported; community content repos are
   AzurKit's extension point.
2. D1179: Modkit's policy.yml isn't ported (13).
3. 4.20's Q1: Easy's 5-9 % more fill work at Hard/Hard with the powers kept
   stays (8.30).
4. ci57's defaults: no measure seat loads the Mac on purpose; cancels act
   at attempt granularity; `fill.roll` stays off the kernel; no
   sanitized-kernel check.
5. D1175 is a record field: the retired records still resolve (6.2).
6. devkit's `models edit --build` keeps AzurKit's chain default "hit"
   (D1045), not Modkit's "any" (4.15a5).

Standing asks:

7. **D1075:** every session start reads AzurKit's new issues and pull
   requests (gh, read-only), reproduces each, fixes what reproduces in a
   lane and reports a summary. No public reply, label, close or merge from
   the owner's account.
8. ~~D1076, D1084's announcement drafts~~: retired; none is drafted or
   suggested again (D1208).

What only the owner does:

9. ~~File the Chromium bug from its draft~~: dropped (D1269).
10. ~~Post the announcements~~: none is drafted (D1208).
11. The hub notes, only when the owner says (D134).
12. ModMG's disk use in `/private/tmp` (D1140).
13. ~~Remove the empty Modkit folder~~: gone by the 2026-11-10 session's
    start.
14. ~~See the MEMORY.md diff in chat~~: shown on 2026-11-09 (G6).

Group 9's questions for the owner (2026-11-14), each answered by the
default here until the owner overrules it (D115):

15. ~~4.6i's default: mod-template and entity diff stay command-line only
    (9.33)~~: decided by the owner (D1287).
16. ~~D1131's default: fixes first, no new player features until
    PENDING's lanes are done (9.41)~~: the death realm unlock came first
    and landed (9.49, D1301-D1303); the practice pack, race code and Live
    autosplit are dropped (D1304).
17. ~~The real-xemu Play and Attach demo (D205; 9.40)~~: dropped (D1306),
    with the Spideyzar fight D1303 had added: sittings and a skeptic set
    his numbers (9.49), and headless sittings check Play and Attach.
18. ~~booblord_human's eye texel (9.44, D1255)~~: cleared by 4.64e's
    colour op (afa9f214), the owner carrying her grade (D1281).
19. Seed difficulty's detours with the save warp ticked (9.6): fixed the
    narrow way (4.64d). `SEED_DIFFICULTY_FILL` goes to 3, so Easy, Hard
    and Expert share links made with the warp ticked refuse, by name;
    links without the warp keep working.
20. ~~Group 9's re-record (9.2, 9.48, 9.44; 4.64e) moves booblord's
    content to v12~~: done. 1.3.1 was cut after 4.70a-c (D1300) and
    published on 11-15 when green, and content `main` moved to v12
    (baef191) at its publish (2.8).

## 13. Retired by name with Modkit's delete (D1171)

Each Modkit test or feature with no AzurKit home, by area, with the id that
retires it. The census rows older decisions retired (the Tk GUI's, D866;
the retired authoring scripts', D955; and D956, D457, D1061, D133, D181,
D329, D43, D1123) aren't repeated here.

### Features

- The drop-in WAV folder for a variant's sounds
  (`--player-variant-sounds`): no host reached it, so Step 4.30 deleted
  it; a recipe's `wavs` (the Variants editor's Add WAV) take its place
  (D1184).
- The shim toolchain's shared libraries: no consumer but its own fixture;
  AzurKit lands each pack's objects itself (D1184).
- Modkit's entry-point plugin loader (`plugins list`, its plugins doc and
  about 20 tests: test_plugins, test_audio_and_plugins' plugin discovery,
  test_categories' and the pack browser's plugin rows): community content
  repos are the extension point (D1178).
- Modkit's `policy.yml` (a pull request changing a protected path waits for
  a 'reviewed' label) and test_ci_workflows' three policy tests: it ran on
  pull_request_target, which AzurKit never uses; `pins.yml` is ported
  (D1179).

### Packs, mods and the engine

- `test_apply_pack.py:254` `test_no_shims_env_swaps_in_legacy_sites`: no
  AZURIK_NO_SHIMS legacy path; the shim ships prebuilt (D1171).
- `test_apply_pack.py:359` `test_non_patchpack_raises`: a type check of
  Modkit's apply_pack API; `engine.plan` takes a Pack (D1171).
- `test_apply_pack.py:363` `test_unknown_site_type_raises`: `Pack.sites` is
  typed (D1171).
- `test_legacy_pack_migration.py:27`
  `test_legacy_name_resolves_with_deprecation_warning`: no pack aliases; a
  remembered setup names and drops a renamed pack (D1171).
- `test_legacy_pack_migration.py:45`
  `test_legacy_name_warns_only_once_per_process`: as above (D1171).
- `test_float_param_injection.py:148` `test_returns_none_for_missing_symbol`:
  Modkit's internal lookup; AzurKit's engine raises instead (D1171).
- `test_float_param_injection.py:152`
  `test_returns_none_for_undefined_symbol`: as above (D1171).
- `test_mcp_game_tools.py:533`
  `test_l3_config_mod_offset_guard_covers_the_full_8_byte_write`: Modkit's
  raw-offset cell writer; AzurKit writes cells by name (D1171).
- `test_qol_skip_logo.py:98` `test_legacy_mode_writes_corrected_bytes`: no
  AZURIK_NO_SHIMS (D1171).
- `test_xbr_pack_dispatch.py:143` `test_missing_xbr_files_raises`:
  apply_pack's xbr_files plumbing; `mods.plan` always takes the image's
  files (D1171).
- `test_xbr_pack_dispatch.py:235` `test_contains_and_get`: IsoStaging's API;
  AzurKit has no staging object (D1171).
- `test_xbr_schema_lint.py:104` `test_unchecked_xbr_sites_suppresses_warning`:
  no pack opts out of the cross-check (D1171).
- `test_patch_loader.py:117` `test_patch_pack_fields`: trivial, `engine.Pack`
  is a frozen dataclass (D150).

### Level patches (AZ-009)

~~AzurKit refuses a mod file's level patches by name~~: since 4.41b a
mod file's level moves build, by the vanilla level's name or id (a rename
stays refused, by itself), pinned by test_edits'
`test_a_level_move_means_the_vanilla_generator_whether_split_across_mod_files_or_after_the_randomizer`
and the Modkit mod-file test's refusals; the tests below are struck.

- ~~`test_edit_layers.py:343`
  `test_level_patch_targets_same_slot_whether_split_across_mods_or_not`
  (D1171).~~
- ~~`test_edit_layers.py:424`
  `test_randomize_full_level_patches_mean_the_input_levels_entities`
  (D1171).~~
- ~~`test_edit_layers.py:483`
  `test_a_level_patch_float_saturates_past_float32_range_and_refuses_nan_or_inf`
  (AZ-181; D1171).~~
- ~~`test_edit_layers.py:547`
  `test_a_level_patch_name_without_a_marker_means_the_input_levels_slot`
  (AZ-183; D1171).~~
- ~~`test_edit_layers.py:584` `test_m16_missing_patch_keys_are_errors_not_keyerrors`
  (D1171).~~
- ~~`test_edit_layers.py:595` `test_l21_raw_patch_rejects_malformed_entries`
  (D1171).~~
- ~~`test_edit_layers.py:611`
  `test_l21_raw_patch_rejects_negative_and_float_offsets` (D1171).~~
- ~~`test_edit_layers.py:623` `test_l21_raw_patch_still_applies_valid_entries`
  (D1171).~~

### Shims, the XBE and the kernel

- `test_goldens.py:338`
  `test_normalized_shim_object_hash_ignores_timestamp_and_debug_records_only`:
  shims rebuild byte for byte (`shimkit --check`), no normalizer (D1171).
- `test_xbe_tools.py:779` `test_pin_failure_has_structured_attrs`: Modkit's
  pin_va helper; `anchors.toml` and its test replace it (D1171).
- `test_xbe_tools.py:792` `test_load_vanilla_xbe_cached`: Modkit's test
  helper's cache (D1171).
- `test_xbe_tools_repo_root.py:10`
  `test_find_repo_root_outside_source_checkout_raises_instead_of_returning_cwd`:
  AzurKit reads its data beside its modules (D1171).
- `test_append_xbe_section.py:206` `test_append_rejected_when_name_too_long`:
  AzurKit appends only SHIMS, a fixed name (D1171).
- `test_append_xbe_section.py:211` `test_append_rejected_on_empty_name`: as
  above (D1171).
- `test_autocompile.py:54` `test_build_stem_maps_to_feature_folder_shim`:
  prebuilt objects beside their sources, no guessing (D895).
- `test_autocompile.py:68` `test_sibling_fallback_when_not_in_build_dir`: as
  above (D1171).
- `test_autocompile.py:78` `test_no_repo_root_still_returns_sibling`: as
  above (D1171).
- `test_autocompile.py:107`
  `test_shim_feature_outside_repo_compiles_its_declared_shim_c`: no
  out-of-tree shim; objects are committed (D895).
- `test_autocompile.py:140` `test_kernel_resolver_obeys_no_autocompile`: no
  autocompile; the resolver is a committed object (D895).
- `test_autocompile.py:228` `test_stale_c_triggers_rebuild_decision`: no
  rebuild at build time (D895).
- `test_autocompile.py:238` `test_fresh_o_does_not_trigger_rebuild`: as
  above (D1171).
- `test_autocompile.py:244` `test_force_rebuild_env_rebuilds_fresh_o`: as
  above (D1171).
- `test_d1_extend.py:440` `test_every_extended_extern_has_catalogue_entry`:
  no hand header; the kernel header is written from the facts (Q85).
- `test_kernel_imports.py:99` `test_stdcall_strips_prefix_and_suffix`:
  AzurKit never demangles; each facts function and kernel export carries
  its mangled name (D1171).
- `test_kernel_imports.py:104` `test_stdcall_rejects_cdecl_shape`: as above
  (D1171).
- `test_kernel_imports.py:107` `test_stdcall_rejects_missing_underscore`: as
  above (D1171).
- `test_kernel_imports.py:110` `test_stdcall_rejects_nondigit_arg_bytes`: as
  above (D1171).
- `test_kernel_imports.py:113` `test_cdecl_strips_prefix_only`: as above
  (D1171).
- `test_kernel_imports.py:116` `test_cdecl_rejects_stdcall_shape`: as above
  (D1171).
- `test_kernel_imports.py:119` `test_cdecl_rejects_empty_name`: as above
  (D1171).
- `test_kernel_imports.py:122` `test_kernel_name_for_symbol_tries_both_shapes`:
  as above (D1171).
- `test_kernel_imports.py:130` `test_kernel_name_for_symbol_rejects_unknown`:
  as above (D1171).
- `test_kernel_imports.py:148` `test_rejects_out_of_range`: a slot comes
  from the facts, never an argument (D1171).
- `test_scaffolder.py:245` `test_planner_failure_leaves_placeholder_bytes`:
  the scaffold writes no replaced bytes; an `--xbe` it can't read exits 2
  (D1171).
- `test_scaffolder.py:388` `test_va_wins_over_string`: find-refs takes
  `--va` or `--string`, never both (D1171).
- `test_shared_library.py:73` `test_apply_places_library_and_returns_exports`:
  no shared libraries (D1184).
- `test_shared_library.py:82` `test_second_apply_is_no_op`: as above (D1184).
- `test_shared_library.py:97` `test_export_vas_lie_inside_placed_region`: as
  above (D1184).
- `test_shared_library.py:117`
  `test_apply_library_with_no_externals_is_rejected`: as above (D1184).
- `test_shared_library.py:155`
  `test_shared_library_export_in_second_rdata_section_points_at_its_own_bytes`:
  as above (D1184).
- `test_shared_library.py:185`
  `test_get_or_create_session_returns_same_session_for_same_bytearray`: as
  above (D1184).
- `test_shared_library.py:243` `test_both_consumers_resolve_to_same_helper_va`:
  as above (D1184).
- `test_shared_library.py:266`
  `test_shared_lib_not_re_placed_between_consumers`: as above (D1184).
- `test_shim_builder.py:82` `test_rejects_bad_mode`: no HandShimSpec;
  player_physics writes its hand shims through `Xbe.carve`, pinned by its
  golden cases (D1171).
- `test_shim_builder.py:90` `test_rejects_wrong_vanilla_length`: as above
  (D1171).
- `test_shim_builder.py:100` `test_defaults_hook_return_va`: as above
  (D1171).
- `test_shim_builder.py:110` `test_explicit_hook_return_va`: as above
  (D1171).
- `test_shim_builder.py:171` `test_install_lands_trampoline`: as above
  (D1171).

### XBR files

- `test_assets_manifest.py:61` `test_empty_file_rejected`: a build reads only
  the manifest-pinned vanilla filelist.txt (D1171).
- `test_orphan_xbrs.py:120` `test_contains_f7_and_e4`: no KNOWN_CUT_LEVELS
  constant (D1171).
- `test_orphan_xbrs.py:125` `test_frozen`: as above (D1171).
- `test_xbr_cli.py:172` `test_add_row_surfaces_blocker`: `xbr edit` has no
  add-row op (D1171).
- `test_xbr_cli.py:185` `test_blocker_checked_before_legal_edits_run`: as
  above; whole-or-nothing stays pinned (D1171).
- `test_xbr_keyed_structural.py:330`
  `test_keyed_table_growth_blockers_point_at_an_open_backlog_item`: no
  add-row, remove-row or grow-pool (D1171).
- `test_xbr_keyed_structural.py:352` `test_add_level_entity_raises_with_blocker`:
  as above (D1171).
- `test_xbr_keyed_structural.py:358` `test_resize_toc_entry_raises_with_blocker`:
  as above (D1171).
- `test_xbr_pointer_graph.py:87` `test_shift_before_origin_and_target_noop`:
  AzurKit never grows a file in place; it appends (D1171).
- `test_xbr_pointer_graph.py:98` `test_shift_between_origin_and_target_patches`:
  as above (D1171).
- `test_xbr_pointer_graph.py:128` `test_shift_both_moves_noop_for_selfrelative`:
  as above (D1171).
- `test_xbr_pointer_graph.py:143` `test_file_absolute_ref_rewrites_on_target_move`:
  as above (D1171).
- `test_xbr_sections.py:59` `test_filter_returns_only_requested`: no
  `sections=` filter; each table parses on demand (D1171).
- `test_xbr_sections.py:69` `test_empty_filter_returns_empty_dict`: as above
  (D1171).
- `test_xbr_sections.py:74` `test_unknown_section_silently_ignored`: as above
  (D1171).
- `test_xbr_sections.py:82` `test_mix_known_and_unknown`: as above (D1171).

### Images, setup and packaging

- `test_iso_roundtrip.py:382`
  `test_extract_refuses_an_entry_name_windows_reads_as_a_drive_stream_or_device`:
  AzurKit makes no path from an entry name (AZ-216; D1171).
- `test_iso_roundtrip.py:397`
  `test_the_xiso_command_reports_a_missing_or_refused_image_in_one_line`:
  no xiso command (AZ-245; D1171).
- `test_packaging.py:42` `test_documented_pip_extras_are_shell_quoted`: no
  extras (D1171).
- `test_setup.py:25`
  `test_bootstrap_iso_refuses_a_dump_that_fails_the_vanilla_gate_and_places_nothing`:
  AzurKit's bootstrap places no image (D953; D1171).
- `test_setup.py:35`
  `test_bootstrap_links_each_iso_into_the_user_data_folder_and_leaves_another_file_there_alone`:
  AzurKit's bootstrap makes no links (D1171).

### Saves

- `test_save_format.py:105` `test_set_updates_existing_field`: AzurKit's
  save editor edits text saves' lines and never writes SaveMeta.xbx (D1171).
- `test_save_format.py:111` `test_get_default_on_missing`: a trivial default
  argument; AzurKit's get returns None (D1171).
- `test_save_format.py:300` `test_summary_partitions_root_vs_level`: AzurKit
  lists each file by path (D1171).
- `test_save_format.py:509` `test_h10_set_appends_utf16_terminator`: AzurKit
  never writes SaveMeta.xbx (D1171).

### The randomizer

- `test_gui_randomizer_slider_wiring.py:157`
  `test_randomize_full_builds_pack_params_json_values_and_refuses_a_conflicting_flag`:
  no per-slider flags to conflict with a recipe (AZ-148; D1171).
- `test_randomizer_fill.py:577`
  `test_restack_moves_the_d185_seed_at_every_site_that_cites_it_or_at_none`:
  Modkit's lane tool `scripts/restack.py` (D1171).
- `test_randomizer_settings.py:225`
  `test_a_slider_builds_spoiler_and_placement_file_read_its_plan_on_its_logic`,
  its placement-file half: the build report holds the plan (D1171).
- `test_randomizer_writer.py:143`
  `test_a_build_that_does_not_randomize_drops_the_placement_file_an_earlier_build_left`:
  no placement file (D1171).
- `test_gui_pages.py:3266`
  `test_the_patches_page_shows_no_tags_ranges_or_notes_and_a_safe_hint_only_while_randomizing`,
  its per-slider safe-hint half: movement's slider ranges were dropped; the
  warning line says what a build leaves unverified (D1171).
- `test_gui_pages.py:506`
  `test_a_ticked_skip_group_turns_on_its_skips_up_to_the_movement_difficulty_and_a_pick_wins`,
  its "up to the movement difficulty" half: a ticked group no longer stops
  there (D1061).
- `test_randomizer_logic.py:1174`
  `test_physical_reach_takes_the_edges_out_of_logic_and_only_the_skips_that_are_on`,
  its dark_fire 3 case: a dark area always needs Fire 1 (D1061).

### Characters

- `test_player_variants.py:2274`
  `test_booblords_gait_turns_her_sash_flap_out_over_a_thigh_swinging_through_where_it_hangs`:
  it tests an authoring script D955 retired; her clips' bytes are in the
  goldens (D955).
- `test_player_variants.py:2345`
  `test_booblords_borrowed_hit_and_fall_clips_turn_her_sash_flaps_out_at_least_as_far_as_each_tick_needs`:
  as above (D955).
- `test_player_variants.py:1266`
  `test_a_drop_in_wav_replaces_a_variants_sound_by_its_role`: the drop-in
  WAV folder is deleted (D1184).
- `test_player_character.py:10572`
  `test_a_player_model_build_leaves_no_shim_session_holding_its_xbe`: the
  swap keeps no shim session (D1171).
- `test_player_character.py:10608`
  `test_player_models_json_names_its_mode_and_the_counts_its_text_ends_with`:
  no player-models verb; the list is the Characters tab's (D866/D882).
- `test_player_weapons.py:163`
  `test_the_attack_listing_shows_what_the_build_installs`, its printed-line
  half: the listing has no home; its data is ported (D866/D882).

### Tests, CI and lane tooling

- `test_goldens.py:375`
  `test_restack_flags_a_re_recorded_case_only_when_the_lane_changes_none_of_its_sources`:
  AzurKit's restack records the randomizer only (D1171).
- `test_goldens.py:407`
  `test_restack_authors_from_the_kept_result_while_every_file_the_authoring_read_is_unchanged`:
  its restack keeps no author result (D1171).
- `test_ci_workflows.py:106`
  `test_three_os_yml_never_spells_an_owner_grep_phrase_so_only_check_output_can_match`:
  Modkit's workflow (D1171).
- `test_ci_workflows.py:129`
  `test_full_tier_dispatch_checks_the_pr_before_checking_out_its_code`:
  AzurKit's vanilla tier runs only on pushes to `main` and lane branches
  (D1171).
- `test_ghidra_harness.py:496` `test_ping_and_program_info`: a live Ghidra
  smoke Modkit skipped by its allow-list; AzurKit's allow-list is empty
  (D1171).
- `test_ghidra_harness.py:504` `test_get_known_function_if_default_xbe`: as
  above (D1171).
- `test_randomize_full_golden.py:403`
  `test_a_kept_build_is_a_cold_builds_output_and_a_changed_input_misses`:
  Modkit's test build cache (D1171).
- `test_retired_names.py:165` `test_no_examples_dir`: Modkit's layout
  (D1171).
- `test_retired_names.py:179` `test_no_azurik_cli_references`: Modkit's
  console-script name; the agent-files lint guards Modkit text (D1171).
- `test_retired_names.py:250` `test_whats_new_is_short_and_plain`: no
  CHANGELOG.md; the guide holds the features (D1171).
- `test_skip_budget.py:109`
  `test_default_xbe_check_may_skip_when_live_ghidra_serves_another_program`:
  no live-Ghidra check, so no skip (D1171).
- `test_skip_budget.py:131`
  `test_ci_full_fails_a_narrowed_run_no_vanilla_run_and_an_allowlisted_skip_that_never_skipped`:
  no `--ci-full`; a receipt is fullsuite's own selection (D1171).
- `test_test_for_va.py:59` `test_requires_exactly_one_of_va_or_pack`:
  `find_matches` takes one target (D1171).
- `test_test_for_va.py:66` `test_hit_lines_are_sorted`: an internal list's
  order (D1171).
- `test_test_hermeticity.py:151`
  `test_a_result_kept_across_runs_is_served_only_while_what_it_read_is_unchanged_and_only_an_opted_in_run_keeps_it`:
  Modkit's session cache (D1171).
- `test_worker_processes.py:15`
  `test_workers_run_this_checkouts_code_whatever_package_the_cwd_holds`:
  AzurKit's engine holds no processes (D1171).
- `test_worker_processes.py:33`
  `test_a_failed_workers_items_are_redone_here_and_raise_what_a_loop_would_first`:
  as above (D1171).

## How this list was made

Step 4.32 rewrote Step 4.23's list at the session's end. It read 4.23's
four sweeps of the session's log, reports, plans and git with that list's
sources, the decisions through D1193, every step report and review written
after 19:00 on 2026-11-08 (4.13f to 4.31), the coverage and test censuses,
4.30's list of retired rows, the gate's receipts with their flake and
perf-debt rows, the private ledger, and the state of `main`, the lanes, the
L3 store and this Mac at 04:00. It dropped what was done: the port lanes
and their review fixes, stack 2's landing, the x7 rebuild, the reach bench,
the `$EV` tools' flip, the brief, the census gaps and the cleanups already
made. A sources file beside the step's report gives each item's evidence.
