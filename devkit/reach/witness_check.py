"""The witness check (Step 4.78a, check v1: what "passes xemu checks" means for D1311; v2 since Step 4.85a, the
arrival's pace pinned at the hop's end): a reach witness replayed in xemu from the game's own arrival on the engine
snapshot's event clock, and judged by zones (dev only).

``plan`` picks the rows from a level's witness file (``reach-engine witness``'s ``azurik-l3-proof/1`` edge records),
ids only, each joined with its class fields from the cache's job records and the plans' graph (plan, backend,
macro, pass, rank, kit, swim, zone-mapping flags, the derived edge's kind or ``new``; ``cls`` their tags): every
record, or with ``--edges`` the witness of each (from, to, air) row of those rows files (its pair's at the least rank
at or under the row's air), ``--minus`` what another witness file lacks, ``--negatives hold`` the candidates whose
cached hold answer leaves (their records written privately beside ``--out``), and ``--per-class N`` each class's
first N by the sha256 of the record's ``ref`` (so any seat draws the same rows).  It refuses a witness file of
another zoning than the level's derived file or of a snapshot whose ``meta_sha12`` isn't the store's.

``run`` checks the rows in one sitting (``devkit.xemu.sitting``), a level at a time: the warm boot of
``vanilla-ig-new``'s SaveGame #2, R7 to the level's arrival (:data:`ARRIVALS`, the engine's snapshots'), R2 kit 0,
every popup seen, the game's pace held to one scene tick a frame from there on (``oracle.pin_pace``, as the engine's
snapshots' first probe held it: v2; v1's arrival pinned it only at its snapshot, so the frame's render, which draws
from the game's random numbers, followed the run's tick count, and e7's arrival sat 1,888 pages from the engine's),
the player ticks run to the engine snapshot's event clock, an in-memory checkpoint and its RAM's
``control_state_sha12``.  Per row, from that checkpoint (the check):

- **the start:** ``--start recipe`` (v1's proposal) takes one L3 snapshot a level at the arrival (into the L3
  store's ``witness-check/<NAME>/``, never ``reach-live``), where and when the engine's own were taken: at the scene
  entry whose event clock is the engine snapshot's (0 ticks past; Step 4.78e: a player tick reads the clock of the
  next update and a snapshot runs one more player tick, so the run to it stops one tick short; any other arrival
  snapshot is refused), and runs the witness record's own setup in L3 from it (its
  idle wait, R6 onto the start's feet at its yaw in its cell, the 20-tick settle, R2's kit, with air the cast), then
  the string and :data:`HOLD` idle ticks, every tick whose pad holds no camera carrying the record's start camera
  (``runner.find_start``'s ``cam``); xemu replays that whole run tick for tick with L3's writes and camera.
  ``--start placed`` is R2.16e's arm: the sitting's R6 and the game's own settle, R2, an L3 snapshot there, and from
  it a kit tick, the cast, the string and the hold.
- **a pass is all of:** the start stands (at the settle's end the body stands, in state 0 or at rest on near-flat
  ice in the slide state, ``obs.settled``'s rule (AZ-737, Step 4.78e: a5.Z051's floor), within ``runner.START_XY``
  across and ``START_Z`` up or down of the start's feet, and in the from-zone where the record's own start is), alive
  throughout (HP over 0, never state 7), in the to-zone at the string's last tick, settled there :data:`HOLD` ticks on
  (``hold.stays``' rule) and no level load before then.  Zones, never metres or tick equality: the xemu-to-L3
  comparison, the end's distance from the record and the HP lost are diagnostics.
- **verdicts:** PASS; START (the start doesn't stand: a false find); FRAGILE (L3 from the game's own start misses
  too); WORLD (L3 holds and the game doesn't: its HP falls under L3's, a hit state appears, a level loads, or it leaves
  L3's path); LEFT (L3 holds, the game reaches the to-zone and leaves it); STALL (a popup the replay couldn't clear);
  ERROR (the harness: a boot, a restore, a bugcheck, a timeout; run again once from a fresh arrival, and never
  counted against the link).
- **tries:** one (a replay is deterministic); only after a WORLD miss again at each later ``--phases`` wait (15 and
  30 idle ticks before the R6), a pass recording its ``wait``.  A popup on the way is cleared in place
  (``l3_certify.replay_clearing``) and is no new try.

Each try is a coordinate-free row in the evidence folder's ``results/runs.jsonl`` (``row: check``; the last of a row
``final``): the claim's ids and class fields, the verdict, the try, its phase, the HP lost, the string's ticks, the
start's distances, each stage's seconds, the sandbox, the xemu binary's and the disc's sha12, the arrival's
``control_state_sha12`` and the engine's three key sha12s.  Each final verdict's record, its ``replay`` filled
(``equal``, ``max_err_m``, ``ticks``, ``sitting``, ``check``, ``verdict``, ``tries``, ``wait``), is appended privately
beside its witness file (``<stem>.checked.jsonl``, mode 0600).  A run resumes: a row with a final verdict but ERROR
for its start is skipped, and an evidence folder holding checks made under another check, or of a level under another
zoning, is refused (check into a new one: tally and clip never mix two checks' rows); a rows file planned for another
check is refused (plan it again).
The arrival snapshots are deleted at the end once ``devkit sim l3-hold --check`` holds none of them; with ``--corpus
STORE``, which appends every try's replay to that conformance corpus, they are taken into STORE and kept there, where
its re-run finds them.

``tally`` counts the final verdicts by start, level and class with Wilson 95 % intervals (ERROR outside them), and
with ``--truth`` (kept ``runs.jsonl`` files: R2.16e's rows by level, from, to and air, a check's own by ``ref``, start
and check, a row meeting its own check's kept verdict, else another check's, named) the rows whose verdict moved.

``clip`` (Step 4.78c, D1312: the owner reviews new links as a list, a row a link with a short xemu clip) runs each
named PASS try of a run (``--runs``: its evidence folder; ``--refs``: a ref, or 5 or more hex digits of its sha256;
``--rows``: its rows files) again in one offscreen deterministic sitting (``Sitting(headless="1",
deterministic=True)``: no window), from a fresh arrival as the check's, at its phase, and takes a picture at each
tick's update entry once the guest has flipped since the restore (``devkit.xemu.clip``: never an advance to
freshen one), made an MP4 at 30 frames a second in ``--out`` (private, mode 700) by ffmpeg (a host without it is
refused by name).  A try whose per-tick rows (each tick's body centre, state and HP: the check row's
``xemu_rows_sha12``, which ``run`` keeps since 4.78c) differ from the check's, or that doesn't pass again, is refused
by name and makes no file; its pictures go either way.  Each clip is a ``clip`` row in ``--runs``' results
(pictures, the ticks skipped stale, the share of consecutive pictures that differ, ffprobe's duration, the bytes and
the seconds); ``--corpus`` is ``run``'s, so a refused clip's ticks can be set against the check's there.  ``list``
writes the owner's rows as Markdown: a row a final check (``--clipped``: those with a clip row), its link, kit,
verdict, tries, flags, clip file and an empty tier column an intake fills.

    uv run --locked python -m devkit reach witness-check plan LEVEL --witness FILE --plan P [P ...]
        --snapshot LABEL [--store DIR] [--backend l3|kernel] [--edges ROWS.json ...] [--minus FILE]
        [--negatives hold] [--per-class N] --out ROWS.json
    nice -n 10 uv run --locked python -m devkit reach witness-check run NAME --rows ROWS.json [...] --ev DIR
        [--start recipe|placed] [--phases 0,15,30] [--corpus STORE]
    uv run --locked python -m devkit reach witness-check tally DIR [--truth KEPT.jsonl ...]
    nice -n 15 uv run --locked python -m devkit reach witness-check clip NAME --runs DIR --rows ROWS.json [...]
        --refs REF [...] --out DIR [--corpus STORE]
    uv run --locked python -m devkit reach witness-check list DIR [--clipped] [--out FILE.md]

Positions and strings stay in memory, the private rows and the reach cache; nothing printed or kept in ``--ev`` holds
one (:func:`public`), and a clip is a picture of the game, kept in ``--out`` alone.  Dev only: never in pytest but
its offline tests (stand-ins, no xemu), never a CLI verb.
"""

from __future__ import annotations

import argparse
import collections
import contextlib
import hashlib
import json
import math
import os
import struct
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

from azurkit.tools.randomizer.live import recipes
from devkit.reach.engine import cache, hold
from devkit.reach.engine.macros import KITS, SWIMMING, settled
from devkit.reach.engine.runner import SETTLE_START, START_XY, START_Z
from devkit.sim import l3, obs
from devkit.sim.l3 import L3Error, Pad
from devkit.sim.l3_search import CAST_WAIT

