"""The xemu oracle: its core (Step 4.14a1), the harness's Unicorn-free parts:
the sittings' first-come queue and the batch token that gives way to it
(``devkit.xemu.queue``), a sitting's warm build states (``devkit.xemu.warm``),
the guest RAM snapshot's file (``devkit.sim.snapshot``), the observation both
backends read (``devkit.sim.obs``) and the pad (``devkit.sim.inputs``); and
the harness (Step 4.14a2, ``devkit.xemu.oracle``), by its offline selftest,
with the build data its code check leaves out (``devkit.xemu.shim_ranges``).
xemu is a dev-only oracle (D108): nothing here launches one, and every
memory read is synthetic, no game bytes."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from azurkit.core import facts, gate, iso, xbe
from azurkit.edits.layer import compose
from azurkit.tools import mods
from azurkit.tools.characters import ports
from azurkit.tools.mods import engine
from devkit.sim import inputs, obs, snapshot
from devkit.xemu import queue, shim_ranges
from devkit.xemu.warm import HDD, IDLE_S, WarmStore, sweep


def test_a_batch_that_gave_way_takes_its_workers_back_within_a_poll_once_the_sitting_is_gone(tmp_path):
    """AZ-563: a batch whose token fell to one task while a sitting's ticket waited starts its next task within a
    poll of the ticket going, while the running task is still running (it waited for a task to end before)."""
    ticket = queue.take_ticket({"W": "test"}, tmp_path)
    queue.renew_ticket(ticket, "1.0 of 24 CPU cores are free (test)")
    b_started = threading.Event()

    def task(name: str) -> bool:
        if name == "B":
            b_started.set()
            return True
        queue.drop_ticket(ticket)        # the sitting starts; A runs on and waits for B
        return b_started.wait(5.0)
    with ThreadPoolExecutor(2) as pool, queue.BatchToken("test", 2, root=tmp_path) as tok:
        tok.POLL_S = 0.05
        got = list(tok.ordered(pool, task, [("A",), ("B",)]))
    assert got == [True, True]


def test_a_batch_gives_way_only_to_a_sitting_that_waits_for_free_cores(tmp_path, monkeypatch):
    """AZ-620: while a sitting's ticket waits for what freed cores can't give it (RAM, an owner demo's hold) a batch
    keeps every worker and the explorer's ``give_way`` doesn't sleep; a ticket waiting for cores, or one from a
    harness that doesn't say which (no ``cores``), takes the batch down to one task and makes ``give_way`` wait; a
    wait for another launch's lock (``cores`` None) leaves the ticket as it was."""
    ticket = queue.take_ticket({"W": "test"}, tmp_path)
    got = []
    for why, cores in (("0.1 GiB of RAM is free (test)", False), ("another sandbox is launching", None),
                       ("1.0 of 24 CPU cores are free (test)", True), ("another sandbox is launching", None),
                       ("an older harness's refusal (test)", "old")):
        queue.renew_ticket(ticket, why, cores=None if cores == "old" else cores)
        if cores == "old":
            doc = json.loads(ticket.read_text(encoding="utf-8"))
            ticket.write_text(json.dumps({k: v for k, v in doc.items() if k != "cores"}), encoding="utf-8")
        monkeypatch.setattr(queue, "_WAY_AT", -math.inf)
        stops = []
        with queue.BatchToken("test", 4, root=tmp_path) as tok:
            got.append((tok.allowed(), queue.give_way(lambda: stops.append(1) or True, root=tmp_path) >= 0
                        and len(stops)))
    assert got == [(4, 0), (4, 0), (1, 1), (1, 1), (1, 1)]


def test_a_batch_beside_an_owner_demo_keeps_its_budget_and_runs_its_workers_in_the_background(tmp_path, monkeypatch):
    """D526 (Step X.59): while the owner-demo file names a live pid a batch keeps at most the demo's budget of tasks in
    flight and puts every process under it at background priority (a worker started since too, never the demo's own
    xemu), and the token's file says so; once the demo ends it takes them back out and its workers back. A record of the
    harnesses' own whose pid is no xemu (a reused pid) is no demo."""
    lease, calls, kids = tmp_path / "owner-demo.json", [], [111, 222]
    monkeypatch.setattr(queue, "demo_budget", lambda: 2)
    monkeypatch.setattr(queue, "descendants", lambda pid=None: list(kids))
    monkeypatch.setattr(queue, "set_background", lambda pid, on: calls.append((pid, on)) or True)
    with queue.BatchToken("test", 4, root=tmp_path, lease=lease) as tok:
        tok.POLL_S = 0.0
        got = [tok.allowed()]
        ours = {"pid": os.getpid(), "who": queue.OWNER_DEMO_WHO}   # its pid no xemu: no demo
        lease.write_text(json.dumps(ours), encoding="utf-8")
        got.append(tok.allowed())
        lease.write_text(json.dumps({"pid": os.getpid(), "who": "the owner"}),
                         encoding="utf-8")   # this process stands in for its xemu
        got.append(tok.allowed())
        kids += [333, os.getpid()]
        got.append(tok.allowed())
        listed = [j["background"] for j in queue.batch_jobs(tmp_path)]
        lease.unlink()
        got.append(tok.allowed())
    assert (got, listed) == ([4, 4, 2, 2, 4], [True])
    assert calls == [(111, True), (222, True), (333, True), (111, False), (222, False), (333, False)]


def test_a_sittings_sandboxes_boot_each_build_and_tag_cold_once(tmp_path):
    """Step X.81d: a sitting's sandboxes share its warm build states (``WarmStore``): each (build, tag) boots cold
    once and is published; a later sandbox, or a running one that relaunches onto the drive holding it, loads it
    warm, also after two sandboxes published apart; a sandbox that saved a tag no drive holds (a parked start) keeps
    its drive; a store left idle goes."""
    store = WarmStore(tmp_path / "warm", {"sitting": "ev", "xemu": "abc", "release": "usa", "deterministic": True})
    cold: list[str] = []

    class Box:   # a sandbox whose drive is a file listing the snapshot tags it holds
        def __init__(self, name: str):
            self.w = tmp_path / name
            self.w.mkdir()
            self.drive(set())
            self.warm, self.saved = {}, set()
            self.adopt()

        def drive(self, tags: set[str] | None = None) -> set[str]:
            if tags is not None:
                (self.w / HDD).write_text(json.dumps(sorted(tags)), encoding="utf-8")
            return set(json.loads((self.w / HDD).read_text(encoding="utf-8")))

        def adopt(self, need=None):
            if got := store.adopt(self.w, set(self.warm), self.saved, need):
                self.warm, self.saved = got, set(got)

        def boot(self, build: str, tag: str) -> str:
            key = f"b-{build}-{tag}"
            if store.plan(key, self.warm, self.saved) == "adopt":
                self.adopt(key)
            if key in self.warm:
                assert key in self.drive() and (self.w / f"b-{build}.iso").exists()
                return "warm"
            cold.append(key)
            (self.w / f"b-{build}.iso").write_text(build, encoding="utf-8")
            self.drive(self.drive() | {key})
            self.warm[key] = {"disc": f"b-{build}.iso", "level": tag}
            self.saved.add(key)
            store.publish(self.w, self.warm)
            return "cold"

    runs = [(b, t) for b in ("ctl", "flicken") for t in ("w1", "f6", "a1")]
    first = Box("s1")
    assert [first.boot(*r) for r in runs] == ["cold"] * 6
    later = Box("s2")   # a re-run's sandbox
    assert [later.boot(*r) for r in runs] == ["warm"] * 6
    a, b = Box("s3"), Box("s4")   # two at once: each publishes a drive the other's lacks
    got = [a.boot("x", "w1"), b.boot("y", "w1"), a.boot("y", "w1"), b.boot("x", "w1")]
    assert got == ["cold", "cold", "warm", "warm"]
    parked = Box("s5")
    parked.saved.add("start-1")
    assert [parked.boot("z", "w1"), Box("s6").boot("z", "w1"), parked.boot("x", "w1")] == ["cold", "warm", "cold"]
    assert cold == [f"b-{b}-{t}" for b, t in runs] + ["b-x-w1", "b-y-w1", "b-z-w1", "b-x-w1"]   # the last: parked's
    assert sorted(p.name for p in store.dir.glob("b-*.iso")) == ["b-ctl.iso", "b-flicken.iso", "b-x.iso", "b-y.iso",
                                                                 "b-z.iso"]
    os.utime(store.dir / "warm.json", (0, 0))
    assert sweep(store.root, IDLE_S) == [store.dir.name] and not store.dir.exists()


def test_the_private_store_keeps_snapshots_and_results_mode_600_and_reads_each_snapshot_format_it_knows(tmp_path):
    """Steps X.5, X.10, X.51: guest RAM holds console keys, so a store others may enter is refused and one made is
    mode 700; a snapshot (the present user pages through the page tables' self-map, the registers, the metadata and
    the runs at or above HIGH) is written mode 0600 and read back page for page with its metadata, in format 3 with
    high runs and 2 without (a format 1 file, its pages right after the header, still reads; an unknown format is
    refused by name); a label is a plain name; a results file never replaces another."""
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o755)
    posix = os.name == "posix"   # modes say nothing on Windows
    if posix:
        with pytest.raises(ValueError, match="must be private"):
            snapshot.store(shared)
    assert not posix or snapshot.snapshot_path("w1-start", tmp_path / "s").parent.stat().st_mode & 0o777 == 0o700
    with pytest.raises(ValueError, match="bad snapshot label"):
        snapshot.snapshot_path("../w1", tmp_path / "s")

    page = snapshot.PAGE
    pages = {va: bytes([va >> 12 & 0xFF]) * page for va in (0x10000, 0x11000, 0x20000, 0x80010000, 0x80011000)}
    pde, pte = bytearray(page), bytearray(page)
    struct.pack_into("<I", pde, 0, 0x2001)                      # PDE 0: a page table
    for va in (0x10000, 0x11000, 0x20000):
        struct.pack_into("<I", pte, 4 * (va >> 12), va | 1)
    pages |= {snapshot.PDE_BASE: bytes(pde), snapshot.PTE_BASE: bytes(pte)}

    def read(va, n):   # page by page: a run spans several
        return b"".join(pages[p][max(va, p) - p:min(va + n, p + page) - p] for p in range(va & ~0xFFF, va + n, page))
    store = snapshot.store(tmp_path / "store")
    meta = {"level": "levels/water/w1", "entity": 0x100000, "at": "update"}
    info = snapshot.write_snapshot(read, store / "s.l3snap", {"fs_base": 0x80035BDC}, meta, [(0x80010000, 0x2000, read)])
    low = pages[0x10000] + pages[0x11000] + pages[0x20000]
    assert info == {"pages": 3, "runs": 2, "high_pages": 2, "bytes": 0x3000,
                    "sha12": hashlib.sha256(low).hexdigest()[:12]}
    assert (not posix or (store / "s.l3snap").stat().st_mode & 0o777 == 0o600) and snapshot.read_meta(store / "s.l3snap") == meta
    snap = snapshot.read_snapshot(store / "s.l3snap")
    want = [(0x10000, low[:0x2000]), (0x20000, low[0x2000:]), (0x80010000, pages[0x80010000] + pages[0x80011000])]
    assert ([(va, bytes(d)) for va, d in snap.runs], snap.regs, snap.meta) == (want, {"fs_base": 0x80035BDC}, meta)

    snapshot.write_snapshot(read, store / "two.l3snap", {}, meta)
    raw = (store / "two.l3snap").read_bytes()
    n = struct.unpack_from("<I", raw, 8)[0]
    hdr = json.loads(raw[12:12 + n])
    assert hdr["format"] == 2 and [(va, bytes(d)) for va, d in snapshot.read_snapshot(store / "two.l3snap").runs] \
        == want[:2]
    for fmt, name in ((1, "old.l3snap"), (9, "new.l3snap")):
        head = json.dumps({**{k: v for k, v in hdr.items() if k != "format"}, **({"format": 9} if fmt == 9 else {})})
        (store / name).write_bytes(snapshot.MAGIC + struct.pack("<I", len(head)) + head.encode() + low)
    assert [(va, bytes(d)) for va, d in snapshot.read_snapshot(store / "old.l3snap").runs] == want[:2]
    with pytest.raises(ValueError, match="of format 9; this reader reads formats 1 to 3"):
        snapshot.read_snapshot(store / "new.l3snap")

    first = snapshot.private_out(store / "r.json", {"run": 1})
    second = snapshot.private_out(store / "r.json", {"run": 2})
    assert (first.name, second.name) == ("r.json", "r.2.json")
    assert [json.loads(p.read_text(encoding="utf-8")) for p in (first, second)] == [{"run": 1}, {"run": 2}]
    assert not posix or {p.stat().st_mode & 0o777 for p in (first, second)} == {0o600}