CHECK = "v2"   # v2 (Step 4.85a): the arrival pinned at the hop's end; a v1 rows file, --ev or final row is refused
PASS, START, FRAGILE, WORLD, LEFT, STALL, ERROR = "PASS", "START", "FRAGILE", "WORLD", "LEFT", "STALL", "ERROR"
DONE = frozenset({PASS, START, FRAGILE, WORLD, LEFT, STALL})   # a resumed run skips a row with one of these
HOLD = hold.HOLD          # idle ticks after the string the body must stay through
DEAD = 7                  # entity+0x94: the death check's state (alive: never this, HP over 0)
HIT = 0x102               # entity+0x94: the hit handler's state (13 ticks, the game reference's)
PHASES = (0, 15, 30)      # idle ticks before the R6 a try waits: the first, then one more each after a WORLD miss
SAVE_TAG, SAVE = "vanilla-ig-new", 2   # the D98 drive's new-game character, as the engine's snapshots were taken
PRESSES = 20              # A presses on the way to the snapshot's clock (a dialog) before the arrival fails
TICK = 1 / 30             # a player tick on the event clock (vanilla's 30 a second)
FOLDER = "witness-check"  # the L3 store's folder of a run's arrival snapshots (<FOLDER>/<NAME>/)
PRIVATE = frozenset({"pos", "feet", "land", "settled", "first", "took", "cam", "segments", "obs", "writes",
                     "centre", "quat"})   # keys that hold a position, a camera or a string: never in a public row
CLASS = ("from", "to", "rank", "kit", "id", "plan", "backend", "by", "macro", "pass", "swim", "flags", "derived",
         "cls", "negative", "edges", "string_sha12", "ticks")   # a row's ids a try's row carries (and its record_wait)
# The engine's per-level snapshots' arrivals (R7: the level's path, the playerLocation; the L3 store's
# reach-live/README.txt): the check arrives where its level's snapshot was taken.
ARRIVALS = {
    "w1": ("levels/water/w1", "W3_W1d"), "w2": ("levels/water/w2", "W1_W2"), "w3": ("levels/water/w3", "W1_W3d"),
    "w4": ("levels/water/w4", "W1_W4"), "a1": ("levels/air/a1", "E6_A1"), "a3": ("levels/air/a3", "W1_A3"),
    "a5": ("levels/air/a5", "A3_A5"), "a6": ("levels/air/a6", "A1_A6"), "airship": ("levels/air/airship", "startspot"),
    "d1": ("levels/death/d1", "D2_D1"), "d2": ("levels/death/d2", "D1_D2"), "e2": ("levels/earth/e2", "Town_E2"),
    "e5": ("levels/earth/e5", "E2a_E5a"), "e6": ("levels/earth/e6", "A1_E6"), "e7": ("levels/earth/e7", "E2_E7"),
    "f1": ("levels/fire/f1", "Town_F1"), "f2": ("levels/fire/f2", "F4_F2"), "f3": ("levels/fire/f3", "F1_F3"),
    "f4": ("levels/fire/f4", "F2_F4b"), "f6": ("levels/fire/f6", "F1_F6"), "life": ("levels/life", "Town_L1"),
    "town": ("levels/town", "W1_Town")}


# -- the judgement (pure) ---------------------------------------------------------------------------------------------

def _feet(pos) -> tuple[float, float, float]:
    return pos[0], pos[1], pos[2] - 1.0


def _fields(r) -> tuple:
    """A row's body centre, state and HP: an L3 ``Row``, a replay's dict or a snapshot's metadata."""
    return (r.pos, r.state, r.hp) if hasattr(r, "pos") else (r["pos"], r["state"], r["hp"])


def _settled(r) -> bool:
    """Whether a row's body is settled by ``hold.stays``' rule (``obs.settled``: standing, swimming or at rest on
    near-flat ice, AZ-737): an L3 ``Row`` as it is, a replay's dict by its state and observation."""
    return settled(r if hasattr(r, "state") else SimpleNamespace(state=r["state"], obs=r.get("obs")))


def stands(row, feet, zone_at, frm: str | None) -> dict:
    """Whether the start stands at ``row`` (the settle's end; None: the run never got there): standing (state 0,
    or at rest on near-flat ice in the slide state: :func:`_settled`, which reads the row's observation; swimming
    is no stand) within ``START_XY`` across and ``START_Z`` up or down of the start's ``feet`` and, with ``frm``, in
    that zone.  On a flat slippery floor a still body cycles 0, 3, 3 or stays in state 3 (AZ-737): a5.Z051's start
    read 3 after the game's settle where the engine's L3 had read 0 (4.78b's 5 false STARTs)."""
    if row is None:
        return {"stands": None}
    pos, state, _ = _fields(row)
    g = _feet(pos)
    xy, dz = math.hypot(g[0] - feet[0], g[1] - feet[1]), abs(g[2] - feet[2])
    inside = None if frm is None else zone_at(g, state == SWIMMING, False) == frm
    return {"stands": state != SWIMMING and _settled(row) and xy <= START_XY and dz <= START_Z
            and inside is not False,
            "start_xy_m": round(xy, 3), "start_z_m": round(dz, 3), "start_state": state, "start_in_from": inside}


def judge(rows, end: int, to: str, zone_at, land=None, held_land=None) -> dict:
    """A run's outcome (``rows``: its string ends at row ``end``, its hold :data:`HOLD` rows on): alive throughout,
    in ``to`` at the string's end, settled there at the hold's end; with ``land`` (``held_land``) the end's (the
    hold's) distance from the record's."""
    n = end + HOLD
    sts = [_fields(r) for r in rows[:n]]
    out = {"ticks": len(rows), "alive": all(hp > 0 and st != DEAD for _, st, hp in sts),
           "hp_min": min((hp for *_, hp in sts), default=None), "short": len(rows) < n, "in_to_end": False,
           "held": False}
    if 0 < end <= len(rows):
        pe, se, _ = sts[end - 1]
        out |= {"in_to_end": zone_at(_feet(pe), se == SWIMMING, False) == to, "state_end": se}
        if land is not None:
            out["end_vs_record_m"] = round(math.dist(_feet(pe), land), 3)
    if not out["short"]:
        ph, sh, _ = sts[n - 1]
        out |= {"held": _settled(rows[n - 1]) and zone_at(_feet(ph), sh == SWIMMING, False) == to, "state_held": sh}
        if held_land is not None:
            out["held_vs_record_m"] = round(math.dist(_feet(ph), held_land), 3)
    out["pass"] = out["alive"] and out["in_to_end"] and out["held"]
    return out


def verdict(start: dict, game: dict, sim: dict, stop: str | None, hit: bool) -> str:
    """The try's verdict (the module docstring) from the start's stand, the game's and L3's :func:`judge`, how the
    replay ended and whether a hit state appeared in the game where L3 had none."""
    if stop == "stall":
        return STALL
    if start["stands"] is False:
        return START
    if game["pass"]:
        return PASS
    if not sim["pass"]:
        return FRAGILE
    if stop == "load" or hit or (game["hp_min"] is not None and sim["hp_min"] is not None
                                  and game["hp_min"] < sim["hp_min"]):
        return WORLD
    return LEFT if game["in_to_end"] and not game["held"] else WORLD


def public(row: dict) -> dict:
    """``row``, refused (ValueError) where a key at any depth may hold a position or a string (:data:`PRIVATE`)."""
    def walk(v, where: str) -> None:
        if isinstance(v, dict):
            for k, x in v.items():
                if k in PRIVATE:
                    raise ValueError(f"a public row holds {where}{k}")
                walk(x, f"{where}{k}.")
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x, where)
    walk(row, "")
    return row


def order(ref: str) -> str:
    """A record's place in a class's sample: the sha256 of its ``ref``."""
    return hashlib.sha256(ref.encode()).hexdigest()


def rows_sha12(got) -> str:
    """The sha256[:12] of a replay's rows, each tick's body centre, state and HP: two replays' are equal where every
    tick is (0.0 m, the same states and HP), a coordinate-free key a clip is held to (Step 4.78c)."""
    h = hashlib.sha256()
    for r in got:
        pos, state, hp = _fields(r)
        h.update(json.dumps([[float(x) for x in pos], state, hp]).encode() + b"\n")
    return h.hexdigest()[:12]


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    """The Wilson interval of ``k`` passes in ``n`` (95 % by default); None for none."""
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def read_jsonl(path) -> list[dict]:
    return [json.loads(ln) for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]


# -- plan -------------------------------------------------------------------------------------------------------------

def setup_of(w: dict) -> dict:
    """A witness record's R6 step (its job, start, yaw, cell, place sha12) and its idle wait."""
    out = {"wait": 0}
    for step in w["start"]["setup"]:
        if step[0] == "idle":
            out["wait"] = int(step[1])
        elif step[0] == "R6":
            out |= step[1]
    return out


def refuse(ws, level: str, zoning: str, meta_sha12: str, name: str) -> None:
    """Refuse (SystemExit) a witness file holding a record of another level, of another zoning than the level's
    derived file or of a snapshot whose metadata hash isn't the store's."""
    for w in ws:
        c, m = w["claim"], w["start"]["snapshot"].get("meta_sha12")
        if c.get("level") != level:
            raise SystemExit(f"{name}: a record of {c.get('level')}, not {level}")
        if c.get("zoning") != zoning:
            raise SystemExit(f"{name}: a record of another zoning ({str(c.get('zoning'))[:12]}) than {level}'s derived "
                             f"file ({zoning[:12]}): witness it again")
        if m != meta_sha12:
            raise SystemExit(f"{name}: a record of snapshot {m}, not the store's ({meta_sha12})")


def pick_edges(ws, level: str, files) -> tuple[dict, list]:
    """The witness of each (from, to, air) row of ``files`` (rows files, ``{"rows": [...]}``, of ``level``): its
    pair's at the least rank at or under the row's air, by ``ref`` with the rows it answers; and the rows none
    answers."""
    by_pair = collections.defaultdict(list)
    for w in ws:
        by_pair[(w["claim"]["from"], w["claim"]["to"])].append(w)
    picked, missing = {}, []
    for f in files:
        doc = json.loads(Path(f).read_text(encoding="utf-8"))
        for x in doc["rows"] if isinstance(doc, dict) else doc:
            if x.get("level", level) != level:
                continue
            e = {"src": Path(f).name, "i": x.get("i"), "air": x["air"]}
            got = [w for w in by_pair[(x["from"], x["to"])] if w["claim"]["min_air"] <= x["air"]]
            if not got:
                missing.append(e | {"from": x["from"], "to": x["to"]})
                continue
            w = min(got, key=lambda w: w["claim"]["min_air"])
            picked.setdefault(w["ref"], (w, []))[1].append(e)
    return picked, missing


def tags(row: dict) -> list[str]:
    """A row's classes: its plan, backend, stage (its job id's first letter), kit, derived kind or ``new``, swim,
    flags and negative kind."""
    from devkit.reach.reach_engine import STAGES
    out = [f"plan:{row['plan']}", f"backend:{row['backend']}", f"stage:{STAGES.get(row['id'][:1], row['id'][:1])}",
           f"kit:{row['kit']}", "new" if row["derived"] == "new" else f"derived:{row['derived']}"]
    out += ["swim"] * bool(row["swim"]) + [f"flag:{f}" for f in row["flags"] or ()]
    return out + ([f"negative:{row['negative']}"] if row.get("negative") else [])


def per_class(rows: list[dict], n: int) -> list[dict]:
    """Each class's (:func:`tags`) first ``n`` rows by :func:`order`, together, in that order."""
    keep = set()
    for t in sorted({t for r in rows for t in r["cls"]}):
        keep |= {r["ref"] for r in sorted((r for r in rows if t in r["cls"]), key=lambda r: order(r["ref"]))[:n]}
    return [r for r in rows if r["ref"] in keep]


def joined(level: str, w: dict, rec: dict, job: dict, plan: str, g, kinds: dict, negative: str | None) -> dict:
    """Witness record ``w``'s row: its ids and class fields, from its job record ``rec``, ``job``, its ``plan``, graph
    ``g``'s candidates at its pair (its flags: its tries and the cap's spill, which the hold may keep too, AZ-848; at
    any rank, as the hold files a FastL3 confirm under FastL3's rank, which may be below its candidate's, AZ-853)
    and the derived edges' ``kinds``."""
    su, c = setup_of(w), w["claim"]
    pair = (c["from"], c["to"])
    cands = [x for d in (g.cands, g.spill) for ws in d.get(pair, {}).values() for x in ws]
    k = next((k for k, o in enumerate(rec["outcomes"]) if o["string_sha12"] == w["string"]["sha12"]
              and o["start"] == su["start"]), None)
    if k is None:
        raise SystemExit(f"{w['ref']}: job {rec['key']} holds no outcome of its string: another cache's witness")
    o = rec["outcomes"][k]
    cand = next((x for x in cands if x["job"] == rec["key"] and x["outcome"] == k), None)
    row = {"ref": w["ref"], "level": level, "from": c["from"], "to": c["to"], "rank": c["min_air"], "kit": o["kit"],
           "job": rec["key"], "id": rec["id"], "outcome": k, "start_id": su["start"], "wait": su["wait"],
           "place_sha12": su.get("place_sha12"), "string_sha12": w["string"]["sha12"], "ticks": w["string"]["ticks"],
           "plan": plan, "backend": job.get("backend", "l3"), "by": o.get("by", "l3"), "macro": o["macro"],
           "pass": o.get("pass"), "swim": o.get("land_state") == SWIMMING, "flags": cand["flags"] if cand else None,
           "derived": kinds.get((c["from"], c["to"]), "new"), "negative": negative}
    return row | {"cls": tags(row)}


def _private_jsonl(path: Path, recs) -> Path:
    """``recs`` as JSON lines in a new file, mode 0600 (``l3.private_out``'s rule: never over a file there)."""
    path, n = Path(path), 1
    while True:
        p = path if n == 1 else path.with_name(f"{path.stem}.{n}{path.suffix}")
        try:
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            n += 1
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in recs)
        return p


def plan(a) -> dict:
    """The rows file (the module docstring), written privately; its counts."""
    from azurkit.tools.randomizer.planner.proofs import zoning as zoning_of
    from devkit.rando.draft.author import read_derived
    from devkit.reach import reach_engine as RE
    from devkit.reach.engine import verdict as V
    from devkit.reach.engine.graph import Graph
    snap, wpath = RE._snap(a.snapshot, a.store), Path(a.witness)
    derived = read_derived(a.level)
    zoning = zoning_of(derived)
    ws = read_jsonl(wpath)
    refuse(ws, a.level, zoning, snap["meta_sha12"], wpath.name)
    base, jobs, plan_of = cache.folder(a.level), {}, {}
    for name in a.plan:
        for j in RE._plan(a.level, name, snap, a.backend)["jobs"]:
            if j["key"] not in jobs:
                jobs[j["key"]], plan_of[j["key"]] = j, name
    recs = {k: r for k in jobs if (r := cache.get(base, k)) is not None}
    if lost := sum(setup_of(w)["job"] not in recs for w in ws):
        raise SystemExit(f"{lost} of {len(ws)} witness records name a job these plans (keyed --backend {a.backend}) "
                         "or the cache don't hold: name the witness run's plans, snapshot and backend")
    g = Graph(RE._nodes(a.level), jobs, list(recs.values()))
    negative, src = None, wpath
    if a.negatives:
        negative, got = a.negatives, {}
        for pair, ranks in sorted(g.cands.items()):
            for _, cands in sorted(ranks.items()):
                for w in cands:
                    ans = hold.answer(base, recs[w["job"]], w["outcome"])
                    if ans is not None and not hold.stays(ans, pair[1], g.nodes.zone_at):
                        rec = V.witness(a.level, w, recs[w["job"]], jobs[w["job"]]["heading"], snap, zoning, pair)
                        got.setdefault(rec["ref"], rec)
        ws = list(got.values())
        src = _private_jsonl(Path(a.out).with_suffix(".negatives.jsonl"), ws)
    if a.minus:
        drop = {w["ref"] for w in read_jsonl(a.minus)}
        ws = [w for w in ws if w["ref"] not in drop]
    edges, missing = {}, []
    if a.edges:
        picked, missing = pick_edges(ws, a.level, a.edges)
        ws, edges = [w for w, _ in picked.values()], {ref: e for ref, (_, e) in picked.items()}
    kinds = {}
    for e in derived.get("edges", ()):
        kinds.setdefault((e["from"], e["to"]), f"{e['kind']}:{e.get('confidence')}")
    rows = []
    for w in ws:
        job = setup_of(w)["job"]
        r = joined(a.level, w, recs[job], jobs[job], plan_of[job], g, kinds, negative)
        rows.append(r | ({"edges": edges[w["ref"]]} if w["ref"] in edges else {}))
    rows.sort(key=lambda r: order(r["ref"]))
    if a.per_class:
        rows = per_class(rows, a.per_class)
    doc = {"level": a.level, "check": CHECK, "witness": str(src.resolve()), "zoning": zoning,
           "snapshot": {k: snap[k] for k in ("label", "meta_sha12", "store")}, "plans": a.plan, "backend": a.backend,
           "records": len(ws), "missing": missing, "rows": rows}
    p = l3.private_out(a.out, doc, indent=1)
    return {"level": a.level, "rows": len(rows), "records": len(ws), "edges_missing": len(missing),
            "unflagged": sum(r["flags"] is None for r in rows),
            "by_class": dict(sorted(collections.Counter(t for r in rows for t in r["cls"]).items())), "out": p.name}