def test_an_observation_reads_the_players_fields_and_hashes_through_any_reader():
    """Steps X.10, TD.0, R1.29e: the observation reads the player through any ``read(va, n)`` (L3's memory or a halted
    xemu's gdbstub): the body centre, velocity, state, HP, the camera the input builder read, the armor's Flaps and
    Level, the gauge, the contact normal, fall reference, state time, animation and peak_z; with ``deep`` the kit and
    the inventory's hash past its day clock (AZ-389) and the global latches' hash; before the player data exists the
    armor's fields are None. Its digest is coordinate-free, and a trace comparison counts every field but judges only
    those before TD.0's."""
    base, ent, crit, pd, armor, slot, inv, shared = (0x100000, 0x100000, 0x103000, 0x101100, 0x101400, 0x101500,
                                                     0x101600, 0x101800)
    mem = bytearray(0x4000)
    for va, fmt, *v in ((ent + 0x20, "<I", crit), (ent + 0x24, "<3f", 0.5, 0.0, -1.0), (ent + 0x94, "<I", 1),
                        (ent + 0x9C, "<f", 0.25), (ent + 0xB8, "<3f", 0.0, 0.6, 0.8), (ent + 0xD8, "<i", 1),
                        (ent + 0x164, "<f", 2.25), (ent + 0x168, "<f", 3.5),
                        (crit + 0x154, "<I", pd), (crit + 0x15C, "<3f", 6.5, 6.0, 7.0), (crit + 0x200, "<i", 9),
                        (crit + 0x210, "<2i", 200, 250), (pd + 0xCC, "<I", armor), (pd + 0xE0, "<2I", inv, shared),
                        (armor + 0x20, "<If", slot, 0.6), (slot + 0x08, "<i", 3), (slot + 0x38, "<i", 2),
                        (inv, "<5i", 77, 1, 2, 0, 3), (shared, "<I", 0x101820), (0x101824, "<I", 0x101840),
                        (0x101850, "<5s", b"Gate"), (0x1018A0, "<I", 0x1018B0), (0x1018B0, "<I", 1)):
        struct.pack_into(fmt, mem, va - base, *v)

    def read(va, n):
        return bytes(mem[va - base:va - base + n])
    cam = snapshot.camera_dir(math.pi / 2)
    o = obs.read(read, ent, cam)
    f32 = lambda v: struct.unpack("<f", struct.pack("<f", v))[0]   # noqa: E731
    flags = hashlib.sha256(struct.pack("<I", 4) + b"Gate" + struct.pack("<I", 1)).hexdigest()[:12]
    assert (o.pos, o.feet, o.vel, o.state, o.hp, o.hp_max, o.flaps_used, o.kit, o.inv_sha12, o.flags_sha12) == (
        (6.5, 6.0, 7.0), (6.5, 6.0, 6.0), (0.5, 0.0, -1.0), 1, 200, 250, 1, (1, 2, 0, 3),
        hashlib.sha256(read(inv + 4, 0x1D4 - 4)).hexdigest()[:12], flags)
    td0 = ("normal", "fall_ref", "state_t", "anim", "gauge", "armor_level", "flaps", "peak_z")
    assert [getattr(o, f) for f in td0] == [(0.0, f32(0.6), f32(0.8)), 3.5, 0.25, 9, f32(0.6), 3, 2, 2.25]
    assert o.cam_yaw == pytest.approx(math.pi / 2)
    light = obs.read(read, ent, cam, deep=False)
    assert [getattr(light, f) for f in td0] == [getattr(o, f) for f in td0] and light.kit is light.flags_sha12 is None
    struct.pack_into("<I", mem, crit + 0x154 - base, 0)   # no player data yet
    bare = obs.read(read, ent)
    assert (bare.cam, bare.gauge, bare.armor_level, bare.flaps, bare.kit) == (None, None, None, None, None)
    assert obs.digest(o) == obs.digest(o._replace()) != obs.digest(o._replace(pos=(6.5, 6.0, 7.5)))
    assert obs.digest(o, obs.CORE) == obs.digest(o._replace(anim=10), obs.CORE)
    assert obs.compare([o, o, o], [o, o._replace(anim=10), o._replace(flaps=3, anim=10)]) == {   # a TD.0 field:
        "fields_differ": {"anim": 2, "flaps": 1}, "first_diff": [2, ["flaps"]]}                # counted, not judged


def test_a_pad_string_is_controllerstates_floats_and_the_stick_a_real_pad_gives():
    """Steps X.4, X.6: a run-length input string becomes one pad a tick (its camera a yaw or the exact f32 pair);
    a pad is ControllerState's 18 floats (the sticks, the D-pad, the 12 buttons at 1.0 held), an unknown button and a
    stick that isn't finite refused; the camera yaw is the ground direction (-sin, cos). The pilot's stick points up
    along the camera and left 90 degrees to its left; along an axis (or within 5 degrees of one, the other axis left
    in its dead zone) it reaches 1.0, on a diagonal only the round gate's 0.761."""
    got = snapshot.pads([{"n": 2, "stick": [0, 1], "buttons": ["y"], "yaw": 0.5}, {"n": 1, "cam": [0, 1]}])
    y = frozenset({"y"})
    assert got == [snapshot.Pad((0.0, 1.0), y, 0.5)] * 2 + [snapshot.Pad(cam=(0.0, 1.0))]
    floats = struct.unpack("<18f", snapshot.pad_floats(got[0]))
    assert floats == (0.0, 1.0) + (0.0,) * 4 + tuple(float(b == "y") for b in snapshot.BUTTONS)
    for pad, why in ((snapshot.Pad(buttons=frozenset({"jump"})), "unknown buttons"),
                     (snapshot.Pad((math.nan, 0.0)), "isn't finite")):
        with pytest.raises(ValueError, match=why):
            snapshot.pad_floats(pad)
    assert snapshot.camera_dir(0.0) == struct.pack("<2f", -0.0, 1.0)

    r = math.radians
    assert inputs.stick(r(30.0), r(30.0)) == inputs.stick(r(33.0), r(30.0)) == pytest.approx((0.0, 1.0), abs=1e-4)
    assert inputs.stick(r(120.0), r(30.0), 0.5) == pytest.approx((-0.5, 0.0), abs=1e-9)
    x, yy = inputs.stick(r(75.0), r(30.0))
    assert math.hypot(x, yy) == pytest.approx(0.761, abs=1e-3) and x == pytest.approx(-yy)
    assert inputs.stick(None, 0.0) == (0.0, 0.0)


@pytest.mark.xemu
def test_the_harness_passes_its_offline_selftest_with_no_xemu_and_no_fixtures(capsys):
    """Step 4.14a2 (D11): the harness's own logic against stand-ins, launching no xemu and reading no fixtures: the
    scratch config (volume 0, the keyboard pad on scancodes no key reaches), the sandbox proof, the slots and their
    admission (D108 as D174 and D263 amend it: a third sandbox waits while any suite's lock is held, Modkit's or
    AzurKit's pytest's or stages'), the queue and the owner demo's lease, QMP, the gdbstub and the pad, readiness, parks, relaunches and
    the teardown, the code check, a Europe disc's addresses and a build of the other release refused by name."""
    from devkit.xemu import oracle   # macOS's own calls: imported here, so the file collects on every platform

    assert oracle.selftest() == 0, "\n".join(line for line in capsys.readouterr().out.splitlines()
                                             if line.startswith("FAIL"))


@pytest.mark.xemu
def test_a_third_sandbox_waits_through_a_gates_flake_and_perf_stages_as_through_its_pytest():
    """D1215's P2: a gate's pytest holds its receipts folder's suite lock and its flake and perf stages the perf
    lock alone (scripts/fullsuite.py), so the suite locks the oracle's admission reads (each one's hold makes a
    third sandbox wait: its offline selftest) are that folder's two, not the suite lock alone."""
    from devkit.xemu import oracle
    from scripts import fullsuite

    receipts = fullsuite.receipts(oracle.ROOT)
    assert oracle.SUITE_LOCKS[1:] == (receipts / "lock", receipts / fullsuite.PERF_LOCK)


@pytest.mark.xemu
@pytest.mark.parametrize("kit", ["sitting", "sittings.model_kit"])
def test_the_sitting_kit_and_its_model_rows_pass_their_offline_selftests_with_no_xemu(kit, capsys):
    """Step 4.14a3 (D11): the sitting kit on stand-in sandboxes, launching no xemu: a capture's public copy holds
    positions only as deltas, REPORT.txt's generated part is rewritten around the agent's findings, the teardown runs
    after an error or a signal, a sitting yields its slot to one that waits, two serves pull one queue file, an owner
    demo never idles out, a held game is told by its census, the game's cheat codes and the debug menu's warp go in
    by real input, and each example spec resolves while a bad one names every problem; and the model rows on a fake
    row: its fresh process, boot and steps, a lost tick ending it, the zipline's and the camera's judges, and the
    frame's cost warned past vanilla's heaviest frame, never refused (D603), a real-time drop drafting the fork's
    request (D604)."""
    from devkit.xemu import sitting   # macOS's own calls: imported here, as the harness
    from devkit.xemu.sittings import model_kit

    module = {"sitting": sitting, "sittings.model_kit": model_kit}[kit]
    assert module.selftest() == 0, "\n".join(line for line in capsys.readouterr().out.splitlines()
                                             if line.startswith("FAIL"))