# -- run --------------------------------------------------------------------------------------------------------------

def recipe(sim, st: dict, yaw: float, kit: dict, cast: list, string: list, idle: int) -> tuple:
    """The witness record's setup and string as L3 runs them from an arrival snapshot (the module docstring's recipe
    start): its pads, rows, the settle's last row's index, the rows through the string's end and the fault site
    that stopped L3 early (None)."""
    cam = st.get("cam")

    def carry(p: Pad) -> Pad:
        return p if cam is None or p.cam is not None or p.yaw is not None else p._replace(yaw=cam)
    steps = ([(Pad(), None)] * idle + [(Pad(), "R6")] + [(Pad(), None)] * SETTLE_START + [(Pad(), "R2")]
             + [(p, None) for p in cast + string] + [(Pad(), None)] * HOLD)
    pads, rows = [carry(p) for p, _ in steps], []
    sim.reset()
    try:
        for p, (_, what) in zip(pads, steps):
            writes = (recipes.place(sim.u32, st["feet"], yaw, cell=st["cell"]) if what == "R6"
                      else sim.kit_writes(kit) if what == "R2" else ())
            rows.append(sim.step(p, writes=writes))
            if what == "R6" and sim.u32(writes[-1][0]):
                raise L3Error("the place request wasn't consumed", "place not consumed")
    except L3Error as exc:
        return pads, rows, idle + SETTLE_START, len(steps) - HOLD, l3.fault_site(exc)
    return pads, rows, idle + SETTLE_START, len(steps) - HOLD, None


def _steps(sim, pads) -> tuple[list, str | None]:
    """``pads`` run on ``sim``: its rows, and the fault site that stopped it early (None)."""
    rows = []
    try:
        for p in pads:
            rows.append(sim.step(p))
    except L3Error as exc:
        return rows, l3.fault_site(exc)
    return rows, None


def compare(rows, got) -> dict:
    """xemu's rows against L3's (``oracle.l3_compare``'s counts: no positions)."""
    if not rows or not got:
        return {"ticks": len(got), "l3_ticks": len(rows), "max_err_m": None, "first_err_tick": None,
                "states_differ": None, "hp_differ": None}
    from devkit.xemu import oracle as xo
    c = xo.l3_compare(rows, got)
    return {k: c[k] for k in ("ticks", "l3_ticks", "max_err_m", "first_err_tick", "states_differ", "hp_differ")}


def engine_keys() -> dict:
    """The engine's three key sha12s: the L3 core's, an aimed job's core's and the native kernel's."""
    from devkit.reach.native import backend
    return {"core_sha12": cache.core_sha12(),
            "core_aim_sha12": cache.core_sha12(files=cache.CORE_FILES + cache.AIM_FILES),
            "kernel_sha12": backend.kernel_sha12()}


class Game:
    """The check's hands on a sitting (``devkit.xemu.sitting.Sitting``); the table test's stand-in has the same."""

    def __init__(self, s) -> None:
        self.s = s

    def boot(self) -> dict:
        return self.s.boot(tag=SAVE_TAG, save=SAVE)

    def hop(self, level: str) -> dict:
        """R7 to the level's arrival; refused (SystemExit) where the game isn't in that level after it."""
        path, spot = ARRIVALS[level]
        got = self.s.hop(path, spot)
        if got.get("level") != path:
            raise SystemExit(f"{level}: the hop to {path} left the game in {got.get('level')}")
        return got

    def kit(self, levels: dict) -> dict:
        return self.s.kit(**levels)

    def quiet(self) -> None:
        self.s.quiet()

    def pin(self) -> bool:
        """The game's pace held to one scene tick a frame (``oracle.pin_pace``) at the hop's end, as the engine's
        snapshots' first probe held it (Step 4.84d: unpinned, the render's random draws follow the tick count; check
        v2, Step 4.85a)."""
        from devkit.xemu import oracle as xo
        return xo.pin_pace(self.s.sb.g)

    def clock(self) -> float | None:
        """Run to the next player tick: the player's event clock there, None for no tick."""
        ent = self.s.tick()
        return None if ent is None else struct.unpack("<d", self.s.sb.read(ent + 0x18, 8))[0]

    def press_a(self) -> None:
        self.s.sb.press("a", seconds=0.3)

    def idle(self, n: int) -> None:
        for _ in range(n):
            if self.s.tick() is None:
                raise SystemExit("no player tick in the idle wait before the R6")

    def place(self, feet, yaw: float, cell: int) -> dict:
        return self.s.place(feet, math.degrees(yaw), cell=cell, settle=SETTLE_START)

    def checkpoint(self, name: str) -> None:
        self.s.sb.checkpoint_save(name)

    def restore(self, name: str) -> None:
        self.s.sb.checkpoint_restore(name)

    def ram_sha12(self) -> str:
        return self.s.sb.ram_sha256()[:12]

    def snapshot(self, label: str, store: Path, scene: bool = False) -> Path:
        return Path(self.s.sb.snapshot(label, store=store, scene=scene)["path"])

    def replay(self, pads, rows, meta, on_tick=None) -> tuple[list, dict]:
        from devkit.reach import l3_certify
        from devkit.xemu import oracle as xo
        return l3_certify.replay_clearing(self.s.sb, xo, pads, rows, meta, on_tick=on_tick)

    def xbe(self) -> bytes:
        return self.s.sb._xbe("dvd.iso")

    def ids(self) -> dict:
        st = self.s.sb.st
        return {"xemu_sha12": st.get("xemu_sha12"), "disc_sha12": (st.get("disc_sha12") or {}).get("dvd.iso")}

    def corpus(self, meta: dict, pads, rows, got, store) -> None:
        from devkit.sim import corpus
        corpus.record(meta, False, pads, rows, got, store=store, disc=self.s.sb.disc_source())

    def result(self, row: dict) -> dict:
        return self.s.result(row)

    def note(self, text: str) -> None:
        self.s.notes.append(text)

    def maybe_yield(self) -> bool:
        return self.s.maybe_yield()


class Sources:
    """What the check reads offline: the cache's job records and hold answers, a level's zones, the snapshots and
    L3; the table test's stand-in has the same."""

    def __init__(self) -> None:
        self._zones: dict = {}

    def check(self, doc: dict) -> None:
        """Refuse (SystemExit) a rows file whose snapshot's metadata or level's zoning isn't today's."""
        from azurkit.tools.randomizer.planner.proofs import zoning
        from devkit.rando.draft.author import read_derived
        from devkit.reach import reach_engine as RE
        snap = RE._snap(doc["snapshot"]["label"], doc["snapshot"]["store"])
        if snap["meta_sha12"] != doc["snapshot"]["meta_sha12"]:
            raise SystemExit(f"{doc['level']}: the rows name snapshot {doc['snapshot']['meta_sha12']}, the store holds "
                             f"{snap['meta_sha12']}")
        if zoning(read_derived(doc["level"])) != doc["zoning"]:
            raise SystemExit(f"{doc['level']}: the rows were planned under another zoning: plan them again")

    def record(self, level: str, job: str) -> dict:
        if (rec := cache.get(cache.folder(level), job)) is None:
            raise SystemExit(f"{level}: the cache holds no record of job {job}")
        return rec

    def hold(self, level: str, rec: dict, k: int) -> dict | None:
        return hold.answer(cache.folder(level), rec, k)

    def zone_at(self, level: str):
        """The level's ``zone_at``: the engine's pickled zones for today's zoning, else its nodes (built, not kept)."""
        if level not in self._zones:
            import pickle
            from azurkit.tools.randomizer.planner.proofs import zoning
            from devkit.rando.draft.author import read_derived
            p = cache.folder(level) / f"zones-{zoning(read_derived(level))[:12]}.pkl"
            if p.exists():
                with p.open("rb") as f:
                    self._zones[level] = pickle.load(f).zone_at
            else:
                from devkit.reach import reach_engine as RE
                self._zones[level] = RE._nodes(level).zone_at
        return self._zones[level]

    def engine_meta(self, snap: dict) -> dict:
        return l3.read_meta(l3.snapshot_path(snap["label"], snap["store"]))

    def snapshot(self, path: Path):
        return l3.read_snapshot(path)

    def sim(self, sn, xbe: bytes):
        return l3.L3(sn, xbe)

    def start_obs(self, sim) -> obs.Obs:
        """The player's observation as ``sim``'s snapshot holds it (before any step): the placed start's."""
        return obs.read(sim.read, sim.entity, deep=False)

    def held(self, folder: Path) -> bool:
        """Whether ``devkit sim l3-hold --check`` holds a snapshot at or under ``folder``."""
        from devkit.sim import l3_hold
        return l3_hold.main(["--store", str(l3.store()), "--check", str(folder)]) != 0