@pytest.mark.xemu
def test_a_held_sandbox_downed_by_hand_is_listed_held_no_more_and_one_kept_outlives_its_holds_reaper(
        tmp_path, monkeypatch, capsys):
    """PENDING's 10.28: ``oracle down`` on a sandbox held for its sitting's next run (``hold_for_sitting``) took its
    slot and W but left its hold's record, so ``oracle slots`` still listed it as held until the hold's reaper ran, and
    with ``--keep`` that reaper deleted the W it had kept. A down takes the record too. No xemu, no reaper started."""
    from types import SimpleNamespace

    from devkit.xemu import oracle   # macOS's own calls: imported here, as the harness

    monkeypatch.setattr(oracle, "SLOTS", tmp_path / "slots")
    monkeypatch.setattr(oracle, "idle_fraction", lambda: None)
    monkeypatch.setattr(oracle, "delete_sandbox", shutil.rmtree)
    monkeypatch.setattr(oracle.Sandbox, "_quit", lambda self, relaunch=False: {"quit": "qmp"})
    monkeypatch.setattr(oracle.Sandbox, "_baselines", lambda self: {"sources_equal": True, "kept": False})

    def held() -> list[str]:
        capsys.readouterr()
        assert oracle.main(["slots"]) == 0
        return json.loads(capsys.readouterr().out)["held"]

    gone, kept = (tmp_path / f"azx-held.{name}" for name in ("gone", "kept"))
    for w in (gone, kept):
        w.mkdir()
        (w / "xemu.toml").write_text(oracle.scratch_toml(oracle._SAMPLE_TOML.format(fx=tmp_path), str(w), None),
                                     encoding="utf-8")
        (w / "sandbox.json").write_text(json.dumps(
            {"W": str(w), "group": "held", "app": str(oracle.KEPT_APP), "disc": None, "out": None, "hdd": None,
             "fixtures": str(tmp_path), "launches": 1, "pid": 4321, "events": []}), encoding="utf-8")
        oracle._write_slot(w, {"pid": 4321})
        with monkeypatch.context() as no_reaper:
            no_reaper.setattr(oracle.subprocess, "Popen", lambda *a, **k: SimpleNamespace(pid=0))
            assert oracle.Sandbox.attach(w).hold_for_sitting("ev", {}, hold_s=5.0)["held"]
    assert held() == [gone.name, kept.name]
    assert oracle.main(["down", str(gone)]) == 0 and oracle.main(["down", str(kept), "--keep"]) == 0
    assert held() == [] and not gone.exists()
    assert oracle.unhold(kept, 0) == 0 and kept.exists()   # its reaper's time come


@pytest.mark.xemu
def test_a_sandbox_sits_on_its_fixtures_volume_so_its_clones_are_clones_and_down_deletes_only_inside_that_root(
        tmp_path, monkeypatch):
    """Step 4.97a: an APFS clone can't cross volumes (``cp -c`` from another volume silently copies whole: 6.5 GB of
    fixtures a sandbox once they moved off /tmp's volume), so a sandbox's W, its sitting's private folder and builds
    scratch go in ``sandbox_root``: /tmp where /tmp is on the fixtures' volume, else beside their real folder (here
    /dev stands in for a /tmp on another volume), and the folder AZURIK_XEMU_SANDBOXES names over both (absolute: a
    relative one is refused by name). An xemu running in an azx folder of that root is a sandbox. down deletes only an
    azx folder under that root, refusing one outside it, a link to one outside it included; a sandbox's down keeps a W
    outside it (an older checkout's, in /tmp) and frees its slot, never raising."""
    from devkit.xemu import oracle   # macOS's own calls: imported here, as the harness

    fx, tmp = tmp_path / "fixtures", tmp_path / "tmp"
    fx.mkdir()
    tmp.mkdir()
    (tmp_path / "fx-link").symlink_to(fx)
    monkeypatch.delenv(oracle.SANDBOXES_ENV, raising=False)
    monkeypatch.setattr(oracle, "FIXTURES", tmp_path / "fx-link")   # found through a link: its real folder decides
    monkeypatch.setattr(oracle, "TMP", tmp)   # a /tmp on the fixtures' volume
    made = [oracle.sandbox_dir("azx-st.")]
    monkeypatch.setattr(oracle, "TMP", Path("/dev"))   # a /tmp on another volume
    made.append(w := oracle.sandbox_dir("azx-st."))
    assert [d.parent for d in made] == [tmp, tmp_path / "xemu-sandboxes"]
    assert [os.stat(d).st_dev for d in made] == [os.stat(fx).st_dev] * 2
    assert oracle._sandbox_app().match(f"{w}/xemu.app/Contents/MacOS/xemu -config_path x")   # off /tmp, still ours
    outside = tmp_path / "azx-outside"
    outside.mkdir()
    (w.parent / "azx-link").symlink_to(outside)
    for bad in (outside, w.parent / "azx-link", w.parent):
        with pytest.raises(RuntimeError, match="refusing to delete"):
            oracle.delete_sandbox(bad)
    oracle.delete_sandbox(w)
    assert not w.exists() and outside.exists()
    monkeypatch.setattr(oracle, "SLOTS", tmp_path / "slots")   # outside, an older checkout's sandbox: downed
    monkeypatch.setattr(oracle.Sandbox, "_quit", lambda self, relaunch=False: {"quit": "qmp"})
    monkeypatch.setattr(oracle.Sandbox, "_baselines", lambda self: {"sources_equal": True, "kept": False})
    (outside / "xemu.toml").write_text(oracle.scratch_toml(oracle._SAMPLE_TOML.format(fx=fx), str(outside), None),
                                       encoding="utf-8")
    (outside / "sandbox.json").write_text(json.dumps(
        {"W": str(outside), "group": "st", "app": str(oracle.KEPT_APP), "disc": None, "out": None, "hdd": None,
         "fixtures": str(fx), "launches": 1, "events": []}), encoding="utf-8")
    oracle._write_slot(outside, {"pid": 4321})
    assert oracle.Sandbox.attach(outside).down()["kept"] and outside.exists()
    assert not list(oracle.SLOTS.glob("azx-*.json"))
    monkeypatch.setenv(oracle.SANDBOXES_ENV, str(tmp_path / "mine"))
    assert oracle.sandbox_dir("azx-env.").parent == tmp_path / "mine"
    monkeypatch.setenv(oracle.SANDBOXES_ENV, "mine")   # a hold's reaper, run from another folder, would read another
    with pytest.raises(SystemExit, match=oracle.SANDBOXES_ENV):
        oracle.sandbox_dir("azx-env.")