class Check:
    """One run's checks (``run``; the module docstring): ``game`` a :class:`Game`, ``src`` a :class:`Sources`,
    ``ev`` the evidence folder (its ``results/runs.jsonl``), ``folder`` the arrival snapshots' folder."""
    ARRIVE = "arrive"   # an arrival's results row (a clip's are its own, so tally counts a check's alone)
    on_tick = None      # a callable at each replayed tick's update entry (a clip's pictures)

    def __init__(self, game, src, *, ev, name: str, folder, start: str = "recipe", phases=PHASES, keys=None,
                 corpus=None) -> None:
        # a corpus's rows re-run from their snapshots in its own store (corpus.rerun), so they are taken there
        self.game, self.src, self.ev, self.name = game, src, Path(ev), name
        self.folder = Path(corpus) if corpus else Path(folder)
        self.start, self.phases, self.keys, self.corpus = start, tuple(phases), keys or {}, corpus
        self.arrived: dict[str, dict] = {}
        self.snaps: list[Path] = []
        self.records: dict[Path, dict] = {}
        self.ids: dict | None = None
        self.xbe: bytes | None = None
        self.n = 0
        self.verdicts: collections.Counter = collections.Counter()

    def done(self, zoning: dict) -> set:
        """(check, start, level, ref) of each row the evidence folder holds a final verdict for, ERROR aside; refused
        (SystemExit) where a check there was made under another check than :data:`CHECK` (Step 4.85a's review: its
        final rows would merge with this check's in tally's counts and clip's picks), or where a level's checks there
        carry another zoning than ``zoning``'s (by level), so a resumed run never skips, nor tally counts, a row
        checked in zones the derive has since moved."""
        p = self.ev / "results" / "runs.jsonl"
        rows = [r for r in (read_jsonl(p) if p.exists() else ()) if r.get("row") == "check"]
        for r in rows:
            if r.get("check") != CHECK:
                raise SystemExit(f"{r['level']}: {self.ev.name} holds checks of check {r.get('check')}, not {CHECK}: "
                                 "check into a new --ev")
            if (z := zoning.get(r["level"])) is not None and r.get("zoning", z) != z:
                raise SystemExit(f"{r['level']}: {self.ev.name} holds checks under another zoning "
                                 f"({r['zoning'][:12]}, today's {z[:12]}): check into a new --ev")
        return {(r.get("check"), r["start"], r["level"], r["ref"]) for r in rows
                if r.get("final") and r.get("verdict") in DONE}

    def run(self, docs) -> collections.Counter:
        """Every row of ``docs`` (rows files) not done, a level at a time; the final verdicts' counts."""
        by_level = {}
        for d in docs:
            by_level.setdefault(d["level"], []).append(d)
        done = self.done({level: ds[0]["zoning"] for level, ds in by_level.items()})
        for level, ds in by_level.items():
            todo = [(d, r) for d in ds for r in d["rows"] if (CHECK, self.start, level, r["ref"]) not in done]
            if not todo:
                continue
            zone_at = self.src.zone_at(level)
            self.arrive(level, ds[0]["snapshot"], again=True)
            for d, r in todo:
                self.row(level, d, r, zone_at)
                if self.game.maybe_yield():           # a new sandbox: its checkpoints are gone
                    self.arrive(level, d["snapshot"])
        return self.verdicts

    def _label(self, level: str, what: str) -> str:
        self.n += 1
        return f"{self.name}-{level}-{what}-{self.n}"

    def arrive(self, level: str, snap: dict, again: bool = False) -> None:
        """The level's arrival (the module docstring), its checkpoint and its row; with ``again``, a harness error
        on the way is met with one more arrival."""
        if again:
            from devkit.xemu.sitting import Hold, Teardown
            try:
                return self.arrive(level, snap)
            except (KeyboardInterrupt, Teardown, Hold):
                raise
            except (Exception, SystemExit) as exc:
                self.game.note(f"{level}: the arrival failed once ({type(exc).__name__}: {str(exc)[:160]}); again")
        g, t0 = self.game, time.monotonic()
        boot = g.boot()
        self.xbe = self.xbe if self.xbe is not None else g.xbe()
        self.ids = self.ids or g.ids()
        hop = g.hop(level)
        kit = g.kit({})
        g.quiet()
        g.pin()
        want, waited, presses = self.src.engine_meta(snap)["clock"], 0, 0
        # The engine's snapshots are scene-entry snapshots on their clock, each taken (``Sandbox.snapshot(scene=
        # True)``) from before the player tick that reads it: the game advances the entity's event clock (+0x18)
        # in its update before the state machine, so a player tick reads the next update's clock, and a snapshot
        # runs one more player tick before its entry.  The recipe's arrival stops one tick short and takes one so.
        stop = want - (TICK if self.start == "recipe" else 0.0)
        while (clock := g.clock()) is None or clock < stop - 1e-6:
            if clock is None:
                presses += 1
                if presses > PRESSES:
                    raise SystemExit(f"{level}: no player tick on the way to the snapshot's clock")
                g.press_a()
            else:
                waited += 1
        g.quiet()
        arr: dict = {}
        if self.start == "recipe":
            path = g.snapshot(self._label(level, "arrive"), self.folder, scene=True)
            self.snaps.append(path)
            sn = self.src.snapshot(path)
            past = round((sn.meta["clock"] - want) / TICK, 2)
            if past or sn.meta.get("at") != "scene":
                raise SystemExit(f"{level}: the arrival snapshot is at the {sn.meta.get('at')} entry {past} ticks past "
                                 "the engine snapshot's clock, not at the scene entry on it")
            arr |= {"meta": sn.meta, "sim": self.src.sim(sn, self.xbe), "snapshot_ticks_past": past,
                    "snapshot_at": sn.meta["at"]}
        g.checkpoint(f"arrive-{level}")
        arr["ctrl"] = g.ram_sha12()
        self.arrived[level] = arr
        g.result(public({"row": self.ARRIVE, "check": CHECK, "level": level, "start": self.start,
                         "boot_s": (boot or {}).get("s"), "hop_ok": hop.get("ok"), "hop_s": hop.get("s"),
                         "kit_read_back": kit, "clock": {"want": round(want, 4), "got": round(clock, 4),
                                                         "ticks_past": round((clock - want) * 30, 2),
                                                         "ticks_run": waited, "a_presses": presses},
                         "snapshot_ticks_past": arr.get("snapshot_ticks_past"), "snapshot_at": arr.get("snapshot_at"),
                         "control_state_sha12": arr["ctrl"],
                         "s": round(time.monotonic() - t0, 1)}))

    def row(self, level: str, doc: dict, r: dict, zone_at) -> None:
        """Row ``r``'s tries (the module docstring), each a results row; the final one's record kept privately."""
        rec = self.src.record(level, r["job"])
        o = rec["outcomes"][r["outcome"]]
        st = rec["starts"][o["start"]]
        base = {"row": "check", "check": CHECK, "start": self.start, "level": level, "zoning": doc["zoning"],
                "ref": r["ref"], **{k: r.get(k) for k in CLASS}, "record_wait": r.get("wait"), **(self.ids or {}),
                **self.keys}
        for n, phase in enumerate(self.phases, 1):
            got = self.attempt(level, doc, r, rec, o, st, phase, zone_at)
            final = got["verdict"] != WORLD or n == len(self.phases)
            row = base | {"try": n, "phase": phase, "control_state_sha12": self.arrived[level]["ctrl"],
                          **got["public"], "verdict": got["verdict"]}
            if final:
                row |= {"final": True, "tries": n, "wait": phase if got["verdict"] == PASS else None}
            self.game.result(public(row))
            if final:
                self.verdicts[got["verdict"]] += 1
                self.keep(doc, r, got, n, phase)
                return

    def attempt(self, level: str, doc: dict, r: dict, rec: dict, o: dict, st: dict, phase: int, zone_at) -> dict:
        """One try (:meth:`once`); a harness error runs it again once from a fresh arrival, and a second is ERROR."""
        from devkit.xemu.sitting import Hold, Teardown
        err = None
        for k in (0, 1):
            try:
                got = self.once(level, r, rec, o, st, phase, zone_at)
                got["public"] |= {"reruns": k} | ({"error_first": err} if err else {})
                return got
            except (KeyboardInterrupt, Teardown, Hold):
                raise
            except (Exception, SystemExit) as exc:   # a harness error (a boot, a restore, a bugcheck, a timeout)
                err = f"{type(exc).__name__}: {exc}"[:300]
                trace = traceback.format_exc()[-400:]
                if k == 0:
                    self.arrive(level, doc["snapshot"])
        return {"verdict": ERROR, "public": {"error": err, "trace": trace, "reruns": 1}}

    def once(self, level: str, r: dict, rec: dict, o: dict, st: dict, phase: int, zone_at) -> dict:
        """One try from the level's checkpoint: the start, L3's run, xemu's replay of it, the judgement."""
        g, t0 = self.game, time.monotonic()
        kit, idle, yaw = KITS[o["kit"]], int(r.get("wait") or 0) + phase, st.get("yaw", rec["heading"])
        cast = [Pad(buttons=frozenset({"lt", "y"}))] + [Pad()] * CAST_WAIT if kit.get("air") else []
        string = l3.pads(o["segments"])
        g.restore(f"arrive-{level}")
        t1, placed, start_at = time.monotonic(), None, None
        if self.start == "recipe":
            meta = self.arrived[level]["meta"]
            pads, rows, settle, end, fault = recipe(self.arrived[level]["sim"], st, yaw, kit, cast, string, idle)
        else:
            g.idle(idle)
            p = g.place(st["feet"], yaw, st["cell"])
            placed = {"stood": p.get("settled"), "off_m": p.get("off_m")}
            g.kit(kit)
            path = g.snapshot(self._label(level, "placed"), self.folder)
            try:
                sn = self.src.snapshot(path)
                sim = self.src.sim(sn, self.xbe)
                meta, pads = sn.meta, [Pad()] + cast + string + [Pad()] * HOLD
                start_at = meta | {"obs": self.src.start_obs(sim)}   # its normal and velocity: at rest on ice?
                rows, fault = _steps(sim, pads)
                settle, end = None, 1 + len(cast) + len(string)
            finally:
                path.unlink(missing_ok=True)
        t2 = time.monotonic()
        tick = {} if self.on_tick is None else {"on_tick": self.on_tick}
        got, stops = g.replay(pads[:len(rows)], rows, meta, **tick) if rows else ([], {})
        if stops.get("at") == "lost":
            raise SystemExit(f"the replay lost a tick clearing a popup (at tick {stops.get('k')})")
        t3 = time.monotonic()
        if self.corpus and rows:
            g.corpus(meta, pads[:len(rows)], rows, got, self.corpus)
        frm = r["from"] if zone_at(tuple(st["settled"]), False, False) == r["from"] else None
        at = start_at if settle is None else got[settle] if len(got) > settle else None
        start = stands(at, st["feet"], zone_at, frm)
        ans = self.src.hold(level, rec, r["outcome"])
        held_land = ans.get("land") if ans else None
        x = judge(got, end, r["to"], zone_at, o.get("land"), held_land)
        lj = judge(rows, end, r["to"], zone_at, o.get("land"), held_land)
        hit = any(a["state"] == HIT and b.state != HIT for a, b in zip(got, rows))
        v = verdict(start, x, lj, stops.get("at"), hit)
        cmp = compare(rows, got)
        hp0 = _fields(at)[2] if at is not None else None
        out = {"string_ticks": len(string), "idle": idle, "stop": stops.get("at"), "popups": stops.get("popups", 0),
               **start, "hp_lost": None if hp0 is None or x["hp_min"] is None
               else hp0 - x["hp_min"], "hit": hit, "l3_fault": fault, "placed": placed,
               "record_held": bool(ans and hold.stays(ans, r["to"], zone_at)), "xemu": x, "l3": lj,
               "xemu_vs_l3": cmp, "xemu_rows_sha12": rows_sha12(got),
               "s": {"restore": round(t1 - t0, 2), "l3": round(t2 - t1, 2),
                                         "xemu": round(t3 - t2, 2), "row": round(time.monotonic() - t0, 2)}}
        equal = bool(cmp["max_err_m"] == 0 and cmp["ticks"] == cmp["l3_ticks"] and not cmp["states_differ"]
                     and not cmp["hp_differ"])
        return {"verdict": v, "public": out, "replay": {"equal": equal, "max_err_m": cmp["max_err_m"],
                                                         "ticks": len(got)}}

    def keep(self, doc: dict, r: dict, got: dict, tries: int, phase: int) -> None:
        """The row's witness record, its ``replay`` filled, appended privately beside its witness file."""
        src = Path(doc["witness"])
        if src not in self.records:
            self.records[src] = {w["ref"]: w for w in read_jsonl(src)} if src.exists() else {}
        if (w := self.records[src].get(r["ref"])) is None:
            return
        rep = {**got.get("replay", {}), "sitting": self.name, "check": CHECK, "start": self.start,
               "verdict": got["verdict"], "tries": tries, "wait": phase if got["verdict"] == PASS else None}
        fd = os.open(src.with_name(f"{src.stem}.checked.jsonl"), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps({**w, "replay": rep}, sort_keys=True, separators=(",", ":")) + "\n")

    def finish(self) -> None:
        """The arrival snapshots: kept with a corpus (its rows re-run from them), else deleted, each by its path,
        once ``l3-hold`` holds none of them; then the run's own folder once that leaves it empty, on every path (a
        placed run keeps no arrival snapshot and deletes each of its own after its row: 4.78b left 8 such folders),
        never a corpus's store nor a folder holding anything else."""
        if self.corpus:
            if self.snaps:
                self.game.note(f"kept {len(self.snaps)} arrival snapshot(s) in {self.folder.name}/ for the corpus's "
                               "rows")
            return
        if self.snaps and self.src.held(self.folder):
            self.game.note(f"l3-hold holds a snapshot in {self.folder.name}/: none deleted")
            return
        for p in self.snaps:
            p.unlink(missing_ok=True)
        with contextlib.suppress(OSError):   # only an empty one goes (a missing one: a run that took none)
            self.folder.rmdir()


def run(a) -> dict:
    """The rows files' checks in one sitting (the module docstring); the final verdicts' counts."""
    from devkit.xemu import sitting as xs
    docs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in a.rows]
    src = Sources()
    for d in docs:
        if d.get("check") != CHECK:
            raise SystemExit(f"{d.get('level')}: rows of check {d.get('check')}, not {CHECK}")
        src.check(d)
    keys, folder = engine_keys(), l3.store() / FOLDER / xs.slug(a.name)
    with xs.Sitting(a.name, ev=a.ev) as s:
        chk = Check(Game(s), src, ev=a.ev, name=xs.slug(a.name), folder=folder, start=a.start, phases=a.phases,
                    keys=keys, corpus=a.corpus)
        try:
            got = chk.run(docs)
        finally:
            chk.finish()
    return {"start": a.start, "verdicts": dict(sorted(got.items()))}


# -- tally ------------------------------------------------------------------------------------------------------------

def finals(path: Path) -> list[dict]:
    """The last final row of each (start, level, ref) in a results file."""
    last = {}
    for r in read_jsonl(path):
        if r.get("row") == "check" and r.get("final"):
            last[(r["start"], r["level"], r["ref"])] = r
    return list(last.values())


def rate(rows) -> dict:
    """Verdict counts and the PASS share with its Wilson interval, ERROR outside it (never against the link)."""
    v = collections.Counter(r["verdict"] for r in rows)
    n = len(rows) - v[ERROR]
    return {"n": len(rows), "verdicts": dict(sorted(v.items())), "pass": v[PASS],
            "pass_share": round(v[PASS] / n, 4) if n else None, "wilson95": wilson(v[PASS], n)}


R216E = "R2.16e"   # where an edge's kept verdict came from: R2.16e's sitting (its arrival beside it)