@pytest.mark.xemu
def test_the_kit_never_names_or_writes_a_block_that_is_no_longer_a_critter():
    """AZ-868 (AZ-867's bugcheck was a sitting driver's stun write through a target gone stale): three blocks that
    each read a species, HP 124 and a finite place, a live critter (the critter class's vtable), a destroyed one
    (the base destructor's, its fields intact) and a freed block handed out again (another class's, a pointer where
    the flags were). The arena names the live one alone, and hp_up, a checked hold made over all three and a
    driver's poke write it alone; on Europe the live one is the one whose vtable is Europe's, and an address the map
    lacks is refused by name."""
    from devkit.xemu import sitting as xs   # macOS's own calls: imported here, as the harness
    from devkit.xemu.sittings import model_kit as mk

    live, dead, reused, def_, name = 0xA00000, 0xB00000, 0xC00000, 0xD00000, 0xE00000
    vtables = {live: 0x19FC08, dead: 0x19DF08, reused: 0x19D0E0}

    class Guest:   # synthetic memory, no game bytes: each write's address kept
        def __init__(self):
            self.st, self.mem, self.writes = {}, {}, []
            for b, vt in vtables.items():
                m = self.mem[b] = bytearray(0x2A0)
                struct.pack_into("<I", m, 0, vt)
                struct.pack_into("<3f", m, 0x15C, 1.0, 2.0, 3.0)
                struct.pack_into("<I", m, 0x168, 0x1044)
                struct.pack_into("<I", m, 0x178, def_)
                struct.pack_into("<ii", m, 0x210, 124, 124)
            struct.pack_into("<I", self.mem[reused], 0x168, 0x015C6970)
            self.mem[def_] = bytearray(struct.pack("<I", name).ljust(0x200, b"\0"))
            self.mem[name] = bytearray(b"blaze_sentinel".ljust(0x40, b"\0"))

        def _at(self, va, n):
            for b, m in self.mem.items():
                if b <= va and va + n <= b + len(m):
                    return m, va - b
            raise OSError(f"unmapped {va:#x}")

        def read(self, va, n):
            m, o = self._at(va, n)
            return bytes(m[o:o + n])

        def write(self, va, data):
            m, o = self._at(va, len(data))
            m[o:o + len(data)] = data
            self.writes.append(va)

        def read_u32(self, va):
            return struct.unpack("<I", self.read(va, 4))[0]

        def read_i32(self, va):
            return struct.unpack("<i", self.read(va, 4))[0]

        def write_i32(self, va, v):
            self.write(va, struct.pack("<i", v))

    def hp_fell():
        for b in vtables:
            struct.pack_into("<i", sb.mem[b], 0x210, 40)
        sb.writes.clear()

    sb, sit = Guest(), xs.Sitting.__new__(xs.Sitting)
    sit.sb, kit, arena = sb, mk.Kit(sit), mk.Arena.__new__(mk.Arena)
    arena.k, arena.seen = kit, set(vtables)
    assert [t for t, *_ in arena.enemies()] == [live]
    hp_fell()
    assert kit.hp_up(list(vtables)) == {live: 124} and sb.writes == [live + 0x210]
    log = []
    hold = sit.hold_targets(dict.fromkeys(vtables, 124), log)   # made after the blocks went stale, as 4.87b's was
    hp_fell()
    hold(sb, {"k": 0}, [])
    assert sb.writes == [live + 0x210] and log == [(0, 1, "skipped"), (0, 2, "skipped")]
    sb.writes.clear()
    stun = {t: kit.poke(t, 0x168, struct.pack("<I", sb.read_u32(t + 0x168) | 0x8000)) for t in vtables}
    assert stun == {live: True, dead: False, reused: False} and sb.writes == [live + 0x168]
    assert sb.read_u32(reused + 0x168) == 0x015C6970
    sb.st["release"] = "europe"
    assert not sit.is_critter(live)   # USA's vtable
    sb.write(live, struct.pack("<I", 0x1A1E18))
    assert [t for t in vtables if sit.is_critter(t)] == [live]
    with pytest.raises(ports.UnmappedAddressError, match="0x00012345"):
        sit._va(0x12345)


@pytest.mark.xemu
@pytest.mark.parametrize("release, writers", [
    pytest.param(gate.USA, ((0x403B6, 2), (0x40FAE, 2), (0x790BA, 2), (0x7921D, 3)), marks=pytest.mark.vanilla, id="usa"),
    pytest.param(gate.EUROPE, ((0x403B6, 2), (0x40FAE, 2), (0x7906A, 2), (0x791CD, 3)),
                 marks=[pytest.mark.vanilla, pytest.mark.europe], id="europe")])
def test_the_vtables_the_kit_tells_a_critter_and_a_platform_by_are_the_ones_each_releases_code_writes(
        release, writers, request):
    """PENDING's 10.27: the critter class's vtable and the moving platform's, at each release's address
    (``facts.europe.json``'s map), are what that release's constructor and destructor write (each writer's VA and its
    immediate's offset), and no other dword of its XBE holds either."""
    from devkit.xemu import sitting as xs   # macOS's own calls: imported here, as the harness
    from devkit.xemu.sittings import model_kit as mk

    with iso.Reader(request.getfixturevalue(f"{release.name}_iso")) as r:
        data = r.read(engine.XBE)
    critter, platform = (facts.of(release).va(va) for va in (xs.CRITTER_VT, mk.PLATFORM_VT))
    at = [xbe.resolve_va_to_file(data, va + offset) for va, offset in writers]
    found = {vt: [m.start() for m in re.finditer(re.escape(struct.pack("<I", vt)), data)] for vt in (critter, platform)}
    assert found == {critter: at[:2], platform: at[2:]}


@pytest.mark.xemu
def test_the_kit_refuses_a_floor_cast_outside_a_capture_by_name():
    """AZ-865, AZ-871 (4.88a's guest bugcheck 0x1e at 0x8CCC9, twice: a driver's floor cast after its capture had
    returned): the kit's floor cast calls the game's collision_sweep through the guest and returns to the halted
    player tick, where only that tick's breakpoint stops it. On a stand-in gdbstub (synthetic registers and memory,
    a continue that runs the call's RET 0x24): inside a capture's tick, the breakpoint armed as a capture arms it,
    sweep_down and floor_tick cast and put every register back; once the capture has lifted its breakpoints, or
    halted anywhere but the tick, each refuses by its name, having written nothing."""
    from devkit.xemu import oracle as xo   # macOS's own calls: imported here, as the harness
    from devkit.xemu import sitting as xs
    from devkit.xemu.sittings import model_kit as mk

    tick, esp0, crit, ent = xo.PLAYER_TICK, 0xD0001000, 0xA00000, 0xB00000

    class Wire(xo.RSP):   # the gdbstub's side, no socket: each packet answered as the guest would
        stepover = True   # a v0.15+ stub: arm() sets Z0 alone

        def __init__(self):
            self.mem, self.q, self.touched = {}, [], []
            self.r = dict.fromkeys(xo._REGS, 0) | {"eip": tick, "esp": esp0}

        def put(self, va, data):
            self.mem.update((va + i, b) for i, b in enumerate(data))

        def get(self, va, n):
            return bytes(self.mem.get(va + i, 0) for i in range(n))

        def _send(self, p):
            reply, k = b"OK", p[:1]
            if p == b"g":
                reply = struct.pack("<16I", *(self.r[x] for x in xo._REGS)).ljust(344, b"\0").hex().encode()
            elif p == b"?":
                reply = b"S05"
            elif k in (b"M", b"P", b"G", b"c"):   # a write, a register set or a continue: the guest touched
                self.touched.append(k.decode())
                if k == b"M":
                    head, data = p[1:].split(b":", 1)
                    self.put(int(head.split(b",")[0], 16), bytes.fromhex(data.decode()))
                elif k == b"P":
                    i, v = p[1:].split(b"=")
                    self.r[xo._REGS[int(i, 16)]] = struct.unpack("<I", bytes.fromhex(v.decode()))[0]
                elif k == b"G":
                    self.r = dict(zip(xo._REGS, struct.unpack_from("<16I", bytes.fromhex(p[1:].decode()))))
                else:   # the sweep: AL 1, its record's fraction 0.25, RET 0x24 to the address it was called from
                    sp = self.r["esp"]
                    self.put(struct.unpack("<I", self.get(sp + 36, 4))[0] + 0x18, struct.pack("<f", 0.25))
                    self.r |= {"eax": 1, "eip": struct.unpack("<I", self.get(sp, 4))[0], "esp": sp + 40}
                    reply = b"T05"
            self.q.append(reply)

        def _recv(self):
            return self.q.pop(0)

        def wait_stop(self, timeout):
            return self._recv()

    class Box:   # the sandbox: its reads from the same memory
        st: dict = {}

        def __init__(self):
            self.g = Wire()

        def read(self, va, n):
            return self.g.get(va, n)

        def read_u32(self, va):
            return struct.unpack("<I", self.read(va, 4))[0]

    sb, sit = Box(), xs.Sitting.__new__(xs.Sitting)
    g, sit.sb = sb.g, sb
    g.put(ent + 0x20, struct.pack("<I", crit))
    g.put(crit + 0x15C, struct.pack("<3f", 1.0, 2.0, 3.0))
    kit, row = mk.Kit(sit), {"k": 0, "ent": ent}
    floor = kit.floor_tick()
    xo.arm(g, [tick])   # a capture's tick
    assert kit.sweep_down(sb, crit) == {"al": 1, "frac": 0.25, "nz": 0.0, "fl": 0}
    floor(sb, row, [])
    assert kit.floor[0]["frac"] == 0.25 and (g.r["eip"], g.r["esp"]) == (tick, esp0) and "c" in g.touched
    g.cmd("?")   # the capture returned (leave="halt": halted at the tick, every breakpoint lifted)
    g.touched.clear()
    for verb, cast in (("sweep_down", lambda: kit.sweep_down(sb, crit)), ("floor_tick", lambda: floor(sb, row, []))):
        with pytest.raises(RuntimeError, match=rf"^{verb}: a floor cast runs only inside a capture's tick .*"
                                               "no breakpoint is armed there"):
            cast()
    xo.arm(g, [tick])
    g.r["eip"] = 0x1000   # halted at another breakpoint
    with pytest.raises(RuntimeError, match=r"^sweep_down: .* halted at 0x1000"):
        kit.sweep_down(sb, crit)
    assert g.touched == []