def truths(files) -> dict:
    """Kept verdicts, each (verdict, where from): a check's own final rows by ``ref``, start and check, from that
    start and check (a later file's over an earlier one's within one start and check only: name the files oldest
    first); R2.16e's sitting rows (``row: witness``, its ``xemu`` judgement) by level, from, to and air as PASS or
    FAIL, the clock arrival's over the fresh one's, from ``R2.16e <arrival>``."""
    out: dict = {}
    for f in files:
        for r in read_jsonl(f):
            if r.get("row") == "check" and r.get("final"):
                out[("ref", r["ref"], r["start"], r.get("check"))] = (r["verdict"], f"{r['start']} {r.get('check')}")
            elif r.get("row") == "witness" and "error" not in r and isinstance(r.get("xemu"), dict):
                key, arr = ("edge", r["level"], r["from"], r["to"], r["air"]), r.get("arrival", "fresh")
                if arr == "clock" or out.get(key, (None, None))[1] != f"{R216E} clock":
                    out[key] = (PASS if r["xemu"].get("match") else "FAIL", f"{R216E} {arr}")
    return out


def against(rows, files) -> dict:
    """The rows whose verdict moved from the kept one (a check's of the row's own start and check, else of its start
    under another check, the one named last, else an R2.16e label: PASS or not), ERROR rows aside; ``from`` counts
    the joined rows by where their kept verdict came from (a start and check, or R2.16e), and each moved row says it
    (``kept_from``)."""
    t, joined, agree, moved, came = truths(files), 0, 0, [], collections.Counter()
    other = {k[1:3]: k for k in t if k[0] == "ref"}   # (ref, start): a kept check's key, the last one named
    for r in rows:
        if r["verdict"] == ERROR:
            continue
        if (key := ("ref", r["ref"], r["start"], r.get("check"))) in t or (key := other.get((r["ref"], r["start"]))):
            label, where = t[key]
            labels, same = [label], label == r["verdict"]
        else:
            hits = [t[k] for e in r.get("edges") or () if (k := ("edge", r["level"], r["from"], r["to"],
                                                                   e["air"])) in t]
            if not hits:
                continue
            labels, where = [x for x, _ in hits], ", ".join(sorted({w for _, w in hits}))
            same = all((x == PASS) == (r["verdict"] == PASS) for x in labels)
        joined, agree = joined + 1, agree + same
        came[R216E if where.startswith(R216E) else where] += 1
        if not same:
            moved.append({k: r.get(k) for k in ("start", "level", "from", "to", "rank", "ref", "verdict")}
                         | {"kept": labels, "kept_from": where})
    return {"joined": joined, "agree": agree, "from": dict(sorted(came.items())), "moved": moved}


def tally(a) -> dict:
    """The final verdicts by start, level and class, the seconds a row and the rows a sandbox-hour; with ``--truth``
    the rows that moved."""
    path = Path(a.dir) / "results" / "runs.jsonl"
    rows, allr = finals(path), read_jsonl(path)
    out: dict = {"rows": len(rows), "by_start": {}}
    for start in sorted({r["start"] for r in rows}):
        rs = [r for r in rows if r["start"] == start]
        secs = collections.Counter()
        for r in allr:
            if r.get("row") == "check" and r.get("start") == start:
                secs[(r["level"], r["ref"])] += (r.get("s") or {}).get("row", 0.0)
        arrive_s = sum(r.get("s", 0.0) for r in allr if r.get("row") == "arrive" and r.get("start") == start)
        per = sorted(secs.values())
        out["by_start"][start] = {
            **rate(rs), "by_level": {lv: rate([r for r in rs if r["level"] == lv])
                                     for lv in sorted({r["level"] for r in rs})},
            "by_class": {c: rate([r for r in rs if c in (r.get("cls") or ())])
                         for c in sorted({c for r in rs for c in r.get("cls") or ()})},
            "passed_at_a_later_phase": sum(r["verdict"] == PASS and r["tries"] > 1 for r in rs),
            "rerun_after_an_error": sum(bool(r.get("reruns")) for r in rs),
            "row_s_median": per[len(per) // 2] if per else None, "arrival_s": round(arrive_s, 1),
            "rows_a_sandbox_hour": round(3600 * len(per) / spent, 1) if (spent := sum(per) + arrive_s) else None}
    if a.truth:
        out["truth"] = against(rows, a.truth)
    return out


# -- clip and list (Step 4.78c, D1312) --------------------------------------------------------------------------------

def picked(rows: list[dict], docs, refs, start: str = "recipe") -> list[tuple[dict, dict, dict]]:
    """Each of ``refs`` (a ``ref``, or 5 or more hex digits of its sha256) as (its rows file, its row there, its final
    check row of ``rows`` under ``start``: a ref checked under both starts has a final row each); refused (SystemExit)
    by name where it answers more than one ref (under any start) or no final row of ``start`` or more than one
    answers it, where its check was made under another check than :data:`CHECK` (Step 4.85a's review), isn't a PASS
    or kept no per-tick digest (a check before Step 4.78c), and where no rows file holds it."""
    out = []
    for x in refs:
        named = [r for r in rows if x == r["ref"] or (len(x) >= 5 and order(r["ref"]).startswith(x.lower()))]
        if (n := len({r["ref"] for r in named})) > 1:
            raise SystemExit(f"clip {x}: {n} refs answer it: name more of it")
        if len(hits := [r for r in named if r["start"] == start]) != 1:
            other = ", ".join(sorted({r["start"] for r in named} - {start}))
            why = ": name more of it" if hits else f" (checked under {other})" if other else ""
            raise SystemExit(f"clip {x}: {len(hits)} final check rows answer it under --start {start}{why}")
        f = hits[0]
        if f.get("check") != CHECK:
            raise SystemExit(f"clip {x}: checked under check {f.get('check')}, not {CHECK}: check it again")
        if f["verdict"] != PASS:
            raise SystemExit(f"clip {x}: its check is {f['verdict']}: a clip shows a passing try")
        if not f.get("xemu_rows_sha12"):
            raise SystemExit(f"clip {x}: its check kept no per-tick digest (a check before Step 4.78c): check it again")
        got = [(d, r) for d in docs if d["level"] == f["level"] for r in d["rows"] if r["ref"] == f["ref"]]
        if not got:
            raise SystemExit(f"clip {x}: no --rows file of {f['level']} holds its row")
        out.append((*got[0], f))
    return out


def clip_name(level: str, ref: str, start: str) -> str:
    """A clip's file name: its level, 12 hex digits of its ref's sha256 and, under any start but the recipe's, that
    start, so a ref clipped under each start makes a clip each in one ``--out``."""
    return f"{level}-{order(ref)[:12]}{'' if start == 'recipe' else '-' + start}.mp4"


class Clip(Check):
    """``clip``'s tries: each picked PASS try again from a fresh arrival, its replay's pictures (``pics``: the
    ``devkit.xemu.clip`` module, or the test's stand-in, its ``Frames`` the replay's ``on_tick``) made an MP4 in
    ``out`` only where its per-tick rows equal the check's (:func:`rows_sha12`) and it passes again, else refused by
    name; a ``clip`` results row each, its pictures deleted."""
    ARRIVE = "clip-arrive"

    def __init__(self, game, src, *, out, pics, **kw) -> None:
        super().__init__(game, src, **kw)
        self.out, self.pics = Path(out), pics
        self.made: collections.Counter = collections.Counter()

    def take(self, items) -> collections.Counter:
        """The clips of ``items`` (:func:`picked`), a level at a time; made and refused counts."""
        by_level: dict = {}
        for it in items:
            by_level.setdefault(it[0]["level"], []).append(it)
        for level, its in by_level.items():
            zone_at = self.src.zone_at(level)
            self.arrive(level, its[0][0]["snapshot"], again=True)
            for d, r, f in its:
                self.one(level, d, r, f, zone_at)
                if self.game.maybe_yield():           # a new sandbox: its checkpoints are gone
                    self.arrive(level, d["snapshot"])
        return self.made

    def once(self, *a) -> dict:
        self.on_tick.reset()   # a try run again (after a harness error) pictures its own run
        return super().once(*a)

    def one(self, level: str, doc: dict, r: dict, f: dict, zone_at) -> None:
        """Row ``r``'s clip (its check's final row ``f``: its phase, its digest)."""
        dest = self.out / clip_name(level, r["ref"], self.start)
        if dest.exists():                             # a resumed run: made before
            self.game.note(f"{dest.name} exists: kept")
            return
        rec = self.src.record(level, r["job"])
        o, t0 = rec["outcomes"][r["outcome"]], time.monotonic()
        self.on_tick = frames = self.pics.Frames(self.out / f".{dest.stem}.frames")
        try:
            got = self.attempt(level, doc, r, rec, o, rec["starts"][o["start"]], f["phase"], zone_at)
            pub, v, t1 = got["public"], got["verdict"], time.monotonic()
            row = {"row": "clip", "check": CHECK, "start": self.start, "level": level, "ref": r["ref"],
                   **{k: r.get(k) for k in CLASS}, "phase": f["phase"], "verdict": v, "check_verdict": f["verdict"],
                   "xemu_rows_sha12": pub.get("xemu_rows_sha12"), "check_rows_sha12": f["xemu_rows_sha12"],
                   "equal": pub.get("xemu_rows_sha12") == f["xemu_rows_sha12"], "pictures": len(frames),
                   "stale": frames.stale, "distinct_share": frames.distinct(), "stop": pub.get("stop"),
                   "popups": pub.get("popups"), "reruns": pub.get("reruns"), "xemu_vs_l3": pub.get("xemu_vs_l3"),
                   **({"error": pub["error"]} if "error" in pub else {}), **(self.ids or {}), **self.keys}
            why = (f"its verdict is {v}, its check's {f['verdict']}" if v != PASS
                   else "its per-tick rows differ from the check's" if not row["equal"]
                   else "no picture: the guest never flipped after the restore" if not len(frames) else None)
            if why is None:
                row |= {"clip": dest.name, "clips": str(self.out), **self.pics.encode(frames, dest)}
            else:
                row["refused"] = why
            row["s"] = {"try": round(t1 - t0, 2), "encode": round(time.monotonic() - t1, 2),
                        "clip": round(time.monotonic() - t0, 2)}
        finally:
            frames.clear()
            self.on_tick = None
        self.made["made" if why is None else "refused"] += 1
        self.game.result(public(row))


def clip(a) -> dict:
    """The refs' PASS tries again in one offscreen deterministic sitting (``Sitting(headless="1",
    deterministic=True)``: no window), each a clip in ``--out`` (:class:`Clip`), its rows in ``--runs``' results."""
    from devkit.xemu import clip as xc
    from devkit.xemu import sitting as xs
    xc.need("ffmpeg")
    out = xc.private_dir(a.out)
    docs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in a.rows]
    src = Sources()
    for d in docs:
        if d.get("check") != CHECK:
            raise SystemExit(f"{d.get('level')}: rows of check {d.get('check')}, not {CHECK}")
        src.check(d)
    items = picked(finals(Path(a.runs) / "results" / "runs.jsonl"), docs, a.refs, a.start)
    start, folder = a.start, l3.store() / FOLDER / xs.slug(a.name)
    with xs.Sitting(a.name, ev=a.runs, headless="1", deterministic=True) as s:
        c = Clip(Game(s), src, ev=a.runs, name=xs.slug(a.name), folder=folder, start=start, keys=engine_keys(),
                 corpus=a.corpus, out=out, pics=xc)
        try:
            got = c.take(items)
        finally:
            c.finish()
    return {"start": start, "clips": dict(sorted(got.items())), "out": out.name}


def _cell(x) -> str:
    return str(x).replace("|", "\\|")


def owner_list(a) -> dict:
    """The owner's rows (D1312) as Markdown, a row a final check of ``dir`` (``--clipped``: those with a clip row):
    its link, kit, verdict, tries, flags (the zone's, HP lost, popups, a start over 0.5 m off), clip file and an
    empty tier column (an intake proposes one); ``--out`` writes it there, its clip links relative to it."""
    path = Path(a.dir) / "results" / "runs.jsonl"
    clips = {(r["start"], r["level"], r["ref"]): r for r in read_jsonl(path) if r.get("row") == "clip"}
    rows = sorted((r for r in finals(path) if not a.clipped or (r["start"], r["level"], r["ref"]) in clips),
                  key=lambda r: (r["level"], r["start"], r["from"], r["to"], r["rank"], r["ref"]))
    base = Path(a.out).resolve().parent if a.out else Path(a.dir).resolve()
    lines = ["| link | kit | verdict | tries | flags | clip | tier |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        c = clips.get((r["start"], r["level"], r["ref"]))
        flags = [*(r.get("flags") or ()), *([f"hp -{r['hp_lost']}"] if r.get("hp_lost") else ()),
                 *([f"popups {r['popups']}"] if r.get("popups") else ()),
                 *([f"start {r['start_xy_m']} m off"] if (r.get("start_xy_m") or 0) > 0.5 else ())]
        film = "" if c is None else f"refused: {c['refused']}" if c.get("refused") else \
            f"[{c['clip']}]({os.path.relpath(Path(c['clips']) / c['clip'], base)})"
        link = f"{r['from']} → {r['to']}, air {r['rank']}" + ("" if r["start"] == "recipe" else f", {r['start']}")
        tries = f"{r['tries']}" + (f", wait {r['wait']}" if r.get("wait") else "")
        lines.append("| " + " | ".join(_cell(x) for x in (link, r["kit"], r["verdict"], tries,
                                                          ", ".join(flags) or "none", film, "")) + " |")
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        return {"rows": len(rows), "clips": sum(bool(c.get("clip")) for c in clips.values()), "out": Path(a.out).name}
    return {"markdown": text}


def _phases(text: str) -> tuple[int, ...]:
    got = tuple(int(x) for x in text.split(","))
    if not got or any(x < 0 for x in got):
        raise argparse.ArgumentTypeError("phases: idle ticks, comma separated, none negative (0,15,30)")
    return got


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m devkit reach witness-check", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="the rows to check, ids only (private: --out)")
    p.add_argument("level")
    p.add_argument("--witness", required=True, help="the level's witness file (reach-engine witness --out)")
    p.add_argument("--plan", nargs="+", required=True, help="the plans the witness run read")
    p.add_argument("--snapshot", required=True, help="the engine snapshot's label")
    p.add_argument("--store", help="the snapshot's folder (default: the L3 store's reach-live)")
    p.add_argument("--backend", choices=("l3", "kernel"), default="l3", help="the witness run's (it keys the jobs)")
    p.add_argument("--edges", nargs="+", metavar="ROWS.json", help="the witness of each (from, to, air) row")
    p.add_argument("--minus", metavar="FILE", help="keep what this witness file lacks")
    p.add_argument("--negatives", choices=("hold",), help="the candidates whose hold answer leaves")
    p.add_argument("--per-class", type=int, metavar="N", help="each class's first N by sha256 of ref")
    p.add_argument("--out", required=True)
    r = sub.add_parser("run", help="the rows checked in one sitting, results in --ev")
    r.add_argument("name", help="the sitting's name (its sandbox group)")
    r.add_argument("--rows", nargs="+", required=True, help="plan's rows files")
    r.add_argument("--ev", required=True, help="the evidence folder (results/runs.jsonl, REPORT.txt)")
    r.add_argument("--start", choices=("recipe", "placed"), default="recipe")
    r.add_argument("--phases", type=_phases, default=PHASES, help="idle ticks before the R6 a try waits (0,15,30)")
    r.add_argument("--corpus", metavar="STORE",
                   help="append each try's replay to this conformance corpus, the arrival snapshots kept there")
    t = sub.add_parser("tally", help="verdicts by class with Wilson intervals; --truth: the rows that moved")
    t.add_argument("dir", help="a run's evidence folder")
    t.add_argument("--truth", nargs="+", metavar="KEPT.jsonl")
    c = sub.add_parser("clip", help="the refs' PASS tries again offscreen, a picture a tick, each an MP4 in --out")
    c.add_argument("name", help="the sitting's name (its sandbox group)")
    c.add_argument("--runs", required=True, help="the check's evidence folder (its results/runs.jsonl; the clip rows "
                   "go there)")
    c.add_argument("--rows", nargs="+", required=True, help="the check's rows files (plan's)")
    c.add_argument("--refs", nargs="+", required=True, help="the rows: each a ref, or 5+ hex digits of its sha256")
    c.add_argument("--start", choices=("recipe", "placed"), default="recipe",
                   help="the start whose final checks to clip (a ref checked under both has one each)")
    c.add_argument("--out", required=True, help="the clips' folder (private: mode 700, never in the repository)")
    c.add_argument("--corpus", metavar="STORE", help="as run's: each clip's replay appended there, its arrivals kept")
    li = sub.add_parser("list", help="the owner's rows as Markdown (link, kit, verdict, tries, flags, clip, tier)")
    li.add_argument("dir", help="a run's evidence folder")
    li.add_argument("--clipped", action="store_true", help="only the rows a clip was made or refused for")
    li.add_argument("--out", help="write the Markdown here (its clip links relative to it); default stdout")
    a = ap.parse_args(argv)
    out = {"plan": plan, "run": run, "tally": tally, "clip": clip, "list": owner_list}[a.cmd](a)
    if "markdown" in out:
        print(out["markdown"], end="")
        return 0
    print(json.dumps(out, indent=1 if a.cmd == "tally" else None, sort_keys=True))
    return 0