@pytest.mark.xemu
def test_a_links_clip_pictures_each_replayed_tick_once_fresh_never_advancing_and_keeps_only_a_try_equal_to_its_check(
        tmp_path, monkeypatch):
    """Step 4.78c (D1312), on stand-ins (no xemu, no ffmpeg run): ``Sandbox.replay(on_tick=)`` calls its callable at
    each tick's update-entry halt (the entry after the last too) and holds the replay to the gdbstub's stops where
    PC hooks would run; a clip's picture is the frame on screen once the guest has flipped since the restore, the
    stale ticks before it skipped, never an advance; the witness check's ``clip`` makes an MP4 of a PASS try whose
    per-tick rows equal the check's and refuses by name, with no file, one whose rows differ, the pictures gone
    either way; a host without ffmpeg is refused by name; and ``list`` writes the owner's rows (link, kit, verdict,
    tries, flags, clip file, an empty tier column)."""
    import struct
    from pathlib import Path
    from types import SimpleNamespace

    from devkit.reach import witness_check as wc
    from devkit.sim import l3
    from devkit.xemu import clip, oracle   # macOS's own calls: imported here, as the harness

    class Guest(oracle._FakeGuest):   # the player's update: its entry, the camera's read, its RET; lx moves the body
        stepover = True

        def __init__(self):
            super().__init__()
            self.mem[self.esp] += bytes(0x30)
            self.mem[l3.MAIN_RATE] = bytearray(struct.pack("<d", 30.0))
            self.eip = l3.PLAYER_UPDATE
            struct.pack_into("<d", self.mem[self.ent], 0x18, 10.0)

        def regs(self):
            return {**super().regs(), "ecx": self.ent}

        def cont(self):
            pass

        def wait_stop(self, timeout):
            if self.eip == l3.CAMERA_DIR:   # the update runs on: the stick moves the body, the clock a tick
                body, pad = self.mem[0x500000], self.mem[oracle.CONTROLLER_STATE]
                struct.pack_into("<f", body, 0x15C, struct.unpack_from("<f", body, 0x15C)[0]
                                 + struct.unpack_from("<f", pad, 0x54)[0])
                struct.pack_into("<d", self.mem[self.ent], 0x18, struct.unpack_from("<d", self.mem[self.ent], 0x18)[0]
                                 + 1 / 30)
            self.eip = {l3.PLAYER_UPDATE: l3.CAMERA_DIR, l3.CAMERA_DIR: l3.UPDATE_RETS[0]}.get(self.eip,
                                                                                          l3.PLAYER_UPDATE)
            return b"T05"

    class Box(oracle.Sandbox):
        @property
        def g(self):
            return self.guest

    guest, sent = Guest(), []

    def qmp(cmd, **a):
        sent.append(cmd)
        if cmd == oracle.DISPLAY_QUERY:   # the restored state's own frame until the guest's first flip
            return {"return": {"picture-stale": sent.count(cmd) == 1}}
        if cmd == "screendump":
            Path(a["filename"]).write_bytes(b"x %f" % struct.unpack_from("<f", guest.mem[0x500000], 0x15C)[0])
        return {"return": {}}
    sb = Box("st")
    sb.guest, sb.qmp, sb.w, sb._owner, sb._halted = guest, qmp, tmp_path, False, True
    sb.st = {"W": str(tmp_path), "hooks": True, "checkpoints": True, "deterministic": True, "pid": 7, "events": [],
             "headless": "1", "display_query": True}
    meta = {"label": "c", "at": "update", "entity": guest.ent, "clock": 10.0,
            "start_sha12": oracle.start_hash(guest.read, guest.ent)}
    rows = [l3.Row(k, (float(k + 1), 0.0, 0.0), 0, 318, None, ((oracle.CONTROLLER_STATE + 0x54, b""),),
                   l3.camera_dir(0.0)) for k in range(3)]
    ticks, frames = [], clip.Frames(tmp_path / "frames")
    frames.reset()
    got = sb.replay([l3.Pad(stick=(1.0, 0.0))] * 3, rows, meta, deep=False,
                    on_tick=lambda s, k: ticks.append(k) or frames(s, k))
    assert [x["pos"][0] for x in got] == [1.0, 2.0, 3.0] and ticks == [0, 1, 2, 3]
    assert not {"xemu-hooks-set", "xemu-frame-advance", "xemu-render-next", oracle.XEMU_RUN} & set(sent)
    assert any("gdbstub stops: a per-tick callable" in e for e in sb.st["events"])
    assert (frames.stale, [p.name for p in frames.paths], frames.distinct()) == (1, ["00001.png", "00002.png",
                                                                                     "00003.png"], 1.0)
    frames.clear()
    assert not (tmp_path / "frames").exists()

    # the check, then its clips, on the 4.78a test's stand-ins: L3 moves the body along y, xemu replays L3's rows
    rec = {"key": "j", "id": "a1", "heading": 0.0, "starts": {"run": {
        "feet": [0.0, 0.0, 0.0], "cell": 3, "settled": [0.0, 0.0, 0.0], "cam": 0.5}}, "outcomes": [{
            "start": "run", "kit": "air3", "segments": [{"n": 10, "stick": [0.0, 1.0], "cam": [0.0, 1.0]}],
            "land": [0.0, 10.0, 0.0], "macro": "m"}]}
    refs = ["r/a@m", "r/b@m"]
    doc = {"level": "t", "check": wc.CHECK, "witness": str(tmp_path / "none.jsonl"), "zoning": "z",
           "snapshot": {"label": "s", "meta_sha12": "m", "store": "x"},
           "rows": [{"ref": ref, "job": "j", "outcome": 0, "from": "Z0", "to": "Z1", "rank": 3, "kit": "air3",
                     "wait": 0, "cls": ["new"], "flags": ["zone_far"] * (ref == refs[1])} for ref in refs]}

    class Sim:
        entity = 0

        def __init__(self, meta):
            self.meta = meta
            self.reset()

        def reset(self):
            self.pos = list(self.meta["pos"])

        def u32(self, va):
            return 0

        def kit_writes(self, kit):
            return ((0x7000, bytes([kit.get("air", 0)])),)

        def step(self, pad=l3.Pad(), *, writes=()):
            for _, data in writes:
                if len(data) == 30:   # R6's place request: the feet
                    f = struct.unpack("<3f", data[:12])
                    self.pos = [f[0], f[1], f[2] + 1.0]
            self.pos[1] += pad.stick[1]
            return l3.Row(0, tuple(self.pos), 0, 100, None, tuple(writes), None)

    class Game:
        def __init__(self):
            self.metas, self.script, self.sb = {}, [], SimpleNamespace()

        def boot(self):
            self.t = 9.9
            return {"s": 1.0}

        def clock(self):
            self.t += 1 / 30
            return self.t

        def snapshot(self, label, store, scene=False):
            self.t += 1 / 30
            p = Path(store) / f"{label}.l3snap"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"")
            self.metas[p] = {"label": label, "pos": [0.0, -3.0, 1.0], "state": 0, "hp": 100, "clock": self.t,
                             "at": "scene" if scene else "update"}
            return p

        def replay(self, pads, rows, meta, on_tick=None):   # "off": a millimetre off on the hold's last tick
            got = [{"pos": r.pos, "state": r.state, "hp": r.hp, "obs": None} for r in rows]
            if self.script.pop(0) == "off":
                got[-1] = got[-1] | {"pos": (got[-1]["pos"][0] + 0.001, *got[-1]["pos"][1:])}
            for k in range(len(rows) + 1):
                if on_tick is not None:
                    on_tick(self.sb, k)
            return got, {"at": "entry"}

        def result(self, row):
            with (ev / "results" / "runs.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")

        xbe, ids = (lambda self: b""), (lambda self: {"xemu_sha12": "e" * 12, "disc_sha12": "d" * 12})
        hop, kit = (lambda self, level: {"ok": True, "s": 2.0}), (lambda self, levels: {"level.air": 0})
        quiet = press_a = idle = checkpoint = restore = note = pin = lambda self, *a: None
        ram_sha12, maybe_yield = (lambda self: "c" * 12), (lambda self: False)

    game, ev = Game(), tmp_path / "ev"
    (ev / "results").mkdir(parents=True)
    src = SimpleNamespace(zone_at=lambda level: lambda feet, swim, _: "Z1" if feet[1] >= 5 else "Z0",
                          record=lambda level, job: rec, hold=lambda level, rec, k: None,
                          engine_meta=lambda snap: {"clock": 10.0}, held=lambda folder: False,
                          snapshot=lambda path: SimpleNamespace(meta=game.metas[path]), sim=lambda sn, xbe: Sim(sn.meta))
    game.script = ["same", "same"]
    chk = wc.Check(game, src, ev=ev, name="t", folder=tmp_path / "store" / "t")
    assert dict(chk.run([doc])) == {"PASS": 2}
    chk.finish()

    class Take:   # the frame on screen: stale at the restore's entry, then a new one a tick
        def __init__(self):
            self.n = 0

        def __call__(self, sb, dest):
            self.n += 1
            return None if self.n == 1 else dest.write_bytes(b"%d" % self.n) and dest
    made = []

    def encode(frames, dest):
        made.append((len(frames), frames.stale, frames.distinct(), sorted(p.name for p in frames.folder.iterdir())))
        dest.write_bytes(b"")
        return {"bytes": 0, "pictures": len(frames), "duration_s": len(frames) / 30}
    out = clip.private_dir(tmp_path / "private" / "clips")
    items = wc.picked(wc.finals(ev / "results" / "runs.jsonl"), [doc], [wc.order(refs[0])[:6], refs[1]])
    with pytest.raises(SystemExit, match="clip fffff: 0 final check rows answer it"):
        wc.picked(wc.finals(ev / "results" / "runs.jsonl"), [doc], ["fffff"])
    game.script = ["same", "off"]
    c = wc.Clip(game, src, ev=ev, name="c", folder=tmp_path / "store" / "c", out=out,
                pics=SimpleNamespace(Frames=lambda folder: clip.Frames(folder, take=Take()), encode=encode))
    assert dict(c.take(items)) == {"made": 1, "refused": 1}
    c.finish()
    results = [json.loads(ln) for ln in (ev / "results" / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    clips = {r["ref"]: r for r in results if r["row"] == "clip"}
    name, n = f"t-{wc.order(refs[0])[:12]}.mp4", clips[refs[0]]["xemu_vs_l3"]["ticks"]
    assert (clips[refs[0]]["equal"], clips[refs[0]]["clip"], clips[refs[0]]["pictures"]) == (True, name, n)
    assert made == [(n, 1, 1.0, [f"{k:05d}.png" for k in range(1, n + 1)])]
    assert (clips[refs[1]]["equal"], clips[refs[1]]["refused"]) == (False, "its per-tick rows differ from the check's")
    assert sorted(p.name for p in out.iterdir()) == [name] and not list((tmp_path / "store").rglob("*.l3snap"))
    assert all(wc.public(r) for r in results) and [r["row"] for r in results].count("clip-arrive") == 1
    md = tmp_path / "OWNER-LIST.md"
    assert wc.main(["list", str(ev), "--clipped", "--out", str(md)]) == 0
    assert md.read_text(encoding="utf-8").splitlines() == [
        "| link | kit | verdict | tries | flags | clip | tier |", "|---|---|---|---|---|---|---|",
        f"| Z0 → Z1, air 3 | air3 | PASS | 1 | none | [{name}](private/clips/{name}) |  |",
        "| Z0 → Z1, air 3 | air3 | PASS | 1 | zone_far | refused: its per-tick rows differ from the check's |  |"]
    monkeypatch.setattr(clip.shutil, "which", lambda tool: None)
    with pytest.raises(SystemExit, match="ffmpeg isn't installed"):
        wc.main(["clip", "n", "--runs", str(ev), "--rows", "none.json", "--refs", "r", "--out", str(out)])


@pytest.mark.xemu
def test_a_clip_takes_the_final_check_of_the_start_it_names_recipe_by_default_where_a_ref_has_one_under_each(
        tmp_path, monkeypatch):
    """Step 4.78g (4.78c's review, 4): a ref checked under both starts has a final check row each, which no longer
    prefix of its sha256 splits; ``clip --start`` (recipe by default, D1352) takes that start's row alone, and a ref
    with none under it is refused by name, the start it was checked under named; a placed clip is named by its start
    too, so it goes beside the recipe one in one folder, and a prefix that answers two refs, one under each start, is
    refused."""
    import contextlib
    from types import SimpleNamespace

    from devkit.reach import witness_check as wc
    from devkit.xemu import clip, sitting   # macOS's own calls: imported here, as the harness

    ev, refs, took = tmp_path / "ev", ["r/a@m", "r/b@m"], []
    (ev / "results").mkdir(parents=True)
    (ev / "results" / "runs.jsonl").write_text("".join(json.dumps({
        "row": "check", "check": wc.CHECK, "final": True, "start": start, "level": "t", "ref": ref, "verdict": "PASS",
        "phase": phase, "xemu_rows_sha12": start[0] * 12}) + "\n" for start, ref, phase in (
            ("recipe", refs[0], 0), ("placed", refs[0], 15), ("placed", refs[1], 0))), encoding="utf-8")
    rows = tmp_path / "rows.json"
    rows.write_text(json.dumps({"level": "t", "check": wc.CHECK, "rows": [{"ref": ref} for ref in refs]}),
                    encoding="utf-8")

    class Clip:   # the sitting's tries: the start it was given and the final rows it was handed
        def __init__(self, game, src, **kw):
            self.start = kw["start"]

        def take(self, items):
            took.append((self.start, [(f["start"], f["phase"]) for *_, f in items]))
            return {"made": len(items)}

        def finish(self):
            pass
    monkeypatch.setattr(clip.shutil, "which", lambda tool: f"/bin/{tool}")
    monkeypatch.setattr(wc, "Sources", lambda: SimpleNamespace(check=lambda doc: None))
    monkeypatch.setattr(wc, "Clip", Clip)
    monkeypatch.setattr(wc, "engine_keys", dict)
    monkeypatch.setattr(wc.l3, "store", lambda: tmp_path / "store")
    monkeypatch.setattr(sitting, "Sitting", lambda *a, **kw: contextlib.nullcontext())
    argv = ["clip", "n", "--runs", str(ev), "--rows", str(rows), "--out", str(tmp_path / "clips"), "--refs"]
    assert wc.main([*argv, refs[0]]) == 0 and wc.main([*argv, refs[0], "--start", "placed"]) == 0
    assert took == [("recipe", [("recipe", 0)]), ("placed", [("placed", 15)])]
    with pytest.raises(SystemExit, match=r"clip r/b@m: 0 final check rows answer it under --start recipe \(checked "
                                         r"under placed\)"):
        wc.main([*argv, refs[1]])
    assert [wc.clip_name("t", refs[0], s) for s in ("recipe", "placed")] == [
        f"t-{wc.order(refs[0])[:12]}.mp4", f"t-{wc.order(refs[0])[:12]}-placed.mp4"]
    two = [{"ref": "r/p2704@m", "start": "recipe"}, {"ref": "r/p3525@m", "start": "placed"}]   # 30431fb3, 304318a9
    with pytest.raises(SystemExit, match="clip 30431: 2 refs answer it: name more of it"):
        wc.picked(two, [], ["30431"], "placed")


@pytest.mark.xemu
def test_a_clip_folder_named_relative_is_kept_resolved_so_the_owners_list_links_each_clip_from_any_folder(
        tmp_path, monkeypatch):
    """Step 4.78g (4.78c's review, 5): ``clip --out`` named relative to the folder clip runs in is kept resolved
    (``private_dir``, whose folder each clip row keeps), so ``list`` run from another folder links each clip where it
    is; a relative one was joined to the list's folder instead."""
    from pathlib import Path

    from devkit.reach import witness_check as wc
    from devkit.xemu import clip   # macOS's own calls: imported here, as the harness

    for d in ("run", "elsewhere"):
        (tmp_path / d).mkdir()
    monkeypatch.chdir(tmp_path / "run")
    out = clip.private_dir("clips")
    (out / "t-a.mp4").write_bytes(b"")
    ev = tmp_path / "ev"
    (ev / "results").mkdir(parents=True)
    row = {"start": "recipe", "level": "t", "ref": "r/a@m"}
    (ev / "results" / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in (
        row | {"row": "check", "final": True, "from": "Z0", "to": "Z1", "rank": 3, "kit": "air3", "verdict": "PASS",
               "tries": 1},
        row | {"row": "clip", "clip": "t-a.mp4", "clips": str(out)})), encoding="utf-8")   # as Clip.one keeps it
    monkeypatch.chdir(tmp_path / "elsewhere")
    assert wc.main(["list", str(ev), "--out", "OWNER-LIST.md"]) == 0
    link = Path("OWNER-LIST.md").read_text(encoding="utf-8").splitlines()[2].split("](")[1].split(")")[0]
    assert (out.is_absolute(), (tmp_path / "elsewhere" / link).resolve()) == (True, (tmp_path / "run" / "clips"
                                                                                       / "t-a.mp4").resolve())


@pytest.mark.xemu
def test_a_clips_picture_is_refused_by_name_where_the_display_query_gives_no_picture_stale_to_date_it_by(tmp_path):
    """Step 4.78g (4.78c's review, 3): before v0.16.1 the display query gives no ``picture-stale``, and ``flip-loads``
    under ``loads`` misses a checkpoint restore (fresh for 1-6 vblanks while the picture is the loaded frame), so each
    clip try's first pictures, from its restore, could be the old frame taken as fresh: a clip's picture refuses such
    a reply by name and takes no screendump; with ``picture-stale`` it skips a stale frame and takes a fresh one."""
    from pathlib import Path
    from types import SimpleNamespace

    from devkit.xemu import clip, oracle   # macOS's own calls: imported here, as the harness

    sent = []

    def box(reply):   # a halted offscreen sandbox whose display query answers ``reply``
        def qmp(cmd, **a):
            sent.append(cmd)
            if cmd == "screendump":
                Path(a["filename"]).write_bytes(b"")
            return {"return": reply if cmd == oracle.DISPLAY_QUERY else {}}
        return SimpleNamespace(st={"headless": "1", "display_query": True}, w=str(tmp_path), qmp=qmp)
    with pytest.raises(SystemExit, match=f"{oracle.DISPLAY_QUERY} gives no picture-stale"):
        clip.picture(box({"loads": 2, "flip-loads": 2}), tmp_path / "a.png")
    assert sent == [oracle.DISPLAY_QUERY]
    assert clip.picture(box({"picture-stale": True, "loads": 2, "flip-loads": 2}), tmp_path / "b.png") is None
    assert clip.picture(box({"picture-stale": False}), tmp_path / "c.png") == tmp_path / "c.png"
    assert sent.count("screendump") == 1


@pytest.mark.parametrize("release", [pytest.param(gate.USA, marks=pytest.mark.vanilla, id="usa"),
                                     pytest.param(gate.EUROPE, marks=[pytest.mark.vanilla, pytest.mark.europe],
                                                  id="europe")])
def test_xemus_code_check_leaves_out_the_copy_gates_state_a_running_build_writes(release, request):
    """AZ-817's round-2 sitting: main's first frame writes the copy gate's g_main in SHIMS, and xemu's code check
    (boot-build), which left out only the player-model shims' data, refused every default build. The harness reads
    the gate's state from the build: the door's landing's .bss, all seven words the shim writes (the tick's and the
    park's landings reach them through the door and write none of their own); vanilla has none, nor the
    player-model shims' data, and neither has a build without the swap."""
    with iso.Reader(request.getfixturevalue(f"{release.name}_iso")) as r:
        vanilla = r.read(engine.XBE)
    layer = mods.plan(mods.PACKS["qol_alloc_race"], release, {engine.XBE: vanilla})
    built = bytes(compose({engine.XBE: vanilla}, [layer])[0][engine.XBE])
    (lo, hi), = shim_ranges.copy_gate(built)
    with shim_ranges.building(built):
        words = [ports.trampoline_symbol_va(built, shim_ranges.COPY_GATE, f"_g_{name}")
                 for name in ("lock", "main", "parked", "busy", "state", "size", "freed")]
    assert hi - lo == 4 * len(words) and all(lo <= va <= hi - 4 for va in words)
    assert shim_ranges.copy_gate(vanilla) == shim_ranges.player_model(vanilla) == shim_ranges.player_model(built) == []
