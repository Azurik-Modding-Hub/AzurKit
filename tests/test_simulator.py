"""The simulator (``devkit.sim``, Step 4.13a: Modkit's L0-L3, its search and explorer): what each level runs and
judges, on the USA image's XBE (L2) or on synthetic snapshots and XBEs (L3; no game bytes).

What simulator Level 2 can and can't judge (Modkit's Step 2.10).  L2 runs the game's own code on a named fake
state and asserts where the game consumes the value, so it would have caught four of the catalogued patches
whose bytes landed with no in-game effect (the ``azurik-game-reference`` skill).  Replayed from vanilla, each
leaves its L2 measurement at the vanilla value, so the k-times-vanilla check of its behavior test fails:

1.  jump v1: 9.0 -> 9.0·k at the five MOV imm32 sites 0x84ED3, 0x856D4, 0x890EA, 0x89126 and 0x8D322, which set
    air control; the launch speed is the FSQRT at 0x89160;
4.  air control v1: the same five sites; airborne_reinit 0x83F90 rewrites entity+0x140 on every ordinary
    takeoff;
2.  flap v1: the FADD at 0x896EA adds 8.0·k (replayed by scaling the 8.0 it reads, 0x1A25C0); it sits in the
    airborne tick behind the cheat-buttons flag 0x40, and wing_flap never reads it;
10. XBR Editor edits to Flaps that landed in config.xbr's TOC entry 1 (attacks_anims, labelled
    armor_properties_unused until AZ-113: the attacks table, not armor), replayed by overwriting its whole cell
    grid 0x5094-0x6894; the loader 0x3C700 reads the 0x3000 grid.  Its asset-load stub hands over that grid by a
    fixed offset, so this case pins the grid the stub picks; the game's own lookup of config/armor_properties
    doesn't run.

Blind spots are what L2 can't judge.  ``devkit/sim/data/sim_blind_spots.toml`` lists them with the vanilla hash
of each range: a probe may stub only a listed function, and ``Sim`` refuses a build that changes a listed range
unless the test is signed off (:func:`xemu_signoff`) by an xemu session the file lists with that range.  A pass
means "the patched code computes this from this state", not "the game does this".
"""

from __future__ import annotations

import gc
import math
import os
import struct
import typing
from unittest import mock

import pytest

from azurkit.core import facts, gate, iso
from devkit.sim.l2 import (BOOT_TICK, JUMP_INIT, SHIELD_2, STANDING, Boot, PlayerSim, ProbeError, Sim, armor_slots,
                           blind_spots, boot_tick)
from devkit.sim.ports import apply_pack, get_pack, parse_xbe_sections

K = 2.0                    # the slider value each historical patch was tried at
AIR_CONTROL_IMM32 = (0x84ED3, 0x856D4, 0x890EA, 0x89126, 0x8D322)  # MOV [reg+0x140], 9.0
FLAP_V1_ADDEND = 0x1A25C0  # f32 8.0: what the v1 flap FADD at 0x896EA adds
TOC1_GRID = slice(0x5094, 0x6894)  # config.xbr TOC entry 1's 24 x 16 cells (the attacks table)
PRIVATE = 0o600 if os.name == "posix" else 0o666   # a private file's mode bits: owner-only on POSIX; Windows keeps
                                                   # no such mode, only the read-only bit (a writable file: 0o666)


@pytest.fixture(scope="module")
def usa(usa_iso) -> dict[str, bytes]:
    """The USA image's ``default.xbe`` and ``gamedata/config.xbr``."""
    with iso.Reader(usa_iso) as r:
        return {name: bytes(r.read(name)) for name in ("default.xbe", "gamedata/config.xbr")}


def xemu_signoff(session: str):
    """Sign a test off by the xemu session ``session`` (sim_blind_spots.toml's ``[signoffs]``): its run sets
    ``Sim.signoff``, so a build that changes a blind spot that session lists loads (Modkit's marker)."""
    def mark(test):
        test.xemu_signoff = session
        return test
    return mark


@pytest.fixture(autouse=True)
def _xemu_signoff(request, monkeypatch):
    if session := getattr(request.function, "xemu_signoff", None):
        monkeypatch.setattr(Sim, "signoff", session)


def va_to_file(va: int) -> int:
    return facts.of(gate.USA).offset(va)


def _scaled(xbe: bytes, vas: tuple[int, ...], vanilla: float) -> bytes:
    """``xbe`` with the f32 ``vanilla`` at each of ``vas`` times K."""
    out = bytearray(xbe)
    for va in vas:
        assert struct.unpack_from("<f", out, va_to_file(va))[0] == vanilla, hex(va)
        struct.pack_into("<f", out, va_to_file(va), vanilla * K)
    return bytes(out)


def _jump_vz(xbe: bytes) -> float:
    return PlayerSim(xbe).jump().vz


def _air_control(xbe: bytes) -> tuple[float, float]:
    return tuple(PlayerSim(xbe, player).jump().air_control for player in (STANDING, SHIELD_2))


def _flap_next_tick(xbe: bytes) -> float:
    sim = PlayerSim(xbe, SHIELD_2)
    sim.jump()
    sim.flap()
    return sim.fall()


def test_historical_no_effect_patches_fail_the_ratio_checks(usa):
    """Cases 1, 2, 4 and 10 at k = 2: each L2 measurement stays at
    vanilla, so no ratio check passes them."""
    vanilla, config = usa["default.xbe"], usa["gamedata/config.xbr"]
    five_sites = _scaled(vanilla, AIR_CONTROL_IMM32, 9.0)
    toc1 = bytearray(config)
    toc1[TOC1_GRID] = b"\xA5" * len(config[TOC1_GRID])
    for case, measure, before, after in (
            (1, _jump_vz, vanilla, five_sites),
            (4, _air_control, vanilla, five_sites),
            (2, _flap_next_tick, vanilla, _scaled(vanilla, (FLAP_V1_ADDEND,), 8.0)),
            (10, lambda xbr: armor_slots(vanilla, xbr), config, bytes(toc1))):
        assert measure(after) == measure(before), case


@xemu_signoff("xemu-oracle-2026-10-09")
def test_blind_spot_builds_need_an_xemu_signoff(usa):
    """A probe may stub only a listed function.  Vanilla loads, but
    without a sign-off a build that changes any byte of a listed
    blind spot doesn't; and a sign-off unlocks only the spots its
    session lists.  This test's sign-off names the roll and skip-logo
    session, which lists none, so fps_unlock (its solver sites are in
    0x47380) loads only once that session lists 0x47380."""
    vanilla = usa["default.xbe"]
    with pytest.raises(ProbeError, match="stub 0x89060 isn't listed"):
        Sim(vanilla).call(BOOT_TICK, args=(0,), stubs={JUMP_INIT: 0})
    with mock.patch.object(Sim, "signoff", None):
        for spot in blind_spots()[0].values():
            xbe = bytearray(vanilla)
            xbe[va_to_file(spot.va + spot.size - 1)] ^= 0xFF
            with pytest.raises(ProbeError, match=rf"\({spot.va:#x} "):
                Sim(bytes(xbe))
    fps = bytearray(vanilla)
    apply_pack(get_pack("fps_unlock"), fps, {})
    with pytest.raises(ProbeError, match=r"0x47380 .*'xemu-oracle-2026-10-09' doesn't"):
        Sim(bytes(fps))
    with mock.patch.dict(blind_spots()[1], {Sim.signoff: frozenset({0x47380})}):
        Sim(bytes(fps))


def test_the_logo_state_starts_the_logo_movie_and_qol_skip_logo_starts_prophecy_in_its_place(usa):
    """Modkit's behaviour test 14 (Step 2.10): from the logo state 1 one tick of the boot state machine 0x5F620
    starts AdreniumLogo.bik and polls it (state 2); a qol_skip_logo build's shim at 0x5F6E5 starts prophecy.bik in
    the same tick and polls that (state 4), the tick returning with its stack balanced, which a NOP fill or a shim
    with the wrong ``ret N`` breaks (the NOP patch black-screened the game). play_movie_fn and poll_movie are stubs
    (a movie always starts and is still playing)."""
    xbe = bytearray(usa["default.xbe"])
    assert boot_tick(bytes(xbe), 1) == Boot(("AdreniumLogo.bik",), 2)
    apply_pack(get_pack("qol_skip_logo"), xbe, {})
    assert boot_tick(bytes(xbe), 1) == Boot(("prophecy.bik",), 4)

def _slider_ends(s, setting: str) -> float:
    """A slider's value at ``setting``: its default, its track's ends, or a span past each (D23: the ends are
    display hints), held to what its encoding takes (a whole slider's range, D45; config.xbr's int32)."""
    lo, hi = s.slider_min, s.slider_max
    value = {"default": s.default, "min": lo, "max": hi, "below min": lo - (hi - lo),
             "above max": hi + (hi - lo)}[setting]
    if s.whole:
        value = min(max(round(value), s.whole[0]), s.whole[1])
    return value


def test_every_pack_at_its_slider_ends_builds_a_sound_xbe_whose_patched_code_is_well_formed(usa, usa_iso):
    """Modkit's behavior tests 3 and 4 (Steps 2.5 and 2.7) over every pack at once, each slider at its default,
    its track's ends and a span past each: L0 finds the build sound (sections in bounds and apart, the entry point
    in .text, the image size, kernel thunks by ordinal 1..378, TLS in a section; config.xbr parses) and L1 its
    patched code well formed (it decodes, branches land on instructions in mapped code, shims keep the replaced
    callee's ret N, floats are finite, Pentium III only).  L0 flags a thunk slot with bits above its ordinal: the
    loader indexes the export table with the low 31 bits, so bit 16 set on NtClose (187) is ordinal 65723."""
    from azurkit.edits import layer
    from azurkit.tools.mods import PACKS, engine
    from devkit.sim import l1, static

    floats = [s.va for p in PACKS.values() for s in p.sliders()
              if isinstance(s, engine.ParametricPatch) and not s.virtual]
    with iso.Reader(usa_iso) as r:   # and each other file a pack writes (death_realm's d1.xbr)
        files = usa | {name: bytes(r.read(name)) for p in PACKS.values() for name in p.files() if name not in usa}
    for setting in ("default", "min", "max", "below min", "above max"):
        layers = []
        for pack in PACKS.values():
            layers.append(engine.plan(pack, gate.USA, files, {s.name: _slider_ends(s, setting) for s in pack.sliders()},
                                      [c for la in layers for c in la.claims]))
        built, _ = layer.compose(files, layers)
        xbe = bytes(built["default.xbe"])
        assert xbe != usa["default.xbe"] and "SHIMS" in {s["name"] for s in parse_xbe_sections(xbe)[1]}, setting
        assert static.check(xbe, {"gamedata/config.xbr": bytes(built["gamedata/config.xbr"])}) == [], setting
        assert l1.check(usa["default.xbe"], xbe, floats) == [], setting
    thunk = bytearray(usa["default.xbe"])
    struct.pack_into("<I", thunk, va_to_file(0x18F3A0), 0x80000000 | 0x10000 | 187)
    assert static.check(bytes(thunk)) == ["kernel thunk 0x18F3A0 imports ordinal 65723, not 1..378"]


def test_l1_and_l2_refuse_a_europe_xbe_by_name():
    """Step RG.5 (D146): the simulator's VAs, stubs and blind spots are
    the USA release's, so L1 and L2 refuse a Europe XBE (told by its
    kernel-thunk address) naming the release, instead of judging
    Europe's code at USA addresses."""
    from devkit.sim import l1

    europe = bytearray(0x200)
    europe[:4] = b"XBEH"
    struct.pack_into("<I", europe, 0x158, facts.of(gate.EUROPE).thunks ^ facts.THUNK_KEY)
    for run in (lambda: l1.check(bytes(europe), bytes(europe)), lambda: Sim(bytes(europe))):
        with pytest.raises(ValueError, match="USA release only; this XBE is the Europe release"):
            run()


def _l3_snapshot(tmp_path, code: dict[int, bytes], meta: dict, regs: dict | None = None, window: bool = False):
    """A synthetic L3 snapshot (no game bytes): ``code`` at its VAs; the player entity 0x100000 (its
    scheduler 0x100800, event time 12.5, velocity (0.5, 0, -1), critter 0x103000 in cell 3 of the world's cells
    0x102000, HP 200 of 250, body centre (5, 6, 7));
    the scene 0x101000 with pd 0x101100 (the critter's too), request block 0x101200, world 0x101300, armor
    manager 0x101400 (its slot 0x101500: Flaps 2), inventory 0x101600 (element levels 1, 2, 0, 3) and one latch
    "Gate" = 1 (map 0x101800, head 0x101820, node 0x101840); ControllerState[0] (active index 4); the page
    tables' self-map over all of it.  With ``window``, its high pages are a RAM window (64 MiB at 0x80000000,
    zero but for ``code``'s), else each a run of its own."""
    from devkit.sim import l3

    ent, crit = 0x100000, 0x103000
    pages = {va: bytearray(0x1000) for va in (0x8C000, 0x85000, 0x18F000, 0x100000, 0x101000, 0x102000, crit,
                                             0x198000, 0x1A7000, 0x1BF000, 0x37B000, 0x38C000, 0x390000,
                                             l3.PDE_BASE, l3.PTE_BASE)}
    for va, b in code.items():
        pages.setdefault(va & ~0xFFF, bytearray(0x1000))[va & 0xFFF:(va & 0xFFF) + len(b)] = b
    struct.pack_into("<I", pages[l3.PDE_BASE], 0, 0x1001)
    for va in pages:
        if va < 0x400000:
            struct.pack_into("<I", pages[l3.PTE_BASE], (va >> 12) * 4, va | 1)
    for va, fmt, *v in ((ent + 0x0C, "<I", 0x100800), (ent + 0x18, "<d", 12.5), (ent + 0x20, "<I", crit),
                        (ent + 0x24, "<3f", 0.5, 0.0, -1.0), (ent + 0x40, "<I", 0x3000),   # a size to allocate
                        (crit + 0x154, "<I", 0x101100),
                        (crit + 0x158, "<I", 0x102000 + 3 * 0xB4), (crit + 0x15C, "<3f", 5.0, 6.0, 7.0),
                        (crit + 0x210, "<2i", 200, 250), (l3.ACTIVE_PAD, "<I", 4), (l3.SCENE_PTR, "<I", 0x101000),
                        (0x10102C, "<I", 0x101100), (0x1011D4, "<I", 0x101300), (0x1011D8, "<I", 0x101200),
                        (0x101328, "<I", 0x102000), (0x1011CC, "<I", 0x101400), (0x1011E0, "<2I", 0x101600, 0x101800),
                        (0x101420, "<I", 0x101500), (0x101538, "<i", 2), (0x101604, "<4i", 1, 2, 0, 3),
                        (0x101800, "<I", 0x101820), (0x101824, "<I", 0x101840), (0x101850, "<5s", b"Gate"),
                        (0x1018A0, "<I", 0x1018B0), (0x1018B0, "<I", 1)):
        struct.pack_into(fmt, pages[va & ~0xFFF], va & 0xFFF, *v)
    path = tmp_path / "s.l3snap"
    def read(va, n):   # page by page: a run spans several
        return b"".join(bytes(pages.get(p & ~0xFFF, bytes(0x1000))[max(va, p) & 0xFFF:][:min(va + n, p + 0x1000)
                                                                               - max(va, p)])
                        for p in range(va & ~0xFFF, va + n, 0x1000))
    high = [(va, 0x1000, read) for va in sorted(pages) if va >= l3.HIGH and va not in (l3.PDE_BASE, l3.PTE_BASE)]
    info = l3.write_snapshot(read, path, {"fs_base": 0x80035BDC, **(regs or {})},
                             {"entity": ent, "at": "update", **meta},
                             [(0x80000000, 0x4000000, read)] if window else high)
    return path, info


def _rel(src: int, dst: int) -> bytes:
    return struct.pack("<i", dst - (src + 5))


def _l3_walker(folder, code=None, **meta):
    """A synthetic snapshot ``s`` in ``folder`` (more metadata: ``meta``; more code by VA: ``code``) whose player
    update moves the body centre's x by the stick's y, sets the state to the Y latch from before the tick (latching
    a held Y), consumes a place request and runs an input builder that copies the camera direction it reads at
    0x85276 to entity+0x60.  The player also stands in state 0's timer 0.25 on a 0.8 slope (the contact normal) with
    a fall reference of 3.5, in animation 9, with the gauge at 0.6 of a Level 3 slot (Step TD.0's fields)."""
    upd, ib = 0x8C230, 0x85270
    body = bytes.fromhex(
        "d9059cbe3700" "8b4120" "d8805c010000" "d9985c010000"  # body x += stick y
        "0fb615e3be3700" "899194000000"                         # state = the Y latch before the tick
        "833dbcbe370000" "7407" "c605e3be370001"                # Y down: latch it
        "c7050812100000000000")                                 # [R+8] = 0 (the place request consumed)
    body += b"\xe8" + _rel(upd + len(body), ib)
    body += b"\xe9" + _rel(upd + len(body), 0x8C3F1)
    builder = bytes.fromhex("83ec20" "909090"                   # 0x85276: the camera direction
                            "8b542414" "895160" "8b542418" "895164" "83c420" "c3")   # -> ent+0x60, +0x64
    fields = {0x10009C: struct.pack("<f", 0.25), 0x1000B8: struct.pack("<3f", 0.0, 0.6, 0.8),
              0x100164: struct.pack("<f", 2.25), 0x100168: struct.pack("<f", 3.5), 0x103200: struct.pack("<i", 9),
              0x101424: struct.pack("<f", 0.6), 0x101508: struct.pack("<i", 3)}
    return _l3_snapshot(folder, {upd: body, 0x8C3F1: b"\xc3", ib: builder, **fields, **(code or {})},
                        {"label": "s", **meta})[0]


class _ReachX:
    """A goal the pool's workers build by name: the body centre's x at least ``x``, guided straight ahead."""
    settle = 0

    def __init__(self, x: float):
        self.x = x

    def reached(self, r):
        return r.pos[0] >= self.x

    def cost(self, r):
        return max(0.0, self.x - r.pos[0]) / 7

    def toward(self, r):
        return 0.0, False

    def cell(self, r):
        return (round(r.pos[0] * 4), r.state)

    def zone(self, r):             # the explorer's guide: no zones
        return None


def _l3_xbe(text: bytes, ordinals: list[int], extra=()) -> bytes:
    """A stand-in XBE (no game bytes) for :func:`_l3_snapshot`: ``.text`` = ``text`` at 0x8C000 and ``.rdata``
    at 0x18F000, both executable and read-only, the kernel thunk table at 0x18F400 importing ``ordinals``, then
    each ``extra`` section ``(name, va, data, flags)``."""
    base, x = 0x10000, bytearray(0x3000)
    x[:4] = b"XBEH"
    struct.pack_into("<I", x, 0x104, base)
    struct.pack_into("<I", x, 0x10C, 0x200000)
    struct.pack_into("<II", x, 0x11C, 2 + len(extra), base + 0x200)
    struct.pack_into("<I", x, 0x158, 0x18F400 ^ facts.THUNK_KEY)
    secs = [(b".text", 0x8C000, 0x6, 0x1000, 0x1000), (b".rdata", 0x18F000, 0x6, 0x2000, 0x1000)]
    for name, va, data, flags in extra:
        secs.append((name.encode(), va, flags, len(x), len(data)))
        x += data
    for i, (name, va, flags, raw, size) in enumerate(secs):
        struct.pack_into("<6I", x, 0x200 + 56 * i, flags, va, size, raw, size, base + 0x400 + 8 * i)
        x[0x400 + 8 * i:0x400 + 8 * i + len(name)] = name
    x[0x1000:0x2000] = text
    for i, o in enumerate(ordinals):
        struct.pack_into("<I", x, 0x2400 + 4 * i, 0x80000000 | o)
    return bytes(x)


def test_l3s_contiguous_pool_lies_inside_the_ram_window_a_26_bit_physical_address_maps_back_to(tmp_path):
    """AZ-850 (Step 4.83a, the f2 a3191 hunt's option A): D3D keeps a contiguous resource's data as a 26-bit
    physical address and reads it back OR 0x80000000, so L3's pool, at 0x8C000000 outside the RAM, wrote a texture
    over the kernel image (over L3's own stub page: unmapped at RtlEnterCriticalSection).  On a snapshot holding
    the RAM window, contiguous memory comes from its PFN database's free pages: a step that allocates 0x3000, 0x1000
    and 0x16000 bytes, fills the third through its 26-bit address, frees the second and allocates a page again,
    then enters a critical section gets bases that are their own 26-bit addresses on free pages (the freed one
    again), its stores at the base, and returns; a reset gives the pages and the pool back.  On a snapshot with no
    window, a step that reads 0x83000000 (a zero page mapped) and then allocates gets a run past that page (one
    mapped over it failed)."""
    from devkit.sim.l3 import L3, read_snapshot

    ent, upd, alloc, free, enter = 0x100000, 0x8C230, 0x80016000, 0x80016100, 0x80023120
    call = {k: b"\xff\x15" + struct.pack("<I", 0x18F424 + 4 * i) for i, k in enumerate(("alloc", "enter", "free"))}
    code = (bytes.fromhex("53" "89cb" "6800300000") + call["alloc"] + bytes.fromhex("894344" "6800100000")
            + call["alloc"] + bytes.fromhex("894348" "6800600100") + call["alloc"] + bytes.fromhex(
                "89434c" "57" "89c7" "81e7ffffff03" "81cf00000080"      # edi = (base & 0x3FFFFFF) | 0x80000000
                "b900580000" "b85a5a5a5a" "fc" "f3ab" "5f" "ff7348")    # 0x16000 bytes of 0x5A; free the second
            + call["free"] + bytes.fromhex("6800100000") + call["alloc"] + bytes.fromhex("894350" "6800201000")
            + call["enter"] + b"\x5b")
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    pfn = struct.pack("<16384I", *(0 if 0x1000 <= k < 0x1040 else 1 for k in range(16384)))   # 64 free pages
    window = {0x83FF0000 + o: pfn[o:o + 0x1000] for o in range(0, len(pfn), 0x1000)}   # its PFN database
    path, _ = _l3_snapshot(tmp_path, {upd: code, 0x8C3F1: b"\xc3", 0x18F424: struct.pack("<3I", alloc, enter, free),
                                      **window}, {}, window=True)
    sim = L3(read_snapshot(path), {alloc: "MmAllocateContiguousMemory", free: "MmFreeContiguousMemory",
                                   enter: "RtlEnterCriticalSection"})
    for _ in range(2):
        sim.step()
        bases = [sim.u32(ent + o) for o in (0x44, 0x48, 0x4C, 0x50)]
        runs = sorted(zip(bases[:3], (0x3000, 0x1000, 0x16000)))
        assert all(b == (b & 0x3FFFFFF) | 0x80000000 and 0x81000000 <= b and b + n <= 0x81040000 for b, n in runs)
        assert all(a + n <= b for (a, n), (b, _) in zip(runs, runs[1:])) and bases[3] == bases[1]
        assert sim.read(bases[2], 0x16000) == b"\x5a" * 0x16000 and not sim.taint
        sim.reset()
        assert sim.read(bases[2], 0x16000) == bytes(0x16000)
    assert sim.kernel_calls == {"MmAllocateContiguousMemory": 8, "MmFreeContiguousMemory": 2}
    code = bytes.fromhex("53" "89cb" "a100000083" "6800100000") + call["alloc"] + bytes.fromhex("894344" "5b")
    (plain := tmp_path / "plain").mkdir(mode=0o700)
    path, _ = _l3_snapshot(plain, {upd: code + b"\xe9" + _rel(upd + len(code), 0x8C3F1), 0x8C3F1: b"\xc3",
                                   0x18F424: struct.pack("<I", alloc)}, {})
    sim = L3(read_snapshot(path), {alloc: "MmAllocateContiguousMemory"})
    sim.step()
    assert sim.u32(ent + 0x44) == 0x83001000 and sim.read(0x83001000, 0x1000) == bytes(0x1000)


def test_l3_snapshot_store_and_a_step_with_the_scheduler_clock_allocation_and_fs(tmp_path):
    """Steps X.5-X.6, X.10 (D168, D170): a snapshot read through the page tables' self-map round-trips with its
    metadata, mode 0600 (the store's refusal and the formats: test_xemu_harness); a step runs the player update
    with the scheduler's now set from the event time entity+0x18, NtAllocateVirtualMemory mapping a new region and
    FS on the KPCR, and a reset unmaps that region so the rerun allocates the same one."""
    from unicorn import UcError

    from devkit.sim.l3 import L3, read_meta, read_snapshot

    ent, kernel = 0x100000, 0x80016000
    upd = 0x8C230
    code = bytes.fromhex(
        "53" "89cb" "6a04" "6800200000" "8d4340" "50" "6a00" "8d4344" "50"  # NtAllocateVirtualMemory(
        "ff1524f41800"                                    # &ent+0x44, 0, &ent+0x40, reserve, rw)
        "8b4344" "c70034120000"                           # *base = 0x1234
        "8b430c" "dd4010" "dd5b50"                        # ent+0x50 = sched now (f64)
        "64a128000000" "894358" "5b")                     # ent+0x58 = fs:[0x28]
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)     # out through the update's RET
    store_dir = tmp_path / "store"
    store_dir.mkdir(mode=0o700)
    path, info = _l3_snapshot(store_dir, {upd: code, 0x8C3F1: b"\xc3", 0x18F424: struct.pack("<I", kernel)},
                              {"level": "levels/water/w1"})
    assert (info["pages"], info["runs"]) == (13, 10)
    assert os.name != "posix" or path.stat().st_mode & 0o777 == 0o600   # modes say nothing on Windows
    assert read_meta(path) == {"entity": ent, "at": "update", "level": "levels/water/w1"}
    snap = read_snapshot(path)
    assert snap.meta == read_meta(path) and [va for va, _ in snap.runs][:3] == [0x85000, 0x8C000, 0x100000]

    sim = L3(snap, {kernel: "NtAllocateVirtualMemory"})
    sim.step()
    base = sim.u32(ent + 0x44)
    assert base and sim.u32(base) == 0x1234 and sim.u32(ent + 0x40) == 0x3000
    assert struct.unpack("<d", sim.read(ent + 0x50, 8))[0] == 12.5
    assert sim.kernel_calls == {"NtAllocateVirtualMemory": 1}
    sim.reset()
    with pytest.raises(UcError):
        sim.read(base, 4)
    sim.step()
    assert sim.u32(ent + 0x44) == base and sim.u32(base) == 0x1234


def test_a_cleanup_never_deletes_a_snapshot_the_reach_engine_a_running_run_or_a_proof_starts_from(
        tmp_path, monkeypatch, capsys):
    """AZ-720 (Step X.83): D658's cleanup deleted the start a running reach run read by its bare label and every
    start ``proofs.jsonl`` names.  The hold keeps every snapshot in ``reach-live`` and its ``reach-live-*`` clones
    (and, Step 4.77a, in the compact conformance corpus's ``conformance-live``), each one a running command line
    names (a bare label or a file's path) and each one a checkout's ``proofs.jsonl`` starts from; a check of a
    folder or the store names each held one under it, and a loose one is free.  The CLI's check, like prune's, reads
    every worktree's ``proofs.jsonl`` (the review's D1: it read only its own)."""
    import json
    import subprocess

    from devkit.sim import l3_hold
    from devkit.sim.l3_hold import PROOFS, blocking, held, worktrees

    store = tmp_path / "store"
    for rel in ("reach-live/r216c-w1-k0-1.l3snap", "reach-live-hold-2026-10-27/r216c-w1-k0-1.l3snap",
                "x7/x7-w1-k0-205806.l3snap", "x7/x99-proof-k0-140435.l3snap", "td1/by-path.l3snap",
                "reach-live-old.l3snap", "x7/loose-k0-1.l3snap", "conformance-live/cf-w1-t.l3snap"):
        (store / rel).parent.mkdir(parents=True, exist_ok=True)
        (store / rel).write_bytes(b"")
    checkout, lane = tmp_path / "main", tmp_path / "lanes" / "x.99"
    subprocess.run(["git", "init", "-q", str(checkout)], check=True, timeout=60)
    subprocess.run(["git", "-C", str(checkout), "worktree", "add", "-q", "--orphan", str(lane)], check=True, timeout=60)
    (lane / PROOFS).parent.mkdir(parents=True)
    (lane / PROOFS).write_text(json.dumps({"start": {"snapshot": {"label": "x99-proof-k0-140435"}}}) + "\nnot json\n",
                               encoding="utf-8")
    commands = ["nice -n 19 python scripts/reach_engine.py run w1 --plan a --snapshot x7-w1-k0-205806 --workers 16",
                f"python probe.py --start={store}/td1/by-path.l3snap"]

    holds = held(store, worktrees(checkout), commands)
    assert {p.relative_to(store).as_posix(): why.split(" ")[0] for p, why in holds.items()} == {
        "reach-live/r216c-w1-k0-1.l3snap": "in", "reach-live-hold-2026-10-27/r216c-w1-k0-1.l3snap": "in",
        "x7/x7-w1-k0-205806.l3snap": "named", "td1/by-path.l3snap": "named", "x7/x99-proof-k0-140435.l3snap": "a",
        "conformance-live/cf-w1-t.l3snap": "in"}
    assert holds[store / "conformance-live" / "cf-w1-t.l3snap"] == ("in conformance-live/ (the compact conformance "
                                                                     "corpus's starts)")
    assert sorted(p.name for p, _ in blocking([store / "x7"], holds)) == ["x7-w1-k0-205806.l3snap",
                                                                        "x99-proof-k0-140435.l3snap"]
    assert len(blocking([store], holds)) == 6
    assert blocking([store / "x7" / "loose-k0-1.l3snap", store / "reach-live-old.l3snap"], holds) == []
    monkeypatch.setattr(l3_hold, "CHECKOUT", checkout)
    monkeypatch.setattr(l3_hold, "command_lines", lambda: commands)   # ps -ww is POSIX's; held() pins the rule
    assert l3_hold.main(["--store", str(store), "--check", str(store / "x7" / "x99-proof-k0-140435.l3snap")]) == 1
    assert os.path.join("lanes", "x.99", "") in capsys.readouterr().out


def test_a_hold_check_holds_a_snapshot_under_any_spelling_of_its_path(tmp_path):
    """Step 4.42d: the check compares paths by file identity, not spelling, so the store or a folder in it asked in
    another letter case or through macOS's ``/System/Volumes/Data`` firmlink holds what its own spelling does (a
    string compare answered 0 held, and deleting that path would lose them). One rule on every OS: a spelling that
    names the folder (a case-blind disk, the firmlink) holds its snapshot, one that names nothing holds none."""
    from pathlib import Path

    from devkit.sim.l3_hold import blocking, held

    store = tmp_path / "store"
    (store / "reach-live").mkdir(parents=True)
    (store / "reach-live" / "r1-w1-k0-1.l3snap").write_bytes(b"")
    holds = held(store, (), [])
    for spelling in (store, store / "reach-live", store / "Reach-Live", store.parent / "STORE" / "REACH-LIVE",
                     Path("/System/Volumes/Data" + str(store.resolve()))):
        assert len(blocking([spelling], holds)) == (1 if spelling.exists() else 0), spelling


def test_l3_snapshot_reads_its_pages_from_one_physical_ram_dump_through_the_page_tables_it_holds(tmp_path):
    """Step X.22: ``ram_reader`` reads virtual memory out of a dump of guest RAM (the fork build's QMP
    xemu-dump-ram) through the page directory and tables in the dump itself: pages contiguous in VA but not in
    RAM, a 4 MiB page, the page tables' self-map; a frame no RAM backs goes to the gdbstub, a page that isn't
    present fails as an E14 does.  A snapshot written through it is the one the live (gdbstub) view writes."""
    from devkit.sim import l3

    ram, pd = bytearray(0x800000), 0x1000
    pages = {0x10000: 0x5000, 0x11000: 0x3000, 0x20000: 0x900000}   # VA -> frame (0x900000: past the dump)
    struct.pack_into("<3I", ram, pd, 0x2001, 0x400081, 0)            # PDE 0: a table at 0x2000; PDE 1: 4 MiB
    struct.pack_into("<I", ram, pd + 4 * (l3.PDE_BASE >> 22), pd | 1)   # the self-map
    for va, pa in pages.items():
        struct.pack_into("<I", ram, 0x2000 + 4 * (va >> 12), pa | 1)
    for pa in (0x3000, 0x5000):
        ram[pa:pa + 0x1000] = bytes([pa >> 12]) * 0x1000
    ram[0x400000:] = bytes(range(256)) * 0x4000
    mmio = bytes([0x99]) * 0x1000
    view = {**{va: bytes(ram[pa:pa + 0x1000]) for va, pa in pages.items() if pa < len(ram)}, 0x20000: mmio,
            l3.PDE_BASE: bytes(ram[pd:pd + 0x1000]), l3.PTE_BASE: bytes(ram[0x2000:0x3000]),
            **{0x400000 + o: bytes(ram[0x400000 + o:0x401000 + o]) for o in range(0, 0x400000, 0x1000)}}

    def live(va, n):   # the gdbstub's view, page by page
        out = b""
        while n:
            k = min(n, 0x1000 - (va & 0xFFF))
            if va & ~0xFFF not in view:
                raise OSError(f"read {va:#x}: b'E14'")
            out += view[va & ~0xFFF][va & 0xFFF:(va & 0xFFF) + k]
            va, n = va + k, n - k
        return out

    read = l3.ram_reader(ram, pd, lambda va, n: live(va, n))
    for va, n in ((0x10FF0, 0x20), (0x400123, 0x2000), (0x20004, 8), (l3.PDE_BASE, 0x1000), (l3.PTE_BASE, 0x1000)):
        assert read(va, n) == live(va, n)
    for reader, va in ((read, 0x30000), (l3.ram_reader(ram, pd), 0x20000)):
        with pytest.raises(OSError):
            reader(va, 4)
    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    a, b = (l3.write_snapshot(r, store / f"{n}.l3snap", {}) for n, r in (("dump", read), ("live", live)))
    assert a == b and a["pages"] == 3 + 1024
    assert (store / "dump.l3snap").read_bytes() == (store / "live.l3snap").read_bytes()


def test_l3_a_code_poke_runs_the_new_bytes_and_a_reset_the_old(tmp_path):
    """Step X.7 (the engine review's 2.6 and 7.1): Unicorn 2.1.4 keeps running code it translated before a host
    write, so ``L3.write`` and ``reset`` drop the translations of what they rewrite: a poke of the update's
    immediate takes effect on the next step and a reset brings the old code back."""
    from devkit.sim.l3 import L3, read_snapshot

    ent, upd = 0x100000, 0x8C230
    code = bytes.fromhex("c7405011000000")                    # mov [eax+0x50], 0x11  (ECX = entity; EAX := ECX first)
    code = bytes.fromhex("89c8") + code + b"\xe9" + _rel(upd + 2 + 7, 0x8C3F1)
    store_dir = tmp_path / "store"
    store_dir.mkdir(mode=0o700)
    path, _ = _l3_snapshot(store_dir, {upd: code, 0x8C3F1: b"\xc3"}, {})
    sim = L3(read_snapshot(path), {})
    sim.step()
    assert sim.u32(ent + 0x50) == 0x11
    sim.write(upd + 5, b"\x22")                               # the immediate's low byte, after the code has run
    sim.step()
    assert sim.u32(ent + 0x50) == 0x22
    sim.reset()
    sim.step()
    assert sim.u32(ent + 0x50) == 0x11


def test_l3_a_runaway_step_still_stops_and_the_critical_sections_run_unhooked(tmp_path):
    """Step X.42: arming a step's timeout only stores its deadline (under a lock no thread waits on), and the
    watchdog's thread, looking every period, stops a step that never returns: ``L3Error`` within its timeout and a
    period, the watchdog disarmed.  RtlEnterCriticalSection and RtlLeaveCriticalSection run as guest code at their
    kernel addresses: EAX 0, the argument popped, no hook (no ``kernel_calls``), no taint."""
    import time

    from devkit.sim.l3 import L3, L3Error, read_snapshot

    ent, upd, kern = 0x100000, 0x8C230, 0x80016000
    code = bytes.fromhex("50" "ff1524f41800"                # RtlEnterCriticalSection(entity)  (EAX = ECX here)
                         "89c8" "51" "ff1528f41800"         # RtlLeaveCriticalSection(entity), EAX nonzero before
                         "894158")                          # ent+0x58 = EAX
    code = bytes.fromhex("89c8") + code + b"\xe9" + _rel(upd + 2 + len(code), 0x8C3F1)
    d = tmp_path / "store"
    d.mkdir(mode=0o700)
    path, _ = _l3_snapshot(d, {upd: code, 0x8C3F1: b"\xc3", 0x18F424: struct.pack("<2I", kern, kern + 0x100),
                               ent + 0x58: b"\xff" * 4}, {})
    sim = L3(read_snapshot(path), {kern: "RtlEnterCriticalSection", kern + 0x100: "RtlLeaveCriticalSection"})
    row = sim.step()
    assert (sim.u32(ent + 0x58), sim.kernel_calls, row.taint) == (0, {}, frozenset())
    sim.write(upd, b"\xeb\xfe")                               # jmp $: a runaway
    t0 = time.monotonic()
    with pytest.raises(L3Error, match="did not return within 200000 us"):
        sim.step(timeout_us=200_000)
    assert time.monotonic() - t0 < 5.0 and sim._wd.armed is None


def test_l3_refuses_another_builds_code_and_taints_what_it_does_not_model(tmp_path):
    """Step X.10: a snapshot whose code isn't the given XBE's is refused naming the section (the thunk slots the
    kernel filled aside); each step starts from the snapshot's MXCSR; and a run that reads what L3 doesn't model
    is tainted, row by row and in its saved states: a file read (zeros), a kernel clock (a data export, read
    through its thunk), an RDTSC (a virtual clock instead of host time), a high page (a zero page; its reader)
    and a kernel call L3 only stubs."""
    from devkit.sim.l3 import L3, read_snapshot

    upd, kern = 0x8C230, 0x80016000
    slot = {n: 0x18F400 + 4 * i for i, n in enumerate(("NtReadFile", "KeTickCount", "KeSetEvent"))}
    cases = [(b"\x6a\x00" * 8 + b"\xff\x15" + struct.pack("<I", slot["NtReadFile"]), {"read"}),
             (b"\xa1" + struct.pack("<I", slot["KeTickCount"]) + b"\x8b\x00", {"time"}),
             (b"\x0f\x31", {"rdtsc"}),
             (b"\xa1\x00\x00\x00\xfd", {f"high:{upd:#x}"}),
             (b"\x6a\x00" * 3 + b"\xff\x15" + struct.pack("<I", slot["KeSetEvent"]), {"kernel:KeSetEvent"}),
             (b"\x0f\xae\x1d" + struct.pack("<I", 0x100070), set())]          # stmxcsr [entity+0x70]
    for i, (code, taint) in enumerate(cases):
        code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
        thunks = {va: struct.pack("<I", kern + 0x10 * k) for k, va in enumerate(slot.values())}
        d = tmp_path / str(i)
        d.mkdir(mode=0o700)
        path, _ = _l3_snapshot(d, {upd: code, 0x8C3F1: b"\xc3", **thunks}, {}, {"mxcsr": 0x1FC0})
        snap = read_snapshot(path)
        xbe = _l3_xbe(bytes(dict(snap.runs)[0x8C000]), [219, 156, 145])
        sim = L3(snap, xbe)
        row = sim.step()
        assert (row.taint, sim.taint) == (frozenset(taint), taint), i
        if i == 0:
            state = sim.save()
            sim.reset()
            assert not sim.taint and sim.step().taint == {"read"}
            sim.reset(state)
            assert sim.taint == {"read"}
    assert sim.u32(0x100070) == 0x1FC0
    with pytest.raises(ValueError, match="the snapshot's .text differs from the XBE's in 1 bytes"):
        L3(snap, xbe[:0x1235] + b"\x01" + xbe[0x1236:])


def test_l3_names_each_fault_by_kind_and_site_and_each_kernel_taint_by_its_game_caller_and_file(tmp_path):
    """Step X.52: an ``L3Error`` names its site (a game assert by file and line, an unmapped access, a runaway by
    EIP, a player update that didn't run) and keeps it across a process boundary; a search's result tallies the
    rollouts each site ended.  A kernel call L3 doesn't model taints the run with its first caller in the game's own
    code (an EBP walk past the XAPI wrapper that made it and the C-library frame that called that) and, for
    NtCreateFile, the file it opens, kept in the run's saved states."""
    import pickle

    from devkit.sim.l3 import L3, L3Error, read_snapshot
    from devkit.sim.l3_search import Limits, search

    upd, crt, wrap, kern, oa = 0x8C230, 0xE9000, 0xE1000, 0x80016000, 0x101A00
    name = b"\\Device\\Harddisk0\\Partition1\\TDATA\\x52.bin"
    body = b"\xe8" + _rel(upd, crt)                                   # the update calls the C library (fopen's kind)
    body += b"\xe9" + _rel(upd + len(body), 0x8C3F1)
    fopen = bytes.fromhex("55" "89e5") + b"\xe8" + _rel(crt + 3, wrap) + bytes.fromhex("89ec" "5d" "c3")   # -> XAPI
    wrapper = (bytes.fromhex("55" "89e5") + b"\x6a\x00" * 6           # push ebp; mov ebp, esp; 6 arguments
               + b"\x68" + struct.pack("<I", oa) + b"\x6a\x00" * 2    # ObjectAttributes, DesiredAccess, FileHandle
               + bytes.fromhex("ff1524f41800" "89ec" "5d" "c3"))      # call [NtCreateFile]; leave; ret
    code = {upd: body, 0x8C3F1: b"\xc3", crt: fopen, wrap: wrapper, 0x18F424: struct.pack("<I", kern),
            0xA9000: b"\xc3", oa: struct.pack("<3I", 0, oa + 0x10, 0),     # OBJECT_ATTRIBUTES, its ANSI_STRING
            oa + 0x10: struct.pack("<2HI", len(name), len(name) + 1, oa + 0x20), oa + 0x20: name, oa + 0x80: b"t.cpp\0"}
    d = tmp_path / "store"
    d.mkdir(mode=0o700)
    path, _ = _l3_snapshot(d, code, {})
    sim = L3(read_snapshot(path), {kern: "NtCreateFile"})
    row = sim.step()
    want = {"kernel:NtCreateFile": {f"{upd + 5:#x} {name.decode()}"}}
    assert row.taint == {"kernel:NtCreateFile"} and sim.taint_at == want
    state = sim.save()
    sim.reset()
    assert sim.taint_at == {}
    sim.reset(state)
    assert sim.taint_at == want
    errs = []
    for poke, site, timeout in ((b"\xa1\x00\x00\x50\x00", f"unmapped@{upd:#x}", None),     # mov eax, [0x500000]
                                (b"\xeb\xfe", f"runaway@{upd:#x}", 200_000),                 # jmp $
                                (b"\xc3", "no player update", None),                         # ret: no update's RET
                                (b"\x6a\x07\x68" + struct.pack("<I", oa + 0x80) + b"\xe8" + _rel(upd + 7, 0xA9000),
                                 "assert t.cpp:7", None)):                                   # the game asserts
        sim.reset()
        sim.write(upd, poke)
        with pytest.raises(L3Error) as e:
            sim.step(timeout_us=timeout)
        assert e.value.site == site and pickle.loads(pickle.dumps(e.value)).site == site
        errs.append(e.value)

    class Faulting(_Toy):          # each of the first four jumps raises one of those errors
        def step(self, pad):
            if "y" in pad.buttons and errs:
                raise errs.pop(0)
            return super().step(pad)
    sites = [e.site for e in errs]
    res = search(Faulting(), Faulting().save(), _ToyRow((0.0, 0.0, 1.0), 0, 200), _ToyGoal(),
                 Limits(steps=20_000, ticks=300, seg=4, hold=3), cam=1.2, seed=1)
    assert res.faults == 4 and res.summary()["fault_sites"] == dict.fromkeys(sorted(sites), 1)


def test_a_branch_that_takes_a_level_exit_ends_there_with_no_fault_or_taint_and_the_verdict_counts_it(tmp_path):
    """Step X.52b: a levelSwitch's fire (0x6F050, the switch in EDI) is on its step's row (``Row.exit``: the level
    and movie it posts), the tick run to its end, and in ``L3.fires`` until a reset; a step that reaches the level's
    unload 0x542E0 with flag 0 (a level exit) stops at its entry (``LevelExit``, site ``level exit``: nothing after
    it runs, nothing taints), with flag 1 (a death) it runs on.  A search and the explorer end a branch on a fire's
    row (the goal tests it first) or at that stop, count it by the level it loads, never as a fault or a taint,
    and a miss's verdict names those branches."""
    from devkit.sim import l3, l3_explore as X
    from devkit.sim.l3 import L3, LevelExit, read_snapshot
    from devkit.sim.l3_search import Limits, exits_text, search

    upd, ls, scene, mark = 0x8C230, 0x101A00, 0x101000, bytes.fromhex("c7055800100001000000")   # [ent+0x58] = 1
    calls = {"fire": (b"\xbf" + struct.pack("<I", ls), l3.FIRE),                     # mov edi, switch; call FIRE
             "exit": (b"\x6a\x00\x68" + struct.pack("<I", scene), l3.UNLOAD),        # UNLOAD(scene, 0)
             "death": (b"\x6a\x01\x68" + struct.pack("<I", scene), l3.UNLOAD)}       # UNLOAD(scene, 1)
    got = {}
    for name, (pre, to) in calls.items():
        body = pre + b"\xe8" + _rel(upd + len(pre), to) + mark
        body += b"\xe9" + _rel(upd + len(body), 0x8C3F1)
        d = tmp_path / name
        d.mkdir(mode=0o700)
        path, _ = _l3_snapshot(d, {upd: body, 0x8C3F1: b"\xc3", l3.FIRE: b"\xc3", l3.UNLOAD: b"\xc2\x08\x00",
                                   ls + 0x18: struct.pack("<2I", 0, ls + 0x40), ls + 0x40: b"levels/x\0"}, {})
        sim = L3(read_snapshot(path), {})
        try:
            row = sim.step()
            got[name] = (row.exit, list(sim.fires), sim.u32(0x100058))
        except LevelExit as e:
            got[name] = (e.site, sorted(sim.taint), sim.u32(0x100058))
        sim.reset()
        assert sim.fires == []
    assert got == {"fire": (("levels/x", None), [(0, "levels/x", None)], 1), "exit": ("level exit", [], 0),
                   "death": (None, [], 1)}

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        hp: int
        zone: str | None = None
        flaps: int = 0
        exit: tuple | None = None

    class Leaving(_Toy):        # east of x = 1 a levelSwitch fires; west of x = -0.3 the step reaches the unload
        def step(self, pad):
            r = super().step(pad)
            if r.pos[0] < -0.3:
                raise LevelExit("planted")
            return Row(*r, exit=("levels/x", None) if r.pos[0] > 1.0 else None)

    class East(_ToyGoal):       # x at least ``x``, guided east (the player faces (-sin h, cos h))
        settle = 0

        def __init__(self, x):
            self.x = x

        def reached(self, r):
            return r.pos[0] >= self.x

        def cost(self, r):
            return max(0.0, self.x - r.pos[0]) / 7

        def toward(self, r):
            return -math.pi / 2, False

        def zone(self, r):
            return None
    row0, lim = _ToyRow((0.0, 0.0, 1.0), 0, 200), Limits(steps=3000, ticks=300, seg=4, hold=3)
    sim = Leaving()
    assert search(sim, sim.save(), row0, East(1.2), lim, seed=1).reached     # the fire's row is in the goal
    res = search(sim, sim.save(), row0, East(5.0), lim, seed=1)
    assert not res.reached and res.faults == 0 and not res.taint and set(res.exits) == {"levels/x", "unload"}
    assert res.why == f"the step budget ran out; {exits_text(res.exits)}" and res.summary()["exits"] == res.exits
    ex = X.explore(sim, sim.save(), row0, East(5.0), X.Limits(steps=3000), seed=1)
    assert not ex.found and ex.faults == 0 and not ex.taint and set(ex.exits) == {"levels/x", "unload"}
    n = sum(ex.exits.values())
    assert X._verdict([ex.summary()]) == f"not found within budget; {n} branches fired levels/x " \
        f"({ex.exits['levels/x']}), unload ({ex.exits['unload']})"


def test_l3_rtlinitansistring_fills_the_ansi_string_as_the_kernel_does_and_taints_nothing(tmp_path):
    """Step R1.22a (AZ-381): RtlInitAnsiString(dest, src) sets dest's Length to the source's strlen (here a
    string across a page boundary), MaximumLength to one more and Buffer to the source; a NULL source zeroes all
    three; it pops its two arguments and the run stays untainted."""
    from devkit.sim.l3 import L3, read_snapshot

    ent, upd, kern, src = 0x100000, 0x8C230, 0x80016000, 0x104FF8
    text = b"z:\\gamedata\\level.xbr"
    code = bytes.fromhex("53" "89cb"
                         "68" + struct.pack("<I", src).hex() + "8d4360" "50" "ff1524f41800"   # (&ent+0x60, src)
                         "6a00" "8d4368" "50" "ff1524f41800" "5b")                            # (&ent+0x68, NULL)
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    d = tmp_path / "store"
    d.mkdir(mode=0o700)
    path, _ = _l3_snapshot(d, {upd: code, 0x8C3F1: b"\xc3", 0x18F424: struct.pack("<I", kern),
                               ent + 0x68: b"\xff" * 8, src: text[:8], src + 8: text[8:] + b"\0"}, {})
    sim = L3(read_snapshot(path), {kern: "RtlInitAnsiString"})
    row = sim.step()
    assert sim.read(ent + 0x60, 16) == struct.pack("<2HI", len(text), len(text) + 1, src) + bytes(8)
    assert (row.taint, sim.kernel_calls) == (frozenset(), {"RtlInitAnsiString": 2})


def test_l3_overlay_runs_a_builds_code_sections_and_config_cells_on_a_vanilla_snapshot(tmp_path):
    """Step X.11 (D173's T6): an overlay lays a build over a vanilla snapshot: the bytes it changes in a section
    (a code immediate), a section it appends (SHIMS, mapped where the loader puts it), the world clock's quantum
    the game copied out of 0x198410 into the player's scheduler (fps_unlock's 1/F), and the config cells the
    game read at load (garret4's runSpeed in its CritterData, air shield 1's Flaps in the armor slot vector); a
    reset keeps the overlay.  Refused by name: a changed byte the snapshot holds otherwise than vanilla's loader
    put it (live .data), an appended section over a page the snapshot maps, a config slider it can't poke."""
    from devkit.sim import overlay
    from devkit.sim.l3 import L3, read_snapshot

    ent, upd, shims = 0x100000, 0x8C230, 0x200000
    code = bytes.fromhex("9090909090909090"                        # (L3 hooks the entry's first bytes)
                         "89c8" "c7405011000000"                      # mov eax, ecx; mov [eax+0x50], 0x11
                         "8b5020" "8b9278010000" "8b5240" "895054"     # [eax+0x54] = [[[eax+0x20]+0x178]+0x40]
                         "8b15d4c43800" "8b5238" "895058")             # [eax+0x58] = the first slot's Flaps
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    slot = 0x38C600
    q30, q60 = struct.pack("<f", 1 / 30), struct.pack("<f", 1 / 60)    # the world clock's quantum, and its copy
    planted = {upd: code, 0x8C3F1: b"\xc3", 0x103178: struct.pack("<I", 0x102800), 0x198410: q30, 0x10080C: q30,
               0x102840: struct.pack("<f", 7.0), 0x38C4D4: struct.pack("<II", slot, slot + 0x40),
               slot: struct.pack("<I", 0x38C700), slot + 0x38: struct.pack("<i", 1), 0x38C700: b"air_shield_1\0"}
    d = tmp_path / "store"
    d.mkdir(mode=0o700)
    snap = read_snapshot(_l3_snapshot(d, planted, {})[0])
    text = bytes(dict(snap.runs)[0x8C000])
    data = (".data", 0x1A7000, bytes(0x1000), 0x7)                  # the game since wrote 4 at 0x1A7AE4
    clock = ("CLOCK", 0x198000, bytes(0x410) + q30 + bytes(0xBEC), 0x2)
    vanilla = _l3_xbe(text, [], [data, clock])
    hop = upd + len(code) - 5                                          # the build jumps into its SHIMS instead
    built = bytearray(text)
    built[upd - 0x8C000 + 13] = 0x22
    built[hop - 0x8C000:hop - 0x8C000 + 5] = b"\xe9" + _rel(hop, shims)
    stub = bytes.fromhex("c7405c33000000") + b"\xe9" + _rel(shims + 7, 0x8C3F1)   # [eax+0x5C] = 0x33
    cells = (("critters_critter_data", "garret4", "runSpeed", 14.0), ("armor_properties", "air_shield_1", "Flaps", 3.9))
    ov = overlay.Overlay(_l3_xbe(bytes(built), [], [data, clock[:2] + (bytes(0x410) + q60 + bytes(0xBEC), 0x2),
                                                    ("SHIMS", shims, stub, 0x6)]), cells)

    def run(sim):
        sim.step()
        return (sim.u32(ent + 0x50), struct.unpack("<f", sim.read(ent + 0x54, 4))[0], sim.u32(ent + 0x58),
                sim.u32(ent + 0x5C))
    sim = L3(snap, vanilla, overlay=ov)
    assert run(sim) == (0x22, 14.0, 3, 0x33) and sim.overlay is ov and len(ov.sha12) == 12
    assert sim.read(0x198410, 4) == sim.read(0x10080C, 4) == q60
    sim.reset()
    assert run(sim) == (0x22, 14.0, 3, 0x33)
    assert run(L3(snap, vanilla)) == (0x11, 7.0, 1, 0)
    with pytest.raises(ValueError, match=r"otherwise than vanilla's loader put them \(.data: 1\)"):
        L3(snap, vanilla, overlay=ov._replace(xbe=_l3_xbe(bytes(built), [], [
            (".data", 0x1A7000, bytes(0xAE4) + b"\x05" + bytes(0x51B), 0x7), clock, ("SHIMS", shims, stub, 0x6)])))
    with pytest.raises(ValueError, match="SHIMS section lands on 0x390000, a page the snapshot or L3 maps"):
        L3(snap, vanilla, overlay=ov._replace(xbe=_l3_xbe(bytes(built), [], [data, clock,
                                                                              ("SHIMS", 0x390000, stub, 0x6)])))
    assert overlay.build(vanilla, {"air_shield_flaps": {"air_shield_2_flaps": 4}}) == overlay.Overlay(
        vanilla, (("armor_properties", "air_shield_2", "Flaps", 4.0),))
    with pytest.raises(ValueError, match="player_max_hp.starting_hp: config.xbr settings_foo/initial hp/Value is not"):
        overlay.build(vanilla, {"player_max_hp": {"starting_hp": 50}})


def test_l3_serves_the_stream_modules_file_reads_from_the_disc_and_polls_them_between_steps(tmp_path):
    """Step X.15: the game's file reads in a step are the stream module's (ReadFile returning into 0xA527B), and L3
    serves them from the disc's files at the offsets asked: a read in flight in the snapshot (pending on the list
    0x1AA7F8) completes at load, a read the step makes completes at once (the bytes, the OVERLAPPED's status and
    count; past the file's end STATUS_END_OF_FILE), none of it taints the run, and from the second step on the main
    loop's poll 0xA58A0 runs first.  Without a disc a read stays zeros and taints the run "read"."""
    from devkit.sim import l3
    from devkit.sim.l3 import L3, read_snapshot

    upd, kern, ent = 0x8C230, 0x80016000, 0x100000
    req_a, req_b, req_c, fo_a, fo_b = 0x104000, 0x104100, 0x104200, 0x104400, 0x104440
    code = (b"\x68" + struct.pack("<I", 0xA527B) + b"\x55\x89\xe5"                     # ReadFile's frame
            + b"".join(b"\x68" + struct.pack("<I", v) for v in (req_b + 0x10, 0x200, 0x104800, req_b + 8,
                                                                 req_b + 8, 0, 0x2C, 0x88))  # NtReadFile(...)
            + b"\xff\x15" + struct.pack("<I", 0x18F404) + b"\x5d\x83\xc4\x04")
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    mem = {upd: code, 0x8C3F1: b"\xc3", 0x18F404: struct.pack("<I", kern),
           0xA58A0: b"\xff\x05" + struct.pack("<I", ent + 0x74) + b"\xc3",      # the poll: counts its runs
           l3.STREAM_DIR: b"Z:\\gamedata\0", l3.STREAM_PENDING: struct.pack("<2I", req_a, req_c),
           fo_a: struct.pack("<II", fo_a + 0x10, 0x30) + bytes(8) + b"fx.xbr\0",
           fo_b: struct.pack("<II", fo_b + 0x10, 0x88) + bytes(8) + b"characters.xbr\0"}
    for req, nxt, fo, buf, off in ((req_a, req_c, fo_a, 0x104600, 0x10), (req_c, l3.STREAM_PENDING, fo_a, 0x104700,
                                                                         0x900), (req_b, 0, fo_b, 0x104800, 0x100)):
        mem[req] = struct.pack("<8I4I", nxt, 0, l3.STATUS_PENDING, 0, off, 0, 0x2C, 0,      # links, OVERLAPPED
                               fo, 0, buf, 0x40 if req != req_b else 0x200)                 # file, buffer, length
    files = {"gamedata/fx.xbr": bytes(range(256)) * 8, "gamedata/characters.xbr": bytes(range(255, -1, -1)) * 2}

    def disc(path, off, n):
        return files[path][off:off + n] if path in files else None
    store_dir = tmp_path / "store"
    store_dir.mkdir(mode=0o700)
    snap = read_snapshot(_l3_snapshot(store_dir, mem, {})[0])
    sim = L3(snap, {kern: "NtReadFile"}, disc=disc)
    assert sim.read(0x104600, 0x40) == files["gamedata/fx.xbr"][0x10:0x50]
    assert struct.unpack("<II", sim.read(req_a + 8, 8)) == (0, 0x40)
    assert struct.unpack("<II", sim.read(req_c + 8, 8)) == (l3.STATUS_END_OF_FILE, 0)
    row = sim.step()
    assert sim.read(0x104800, 0x100) == files["gamedata/characters.xbr"][0x100:]
    assert struct.unpack("<II", sim.read(req_b + 8, 8)) == (0, 0x100) and not row.taint and not sim.taint
    assert sim.u32(ent + 0x74) == 0 and (sim.step(), sim.u32(ent + 0x74))[1] == 1
    bare = L3(snap, {kern: "NtReadFile"}, disc=lambda *a: None)
    assert bare.taint == {"read"} and bare.step().taint == {"read"} and bare.read(0x104800, 0x100) == bytes(0x100)


def test_l3_whole_steps_from_an_update_entry_finish_its_frame_on_its_stack_and_map_high_pages_as_taken(tmp_path):
    """Step X.15: a format 3 snapshot holds high runs (the thread's stack, the RAM window), which L3 maps page by
    page as a step touches them, as taken (no taint; a page outside them is still a zero page that taints), the
    real KPCR among them in place of L3's zeroed one.  So whole
    steps run from a player-update-entry snapshot (a chain's join): the first finishes the frame the snapshot
    stopped in, on the snapshot's own stack (the update, the rest of the scheduler, scene_state_tick's return
    pointed at the stop), the next are whole scene ticks; a reset reruns it the same."""
    from devkit.sim import l3
    from devkit.sim.l3 import L3, read_snapshot

    upd, ent, stack = 0x8C230, 0x100000, 0xD0000F00
    code = (b"\xa1" + struct.pack("<I", 0x83000010) + b"\xa3" + struct.pack("<I", ent + 0x78)   # a RAM-window read
            + b"\x64\xa1\x28\x00\x00\x00" + b"\xa3" + struct.pack("<I", ent + 0x88)            # the KPCR's thread
            + b"\xff\x05" + struct.pack("<I", ent + 0x7C))                                     # updates run
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    rest = b"\xff\x05" + struct.pack("<I", ent + 0x80) + b"\xc2\x08\x00"   # the frame's rest: count; RET 8
    tick = (b"\xb9" + struct.pack("<I", ent) + b"\xe8" + _rel(l3.SCENE_TICK + 5, upd)          # the update, then
            + b"\xff\x05" + struct.pack("<I", ent + 0x84) + b"\xc2\x08\x00")                 # count; RET 8
    mem = {upd: code, 0x8C3F1: b"\xc3", 0x8C600: rest, l3.SCENE_TICK: tick, l3.RENDER: b"\xc2\x08\x00",
           0x83000010: struct.pack("<I", 0x5A5A5A5A), stack: struct.pack("<3I", 0x8C600, 0x566E1, 0x101000),
           0x80035BDC + 0x28: struct.pack("<I", 0xD002F018)}
    store_dir = tmp_path / "store"
    store_dir.mkdir(mode=0o700)
    path, info = _l3_snapshot(store_dir, mem, {}, {"esp": stack, "ecx": ent})
    snap = read_snapshot(path)
    assert info["high_pages"] == 3 and [va for va, _ in snap.runs if va >= l3.HIGH] == [0x80035000, 0x83000000,
                                                                                         0xD0000000]
    sim = L3(snap, {}, scene=True)
    rows = [sim.step(), sim.step()]
    assert [sim.u32(ent + o) for o in (0x78, 0x7C, 0x80, 0x84, 0x88)] == [0x5A5A5A5A, 2, 1, 1, 0xD002F018]
    assert [r.k for r in rows] == [0, 1] and not sim.taint and sim.u32(stack + 4) == l3._STOP
    sim.reset()
    assert sim.u32(stack + 4) == 0x566E1 and sim.u32(ent + 0x7C) == 0
    assert [sim.step().k, sim.step().k] == [0, 1] and [sim.u32(ent + o) for o in (0x7C, 0x80, 0x84)] == [2, 1, 1]
    (tmp_path / "bare").mkdir(mode=0o700)
    with pytest.raises(ValueError, match="holds its stack"):
        L3(read_snapshot(_l3_snapshot(tmp_path / "bare", {upd: code, 0x8C3F1: b"\xc3"}, {})[0]), {}, scene=True)


def test_l3_whole_steps_render_each_frame_with_the_gpu_a_stub_that_has_done_its_work(tmp_path):
    """Step X.20 (AZ-358, AZ-361): the frame outside the step moves the game too: after its scene tick the main loop
    renders, and the render moves the cameras and draws from the game's random numbers (its draw lists' sort), which
    critters draw from too.  So a whole step from a format 3 snapshot runs the render 0x54800 (the scene, the step's
    dt) after its scene tick, to 0x55820, before the flush and the present; the next tick sees what it did.  The GPU
    is a stub that has done all it was given: its push buffer's GET reads the last PUT, and a kickoff (a PUT) makes
    D3D's GPU time its CPU time.  A snapshot without high memory skips the render and taints "render"; player
    ticks run none."""
    from devkit.sim import l3
    from devkit.sim.l3 import L3, read_snapshot

    upd, ent, scene, dev = 0x8C230, 0x100000, 0x101000, 0x101900

    def ref(op: bytes, off: int) -> bytes:
        return op + struct.pack("<I", ent + off)
    tick = (b"\xb9" + struct.pack("<I", ent) + b"\xe8" + _rel(l3.SCENE_TICK + 5, upd)
            + ref(b"\xff\x05", 0x84) + b"\xc2\x08\x00")                               # the update; count; RET 8
    code = ref(b"\xa1", 0x98) + ref(b"\xa3", 0x9C)                                       # the render's mark, seen
    code += b"\xe9" + _rel(upd + len(code), 0x8C3F1)
    render = (b"\x8b\x44\x24\x04" + ref(b"\xa3", 0xA0) + b"\x8b\x44\x24\x08" + ref(b"\xa3", 0xA4)   # scene, dt
              + ref(b"\xa1", 0x84) + ref(b"\xa3", 0x98)                                  # mark: the ticks so far
              + b"\xc7\x05" + struct.pack("<II", l3.NV2A + l3.NV_PUT, 0x1234)             # a kickoff: PUT
              + b"\xa1" + struct.pack("<I", l3.NV2A + l3.NV_GETS[0]) + ref(b"\xa3", 0xAC))   # GET
    render += b"\xe9" + _rel(l3.RENDER + len(render), l3.RENDER_END)
    mem = {upd: code, 0x8C3F1: b"\xc3", l3.SCENE_TICK: tick, l3.RENDER: render,
           l3.RENDER_END: ref(b"\xff\x05", 0xA8) + b"\xc2\x08\x00",                    # the present: never
           l3.D3D_DEVICE: struct.pack("<I", dev), dev + 0x1C: struct.pack("<I", 77),        # its CPU time
           dev + 0x3F0: struct.pack("<I", 0x101E00), 0x101E00: struct.pack("<I", 5)}        # -> its GPU time
    meta = {"at": "scene", "scene": scene, "dt": l3.DT_30}
    (tmp_path / "f3").mkdir(mode=0o700)
    (tmp_path / "f2").mkdir(mode=0o700)
    path, _ = _l3_snapshot(tmp_path / "f3", {**mem, 0x83000000: bytes(4)}, meta)   # format 3: a high run
    sim = L3(read_snapshot(path), {}, scene=True)
    sim.run([l3.Pad()] * 3)
    assert [sim.u32(ent + o) for o in (0x84, 0x98, 0x9C, 0xA0, 0xA4, 0xA8, 0xAC)] == [3, 3, 2, scene, l3.DT_30, 0,
                                                                                         0x1234]
    assert sim.u32(0x101E00) == 77 and not sim.taint
    for other in (L3(read_snapshot(_l3_snapshot(tmp_path / "f2", mem, meta)[0]), {}, scene=True),
                  L3(read_snapshot(path), {})):
        other.run([l3.Pad()] * 3)
        assert other.u32(ent + 0x98) == 0 and other.taint == ({"render"} if other.scene else set())


def test_l3_runs_an_input_string_with_the_poll_camera_teleport_and_resets(tmp_path):
    """Step X.6 (D170): an input string, a pad per tick, as the game gets it: the stick and buttons go into
    ControllerState at the player update's entry, and from the second tick on the main loop's poll
    (0xA2880) first frees the latch of each button that read 0 the frame before, so a held Y stays latched
    until a frame after its release; the camera yaw becomes the ground direction (-sin, cos) the input
    builder reads at 0x85276, held until the next yaw; each row is read at the update's RET with the
    caller's zone and the writes and camera a replay needs.  A teleport posts the game's own place request
    (R6) in the player's cell; save and reset replay bit for bit.  Each row's observation is the shared
    reader's (Step X.10): velocity, feet, camera yaw, the armor's Flaps, the kit, the inventory and flag hashes,
    and Step TD.0's contact normal, fall reference, state time, animation, gauge and armor Level, the light read's
    too (the trick explorer's)."""
    import hashlib
    import math

    from devkit.sim import l3, obs
    from devkit.sim.l3 import L3, Pad, read_snapshot

    ent = 0x100000
    sim = L3(read_snapshot(_l3_walker(tmp_path)), {}, zone_at=lambda feet: f"Z{int(feet[0])}")
    y = frozenset({"y"})
    rows = sim.run([Pad((0.0, 1.0), y), Pad((0.0, 0.5), y, math.pi / 2), Pad(), Pad((0.0, 0.0), y)])
    assert [(r.k, r.pos, r.state, r.hp, r.zone) for r in rows] == [
        (0, (6.0, 6.0, 7.0), 0, 200, "Z6"), (1, (6.5, 6.0, 7.0), 1, 200, "Z6"),
        (2, (6.5, 6.0, 7.0), 1, 200, "Z6"), (3, (6.5, 6.0, 7.0), 0, 200, "Z6")]
    turned = l3.camera_dir(math.pi / 2)
    assert [r.cam for r in rows] == [bytes(8), turned, turned, turned] and sim.read(ent + 0x60, 8) == turned
    o = rows[1].obs                    # Step X.10: the observation the xemu replayer reads at the same RET
    inv = sim.read(0x101600, 0x1D4)
    flags = hashlib.sha256(struct.pack("<I", 4) + b"Gate" + struct.pack("<I", 1)).hexdigest()[:12]
    assert (o.pos, o.feet, o.vel, o.state, o.hp, o.hp_max, o.flaps, o.kit, o.inv_sha12, o.flags_sha12) == (
        (6.5, 6.0, 7.0), (6.5, 6.0, 6.0), (0.5, 0.0, -1.0), 1, 200, 250, 2, (1, 2, 0, 3),
        hashlib.sha256(inv[4:]).hexdigest()[:12], flags)     # AZ-389: past the day clock
    f32 = lambda v: struct.unpack("<f", struct.pack("<f", v))[0]   # noqa: E731
    td0 = ("normal", "fall_ref", "state_t", "anim", "gauge", "armor_level", "flaps", "peak_z")   # peak_z: R1.29e
    assert [getattr(o, f) for f in td0] == [(0.0, f32(0.6), f32(0.8)), 3.5, 0.25, 9, f32(0.6), 3, 2, 2.25]
    light = obs.read(sim.read, ent, rows[1].cam, deep=False)
    assert [getattr(light, f) for f in td0] == [getattr(o, f) for f in td0] and light.kit is None
    assert abs(o.cam_yaw - math.pi / 2) < 1e-6 and obs.digest(o) == obs.digest(rows[2].obs) != obs.digest(rows[0].obs)
    assert obs.compare([r.obs for r in rows], [rows[0].obs, rows[1].obs._replace(anim=10),   # a TD.0 field: counted,
                                               o._replace(flaps=3, anim=10), rows[3].obs]) == {   # not judged
        "fields_differ": {"anim": 2, "flaps": 1}, "first_diff": [2, ["flaps"]]}
    assert rows[1].writes == ((l3.CONTROLLER_STATE, l3.pad_floats(Pad((0.0, 0.5), y))),)
    with pytest.raises(ValueError, match="unknown buttons"):
        sim.step(Pad(buttons=frozenset({"jump"})))

    start = sim.save()
    tp = sim.teleport((1.0, 2.0, 3.0), math.pi)
    assert sim.read(l3.PLACE_BUF, 30) == struct.pack("<3f4fH", 1.0, 2.0, 3.0, 0.0, 0.0, 1.0, math.cos(math.pi / 2), 3)
    assert [va for va, _ in tp.writes] == [l3.CONTROLLER_STATE, l3.PLACE_BUF, 0x101208] and sim.u32(0x101208) == 0
    more = [tp, *sim.run([Pad((0.0, 2.0))] * 2)]
    sim.reset(start)
    assert [sim.teleport((1.0, 2.0, 3.0), math.pi), *sim.run([Pad((0.0, 2.0))] * 2)] == more
    sim.reset()
    assert sim.k == 0 and sim.run([Pad((0.0, 1.0), y)]) == rows[:1]


@pytest.mark.parametrize("fast", [None, "python", "c"], ids=["l3", "fastl3", "fastl3-c"])
def test_a_whole_step_holds_an_early_pad_from_the_frames_start_where_a_popup_that_stops_the_update_reads_it(
        tmp_path, monkeypatch, fast):
    """Step 4.85b: the hint popup stops the player's update (``no player update``), so a pad written at the update's
    entry never reaches it; the game's popup reads its A from the pad the main loop's poll left at the frame's start.
    ``step(early=)`` writes that pad's floats there, after the poll's latch pass (A's latch, its float 0 the frame
    before, is freed first) in place of its neutral write: the scene tick sees A, the popup closes and the next
    step's update runs.  Unset, the popup stays up as before; a player tick or a step inside the snapshot's own
    frame refuses one, and a bad one is refused before the poll writes.  FastL3 passes it to L3's whole step, and
    with its C step on (``FASTL3_STEP=c``: a player tick without ``deep``) still refuses one rather than drop it in
    C (Step 4.97c, 4.85b's review)."""
    from devkit.reach.l3_fast import FastL3, step_lib
    from devkit.sim import l3
    from devkit.sim.l3 import L3, L3Error, Pad, read_snapshot

    assert fast != "c" or step_lib() is not None, "the C step needs the ziglang wheel (uv sync)"
    monkeypatch.setenv("FASTL3_STEP", fast or "python")
    ent, upd, pv, up = 0x100000, 0x8C230, l3.CONTROLLER_STATE, 0x1000B0

    def u32(op: bytes, va: int) -> bytes:
        return op + struct.pack("<I", va)
    tick = u32(b"\x83\x3d", up) + b"\x00" + b"\x75\x0d"                             # the popup up? (cmp; jne)
    tick += u32(b"\xb9", ent) + b"\xe8" + _rel(l3.SCENE_TICK + len(tick) + 5, upd) + b"\xc2\x08\x00"   # the update
    tick += (u32(b"\xa1", pv + 0x18) + u32(b"\xa3", ent + 0xA0) + b"\x85\xc0\x74\x0a"   # the popup: A's float seen;
             + u32(b"\xc7\x05", up) + bytes(4) + b"\xc2\x08\x00")                         # held, it closes
    code = u32(b"\xff\x05", ent + 0x7C) + b"\xe9" + _rel(upd + 6, 0x8C3F1)               # updates run
    (tmp_path / "s").mkdir(mode=0o700)
    snap = read_snapshot(_l3_snapshot(tmp_path / "s", {upd: code, 0x8C3F1: b"\xc3", l3.SCENE_TICK: tick},
                                      {"at": "scene", "scene": 0x101000, "dt": l3.DT_30})[0])
    a = Pad(buttons=frozenset({"a"}))

    def make(scene=True):
        return FastL3(snap, {}, code={0x8C, 0x55}, scene=scene) if fast else L3(snap, {}, scene=scene)
    sim = make()
    with pytest.raises(ValueError, match="early pad needs a whole step"):
        sim.step(early=a)                                      # the snapshot's own frame: no poll to stand in for
    assert sim.step().k == 0
    sim.write(up, struct.pack("<I", 1))                         # the popup
    with pytest.raises(L3Error, match="update didn't run"):
        sim.step(a)                                            # the row's own A, at an entry that never comes
    assert sim.u32(ent + 0xA0) == 0 and sim.u32(up) == 1
    sim.write(pv + 0x48, b"\x01")                               # A latched; its float read 0 the frame before
    with pytest.raises(ValueError, match="unknown buttons"):
        sim.step(early=Pad(buttons=frozenset({"jump"})))       # refused before the latch pass frees A's latch
    assert sim.read(pv + 0x48, 1) == b"\x01"
    with pytest.raises(L3Error, match="update didn't run"):
        sim.step(early=a)
    assert (sim.u32(ent + 0xA0), sim.u32(up), sim.read(pv + 0x48, 1), sim.u32(pv + 0x18)) == (
        0x3F800000, 0, b"\0", 0x3F800000)
    assert sim.step().k == 1 and sim.u32(ent + 0x7C) == 2
    sim.reset()
    sim.step()
    sim.write(up, struct.pack("<I", 1))
    for _ in range(3):                                         # unset: the neutral write, the popup stays up
        with pytest.raises(L3Error, match="update didn't run"):
            sim.step(a)
    assert sim.u32(up) == 1 and sim.u32(ent + 0xA0) == 0
    ticks = make(scene=False)
    ticks.deep = False                                         # FastL3 steps such a tick in C, with C on
    ticks.step()
    assert not fast or (ticks.walk != {"mode": 0}) == (fast == "c")   # FASTL3_STEP=c loads the C step
    with pytest.raises(ValueError, match="early pad needs a whole step"):
        ticks.step(early=a)


class _ToyRow(typing.NamedTuple):
    pos: tuple
    state: int
    hp: int
    zone: str | None = None
    flaps: int = 0


class _Toy:
    """0.25 m a tick times the stick, along the camera; a wall at y = 2 for |x| < ``width``, ``wall`` m high.  A jump
    rises 1.05 m; a fresh Y press in the air is a flap (+0.25 m/tick up, the per-jump counter +1) while the counter
    is under ``cap`` (the armor's Flaps)."""
    def __init__(self, wall=0.5, cap=0, width=3.0):
        self.s, self.wall, self.cap, self.width = (0.0, 0.0, 0.0, 0.0, 0, False), wall, cap, width   # x y z vz flaps Y
    def save(self):
        return self.s
    def reset(self, s):
        self.s = s
    def step(self, pad):
        x, y, z, vz, fl, held = self.s
        h = pad.yaw + math.atan2(-pad.stick[0], pad.stick[1])
        m = 0.25 * math.hypot(*pad.stick)
        y_down = "y" in pad.buttons
        if z == 0.0 and y_down:
            vz, fl = 0.3, 0
        elif z > 0 and y_down and not held and fl < self.cap:
            vz, fl = 0.25, fl + 1
        nx, ny = x - m * math.sin(h), y + m * math.cos(h)
        if abs(nx) < self.width and (y < 2) != (ny < 2) and z < self.wall:
            nx, ny = x, y
        z, vz = max(0.0, z + vz), (vz - 0.05 if z + vz > 0 else 0.0)
        self.s = (nx, ny, z, vz, fl if z > 0 else 0, y_down)
        return _ToyRow((nx, ny, z + 1.0), 2 if z > 0 else 0, 200, None, self.s[4])


class _ToyGoal:   # beyond the wall; guidance straight at it (into the wall)
    settle = 3
    def reached(self, r):
        return r.pos[1] >= 4 and abs(r.pos[0]) < 1 and r.state == 0
    def cost(self, r):
        return math.dist(r.pos[:2], (0.0, 4.0)) / 7
    def toward(self, r):
        return math.atan2(r.pos[0], 4.0 - r.pos[1]), False
    def cell(self, r):
        return (int(r.pos[0] // 0.5), int(r.pos[1] // 0.5), int(r.pos[2] // 0.5), r.state)


def test_a_contact_normal_and_a_point_find_the_touched_face_with_its_slippery_climbable_and_spring_bits():
    """Step TD.0: the face a contact touched, looked up in memory from the body centre and the normal the game
    stored (entity+0xB8): of the solid faces near the point, the nearest whose front normal agrees and that the
    point is in front of, so the normal decides between a floor and a nearer wall, and a nearer water surface or a
    sheet the point is behind is passed over; its id, owner and collision bits; none for a normal no nearby face
    has (an edge's) or a point far from every face."""
    from devkit.sim.faces import Faces
    from azurkit.tools.randomizer.art import collision as c

    floor = ((0, 0, 0), (10, 0, 0), (0, 10, 0))                   # faces up
    wall = ((5, 0, 0), (5, 0, 5), (5, 5, 0))                      # faces -x
    pad = ((20, 20, 2), (22, 20, 2), (20, 22, 2))
    water = ((0, 0, 0.5), (10, 0, 0.5), (0, 10, 0.5))             # a water volume's surface, 0.5 m over the floor
    sheet = ((0, 0, 1.4), (10, 0, 1.4), (0, 10, 1.4))             # faces up, 0.4 m over the point: it is behind
    solid = c.W_SOLID | c.W_BLOCK
    fs = Faces([floor, wall, pad, water, sheet], [solid, solid | c.W_SLIPPERY | c.W_CLIMBABLE, solid | c.W_AUTOSPRING,
                                                  c.W_WATER | c.W_FIELD, solid], [0, 0, 3, 4, 5])
    up, off = (0.0, 0.0, 1.0), (0.0, math.sin(math.radians(1)), math.cos(math.radians(1)))
    f = fs.face((2, 2, 1), up)
    assert (f.id, f.owner, f.nz, f.dist, f.slippery, f.climbable, f.spring) == (0, 0, 1.0, 1.0, False, False, False)
    w = fs.face((4.5, 2, 1), (-1.0, 0.0, 0.0))
    assert (w.id, w.dist, w.slippery, w.climbable, w.spring) == (1, 0.5, True, True, False)
    assert fs.face((4.5, 2, 1), off).id == 0 and fs.face((21, 20.5, 3), up)[:2] == (2, 3)
    assert fs.face((21, 20.5, 3), up).spring
    assert fs.face((2, 2, 1), (0.0, -0.7071, 0.7071)) is None and fs.face((50, 50, 0), up) is None
    assert fs.face((2, 2, 4), up) is None                         # 4 m over the floor: no contact


def test_l3_search_finds_confirms_and_grades_a_string():
    """Step X.7 (D170, D172): the L3 input search (Go-Explore over the goal's cells, guidance plus random headings
    and jumps) finds a string over a wall a straight walk can't pass, confirms it from the start and grades it
    under jitter; on a step budget with a seeded stream the same problem gives the same string; a rollout that
    raises ``L3Error`` (a game assert) ends only its branch; the result carries every explored run's taint.
    Its pads are a real pad's: the camera turns at most 3.33 deg a tick toward the heading and the stick stays in
    the round gate; their JSON is the run-length form ``l3.pads`` reads."""
    from devkit.sim import l3
    from devkit.sim.l3 import L3Error
    from devkit.sim.l3_search import (CAM_RATE, Limits, pads, robustness, search, segments,
                                          string_sha12)

    Row, Toy, Goal = _ToyRow, _Toy, _ToyGoal

    class Faulty(Toy):   # the game asserts on the first three jumps: each such rollout ends, the search goes on;
        jumps = 0        # an assert's run read a clock L3 doesn't model, so the result is tainted

        def step(self, pad):
            if "y" in pad.buttons and self.jumps < 3:
                self.jumps += 1
                self.taint = {"time"}
                raise L3Error("assert: a planted one")
            return super().step(pad)

    cam, row0, lim = 1.2, Row((0.0, 0.0, 1.0), 0, 200), Limits(steps=80_000, ticks=300, seg=4, hold=3)
    sim = Toy()
    start = sim.save()
    res = search(sim, start, row0, Goal(), lim, cam=cam, seed=1)
    assert res.reached and res.why == "reached" and 0 < res.ticks <= 300 and any(s.hold for s in res.segs)
    assert search(Toy(), start, row0, Goal(), lim, cam=cam, seed=1).segs == res.segs      # reproducible
    sim.reset(start)
    string = pads(res.segs, cam)
    rows = [sim.step(p) for p in string]
    assert Goal().reached(rows[-1]) and len(rows) == res.ticks
    yaws = [cam] + [p.yaw for p in string]
    assert all(abs(b - a) <= CAM_RATE + 1e-12 for a, b in zip(yaws, yaws[1:]))
    assert all(math.hypot(*p.stick) <= 1.0 + 1e-9 for p in string)
    assert l3.pads(segments(string)) == string and len(string_sha12(string)) == 12
    assert 0.0 <= robustness(sim, start, res.segs, Goal(), cam=cam, trials=8) <= 1.0
    assert search(sim, start, row0, Goal(), Limits(steps=5_000), cam=cam, seeds=[res.segs]).why == "a seed string"
    faulty = search(Faulty(), start, row0, Goal(), lim, cam=cam, seed=1)
    assert faulty.reached and faulty.faults == 3 and any(s.hold for s in faulty.segs)
    assert faulty.taint == {"time"} and not res.taint and faulty.summary()["taint"] == ["time"]


def test_a_runs_wall_cap_follows_its_step_budget_so_a_slow_scene_runs_its_steps(monkeypatch):
    """Step X.52b: with no wall cap given, a search's and an exploration's safety net is their steps at 4 a second
    (``l3_search.WALL_RATE``: under the slowest whole steps measured, 5.8-6.2 a second, which R1.29f's fixed 4,000 s
    cap cut at 23-30 k of 30 k steps), so a run at 5 steps a second ends on its budget and one at 3 on the cap; a
    cap given is kept."""
    import types

    from devkit.sim import l3_explore as X, l3_search as S

    clock = [0.0]
    for mod in (S, X):
        monkeypatch.setattr(mod, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))

    class Slow(_Toy):
        rate = 5.0

        def step(self, pad):
            clock[0] += 1.0 / self.rate
            return super().step(pad)

    class Never(_ToyGoal):
        def reached(self, r):
            return False

        def zone(self, r):
            return None
    got = []
    for rate in (5.0, 3.0):
        Slow.rate, sim, row0 = rate, Slow(), _ToyRow((0.0, 0.0, 1.0), 0, 200)
        clock[0] = 0.0
        got.append(S.search(sim, sim.save(), row0, Never(), S.Limits(steps=2000, ticks=300), seed=1).why)
        clock[0] = 0.0
        got.append(X.explore(sim, sim.save(), row0, Never(), X.Limits(steps=2000), seed=1).verdict)
    assert got == ["the step budget ran out", "not found within budget", "wall-cap", "wall-cap"]
    assert (S.Limits(steps=2000).wall_s(), X.Limits(steps=2000).wall_s(), S.Limits(wall_cap_s=9.0).wall_s()) == (
        500.0, 500.0, 9.0)


def test_every_l3_result_carries_its_engine_and_two_compare_only_on_one_engine_with_no_faults(tmp_path):
    """Step X.52b: a problem id hashes the start, the goal's spec and the search's shape, never code (Step X.52 found
    12 commits that moved TD.2's runs under the same ids), so every search's and exploration's summary carries
    ``l3.engine()``: sha256[:12] of the engine's code and the reach model's data (``l3.ENGINE_FILES``, a folder's
    .py, .toml, .json and .gz files at any depth: a goal names its model only by its pickle's path) and Unicorn's
    version, with the wall-time caps a step runs under; the hash moves with any engine file's bytes.  Two results
    compare only on one engine and with no fault on either side (a fault is a wall-time cap or a step L3 can't run,
    so it isn't reproducible under another load); a result without an engine compares with none."""
    from devkit.sim import l3, l3_explore as X
    from devkit.sim.l3_search import Limits, search

    class Goal(_ToyGoal):       # never reached: each run ends on its budget
        def reached(self, r):
            return False

        def zone(self, r):
            return None
    sim, row0 = _Toy(), _ToyRow((0.0, 0.0, 1.0), 0, 200)
    res = search(sim, sim.save(), row0, Goal(), Limits(steps=500, ticks=300), seed=1).summary()
    ex = X.explore(sim, sim.save(), row0, Goal(), X.Limits(steps=500), seed=1).summary()
    assert res["engine"] == ex["engine"] == l3.engine() and len(l3.engine()["sha12"]) == 12
    assert l3.engine()["caps"] == {"scene_us": l3.SCENE_US, "update_us": l3.UPDATE_US, "render_us": l3.RENDER_US,
                                   "cold_render_us": l3.COLD_RENDER_US, "poll_us": l3.POLL_US, "watchdog_s": 0.025}
    root = tmp_path / "code"
    (root / "sim").mkdir(parents=True)
    (root / "sim" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "x.toml").write_text("y = 1\n", encoding="utf-8")
    one = l3.engine_sha12(root, ("sim", "x.toml"))
    (root / "sim" / "notes.txt").write_text("not code", encoding="utf-8")
    assert l3.engine_sha12(root, ("sim", "x.toml")) == one
    (root / "sim" / "a.py").write_text("x = 2\n", encoding="utf-8")
    two = l3.engine_sha12(root, ("sim", "x.toml"))
    assert two != one and {"src/azurkit/tools/randomizer/draft", "src/azurkit/tools/randomizer/data"} <= set(l3.ENGINE_FILES)
    (root / "sim" / "derived").mkdir()
    (root / "sim" / "derived" / "f3.json.gz").write_bytes(b"model")     # a model fix that changes only data
    assert l3.engine_sha12(root, ("sim", "x.toml")) != two
    clean = {"engine": {"sha12": "a"}, "faults": 0}
    assert l3.comparable(clean, dict(clean)) and l3.comparable({"engine": {"sha12": "a"}, "runs": [clean]}, clean)
    assert not any(l3.comparable(clean, other) for other in (
        {**clean, "faults": 2}, {"engine": {"sha12": "b"}, "faults": 0}, {"faults": 0},
        {"engine": {"sha12": "a"}, "runs": [clean, {"faults": 3}]}))


def test_ram_recipes_post_the_level_hop_and_kit_requests_the_game_reads():
    """Step X.9: the sitting kit's RAM recipes (devkit.sim.recipes, shared with L3's teleport) find the
    request block and inventory from the scene global, write a level hop as the levelSwitch fire builds it
    (movie, level, spot in 0x104-byte slots, then [R+0x10]) and an exact kit (element levels, fragments 1..n,
    keys by fourcc in the 5 key slots, Step R1.16), and read the inventory back by name; a release's address map
    moves the globals they use."""
    from azurkit.tools.randomizer.live import recipes as r

    mem = {r.SCENE_PTR: 0x1000, 0x1000 + r.SCENE_PD: 0x2000, 0x2000 + r.PD_REQ: 0x3000,
           0x2000 + r.PD_INV: 0x4000, 0x2000 + r.PD_WORLD: 0x5000, 0x5000 + r.WORLD_CELLS: 0x6000}
    u32 = lambda va: mem.get(va, 0)  # noqa: E731
    hop = r.hop(u32, "levels/fire/f6", "bossPlatformShape1")
    assert hop == [(r.LEVEL_BUF, b"\0"), (r.LEVEL_BUF + 0x104, b"levels/fire/f6\0"),
                   (r.LEVEL_BUF + 0x208, b"bossPlatformShape1\0"), (0x3010, struct.pack("<I", r.LEVEL_BUF))]
    kit = r.element_levels(u32, {"water": 1, "fire": 0}) + r.fragments(u32, "f", 3) + r.keys(u32, {"d2k1": 6})
    inv = bytearray(r.INV_SAVED)
    for va, data in kit:
        inv[va - 0x4000:va - 0x4000 + len(data)] = data
    got = r.inventory(bytes(inv))
    assert (got["level.water"], got["level.fire"], [got[f"fgf{k}"] for k in range(1, 5)]) == (1, 0, [1, 1, 1, 0])
    assert (inv[r.KEY0:r.KEY0 + 4], [got[f"key{i}"] for i in range(5)]) == (b"d2k1", [6, 0, 0, 0, 0])
    with pytest.raises(ValueError, match="5 key slots"):
        r.keys(u32, {f"k{i}xx"[:4]: 1 for i in range(6)})
    with pytest.raises(ValueError, match="no element 'staff'"):
        r.element_levels(u32, {"staff": 1})
    moved = r.hop(lambda va: mem.get(va - 0x10 if va == r.SCENE_PTR + 0x10 else va, 0), "levels/air/a1", "x",
                  va=lambda v: v + 0x10)
    assert [va for va, _ in moved] == [r.LEVEL_BUF + 0x10, r.LEVEL_BUF + 0x114, r.LEVEL_BUF + 0x218, 0x3010]


def test_a_place_given_the_player_entity_starts_the_body_at_rest():
    """AZ-437: the place consumer 0x855D0 writes the centre, facing and state but keeps the player's velocity
    (PlayerControl +0x24), so a place right after a warp onto a1's rising tree lift flew 6.8 m up.  Given the
    entity, R6 also zeroes those 12 bytes; without one (L3's teleport) it writes the place struct and the request
    pointer alone, as before."""
    from azurkit.tools.randomizer.live import recipes as r

    mem = {r.SCENE_PTR: 0x1000, 0x1000 + r.SCENE_PD: 0x2000, 0x2000 + r.PD_REQ: 0x3000}
    u32 = lambda va: mem.get(va, 0)  # noqa: E731
    bare = r.place(u32, (1.0, 2.0, 3.0), 0.0, cell=4)
    assert [va for va, _ in bare] == [r.PLACE_BUF, 0x3000 + r.R_PLACE]
    assert r.place(u32, (1.0, 2.0, 3.0), 0.0, cell=4, entity=0x7000) == bare + [(0x7024, bytes(12))]


def test_l3_search_dives_for_a_pickup_under_the_water_only_when_its_share_is_set():
    """Step R1.29: swimming, BLACK held sinks (A, B and BLACK dive, X and Y rise: RE_MOVEMENT), so a pickup under
    the surface is out of reach of walks and jumps; with ``Limits.dive`` a share of the segments in the water hold
    BLACK throughout and the search reaches it, the share joining the problem's identity only when set."""
    from devkit.sim.l3_search import Limits, buttons, search

    class Swim(_Toy):    # a pool's surface at z 0 (state 6): BLACK sinks 0.2 m a tick, Y rises
        def step(self, pad):
            x, y, z, *_ = self.s
            h = pad.yaw + math.atan2(-pad.stick[0], pad.stick[1])
            m = 0.25 * math.hypot(*pad.stick)
            z = min(0.0, z - 0.2 * ("black" in pad.buttons) + 0.2 * ("y" in pad.buttons))
            self.s = (x - m * math.sin(h), y + m * math.cos(h), z, 0.0, 0, False)
            return _ToyRow((self.s[0], self.s[1], z + 1.0), 6, 200)

    class Under(_ToyGoal):   # 3 m under the surface, 2 m ahead
        settle = 0
        def reached(self, r):
            return math.dist(r.pos, (0.0, 2.0, -2.0)) < 0.6
        def cost(self, r):
            return math.dist(r.pos, (0.0, 2.0, -2.0)) / 7

    lim = dict(steps=20_000, ticks=200, seg=4, hold=3)
    got = {}
    for dive in (0.0, 0.3):
        sim = Swim()
        got[dive] = search(sim, sim.save(), _ToyRow((0.0, 0.0, 1.0), 6, 200), Under(), Limits(dive=dive, **lim),
                           cam=0.0, seed=1)
    assert not got[0.0].reached and got[0.3].reached, (got[0.0].why, got[0.3].why)
    assert any(all("black" in buttons(s, t) for t in range(s.n)) for s in got[0.3].segs)
    assert "dive" not in Limits().shape() and Limits(dive=0.3).shape()["dive"] == 0.3


def test_l3_search_keeps_to_a_flap_budget_and_a_kit_is_part_of_the_problem():
    """Step R1.8g (D183): the search's flap budget caps the flaps in any one jump (the game's per-jump counter a
    row carries): a wall a jump can't clear is never passed on a budget of 0, and on a budget of 1 the winner
    flaps exactly once; a segment's buttons are Y for a jump or flap, BLACK for a roll, LT+Y for an armor cast;
    the budget, the move shares and the kit join the problem's identity only when set, so an X.7 problem keeps
    its own."""
    from devkit.sim.l3_search import Limits, Seg, Segment, buttons, problem_sha12, search

    lim = dict(steps=60_000, ticks=300, seg=4, hold=3)
    for budget, reached in ((0, False), (1, True)):
        sim = _Toy(wall=1.2, cap=2, width=1e9)
        res = search(sim, sim.save(), _ToyRow((0.0, 0.0, 1.0), 0, 200), _ToyGoal(), Limits(flaps=budget, **lim),
                     cam=1.2, seed=1)
        assert res.reached is reached and (res.flaps == 1 if reached else res.flaps is None), (budget, res.why)
    assert [buttons(Seg(4, 0.0, 2, roll=1), t) for t in range(3)] == [{"y", "black"}, {"y"}, set()]
    assert buttons(Seg(4, 0.0, 2, cast=1), 0) == {"lt", "y"}
    assert "flaps" not in Limits().shape() and Limits(flaps=0).shape()["flaps"] == 0
    with mock.patch("devkit.sim.l3_search.read_meta", return_value={"level": "w1"}), \
            mock.patch("devkit.sim.l3_search.snapshot_path"):
        ids = {problem_sha12(Segment("s", kit=kit), {"g": 1}, Limits(flaps=f)) for kit in (None, {"air": 1})
               for f in (None, 1)}
    assert len(ids) == 4


def test_a_douse_casts_then_walks_through_attacking_until_the_to_node_and_a_leg_runs_on_from_its_pads(
        tmp_path, monkeypatch):
    """Step R1.29e: ``sim.douse`` is ``Chain.staff``'s recipe as a closed loop in L3: it turns to the barrier (12
    ticks at a 0.15 stick), casts the staff's elements (LT from tick 14, water's X at 16, LT up at 21), then walks
    toward the shape's mirror point holding A 4 ticks every 24 until the feet stand in the to-node for 8 ticks; a
    toy fire wall an attack within 2 m opens once water is cast lets it through, the same start gives the same pads,
    and with nothing cast it never opens.  A leg runs on from those pads: ``Segment.tail`` (``l3.pads`` segments)
    runs after the prefix, the camera ends at its last yaw and it joins the problem's identity;
    ``l3_certify.leg_pads`` runs a doused leg's parts in turn; ``l3_certify.crossing`` reads the barrier on
    f1/g0/r1693's way there (f1.flameSpout15: its shape, water, water 1, the to-node's zone) and on the way back
    ``plan`` sets up (its kit search and barrier crossings, AZ-517): none on f1/g0/r1693's, e2.FireWall_03 at water
    1 on e2/g0/r4376's; ``crossings`` reads every barrier of a leg in turn (Step R1.29f: f1/g0/r1689's way back,
    f1.flameSpout11 then f1.flameSpout13), and a leg doused twice keeps its five pieces in turn (to each barrier,
    each douse's pads, on from the last) with their ticks and least robustness.
    A wall is in the way when crossing to the body's mirror point through it brings the to-node nearer (else
    nothing crosses it, as ``Chain.staff``); a leg's start is read from the snapshot (the leader's simulator ran
    the last one's); and ``_verify`` meets a doused leg's goal at its last row and counts no goal row in a leg's
    lead (an air kit's recast before a way back that starts in its goal)."""
    import types
    from pathlib import Path

    from devkit.sim import douse as dz, l3
    from devkit.sim.l3 import Pad
    from devkit.sim.l3_search import Limits, Segment, problem_sha12, segments, start_of

    class Wall:          # a fire wall at y = 3; water cast (LT with X) and A within 2 m of it open it
        def __init__(self):
            self.s = (0.0, 0.0, False, False)

        def step(self, pad):
            x, y, water, lit = self.s
            h, m = pad.yaw + math.atan2(-pad.stick[0], pad.stick[1]), 0.25 * math.hypot(*pad.stick)
            water = water or {"lt", "x"} <= pad.buttons
            lit = lit or water and "a" in pad.buttons and abs(3.0 - y) < 2.0
            nx, ny = x - m * math.sin(h), y + m * math.cos(h)
            self.s = (nx, y if not lit and y < 3.0 <= ny else ny, water, lit)
            return _ToyRow((self.s[0], self.s[1], 1.0), 0, 200)

    def run(elements):
        return dz.douse(Wall(), _ToyRow((0.0, 0.0, 1.0), 0, 200), (0.0, 3.0, 0.0), elements,
                        lambda r: r.pos[1] > 4.0, 0.0)
    d = run(["water"])
    held = [p.buttons for p in d.pads]
    assert d.passed and d.attacks >= 1 and run(["water"]).pads == d.pads
    assert math.hypot(*d.pads[0].stick) == pytest.approx(0.15) and held[12] == set()
    assert held[13] == {"lt"} and held[15] == {"lt", "x"} and held[19] == {"lt"} and held[20] == set()
    assert held[24:29] == [{"a"}] * 4 + [set()]
    stuck = run([])
    assert not stuck.passed and len(stuck.pads) == dz.schedule([])[2] + dz.THROUGH_MAX

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    _l3_walker(store)
    sim = l3.L3(l3.read_snapshot(l3.snapshot_path("s", store)), {})
    tail = segments([Pad((0.0, 1.0), frozenset(), 0.7)] * 3)
    _, row, cam, _, rows = start_of(sim, Segment("s", settle=1, store=str(store), tail=tail))
    assert (len(rows), cam, row.pos[0]) == (4, 0.7, pytest.approx(rows[0].pos[0] + 3.0))
    assert problem_sha12(Segment("s", settle=1, store=str(store), tail=tail), {"g": 1}, Limits()) != \
        problem_sha12(Segment("s", settle=1, store=str(store)), {"g": 1}, Limits())

    from devkit.reach import l3_certify as cert
    pads, cam = cert.leg_pads({"parts": [{"segs": [[3, 0.0, 0]]}, {"pads": segments(d.pads)},
                                         {"segs": [[2, None, 0]]}]}, 0.0)
    assert (len(pads), pads[3:-2], cam) == (len(d.pads) + 5, d.pads, d.cam)
    c = cert.crossing({"level": "f1", "path": ["f1_core>f1_z011 #6 data"]})
    assert {k: c[k] for k in ("barrier", "shape", "elements", "kit", "to_zones")} == {
        "barrier": "f1.flameSpout15", "shape": "f1/g0/r1033", "elements": ["water"], "kit": {"water": 1},
        "to_zones": ["f1.Z011"]}
    assert cert.crossing({"level": "f1", "node": "f1_z011", "start_node": "f1_core"}, 1) is None
    back = cert.crossing({"level": "e2", "node": "e2_z532", "start_node": "e2_core"}, 1)
    assert (back["barrier"], back["edge"], back["kit"]) == ("e2.FireWall_03", "e2_z007>e2_z006 #83 data", {"water": 1})
    two = cert.crossings({"level": "f1", "node": "f1_z001", "start_node": "f1_core"}, 1)
    assert [(c["barrier"], c["edge"], c["kit"]) for c in two] == [
        ("f1.flameSpout11", "f1_z001>f1_keylocks #56 data", {"water": 1}),
        ("f1.flameSpout13", "f1_z003>f1_core #66 data", {"water": 1})]
    to = [{"segs": [[3, 0.0, 0]], "ticks": 3, "robustness": 0.5, "cam": 0.4},
          {"segs": [[2, None, 0]], "ticks": 2, "robustness": 0.25, "cam": 0.9}]
    P = cert._doused(cert._doused(None, to[0], {"ticks": 7}, segments(d.pads)), to[1], {"ticks": 5}, [])
    on = cert._doused_leg(P, {"goal": "back"}, {"segs": [[1, 0.0, 0]], "ticks": 1, "robustness": 1.0})
    assert (on["parts"], on["ticks"], on["robustness"], on["cam"], len(on["douse"]), on["approach"]) == (
        [{"segs": [[3, 0.0, 0]]}, {"pads": segments(d.pads)}, {"segs": [[2, None, 0]]}, {"pads": []},
         {"segs": [[1, 0.0, 0]]}], 18, 0.25, 0.4, 2, to)
    assert len(cert.leg_pads(on, 0.0)[0]) == len(d.pads) + 6
    ahead = lambda r: abs(10.0 - r.pos[1])                                   # noqa: E731  (the to-node at y 10)
    assert dz.in_the_way(ahead, (0.0, 3.0, 0.0), (0.0, 0.0, 1.0)) and not dz.in_the_way(ahead, (0.0, -3.0, 0.0),
                                                                                          (0.0, 0.0, 1.0))
    seg = Segment("s", settle=1, store=str(store), tail=tail)
    assert cert.leg_start(sim, seg)[1].pos == row.pos == cert.leg_start(sim, seg)[1].pos

    class Walk:                          # y += 1 a tick; the goal: y >= 3
        def reset(self):
            self.y = 0.0

        def step(self, pad):
            self.y += 1.0
            return _ToyRow((0.0, self.y, 1.0), 0, 200)
    monkeypatch.setattr(cert, "start_of", lambda sim, seg: (None, None, 0.0, [Pad()], [sim.step(Pad())]))
    monkeypatch.setattr(cert, "_goal", lambda router, t, target, air: types.SimpleNamespace(
        reached=lambda r: r.pos[1] >= 3.0))
    parts = [{"segs": [[1, 0.0, 0]]}, {"pads": segments([Pad()] * 3)}, {"segs": [[1, 0.0, 0]]}]   # in it from row 2
    doused = {"snapshot": "s", "teleport": None, "target": "z", "parts": parts}
    back = {"target": "z", "segs": [list(cert.RECAST), [1, 0.0, 0]], "lead": 3}       # in the goal from its start
    t = {"kind": "spot", "kit": {}, "goal": "z"}
    assert cert._verify(Walk(), t, [doused, back], None)["ok"] == [True, True]
    assert cert._verify(Walk(), t, [doused, {**back, "lead": 0}], None)["ok"] == [True, False]

def test_the_trick_explorer_keeps_a_charged_catch_in_its_own_cell_and_is_the_same_for_a_seed():
    """Step TD.1 (the trick-discovery plan §3.2): in the catch (0x101) the dynamic cell's speed bucket is linear in
    the charge a Y adds (4.6434 m/s along the stored wall normal; the entry's speed into the wall stays), so each
    press is a new cell at the same place, and a place cell keeps two strings: its shortest (a plain walk there) and
    the one of most potential (the most charged), so a quicker plain visit never evicts a charge.  Exploring a toy with a catchable wall from the same seed gives the same archive."""
    from devkit.sim import l3_explore as X

    class Obs(typing.NamedTuple):
        vel: tuple
        flaps: int = 0
        flaps_used: int = 0
        gauge: float | None = None
        normal: tuple | None = None

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        hp: int = 200
        zone: str | None = None
        obs: Obs | None = None

    class Catch:   # flat ground; a wall at y = 3 (|x| < 2) caught in the air (16 ticks); each Y edge charges
        def __init__(self):
            self.s = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0.0, False)

        def save(self):
            return self.s

        def reset(self, s):
            self.s = s

        def step(self, pad):
            x, y, z, vx, vy, vz, st, timer, charge, held = self.s
            h, m = pad.yaw + math.atan2(-pad.stick[0], pad.stick[1]), math.hypot(*pad.stick)
            edge = "y" in pad.buttons and not held
            if st == 0x101:
                timer, charge = timer - 1, charge + X.CHARGE * edge
                vx = vy = vz = 0.0
                if not timer:
                    st, vy, vz = 2, -charge, charge
            elif st == 0:
                vx, vy = -7 * m * math.sin(h), 7 * m * math.cos(h)
                st, vz = (2, 4.64) if edge else (0, 0.0)
            else:
                vz -= 9.8 / 30
            nx, ny, nz = x + vx / 30, y + vy / 30, z + vz / 30
            if st in (0, 2) and abs(nx) < 2 and y < 3 <= ny:
                st, timer, charge, vx, vy, vz = (0x101, 16, 0.0, 0.0, 0.0, 0.0) if st == 2 else (0, 0, 0.0, 0, 0, 0)
                nx, ny, nz = x, min(y, 2.99), z
            if st == 2 and nz <= 0:
                st, nz, vz = 0, 0.0, 0.0
            self.s = (nx, ny, nz, vx, vy, vz, st, timer, charge, "y" in pad.buttons)
            return Row((nx, ny, nz + 1.0), st, obs=Obs((vx, vy, vz)))

    class Guide:
        def zone(self, row):
            return "toy.Z000"

    at = (0.5, 2.9, 3.0)
    plain = Row(at, 0, obs=Obs((0.3, 0.0, 0.0)))
    # caught at 7 m/s into the wall (its normal -y): |v| runs 7, 2.4, 2.3, 6.9 over the presses, the charge rises
    charged = [Row(at, 0x101, obs=Obs((0.0, 7.0 - k * X.CHARGE, 0.0), normal=(0.0, -1.0, 0.0))) for k in range(4)]
    assert len({X.cells(r, "z")[0] for r in [plain, *charged]}) == 1
    assert len({X.cells(r, "z")[1] for r in [plain, *charged]}) == 5
    arch = X.Archive()
    got = []
    for ticks, r in [(40, charged[0]), (44, charged[1]), (48, charged[2]), (52, charged[3]), (12, plain)]:
        e = X.Entry(len(arch.entries), None, (), ticks, r, 0.0, 0, 0, 0, None)
        arch.add(e)
        got.append(arch.offer(e, "z"))
    assert got == [2, 1, 1, 1, 1]                # a new place and dynamic cell, then a new dynamic cell each
    shortest, best = arch.place[X.cells(plain, "z")[0]]
    assert (arch.entries[shortest].row, arch.entries[best].row) == (plain, charged[3])
    assert arch.live(0).tolist() == [False, False, False, True, True] and arch.live(1).all()

    sim, r0 = Catch(), Row((0.0, 0.0, 1.0), 0, obs=Obs((0.0, 0.0, 0.0)))
    start, lim = sim.save(), X.Limits(steps=12_000, exhaust=400)
    runs = [X.explore(sim, start, r0, Guide(), lim, seed=seed, digest=True) for seed in (2, 2)]
    assert runs[0].archive == runs[1].archive and runs[0].place == runs[1].place > 1 and runs[0].classes["catch"]


def test_a_long_string_splits_at_its_last_settle_point_within_the_gate_into_d172_pieces():
    """Step TD.4b (D172): a string longer than the long-replay gate is cut into pieces of at most the gate's ticks,
    each ending at the last settle point within its reach (10 ticks at rest on the ground, where the next piece's
    replay starts from the halted guest), else at the gate's length (marked unsettled: a join in motion); the
    pieces cover the string tick for tick, and a short string is one piece."""
    from devkit.sim.l3_explore import split

    class Obs(typing.NamedTuple):
        vel: tuple

    class Row(typing.NamedTuple):
        state: int
        obs: Obs

    moving, rest, air = Row(0, Obs((5.0, 0.0, 0.0))), Row(0, Obs((0.0, 0.0, 0.0))), Row(2, Obs((0.0, 0.0, -9.0)))
    rows = [moving] * 1000 + [rest] * 12 + [moving] * 1988 + [rest] * 20 + [air] * 6000 + [moving] * 2980
    pieces = split(rows, most=5000)
    assert [(p["start"], p["ticks"], p["settled"]) for p in pieces] == [(0, 3020, True), (3020, 5000, False),
                                                                        (8020, 3980, False)]
    assert split(rows[:3020]) == [{"start": 0, "ticks": 3020, "settled": True}]


def test_the_trick_explorers_ablations_take_the_speed_from_its_cells_and_draw_no_option_and_no_site_weight():
    """Step TD.4b (the pilot's ablations, the trick-discovery plan §4): ``speed`` keys the dynamic cell without its
    speed bucket, ``options`` never draws an option, ``sites`` never asks the guide's site prior; an ablation joins
    the problem's identity only when set, and any other name (or a bare string) is refused."""
    from devkit.sim import l3_explore as X

    class Obs(typing.NamedTuple):
        vel: tuple
        flaps: int = 0
        flaps_used: int = 0
        gauge: float | None = None

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        obs: Obs

    fast, slow = Row((1.0, 1.0, 1.0), 0, Obs((9.0, 0.0, 0.0))), Row((1.0, 1.0, 1.0), 0, Obs((1.0, 0.0, 0.0)))
    assert X.cells(fast, "z")[1] != X.cells(slow, "z")[1] and X.cells(fast, "z", False) == X.cells(slow, "z", False)

    class Count(X.Option):
        name, fired = "count", 0

        def begin(self, row, rng):
            Count.fired += 1

    class Guide:
        asked = 0

        def zone(self, row):
            return None

        def site_prior(self, row, seen):
            Guide.asked += 1
            return 1.0

    got = []
    for ablate in ((), ("options", "sites")):
        Count.fired = Guide.asked = 0
        sim = _Toy()
        X.explore(sim, sim.save(), _ToyRow((0.0, 0.0, 1.0), 0, 200), Guide(), X.Limits(steps=3000, ablate=ablate),
                  options=[Count()], seed=1)
        got.append((Count.fired > 0, Guide.asked > 0))
    assert got == [(True, True), (False, False)]
    assert "ablate" not in X.Limits().shape() and X.Limits(ablate=["speed", "sites", "speed"]).shape()["ablate"] == [
        "sites", "speed"]
    for bad in (["speeds"], "sites"):
        with pytest.raises(ValueError, match="ablate"):
            X.Limits(ablate=bad)


def test_the_trick_miner_counts_presses_takeoffs_slope_contacts_and_hoists_and_names_the_tricks_a_trace_used():
    """Step TD.3 (the trick-discovery plan §3.5): one miner for a demo trace (the recorder's rows) and an L3 string
    counts each button's presses, the takeoffs (entries into the air), the slope contacts (entries into state 3) and
    the hoists, and names the tricks from the game's rules: a hoist (0x100 straight from the air, clip 66), a slope
    hop with an LT+Y recast, a chained roll (40 rows of 0x100: two rolls) ending in a mid-air roll jump, a roll off
    an edge with no Y (no roll jump), a step-up (clip 53), a steep walk (a 0.72 face, rising), a charge in the catch
    (two presses), a deflection (lift off a steep face with no press) and an 0x100 off the slope no rule names (a
    candidate).  An older trace (no animation or stored normal) still gives the hoist, the step-up, the rolls and
    the candidate."""
    from devkit.sim import l3_explore as X
    from devkit.sim import tricks_detect as td

    assert (td.AIRBORNE, td.CHARGE_STEP) == (X.AIRBORNE, X.CATCH_STEP)      # the miner's copies (it loads no L3)

    rows = []

    def put(n, st, b=(), v=(0.0, 0.0, 0.0), dz=0.0, anim=None, n_=(0.0, 0.0, 1.0)):
        for _ in range(n):
            z = (rows[-1]["body"][2] if rows else 0.0) + dz
            rows.append({"n": len(rows), "st": st, "stt": 0.0, "vel": list(v), "body": [0.0, 0.0, z], "fl": 0,
                         "pad": {"ly": 1.0, **{k: 1.0 for k in b}}, "anim": anim, "nrm": list(n_), "fuel": 1.0})
    put(5, 0)
    put(1, 2, ("y",), (0, 0, 4.6))
    put(14, 2, v=(0, 0, -1.0))
    put(36, 0x100, dz=0.05, anim=66)                             # the hoist
    put(3, 3, n_=(0.0, -0.73, 0.68))                             # a slope contact, a jump off it and a recast
    put(1, 2, ("y",), (0, 0, 4.0))
    put(1, 2, ("lt", "y"))
    put(10, 2)
    put(3, 0)
    put(1, 0x100, ("blk",), anim=102)
    put(39, 0x100, dz=-0.1, anim=102)                            # a roll chained into a second, off a ledge
    put(1, 2, ("y",), (0, 0, 4.643))                             # the end-tick jump in mid-air
    put(10, 2)
    put(2, 0)
    put(1, 0x100, ("blk",), anim=102)
    put(20, 0x100, dz=-0.1, anim=102)                            # a roll off an edge, no Y: no roll jump
    put(6, 2, v=(0, 0, -2.0))
    put(2, 0)
    put(6, 0x100, dz=0.1, anim=53)                               # a step-up
    put(12, 0, dz=0.06, n_=(0.0, -0.69, 0.72))                   # a steep walk
    put(1, 2, ("y",), (0, 0, 4.0))
    put(2, 2)
    wall = (0.0, -1.0, 0.0)
    put(1, 0x101, n_=wall)                                       # the catch: two presses, two charges
    put(1, 0x101, ("y",), (0, -4.64, 0), n_=wall)
    put(1, 0x101, v=(0, -4.64, 0), n_=wall)
    put(1, 0x101, ("y",), (0, -9.29, 0), n_=wall)
    put(3, 2, v=(0, -9.29, 5.0), n_=wall)
    put(1, 2, v=(0, -6.0, 7.5), n_=(0.0, -0.95, 0.3))            # lift off a steep face, no press
    put(3, 0)
    put(2, 3, n_=(0.0, -0.73, 0.68))
    put(8, 0x100, dz=0.1, anim=70)                               # an 0x100 off the slope no rule names
    put(2, 0)
    ticks = td.from_trace(rows)

    class Obs(typing.NamedTuple):
        vel: tuple
        anim: int | None
        flaps_used: int
        normal: tuple

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        obs: Obs

    class Pad(typing.NamedTuple):
        buttons: frozenset

    names = {"blk": "black"}
    l3_rows = [Row(tuple(r["body"]), r["st"], Obs(tuple(r["vel"]), r["anim"], 0, tuple(r["nrm"]))) for r in rows]
    pads = [Pad(frozenset(names.get(k, k) for k in r["pad"] if k != "ly")) for r in rows]
    assert td.from_l3(l3_rows, pads) == ticks                    # an L3 string's rows read the same way
    m = td.mine(ticks)
    assert (m["presses"]["black"], m["presses"]["y"], m["presses"]["lt"]) == (2, 6, 1)
    assert (m["takeoffs"], m["slope_contacts"], m["hoists"]) == (6, 2, 1)
    assert m["labels"] == {"CANDIDATE": 1, "DEFLECT_LAUNCH": 1, "HOIST": 1, "ROLL_CHAIN": 1, "ROLL_JUMP_AIR": 1,
                           "SLOPE_RECAST_HOP": 1, "STEEP_WALK": 1, "STEP_UP": 1, "TJUMP_CHARGE": 1}
    old = td.mine(td.from_trace([{k: v for k, v in r.items() if k not in ("anim", "nrm")} for r in rows]))
    assert old["labels"] == {"CANDIDATE": 1, "HOIST": 1, "ROLL_CHAIN": 1, "ROLL_JUMP_AIR": 1, "SLOPE_RECAST_HOP": 1,
                             "STEP_UP": 1}


def test_the_explorers_options_are_registered_and_each_reacts_to_the_rows_it_sees():
    """Step TD.3 (the trick-discovery plan §3.2): the explorer's limits carry every option by spec; each fires on its
    own precondition and steers by each tick's row: the hoist runs, jumps early when stopped against a face and
    pushes into the face the air contact reports until the hoist (0x100) ends; the slope hop jumps uphill off a
    slope and flaps; the steep walk heads uphill on a 0.6-0.8 face; the roll chain presses BLACK, chains on its
    drawn roll tick (the last, 20, too) and holds Y into the last roll's end."""
    import random

    from devkit.sim import l3_explore as X
    from devkit.sim import l3_options as O

    class Obs(typing.NamedTuple):
        vel: tuple = (0.0, 0.0, 0.0)
        normal: tuple = (0.0, 0.0, 1.0)
        flaps: int = 0
        flaps_used: int = 0
        gauge: float | None = None

    class Row(typing.NamedTuple):
        state: int
        obs: Obs = Obs()

    opts = [X.option(s) for s in X.Limits().options]
    assert [o.name for o in opts] == ["hoist", "slope_hop", "steep_walk", "roll_chain"]
    hoist, slope, steep, roll = opts
    run, stopped, face = Row(0, Obs((7.0, 0.0, 0.0))), Row(0, Obs((0.5, 0.0, 0.0))), Obs(normal=(0.0, -1.0, 0.0))
    p = {"h": 1.0, "run": 12, "hold": 2, "jump": None, "up": False}
    got = [hoist.act(p, r, t) for t, r in enumerate([run] * 4 + [stopped, Row(2), Row(2, face), Row(0x100), Row(0)])]
    assert [g and (round(g[0], 3), g[2]) for g in got] == [
        (1.0, frozenset()), (1.0, frozenset()), (1.0, frozenset()), (1.0, frozenset()),
        (1.0, O.Y), (1.0, O.Y), (0.0, frozenset()), (0.0, frozenset()), None]
    assert hoist.applies(Row(2, face)) and not hoist.applies(Row(2)) and hoist.applies(run)
    on = Row(3, Obs(normal=(0.0, 0.73, 0.68), flaps=2))
    assert slope.applies(on) and not slope.applies(run) and abs(O.uphill(on) - math.pi) < 1e-9
    p = {"h": math.pi, "mag": 1.0, "hold": 2, "flap": 6, "cast": None}
    got = [slope.act(p, r, t) for t, r in enumerate([on, Row(2), *[Row(2, Obs(flaps=2))] * 6, Row(0)])]
    assert [g and g[2] for g in got] == [O.Y, O.Y] + [frozenset()] * 4 + [O.Y, O.Y, None]
    walk = Row(0, Obs(normal=(0.69, 0.0, 0.72)))
    assert steep.applies(walk) and not steep.applies(run)
    p = steep.begin(walk, random.Random(0))
    assert abs(steep.act(p, walk, 0)[0] - (O.uphill(walk) + p["off"])) < 1e-9 and O.uphill(walk) == math.pi / 2
    p = {"h": 0.5, "rolls": 2, "chain": 20, "y": 4, "end": None}
    rows = [run] + [Row(0x100)] * 40 + [Row(2), Row(2)]
    got = [roll.act(p, r, t) for t, r in enumerate(rows)]
    pressed = {t: g[2] for t, g in enumerate(got) if g and g[2]}
    assert pressed == {0: O.BLACK, 19: O.BLACK, **{t: O.Y for t in range(22, 41)}} and got[41] and got[42] is None


def test_the_trick_explorer_records_touched_faces_entered_volumes_regions_and_zone_steps_and_the_census_counts_them():
    """Step TD.4 (the trick-discovery plan §3.4, §3.6): each explored row's touched face (the stored contact
    normal's, ``obs.contact`` on the guide's level) and the push or trigger volumes its body centre is in are
    tallied by id and state class, a region's picks since its last new cell mark it saturated, each step from a
    zone stood in to another is recorded row by row (a zone a move only passes through counts), and the site
    prior's visited sites are each exploration's own (one seed run twice on one guide keeps one archive); the site
    miner finds, by one rule, a slope patch, a climb column (3 m and more), a lip (a wall under a ledge, within the
    kit's apex plus the rim step-up), a thin wall with an open top (open air behind it over a floor), a spring, a
    push volume and a trigger poking out into open air (its void share: points with no floor under them); the
    census counts each surface class's faces, those touched, those touched in the class's own state, the sites
    tried (a face touched or a volume entered; runs with no volume record leave a volume unmeasured) and the exits
    with no logic way in that were reached."""
    from devkit.rando.draft import sites as S
    from devkit.sim import l3_explore as X
    from devkit.sim.l3 import Pad
    from devkit.sim.obs import Obs
    from tests.test_reach_model import _box, _level, _quad, _side

    th = math.acos(0.65)                                   # a 0.65 slope: state 3 in game
    top = 5 * math.tan(th)
    up, slope_n = (0.0, 0.0, 1.0), (0.0, -math.sin(th), 0.65)
    inward = lambda tris: [(a, c, b) for a, b, c in tris]   # noqa: E731  the tern's winding for a volume: faces in
    lv = _level(_quad(0, 0, 10, 5, 0.0) + _quad(0, 5, 10, 10, 0.0, z1=top) + _quad(0, 10, 10, 15, top),
                (inward(_box(60, 0, 5.0, 62, 2, 7.0)), {}),                     # a trigger in the air
                (inward(_box(2, 1, 0.0, 4, 3, 2.0)), {"pushEnable": 1.0}),      # a push volume on the floor
                chunks=[(0x8052, _side((20, 4), (20, 0), 0.0, 4.0)),            # a climbable wall, 4 m
                        (0x8050, _box(30, 0, 0.0, 32, 2, 1.0)),                  # a 1 m block
                        (0x8050, _quad(40, 4, 44, 10, 0.0) + _side((40, 7), (44, 7), 0.0, 2.0)),   # a sheet, a floor
                        (0x8054, _quad(50, 0, 52, 2, 0.0))])                     # a spring pad

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        obs: Obs
        hp: int = 200
        zone: str | None = None

    class Walk:   # 7 m/s along the stick over the floor (state 0), up the slope (state 3) onto the upper floor
        def __init__(self):
            self.s = (5.0, 2.0)

        def save(self):
            return self.s

        def reset(self, s):
            self.s = s

        def step(self, pad):
            h, m = pad.yaw + math.atan2(-pad.stick[0], pad.stick[1]), math.hypot(*pad.stick)
            x = min(max(self.s[0] - 7 * m * math.sin(h) / 30, 0.5), 9.5)
            y = min(max(self.s[1] + 7 * m * math.cos(h) / 30, 0.5), 14.5)
            self.s = (x, y)
            z, st, n = (0.0, 0, up) if y < 5 else ((y - 5) * math.tan(th), 3, slope_n) if y < 10 else (top, 0, up)
            return Row((x, y, z + 1.0), st, Obs((x, y, z + 1.0), (0.0, 0.0, 0.0), st, 200, 200, 0, normal=n,
                                                  gauge=1.0))

    class Guide:   # a 0.3 m zone at the slope's top, which a walk (0.23 m a tick at most) can't step over
        level = lv

        def zone(self, row):
            y = row.pos[1]
            return "t.Z000" if y < 5 else None if y < 10 else "t.Z002" if y < 10.3 else "t.Z001"

    sim = Walk()
    start = sim.save()
    r0 = sim.step(Pad(yaw=0.0))
    res = X.explore(sim, start, r0, Guide(), X.Limits(steps=20_000, idle=8), seed=1)
    assert res.transitions["t.Z000>t.Z002"][0] >= 1 and res.transitions["t.Z002>t.Z001"][0] >= 1
    assert "t.Z000>t.Z001" not in res.transitions and res.summary()["transitions"] == res.transitions
    cells, picks, saturated = res.regions["t.Z000"]
    assert cells > 0 and picks >= 8 and saturated            # 8 picks there with no new cell (Limits.idle)
    assert set(res.touched) == {(0, "ground"), (1, "ground"), (2, "slope"), (3, "slope"), (4, "ground"),
                                (5, "ground")} and res.summary()["faces_touched"] == 6
    push = int(lv.tris_of(2).min())
    assert set(res.entered) == {(push, "ground")}

    exits = {"t/g0/r1": ["p1"], "t/g0/r2": ["p2"]}
    found = S.mine(lv, exits=exits)
    by = {c: [s for s in found if s.cls == c] for c in S.SITES}
    assert {c: len(v) for c, v in by.items()} == {"slope": 1, "slide": 0, "steep": 0, "climb": 1, "lip": 1,
                                                  "thin": 1, "open": 1, "trigger": 1, "speed": 2, "oob": 0}
    assert (by["climb"][0].height, by["trigger"][0].void, by["slope"][0].id) == (4.0, 1.0, "t.slope.000")
    assert by["lip"][0].public() == {"id": "t.lip.000", "class": "lip", "faces": 10, "m2": 12.0, "height_m": 1.0}
    faces = S.exit_faces(lv, exits=exits)
    c = S.census(lv, found, res.touched, entered=res.entered, exits=faces, no_way=["t/g0/r2"])
    sur = c["surface"]
    assert [sur[k][f] for k, f in (("floor", "touched"), ("floor", "in_state"), ("slope", "touched"),
                                   ("slope", "in_state"), ("climb", "faces"), ("climb", "touched"),
                                   ("spring", "faces"), ("thin", "faces"))] == [4, 4, 2, 2, 2, 0, 2, 2]
    assert [(c["sites"][k]["tried"], c["sites"][k].get("unmeasured")) for k in ("slope", "climb", "speed",
                                                                               "trigger")] == [
        (1, None), (0, None), (1, None), (0, None)] and list(c["sites"]["lip"]["ids"]) == ["t.lip.000"]
    assert c["exits"] == {"exits": 2, "no_logic_way_in": 1, "reached": 1, "no_logic_way_in_reached": 1}
    old = S.census(lv, found, res.touched, exits=faces)                  # runs from before the volume record
    assert [old["sites"][k].get("unmeasured") for k in ("speed", "trigger")] == [1, 1] and old["exits"]["reached"] \
        is None

    guide = Guide()
    guide.site_prior = S.Prior(found)
    seen: set = set()
    assert guide.site_prior(Row((20 / 3, 20 / 3, top / 3 + 1.0), 3, None), seen) > 1.0 and seen   # on the slope
    runs = [X.explore(sim, start, r0, guide, X.Limits(steps=3000), seed=2, digest=True) for _ in range(2)]
    assert runs[0].archive == runs[1].archive


@pytest.mark.parametrize("native", [False, True], ids=["python", "c-step"])
def test_fast_l3_steps_pokes_and_resets_bit_for_bit_as_l3_does(tmp_path, monkeypatch, native):
    """Step R2.19a (R2.17's emulator prototype): FastL3 (Unicorn's virtual TLB, data pages R+W, translation drops
    over code pages only) gives L3's rows and memory: an input string with a camera turn, a teleport, a data write
    and resets, and a poke of the update's code takes effect on the next step and a reset brings the old code back.
    Step R2.19m: so does its C step (the fill, and each tick without ``deep`` with the update's hooks in C), on
    ticks with and without ``deep`` (the C step's and the Python hooks swapped in turn); ``FASTL3_STEP=python`` (X1's
    re-proof) steps every tick in Python and leaves the library's inline exit test out of a worker's switches."""
    import math

    from devkit.sim.l3 import L3, L3Error, Pad, read_snapshot
    from devkit.reach.l3_fast import LIB_NAME, FastL3, library, step_lib, worker_env

    assert not native or step_lib() is not None, "the C step needs the ziglang wheel (uv sync)"
    monkeypatch.setenv("FASTL3_STEP", "c" if native else "python")
    (lib := library(tmp_path / "cache")).mkdir(parents=True)
    (lib / LIB_NAME).touch()
    assert ("UC_TB_EXIT_INLINE" in worker_env(tmp_path / "cache")) == native

    def drive(sim):
        y = frozenset({"y"})
        rows = sim.run([Pad((0.0, 1.0), y), Pad((0.0, 0.5), y, math.pi / 2), Pad()])
        start = sim.save()
        rows += [sim.teleport((1.0, 2.0, 3.0), math.pi), *sim.run([Pad((0.0, 2.0))] * 2)]
        sim.write(0x100050, b"\x07")
        rows += sim.run([Pad((0.0, 1.0), y)])
        sim.reset(start)
        rows += sim.run([Pad((0.0, -1.0))] * 2)
        sim.reset()
        return rows + sim.run([Pad((0.0, 1.0), y)]), sim.read(0x100000, 0x1000)

    walker = read_snapshot(_l3_walker(tmp_path))
    for deep in (True, False, True) if native else (True,):
        fast, base = FastL3(walker, {}, code={0x8C, 0x85}), L3(walker, {})
        fast.deep = base.deep = deep
        assert drive(fast) == drive(base) and fast.data_fetch == 0 and fast.inval_skipped > 0
        assert (fast.native_steps > 0) == (native and not deep) and (fast.fills > 0) == fast.vtlb
        assert (fast.walk != {"mode": 0}) == native   # FASTL3_STEP=python loads no C step at all
    if native:                            # one simulator, its hooks swapped as deep goes off and on again
        fast, base = FastL3(walker, {}, code={0x8C, 0x85}), L3(walker, {})
        for deep in (False, True, False):
            fast.deep = base.deep = deep
            assert drive(fast) == drive(base)
        assert fast.native_steps == 2 * 10     # the two drives without deep, every tick

    ent, upd = 0x100000, 0x8C230
    code = bytes.fromhex("89c8" "c7405011000000") + b"\xe9" + _rel(upd + 2 + 7, 0x8C3F1)
    (tmp_path / "p").mkdir(mode=0o700)
    sim = FastL3(read_snapshot(_l3_snapshot(tmp_path / "p", {upd: code, 0x8C3F1: b"\xc3"}, {})[0]), {}, code={0x8C})
    sim.deep = not native
    got = []
    for poke in (None, b"\x22", None):
        if poke:
            sim.write(upd + 5, poke)
        elif got:
            sim.reset()
        sim.step()
        got.append(sim.u32(ent + 0x50))
    assert got == [0x11, 0x22, 0x11]
    sim.write(upd, b"\xeb\xfe")                               # jmp $: its watchdog stops a runaway
    with pytest.raises(L3Error, match="did not return within 200000 us"):
        sim.step(timeout_us=200_000)
    assert sim.native_steps == (4 if native else 0)


def test_the_c_walk_drops_the_faces_the_games_face_loop_drops_and_leaves_its_state(tmp_path, monkeypatch, usa):
    """Step R2.19m (m4): the game's own face loop of the collision walk (0xD1E80 to 0xD2303, the vanilla XBE's bytes)
    over a seeded chunk and query frame, run on FastL3 with the C walk off, dropping faces and in check mode (the face
    test 0xB9E60 a stub that hits, each hit taking 1.0 off the query's [ebp+0x10], so a tested face skipped shows),
    leaves the same registers, x87 status word, frame and query; the C walk drops faces and the check mode's decision
    is the game's on every face (one face with a vertex index past the chunk's is outside the envelope)."""
    import random

    from azurkit.tools.randomizer.ports import resolve_va_to_file
    from devkit.sim.l3 import _STOP, read_snapshot
    from devkit.reach.l3_fast import WALK_HEAD, FastL3, step_lib
    from unicorn import x86_const as X

    assert step_lib() is not None, "the C step needs the ziglang wheel (uv sync)"
    xbe = usa["default.xbe"]
    loop_end = 0xD2303
    off = resolve_va_to_file(xbe, WALK_HEAD)
    loop = xbe[off:off + loop_end - WALK_HEAD]
    rng = random.Random(7)
    frame, ebp, chunk, n = 0x104000, 0x104800, 0x105000, 60
    verts = sorted(tuple(rng.randrange(-2000, 2000) for _ in range(3)) for _ in range(n))   # by x, as a chunk's
    faces = [[i, i + 1, i + 2, 0] for i in (rng.randrange(n - 2) for _ in range(150))]     # small faces
    faces[70][1] = n + 3                                         # past the chunk's vertices: the game's own path
    data = bytearray(0x16) + struct.pack(f"<{3 * n}h", *(c for v in verts for c in v))
    data[6] = n
    data += bytes(b for f in faces for b in f)
    fr = bytearray(0x150)
    struct.pack_into("<i", fr, 0x14, 3)                          # the loop's index (from face 3)
    struct.pack_into("<i", fr, 0x30, len(faces))                 # and its end
    for k, v in zip((0x80, 0x84, 0x88, 0x90, 0x94, 0x98, 0xA0, 0xA4, 0xA8, 0xB0, 0xB4, 0xB8),
                    (0.0039, 0.0002, -0.0001, -0.0003, 0.0038, 0.0004, 0.0001, -0.0002, 0.0039, 0.25, -0.5, 0.125)):
        struct.pack_into("<f", fr, k, v)
    for k, v in zip((0x18, 0x1C, 0x20, 0xCC, 0xE8, 0xEC), (-1.5, -1.5, -1.5, 1.5, 1.5, 1.5)):
        struct.pack_into("<f", fr, k, v)
    q = bytearray(0x40)                                          # the query: a hit's fld [ebp+0x10], fsub [esi+0x1C]
    struct.pack_into("<f4xI", q, 0x10, 100.0, ebp + 0x20)        # with esi = [ebp+0x18] = ebp+0x20,
    struct.pack_into("<If", q, 0x38, 0x5A5A, 1.0)                # whose +0x18 goes to [esp+0x74]
    code = {WALK_HEAD: loop[:0xD2000 - WALK_HEAD], 0xD2000: loop[0xD2000 - WALK_HEAD:],   # a page each
            loop_end: b"\xe9" + _rel(loop_end, _STOP),
            0xB9E60: bytes.fromhex("b001c21800"),                # the face test: a hit (mov al, 1; ret 0x18)
            frame: bytes(fr), ebp: bytes(q), chunk: bytes(data)}
    path, _ = _l3_snapshot(tmp_path, code, {})
    ends, walks = [], []
    for mode in ("0", "1", "check"):
        monkeypatch.setenv("FASTL3_WALK", mode)
        sim = FastL3(read_snapshot(path), {}, code={0xD1, 0xD2, 0xB9, 0x8C, 0x85})
        sim._run(WALK_HEAD, None, {X.UC_X86_REG_ESP: frame, X.UC_X86_REG_EBP: ebp, X.UC_X86_REG_EBX: chunk,
                                   X.UC_X86_REG_ECX: 3}, 2_000_000)
        regs = [sim.uc.reg_read(r) for r in (X.UC_X86_REG_EAX, X.UC_X86_REG_EBX, X.UC_X86_REG_ECX, X.UC_X86_REG_EDX,
                                             X.UC_X86_REG_ESI, X.UC_X86_REG_EDI, X.UC_X86_REG_EBP,
                                             X.UC_X86_REG_ESP, X.UC_X86_REG_FPSW)]
        ends.append((regs, sim.read(frame, 0x150), sim.read(ebp, 0x40)))
        walks.append(sim.walk)
    off_, drop, check = walks
    assert ends[0] == ends[1] == ends[2] and ends[0][0][2] == len(faces)
    hits = 100.0 - struct.unpack_from("<f", ends[0][2], 0x10)[0]           # the faces the game tested
    assert hits > 0 and hits + drop["dropped"] <= len(faces) - 3
    assert off_["heads"] == 0 and drop["dropped"] > 50 and drop["unsafe"] >= 1
    assert (check["checked"], check["differ"], check["unsafe"]) == (len(faces) - 3 - 1, 0, 1)


def test_l3_pool_keeps_its_workers_and_gives_the_same_winners_whatever_their_count(tmp_path, monkeypatch):
    """Step X.10: a persistent pool per snapshot (spawned workers, each loading the snapshot once and serving tasks
    from one queue) runs input strings and many search problems at once; every task starts from the snapshot, so
    one worker and three give the same rows and the same winners (the lowest seed index that reached), and the
    same processes serve every call.  Step R1.16: only the winner is graded, its robustness trials run as tasks
    across the pool, to the value ``l3_search.robustness`` gives it in one process, at the problem's frame rate
    (AZ-379: a chain on a 60 fps build grades at 60)."""
    import json

    from devkit.reach import l3_pool
    from devkit.reach.l3_pool import Pool, Problem, pids, solve_many, trace
    from devkit.sim.l3_search import Limits, Segment

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    _l3_walker(store)
    strings = [[{"n": 3, "stick": [0.0, 1.0], "buttons": ["y"]}], [{"n": 2, "stick": [0.0, 0.5], "yaw": 1.0}],
               [{"n": 4, "stick": [0.0, -1.0]}]]
    spec = {"module": __name__, "factory": "_ReachX"}
    problems = [Problem(Segment("s", settle=1, store=str(store)), {**spec, "kwargs": {"x": x}},
                        Limits(steps=300, ticks=40, seg=2, hold=1, exhaust=40), seeds=3, rate=rate)
                for x, rate in ((7.0, 30.0), (4.0, 120.0), (99.0, 30.0))]
    rates, real_jittered = [], l3_pool.jittered
    monkeypatch.setattr(l3_pool, "jittered", lambda segs, **k: rates.append(k.get("rate")) or real_jittered(segs, **k))
    got = []
    for n in (1, 3):
        with Pool("s", {}, store=store, workers=n) as pool:
            ids = {*pool.map(pids, [()] * 6), *pool.map(pids, [()] * 6)}
            runs = pool.map(trace, [(False, s) for s in strings])
            res = solve_many(pool, problems)
        assert len(ids) <= n
        got.append((runs, json.loads(json.dumps(res), object_hook=lambda d: {k: v for k, v in d.items()
                                                                              if k not in ("seconds", "steps_per_s")})))
    assert got[0] == got[1]
    runs, res = got[0]
    assert [(len(r), e) for r, e in runs] == [(3, None), (2, None), (4, None)] and runs[0][0][0][1:3] == (0, 200)
    assert [r["reached"] for r in res] == [True, True, False] and res[0]["winner"]["index"] == 0
    assert len(res[2]["runs"]) == 3 and all(not x["taint"] for r in res for x in r["runs"])
    from devkit.sim import l3
    from devkit.sim.l3_search import robustness, start_of
    sim = l3.L3(l3.read_snapshot(l3.snapshot_path("s", store)), {})
    assert sorted(rates) == [30.0, 30.0, 120.0, 120.0]   # the two winners graded, once per pool size
    for r, x, p in zip(res[:2], (7.0, 4.0), problems):
        w = r["winner"]
        start, _, cam, _, _ = start_of(sim, problems[0].seg)
        assert w["robustness"] == robustness(sim, start, w["segs"], _ReachX(x), cam=cam, trials=16, seed=w["seed"],
                                             rate=p.rate)
    assert ["robustness" in x for r in res for x in r["runs"]] == [x is r["runs"][-1] and r["reached"]
                                                                   for r in res for x in r["runs"]]


def test_a_seeds_error_stays_with_its_seed_and_the_batch_goes_on(tmp_path, monkeypatch):
    """Step X.52: in a batch of problems, a seed whose start raises ``L3Error`` in its worker (whole steps hanging
    in the render after a teleport) is a run that failed at its start, its site counted; a task that raises any
    other error is that seed's run, its error counted; both are tainted (no refutation); a winner's trial that
    raises is counted and not graded; the other problems still find their winners, and only a broken pool ends the
    batch.  The explorer's seeds too (Step X.52b): a start that raises fails that seed's run (``start: <the
    error>``, the problem's verdict when every seed's did, inconclusive) and the batch's other problems run on.  A
    pool started inside a spawned process (a script without the ``__main__`` guard, run again in each worker) is
    refused at once, by name."""
    import concurrent.futures

    from devkit.reach import l3_pool
    from devkit.sim import l3
    from devkit.reach.l3_pool import Pool, Problem, Worker, solve_many
    from devkit.sim.l3_search import Limits, Segment

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    _l3_walker(store)

    class Here:                    # a pool of one worker in this process (so the patched start reaches it)
        snapshot, name, workers = "s", "l3 test", 1

        def __init__(self):
            self.store, self.stop = str(store), bytearray(l3_pool.SLOTS)
            self.w = Worker("s", self.store, {}, self.stop)

        def submit(self, fn, *args):
            f = concurrent.futures.Future()
            try:
                f.set_result(fn(self.w, *args))
            except Exception as exc:
                f.set_exception(exc)
            return f
    real = l3_pool.start_of

    def start_of(sim, seg):        # settle 2: the start hangs in the render, as w4/g0/r645's did
        if seg.settle == 2:
            raise l3.L3Error("0x54800 did not return within 5000000 us (at 0xf4edf)", "render timeout@0xf4edf")
        return real(sim, seg)
    monkeypatch.setattr(l3_pool, "start_of", start_of)
    tried = []

    def trial(*args, **kw):        # the winner's first trial raises, the other reaches
        tried.append(1)
        if len(tried) == 1:
            raise RuntimeError("a worker's wall clock")
        return True
    monkeypatch.setattr(l3_pool, "trial", trial)
    spec = {"module": __name__, "factory": "_ReachX", "kwargs": {"x": 7.0}}
    lim = Limits(steps=300, ticks=40, seg=2, hold=1, exhaust=40)
    res = solve_many(Here(), [Problem(Segment("s", settle=1, store=str(store)), spec, lim, seeds=2, trials=2),
                              Problem(Segment("s", settle=2, store=str(store)), spec, lim, seeds=2),
                              Problem(Segment("s", settle=1, store=str(store)), {**spec, "factory": "_NoSuchGoal"},
                                      lim, seeds=2)])
    assert [r["reached"] for r in res] == [True, False, False]
    assert (res[0]["winner"]["robustness"], res[0]["winner"]["trial_errors"]) == (1.0, 1)
    assert [(x["why"], x["fault_sites"], x["taint"]) for x in res[1]["runs"]] == [
        ("start: 0x54800 did not return within 5000000 us (at 0xf4edf)", {"render timeout@0xf4edf": 1},
         ["failed:start"])] * 2
    assert all(x["why"].startswith("error: AttributeError") and not x["reached"] and x["fault_sites"] == {"other": 1}
               and x["taint"] == ["failed:error"] for x in res[2]["runs"])
    from devkit.sim import l3_explore as X
    monkeypatch.setattr(X, "start_of", start_of)
    got = X.explore_many(Here(), [X.Problem(Segment("s", settle=1, store=str(store)), spec, X.Limits(steps=2000)),
                                  X.Problem(Segment("s", settle=2, store=str(store)), spec, X.Limits(steps=2000), 2)])
    hung = "start: 0x54800 did not return within 5000000 us (at 0xf4edf)"
    assert got[0]["found"] and (got[1]["verdict"], got[1]["inconclusive"]) == (hung, True)
    assert [(x["verdict"], x["fault_sites"], x["taint"]) for x in got[1]["runs"]] == [
        (hung, {"render timeout@0xf4edf": 1}, ["failed:start"])] * 2

    class Broken(Here):
        def submit(self, fn, *args):
            f = concurrent.futures.Future()
            f.set_exception(concurrent.futures.process.BrokenProcessPool("a worker died"))
            return f
    with pytest.raises(concurrent.futures.process.BrokenProcessPool):
        solve_many(Broken(), [Problem(Segment("s", settle=1, store=str(store)), spec, lim, seeds=2)])
    monkeypatch.setattr(l3_pool.mp.current_process(), "_inheriting", True, raising=False)   # a child importing it
    with pytest.raises(RuntimeError, match='started inside a spawned worker process.*__name__ == "__main__"'):
        Pool("s", {}, store=store)


def test_an_l3_pool_task_waits_while_the_pause_file_exists_and_runs_once_it_is_gone(tmp_path, monkeypatch, capsys):
    """Step 4.86b (D1357): while a gate runs its pause file exists, and each task an L3 pool's worker takes
    (``l3_pool._call``) first waits for the file to go, so no step's watchdog runs while it waits; the pause is
    counted and logged as it starts and ends.  A worker of a pool started ``pause=False`` (an xemu sitting's) never
    waits, nor one under pytest with no ``AZURKIT_PAUSE_FILE`` set: a gate's own suite runs while its file exists."""
    import threading

    from devkit.reach import l3_pool, pause

    flag = tmp_path / "gate.pause"
    monkeypatch.setenv(pause.ENV, str(flag))
    monkeypatch.setattr(pause, "POLL_S", 0.02)
    monkeypatch.setattr(pause, "PAUSES", 0)
    monkeypatch.setattr(pause, "PAUSED_S", 0.0)
    monkeypatch.setattr(l3_pool, "Worker", lambda *a: "worker")
    monkeypatch.setattr(l3_pool, "_W", l3_pool._W)
    monkeypatch.setattr(l3_pool, "_PAUSE", l3_pool._PAUSE)
    l3_pool._init("s", None, b"", None, None)             # a research pool's worker
    flag.touch()
    ran, got = [], []
    task = threading.Thread(target=lambda: got.append(l3_pool._call(lambda w, x: ran.append(w) or x + 1, (6,))),
                            daemon=True)
    task.start()
    task.join(0.5)
    assert task.is_alive() and not ran                    # held before it starts
    flag.unlink()
    task.join(10)
    assert (got, ran, pause.PAUSES) == ([7], ["worker"], 1)
    err = capsys.readouterr().err
    assert (err.count("paused while"), err.count("resumed after")) == (1, 1)
    flag.touch()
    l3_pool._init("s", None, b"", None, None, pause=False)   # a sitting's pool's worker: at once
    late = threading.Thread(target=lambda: got.append(l3_pool._call(lambda w: w, ())), daemon=True)
    late.start()
    late.join(2)
    assert not late.is_alive() and got[-1] == "worker" and pause.PAUSES == 1
    monkeypatch.delenv(pause.ENV)                          # under pytest with no file named: never a pause
    assert pause.path() is None and pause.wait() == 0.0 and pause.PAUSES == 1


def test_l3_conformance_corpus_keeps_each_replay_and_reruns_it_against_xemu(tmp_path):
    """Step X.10: each xemu replay of an L3 string goes into the private corpus (the string with its teleport,
    both backends' per-tick digests, a coordinate-free verdict: passed, the first diverging tick); a rerun runs
    every string in L3 again from its kept snapshot and compares with xemu, so a record that passed and now
    diverges is a regression, and a change in L3's own trace is named by its first tick."""
    import json
    import math

    from devkit.sim import corpus
    from devkit.sim.l3 import L3, Pad, read_snapshot

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    snap = read_snapshot(_l3_walker(store))
    sim = L3(snap, {})
    pads = [Pad(), Pad((0.0, 1.0), frozenset({"y"}), 0.3), Pad((0.0, 0.5)), Pad()]
    rows = [sim.teleport((1.0, 2.0, 3.0), math.pi), *sim.run(pads[1:])]
    got = [{"k": r.k, "pos": r.pos, "state": r.state, "hp": r.hp, "obs": r.obs} for r in rows]
    off = [*got[:2], {**got[2], "obs": got[2]["obs"]._replace(pos=(9.0, 9.0, 9.0))}, got[3]]
    assert [{k: v[k] for k in ("passed", "divergence", "ticks")} for v in
            (corpus.record(snap.meta, False, pads, rows, g, store=store) for g in (got, off))] == [
        {"passed": True, "divergence": None, "ticks": 4}, {"passed": False, "divergence": 2, "ticks": 4}]
    assert corpus.corpus_path(store).stat().st_mode & 0o777 == PRIVATE
    res = corpus.rerun({}, store=store)
    assert [(r["passes_now"], r["divergence_now"], r["l3_changed_at"], r["error"]) for r in res] == [
        (True, None, None, None), (False, 2, None, None)]
    recs = corpus.read(store)                    # an engine change: L3 now differs from xemu (and itself) at tick 1
    recs[0]["l3"][1] = recs[0]["xemu"][1] = ["0" * 12, "0" * 12]
    corpus.corpus_path(store).write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    res = corpus.rerun({}, store=store)
    assert (res[0]["passes_now"], res[0]["divergence_now"], res[0]["l3_changed_at"]) == (False, 1, 1)
    assert corpus.report(res) == {"records": 2, "missing": 0, "passed": 1, "passes_now": 0, "regressions": 1,
                                  "l3_changed": 1, "starved": 0}


def test_l3_conformance_reruns_a_builds_record_on_its_own_disc_or_names_it_missing(tmp_path):
    """AZ-380: a corpus record keeps the disc in the tray (the snapshot's sha12 and the image's path), and the
    rerun runs a build's record on that image's XBE with the game's reads served from it, or on an image ``discs``
    names (``--disc``) that hashes the same once it moved, and names the record missing when the disc is gone; it
    ran every record on vanilla's XBE and no disc.  It compares CORE digests: AZ-389 changed the whole
    observation's (the inventory hash), so a whole digest of an older record no longer changes the verdict."""
    import hashlib
    import json

    from devkit.sim import corpus
    from devkit.sim.l3 import L3, Pad, read_snapshot
    from tests._xiso import image as synthetic_xiso

    text = bytes(dict(read_snapshot(_l3_walker(tmp_path)).runs)[0x8C000])
    image = tmp_path / "build.iso"
    image.write_bytes(synthetic_xiso({"default.xbe": _l3_xbe(text, [])}))   # the build: the walker's code
    sha12 = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    snap = read_snapshot(_l3_walker(store, iso_sha12=sha12))
    pads = [Pad((0.0, 1.0))] * 3
    rows = L3(snap, {}).run(pads)
    corpus.record(snap.meta, False, pads, rows, [{"obs": r.obs} for r in rows], store=store, disc=image)
    rec = corpus.read(store)[0]
    assert (rec["iso_sha12"], rec["disc"]) == (sha12, str(image))
    rec["l3"] = [[c, "0" * 12] for c, _ in rec["l3"]]          # whole digests of before AZ-389, CORE equal
    corpus.corpus_path(store).write_text(json.dumps(rec) + "\n", encoding="utf-8")
    other = _l3_xbe(bytes(0x1000), [])                          # another build's code: L3 refuses the snapshot on it
    assert [(r["passes_now"], r["error"], r["l3_changed_at"]) for r in corpus.rerun(other, store=store)] == [
        (True, None, None)]
    moved = tmp_path / "moved.iso"
    image.rename(moved)
    gone = corpus.rerun(other, store=store)
    assert gone[0]["missing"] == f"its disc {sha12} is gone ({image}): pass --disc"
    assert corpus.report(gone)["missing"] == 1
    assert [r["passes_now"] for r in corpus.rerun(other, store=store, discs=[tmp_path / "none.iso", moved])] == [True]


def test_a_conformance_rerun_names_a_retaken_snapshot_missing_and_runs_fastl3_when_asked(tmp_path):
    """Step 4.77a: the rerun ran a record's string from whatever snapshot held its label now, so a start re-taken
    under its label ran old strings from a new state and reported regressions that weren't; such a record is now
    ``missing`` (its snapshot's ``meta_sha12`` isn't the record's), never run.  And it ran base L3 only: ``fast``
    runs FastL3, in this process and in a pool's workers, with L3's trace.  The walker's input builder (page 0x85)
    lies outside a bare XBE's code sections: L3 runs it, FastL3 faults there, so the fault shows which one ran."""
    from devkit.sim import corpus
    from devkit.sim.l3 import L3, Pad, meta_sha12, read_meta, read_snapshot

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    snap = read_snapshot(path := _l3_walker(store))
    runs = {va: bytes(b) for va, b in snap.runs}
    bare = _l3_xbe(runs[0x8C000], [])
    xbe = _l3_xbe(runs[0x8C000], [], extra=[(".b", 0x85000, runs[0x85000], 0x6)])   # the builder's page: code
    pads = [Pad((0.0, 1.0), frozenset({"y"})), Pad((0.0, 0.5)), Pad()]
    rows = L3(snap, xbe).run(pads)
    assert corpus.record(snap.meta, False, pads, rows, [{"obs": r.obs} for r in rows], store=store)["passed"]

    def got(x, **kw):
        return [(r["passes_now"], r["error"], r["l3_changed_at"]) for r in corpus.rerun(x, store=store, **kw)]
    assert got(bare) == got(xbe, fast=True) == [(True, None, None)]
    (ok, err, _), = fault = got(bare, fast=True, workers=1)
    assert not ok and err.startswith("tick 0: ") and "UC_ERR_FETCH_PROT" in err and err.endswith("0x85270"), err
    assert got(bare, fast=True) == fault                       # in this process too: FastL3 ran, not L3
    del snap, rows   # Windows won't truncate a file this process still maps (EINVAL): its map goes with its last
    gc.collect()     # holder, the in-process reruns' simulators among them, kept in reference cycles until collected
    _l3_walker(store, level="levels/water/w2")                 # re-taken under its label: another state
    gone = corpus.rerun(xbe, store=store, fast=True)
    assert gone[0]["missing"] == f"its snapshot was re-taken (its meta_sha12 is {meta_sha12(read_meta(path))} now)"
    assert corpus.report(gone) == {"records": 1, "missing": 1, "passed": 0, "passes_now": 0, "regressions": 0,
                                   "l3_changed": 0, "starved": 0}


def test_a_conformance_rerun_cut_short_by_a_wall_clock_cap_is_starved_never_a_regression(tmp_path, monkeypatch):
    """Step 4.77g: a rerun's step L3's watchdog stopped for time (a starved host's wall cap, ``runaway@`` or
    ``render timeout@``: "did not return within") ended the string early, and a record that had passed counted as
    a regression.  It is ``starved`` now: no pass, no regression, no divergence or change named where the cap cut
    it, counted on its own, and ``conformance`` exits 2 on it where nothing regressed, never 0 (a run that only
    starved would read clean); a string off xemu before its cap keeps its verdict, and any other L3 error keeps its
    class (a regression where the record had passed).  Each record's write at tick 1 pokes the walker's input
    builder (0x85270), so its second step runs away (``jmp $``) or faults (``mov eax, [0x500000]``)."""
    import json

    from devkit.sim import corpus, l3
    from devkit.sim.l3 import L3, Pad, read_snapshot

    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    snap = read_snapshot(_l3_walker(store))
    pads = [Pad((0.0, 1.0))] * 3
    rows = L3(snap, {}).run(pads)
    for _ in range(3):
        corpus.record(snap.meta, False, pads, rows, [{"obs": r.obs} for r in rows], store=store)
    recs = corpus.read(store)
    for rec, poke in zip(recs, ("ebfe", "ebfe", "a100005000")):
        rec["writes"] = [[1, 0x85270, poke]]
    recs[1]["l3"][0] = recs[1]["xemu"][0] = ["0" * 12, "0" * 12]   # an engine change: off xemu at tick 0
    corpus.corpus_path(store).write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    monkeypatch.setattr(l3, "UPDATE_US", 100_000)                  # the cap, met at once by a step that runs on
    res = corpus.rerun({}, store=store)
    assert [(r["starved"], r["passes_now"], r["divergence_now"], r["l3_changed_at"]) for r in res] == [
        (True, False, None, None), (False, False, 0, 0), (False, False, 1, 1)]
    assert corpus.CAPPED in res[0]["error"] and corpus.CAPPED not in res[2]["error"], [r["error"] for r in res]
    assert corpus.report(res) == {"records": 3, "missing": 0, "passed": 3, "passes_now": 0, "regressions": 2,
                                  "l3_changed": 2, "starved": 1}
    from devkit.reach import l3_fast
    from devkit.sim import conformance, ports
    for k in ("LIBUNICORN_PATH", *l3_fast.SWITCHES):             # main clears them for its pool's workers
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(ports, "vanilla_iso", lambda: "usa.iso")
    monkeypatch.setattr(ports, "read_file", lambda image, path: {})
    for got, code in ((res, 1), (res[:1], 2), ([], 0)):         # a regression wins; only starved exits 2
        monkeypatch.setattr(corpus, "rerun", lambda *a, _got=got, **k: _got)
        assert conformance.main(["--store", str(store)]) == code, got


def test_an_explorer_spec_with_an_empty_kit_runs_at_kit_0_and_one_saying_snapshot_at_the_snapshots_levels(
        tmp_path, monkeypatch):
    """AZ-528: ``devkit/sim/explore.py`` turned an empty kit (``{}`` or none) into no kit step, which keeps the
    snapshot's own element levels (vanilla-flat's 3/3/3/3: a "kit 0" problem could cast air 3); an empty kit now
    writes R2's zeros (``start_of``'s kit step, ``L3.kit_writes``), and only ``"snapshot"`` keeps the snapshot's."""
    from devkit.reach import models
    from devkit.sim import explore as script
    monkeypatch.setattr(models, "reach_path", lambda level: tmp_path / "reach.pkl")
    spec = {"key": "k", "snapshot": "s", "level": "w1", "goal": ["w1.Z001"]}
    assert [script.problem({**spec, **more}).seg.kit for more in ({}, {"kit": {}}, {"kit": None}, {"kit": "snapshot"},
                                                                  {"kit": {"air": 1}})] == [{}, {}, {}, None, {"air": 1}]


def test_the_trick_explorer_refuses_a_start_from_an_x36_snapshot_by_name_the_blind_protocol(tmp_path, monkeypatch):
    """Step TD.4b (the trick-discovery plan §4's blind protocol): the explorer reads no ``x36-*`` snapshot or file:
    a problem or a pool task starting from one (in any case), a store under an X.36 folder or a start file there
    (the script's, before it reads it) is refused by name before any state is read; other starts pass."""
    import types

    from devkit.sim import l3_explore as X
    from devkit.sim.l3_search import Segment

    pool = types.SimpleNamespace(snapshot="X36-M2-A-start", store=None, stop={}, name="t", workers=1)
    with pytest.raises(ValueError, match="'X36-M2-A-start' is an X.36 snapshot"):
        X.explore_many(pool, [X.Problem(Segment("X36-M2-A-start"), {})])
    with pytest.raises(ValueError, match="X.36 snapshot"):
        X.explore_task(None, Segment("x36-M2-B-fall-start"), {}, X.Limits(), 0, 0, 0)
    with pytest.raises(ValueError, match="X.36"):
        X.blind(Segment("td0-w1-beach-rz-new", store=str(tmp_path / "X36-demos")))
    from devkit.sim import explore as script
    with pytest.raises(ValueError, match="X.36"):    # the file isn't there: a read first would fail otherwise
        script.problem({"key": "k", "snapshot": "td0-w1-beach-rz-new", "level": "w1",
                        "start": str(tmp_path / "x36-owner-hop-demos" / "start.json")})
    assert X.blind(Segment("td0-w1-beach-rz-new"), str(tmp_path / "start.json")) is None


def test_a_second_explorer_run_never_overwrites_the_first_runs_results_a_taken_name_gets_the_next_number(
        tmp_path, monkeypatch, capsys):
    """Step X.51: ``devkit/sim/explore.py``'s ``--out`` (``run``/``bench`` and ``census``), as ``l3_gate.py``'s and
    ``xemu_demo.py``'s outputs, goes through ``l3.private_out``: a run under a name a file holds already, or under
    one that differs from it only by case (on a case-insensitive disk that is the same file: sitting TD.0's
    ``B-replay.json`` replaced its ``b-replay.json``), writes the first free ``<stem>.<n><suffix>`` (n = 2, 3, ...)
    and says so on stderr; every earlier file keeps its results, and each is private (``PRIVATE``: mode 0600 on
    POSIX, a writable file on Windows, which keeps no owner-only mode)."""
    import json

    from devkit.sim import explore as script
    monkeypatch.setattr(script.signal, "signal", lambda *a: None)   # main's SIGTERM handler stays out of pytest
    n = iter(range(3))
    monkeypatch.setattr(script, "run_one", lambda spec, digest=False, workers=None: {"run": next(n)})
    monkeypatch.setattr(script, "census", lambda level, air, runs, rank=False: {"census": next(n)})
    out = tmp_path / "out.json"
    for _ in range(2):
        script.main(["run", "s", "--level", "w1", "--out", str(out)])
    folds = (tmp_path / "OUT.json").exists()         # one file on a case-insensitive disk (APFS's default)
    script.main(["census", "w1", "--out", str(tmp_path / "OUT.json")])
    third = "OUT.3.json" if folds else "OUT.json"
    assert {p.name: json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.iterdir()} == {
        "out.json": [{"run": 0}], "out.2.json": [{"run": 1}], third: {"census": 2}}
    assert {p.stat().st_mode & 0o777 for p in tmp_path.iterdir()} == {PRIVATE}
    assert f"{out} is there already: wrote {tmp_path / 'out.2.json'}" in capsys.readouterr().err


def test_the_usa_image_passed_once_is_not_hashed_again_by_another_process_while_it_is_unchanged(
        usa_iso, tmp_path, monkeypatch):
    """Step 4.13d1: ``ports.vanilla_iso`` checks every file of the USA image once and keeps the image it passed in
    the user cache (Modkit's ``vanilla-iso-stamps.json``), so a later process trusts it while its path, size and
    times stand: an L3 pool's worker first asks for it inside a step (its disc's first read), where a whole check
    ran past L3's watchdog and every worker's first job stopped for time.  The host's own store stays as it was."""
    from devkit.sim import ports
    monkeypatch.setattr("platformdirs.user_cache_path", lambda *a, **k: tmp_path)
    ports.vanilla_iso.cache_clear()
    try:
        assert ports.vanilla_iso().samefile(usa_iso) and gate.STAMPS is None
        assert (tmp_path / "devkit-iso-stamps.json").is_file()
        ports.vanilla_iso.cache_clear()                       # another process: the stamp, no read of the image
        monkeypatch.setattr(gate.iso, "Reader", lambda *a, **k: pytest.fail("the image was read again"))
        assert ports.vanilla_iso().samefile(usa_iso)
    finally:
        ports.vanilla_iso.cache_clear()


def test_a_spot_leg_searches_longer_flights_recasts_an_air_kit_and_counts_its_cells_at_the_tick_cap(monkeypatch):
    """Step R1.29e: ``devkit/reach/l3_certify.py``'s legs search strings up to 6,000 ticks a leg (less what it ran
    before the search) whose branches may stay 210 ticks in the air (3 to 5 flaps take 123-185), an air kit's
    recasting the armor (LT+Y) in 4% of its segments and its way back starting with a recast at rest (the armor is
    on 2 ticks after it); a search's result counts the cells it left at the tick cap, which it never picks again."""
    from pathlib import Path

    from devkit.sim.l3_search import Limits, Seg, buttons, search

    from devkit.reach import l3_certify as cert
    air, plain = cert.leg_limits(1000, 60.0, 0.0, 1), cert.leg_limits(1000, 60.0, 0.25, 0)
    assert (air.ticks, air.fall, air.cast, plain.fall, plain.cast, plain.dive) == (6000, 210, 0.04, 210, 0.0, 0.25)
    assert cert.leg_limits(1000, 60.0, 0.0, 0, used=700).ticks == 5300          # a doused leg's way on from its wall
    assert cert.leg_lead(1, 1) == [list(cert.RECAST)] and cert.leg_lead(0, 1) == cert.leg_lead(1, 0) == []
    recast = Seg(*cert.RECAST)
    assert recast.heading is None and [buttons(recast, t) for t in range(recast.n)] == [{"lt", "y"}, set(), set()]
    sim = _Toy(wall=9.0)                 # the goal is 4 m away behind a wall: 8 ticks never get round it
    res = search(sim, sim.save(), _ToyRow((0.0, 0.0, 1.0), 0, 200), _ToyGoal(),
                 Limits(steps=4000, ticks=8, seg=4, hold=3), cam=1.2, seed=1)
    assert not res.reached and 0 < res.capped < res.cells and res.summary()["capped"] == res.capped


def test_certify_reads_a_zone_only_where_a_settled_body_stands_or_swims(monkeypatch):
    """AZ-590 (D719): ``devkit/reach/l3_certify.py``'s run outcome (the zones a replay visited, which ``recheck``
    re-zones a walk by) and its douse check read a row's zone only from a standing or swimming body, at the floor
    its feet are on (``Router.zone_at`` with no fallback): a body that never stood in a zone, in the air over it or
    on a rig's tooth over its floor (e5.Z580 under the entrance gear), is not in it."""
    from pathlib import Path

    from devkit.reach import l3_certify as cert

    class Row(typing.NamedTuple):
        state: int
        pos: tuple
        zone: str | None = None
        hp: int = 200

    class Router:   # e5.Z014 floor at z 0, e5.Z580's floor at z -18 with the gear's tooth over it at z -14
        def zone_at(self, p, prefer_water=False, fallback=True):
            if p[2] > -1.0:
                return "e5.Z014"
            if p[2] < -17.0:
                return "e5.Z580" if p[0] < 10.0 else "e5.Z121"
            return "e5.Z580" if fallback else None
    rows = [Row(0, (0.0, 0.0, 1.0)), Row(2, (5.0, 0.0, -8.0)), Row(0, (5.0, 0.0, -13.0)), Row(0x100, (5.0, 0.0, -13.0)),
            Row(2, (12.0, 0.0, -15.0)), Row(6, (12.0, 0.0, -17.5))]
    got = cert._outcome(rows, Router())
    assert (got["zones"], got["states"]) == (["e5.Z014", "e5.Z121"], ["0x0", "0x2", "0x0", "0x100", "0x2", "0x6"])
    assert [cert._settled_zone(Router(), r) for r in rows] == ["e5.Z014", None, None, None, None, "e5.Z121"]


def test_a_body_at_rest_on_near_flat_ice_is_settled_and_every_settled_read_uses_that_one_rule(monkeypatch):
    """AZ-737 (Step R1.39): on a flat slippery floor a still body cycles 0, 3, 3 or stays in the slide state (L3 on
    e6's, w2's, w3's and town's ice), so ``obs.settled`` counts state 3 at rest on a contact of nz at least the
    derive's ``SLIP_FLAT_NZ``, never a body still sliding, held still on a slope or read with no observation; and
    certify's zone read, the L3 goals and the reach engine all import that one rule."""
    from pathlib import Path

    from devkit.rando.draft import l3_goal   # first: it imports the art the shipped draft's geometry needs
    from azurkit.tools.randomizer.draft import floors
    from devkit.reach.engine import aim, fast, hold, macros
    from devkit.sim import l3_search, obs

    from devkit.reach import l3_certify as cert

    class Row(typing.NamedTuple):
        state: int
        obs: object
        pos: tuple = (0.0, 0.0, 1.0)
        zone: str | None = None

    def row(state, vel=(0.0, 0.0, 0.0), nz=1.0, seen=True):
        o = obs.Obs((0.0, 0.0, 1.0), vel, state, 200, 200, 0, normal=(0.0, math.sqrt(1.0 - nz * nz), nz))
        return Row(state, o if seen else None)

    class Router:
        def zone_at(self, p, prefer_water=False, fallback=True):
            return "w2.Z034"
    rows = [row(0), row(6), row(3), row(3, (0.03, -0.02, 0.0)), row(3, (0.6, 0.3, -0.01), 0.9998), row(3, nz=0.99),
            row(3, seen=False), row(2)]
    assert [cert._settled_zone(Router(), r) for r in rows] == ["w2.Z034"] * 4 + [None] * 4
    assert obs.FLAT_NZ == floors.SLIP_FLAT_NZ
    assert {id(m.settled) for m in (l3_search, l3_goal, cert, macros, hold, aim, fast)} == {id(obs.settled)}


def test_certify_finds_a_step_x7_records_teleport_whose_yaw_is_minus_zero(tmp_path, monkeypatch):
    """AZ-590's recheck (Step R1.24a): Step X.7's proof records hashed their R6 place with a -0.0 yaw's sign, which
    ``place_bytes`` (``recipes.place_struct``) reads as 0.0, so ``_teleport`` never found e7's and e2's edge
    records' teleports and ``recheck`` stopped on them."""
    import hashlib
    from pathlib import Path

    from devkit.reach import l3_certify as cert

    (tmp_path / "reach").mkdir()
    (tmp_path / "reach" / "e7.pkl").write_bytes(b"")
    feet = (12.5, -3.25, 4.0)
    monkeypatch.setattr(cert, "private", lambda: tmp_path)
    monkeypatch.setattr(cert, "load_router", lambda path, prof: mock.Mock(pt=lambda v: feet))
    x7 = struct.pack("<3f4fH", *feet, 0.0, 0.0, math.sin(-0.0 / 2), math.cos(-0.0 / 2), 3)     # X.7's place_bytes
    r6 = {"prof": "logic", "sample": 7, "yaw": -0.0, "cell": 3, "place_sha12": hashlib.sha256(x7).hexdigest()[:12]}
    assert cert._teleport("e7", r6) == (feet, -0.0, 3)
    assert cert._teleport("e7", dict(r6, place_sha12="000000000000")) is None


def test_certify_recheck_names_a_retired_record_and_passes_over_it(tmp_path, monkeypatch, capsys):
    """D1175 (Step 4.13f): a proof record whose start snapshot is gone is ``retired`` (it stays as history, its marks
    still resolve); ``recheck`` names it and goes on, reading neither the image, its snapshot nor a reach model,
    where it stopped on the first such record."""
    import json

    from azurkit.tools.randomizer.planner import proofs as pr
    from devkit.reach import l3_certify as cert
    from devkit.sim import ports

    ref, rec = sorted(pr.read_proofs(cert.PROOFS)[0].items())[0]
    rec = dict(rec, retired="D1175: its start snapshot is gone")
    pr.write_proofs(tmp_path / pr.FILE, {ref: rec})
    monkeypatch.setattr(cert, "PROOFS", tmp_path / pr.FILE)
    for mod, name in ((ports, "vanilla_iso"), (cert, "_router"), (cert.l3, "read_snapshot"), (cert, "_teleport")):
        monkeypatch.setattr(mod, name, mock.Mock(side_effect=AssertionError(f"{name} read")))
    row = {"ref": ref, "level": rec["claim"]["level"], "kind": rec["claim"]["kind"], "retired": rec["retired"]}
    assert cert.recheck() == [row] and json.loads(capsys.readouterr().out) == row
    assert cert.recheck(levels=("no-such-level",)) == []


def test_a_certify_verify_that_stops_is_run_once_more_then_kept_inconclusive_with_its_site(monkeypatch):
    """AZ-640 (Step R1.34): ``l3_certify``'s end-to-end verify (``search_all``'s and a skip rung's ``_check_rung``)
    runs ``_verify`` once more from a reset when L3 stops on the way (a warm render past its 5 s cap on a loaded
    host); a second stop is recorded, not raised: unverified, inconclusive, the stop's site and why, with no
    whole-steps verify, so the caller keeps the legs and the rest of the run."""
    import types
    from pathlib import Path

    from devkit.sim import l3
    from devkit.sim.l3 import Pad

    from devkit.reach import l3_certify as cert

    class Stops:                          # y += 1 a tick, after ``stops`` render timeouts (the first one each run)
        def __init__(self, stops):
            self.stops, self.resets = stops, 0

        def reset(self):
            self.y, self.resets = 0.0, self.resets + 1

        def step(self, pad):
            if self.stops:
                self.stops -= 1
                raise l3.L3Error("0x54800 did not return within 5000000 us", "render timeout@0xe35d6")
            self.y += 1.0
            return _ToyRow((0.0, self.y, 1.0), 0, 200)
    monkeypatch.setattr(cert, "start_of", lambda sim, seg: (None, None, 0.0, [Pad()], [sim.step(Pad())]))
    monkeypatch.setattr(cert, "_goal", lambda router, t, target, air: types.SimpleNamespace(
        reached=lambda r: r.pos[1] >= 3.0))
    t = {"kind": "edge", "level": "e2", "kit": {}, "goal": "z"}
    legs = [{"snapshot": "s", "teleport": None, "target": "z", "segs": [[2, 0.0, 0]]}]
    once = Stops(1)
    v, fault = cert._verify_again(once, t, legs, None)
    assert (v["ok"], len(v["rows"]), fault, once.resets) == ([True], 3, {}, 2)
    assert cert._verify_again(Stops(2), t, legs, None)[0] is None
    sims = []
    monkeypatch.setattr(cert, "_router", lambda lvl: None)
    monkeypatch.setattr(cert.l3, "snapshot_path", lambda label: label)
    monkeypatch.setattr(cert.l3, "read_snapshot", lambda path: path)
    monkeypatch.setattr(cert.l3, "L3", lambda snap, xbe, scene=False: sims.append(Stops(2)) or sims[-1])
    rung = {"mode": "tick", "kit": {}, "legs": [{"segs": [[2, 0.0, 0]]}]}
    chk = cert._check_rung(t, "s", {"teleport": None}, ["z"], rung, b"")
    assert chk == {"v": None, "sv": None, "scene_ok": False, "verified": False, "inconclusive": True,
                   "verify_fault": "render timeout@0xe35d6",
                   "why": "the end-to-end verify stopped twice: 0x54800 did not return within 5000000 us"}
    assert len(sims) == 1 and sims[0].resets == 2


def test_a_start_chained_on_found_strings_starts_where_they_ended_camera_and_all_and_refuses_a_find_from_elsewhere(
        tmp_path, monkeypatch):
    """Step TD.2: a Segment's ``prefix`` may be a found string's ``l3.pads`` segments (each tick's camera the exact
    f32 pair it read): ``start_of`` runs it after the settle, so a hop chained on an earlier find starts where that
    find ended, its camera too, and the prefix, every value of it, joins the problem's identity.  The script's spec
    ``prefix`` (found files, in order) takes only finds from the spec's own start and mode, each after the files
    before it; any other is refused by name."""
    import json
    from pathlib import Path

    from devkit.sim import l3
    from devkit.sim.l3_search import Limits, Segment, problem_sha12, segments, start_of

    class Row(typing.NamedTuple):
        pos: tuple
        state: int
        cam: bytes

    class Cam:   # the stick moves the body along the camera; a pad's camera (its f32 pair, else its yaw) is kept
        def __init__(self):
            self.s = (0.0, 0.0, (0.0, 1.0))

        def save(self):
            return self.s

        def step(self, pad=l3.Pad(), writes=()):
            x, y, c = self.s
            if pad.cam is not None:
                c = pad.cam
            elif pad.yaw is not None:
                c = struct.unpack("<2f", l3.camera_dir(pad.yaw))
            h, m = math.atan2(-c[0], c[1]) + math.atan2(-pad.stick[0], pad.stick[1]), math.hypot(*pad.stick)
            self.s = (x - m * math.sin(h), y + m * math.cos(h), c)
            return Row((self.s[0], self.s[1], 1.0), 0, struct.pack("<2f", *c))

    sim = Cam()
    for _ in range(2):                                        # the start's settle
        sim.step()
    found = [l3.Pad((0.0, 1.0), frozenset(), 0.3 * k) for k in range(1, 6)]
    rows = [sim.step(p) for p in found]
    end, sim = sim.save(), Cam()
    st, row, cam, pads, _ = start_of(sim, Segment("s", settle=2, prefix=segments(found, rows)))
    assert st == end and row.pos == rows[-1].pos and len(pads) == 7 and math.isclose(cam, 1.5, abs_tol=1e-6)
    with mock.patch("devkit.sim.l3_search.read_meta", return_value={"level": "w1"}), \
            mock.patch("devkit.sim.l3_search.snapshot_path"):
        ids = {problem_sha12(Segment("s", prefix=p), {"g": 1}, Limits())
               for p in (segments(found, rows), segments(found[:4], rows[:4]),
                         [dict(s, stick=[0.0, 0.5]) for s in segments(found, rows)])}
    assert len(ids) == 3

    from devkit.reach import models
    from devkit.sim import explore as script
    monkeypatch.setattr(models, "reach_path", lambda level: tmp_path / "reach.pkl")   # the problem's reach model
    first, then = segments(found[:2], rows[:2]), segments(found[2:], rows[2:])

    def find(name, string, prefix=(), **kw):
        (tmp_path / name).write_text(json.dumps({"snapshot": "s", "teleport": None, "settle": script.SETTLE,
                                                 "kit": {}, "scene": False, "prefix": list(prefix),
                                                 "string": string, **kw}), encoding="utf-8")
        return str(tmp_path / name)

    a, b = find("a.json", first), find("b.json", then, first)
    spec = {"key": "k", "snapshot": "s", "level": "w1", "goal": ["w1.Z001"]}
    assert script.problem({**spec, "prefix": [a, b]}).seg.prefix == first + then
    for more, why in (({"prefix": [b]}, "b.json.*prefix differ"), ({"prefix": [b, a]}, "b.json.*prefix differ"),
                      ({"prefix": [a], "scene": True}, "a.json.*scene differ"),
                      ({"prefix": [a], "kit": {"air": 1}}, "a.json.*kit differ"),
                      ({"prefix": [find("c.json", first, snapshot="t")]}, "c.json.*snapshot differ"),
                      ({"prefix": [find("d.json", None)]}, "d.json.*no string")):
        with pytest.raises(ValueError, match=why):
            script.problem({**spec, **more})


def test_l3_gates_whole_step_mode_draws_and_replays_5000_whole_steps_and_the_corpus_keeps_them_as_such(tmp_path,
                                                                                                         monkeypatch):
    """Step TD.4b: ``devkit/reach/l3_gate.py --scene``: the long string is drawn and run in whole steps (each a scene
    tick that runs the player's update, carries the body as a ride does, then the frame's render), the replay's L3
    side runs it in whole steps too (against the guest's own whole steps: a player-tick side, with no ride, is off
    from the first tick), the conformance corpus keeps it as a whole-step record, and the gate counts 5,000 whole
    steps replayed exactly."""
    import sys
    from pathlib import Path

    from devkit.sim import corpus, l3
    from devkit.reach import l3_gate

    ent, crit, ride = 0x100000, 0x103000, l3.SCENE_TICK + 37
    tick = (b"\xb9" + struct.pack("<I", ent) + b"\xe8" + _rel(l3.SCENE_TICK + 5, 0x8C230)       # the update, then
            + b"\xd9\x05" + struct.pack("<I", crit + 0x160) + b"\xd8\x05" + struct.pack("<I", ride)   # the ride:
            + b"\xd9\x1d" + struct.pack("<I", crit + 0x160)                                          # body y += 0.01
            + b"\xff\x05" + struct.pack("<I", ent + 0x84) + b"\xc2\x08\x00" + struct.pack("<f", 0.01))   # count; RET 8
    store = tmp_path / "store"
    store.mkdir(mode=0o700)
    _l3_walker(store, {l3.SCENE_TICK: tick, l3.RENDER: b"\xc2\x08\x00", 0x83000000: bytes(4)}, at="scene",
               scene=0x101000, dt=l3.DT_30)
    monkeypatch.setattr(l3_gate.xo, "vanilla_iso", lambda: None)
    monkeypatch.setattr(l3_gate.xo, "read_file", lambda iso, name: {})
    sim = l3_gate._sim("s", store, scene=True)
    segs, info = l3_gate.build(sim, 5000, 1, 1e9)
    assert info["ticks"] >= 5000 and not info["refused"] and sim.u32(ent + 0x84) >= 5000   # scene ticks ran

    class Sandbox:   # xemu's side: the guest's own whole steps from the snapshot, halted at the next entry
        def _xbe(self, name):
            return {}

        def disc_source(self):
            return None

        def replay(self, pads, rows, meta, stops):
            stops["at"] = "entry"
            guest = l3.L3(l3.read_snapshot(l3.snapshot_path("s", store)), {}, scene=True).run(pads)
            return [{"k": r.k, "pos": r.pos, "state": r.state, "hp": r.hp, "obs": r.obs} for r in guest]
    out = l3_gate.replay(Sandbox(), "s", segs, store, scene=True)
    assert (out["mode"], out["gate_5000"], out["exact_ticks"]) == ("scene", True, out["l3_ticks"])
    assert corpus.read(store)[-1]["mode"] == "scene" and corpus.read(store)[-1]["passed"]


def test_an_l3_gate_build_refuses_a_draw_that_reaches_a_level_exit_as_a_level_exit_not_an_l3_error():
    """Step 4.77g: ``l3_gate.build`` counted every ``L3Error`` a draw ended on as "l3 error", and ``LevelExit``
    is one, so a string drawn near a level's exit read as thousands of L3 faults (4.77b's f3 whole-step row: 6,422
    refusals, 30 of 30 probed were exits).  A draw that reaches an exit's unload is refused as a "level exit" now; any other
    L3 error stays an "l3 error".  Here a draw with Y held reaches the unload and one with BLACK held faults."""
    from devkit.reach import l3_gate
    from devkit.sim import l3

    class Row(typing.NamedTuple):
        pos: tuple
        state: int = 0
        hp: int = 200
        cam: bytes = struct.pack("<2f", 0.0, 1.0)
        taint: frozenset = frozenset()

    class Exits:        # a walker on the plane, 0.1 m a tick times the stick
        def __init__(self):
            self.s = (0.0, 0.0)

        def save(self):
            return self.s

        def reset(self, s=(0.0, 0.0)):
            self.s = s

        def run(self, pads):
            return [self.step(p) for p in pads]

        def step(self, pad):
            if "y" in pad.buttons:
                raise l3.LevelExit("planted")
            if "black" in pad.buttons:
                raise l3.L3Error("planted", "unmapped@0x8c230")
            self.s = (self.s[0] + 0.1 * pad.stick[0], self.s[1] + 0.1 * pad.stick[1])
            return Row((*self.s, 1.0))
    _, info = l3_gate.build(Exits(), 1000, 1, 1e9)
    assert info["ticks"] >= 1000 and set(info["why"]) == {"level exit", "l3 error"}, info["why"]
    assert sum(info["why"].values()) == info["refused"] and info["why"]["level exit"] > info["why"]["l3 error"]


# --- Step 4.28c: Modkit's simulator checks no golden carried (the test census's lanes C, L1 and C4): L0's empty
# pointer, the world matrices, the memory and stream packs, photo mode and the speed toggle under L2. A pack's bytes
# are its goldens'; these run its code.

from azurkit.core.xbr import Document
from azurkit.edits import layer as _layer
from azurkit.tools.mods import PACKS, engine
from azurkit.tools.mods.packs import player_physics as pp
from devkit.sim import l2, static
from devkit.sim.ports import build as _build


def test_level0_takes_a_zero_xbr_pointer_as_an_empty_slot(usa):
    """Modkit's L0 (``static.check``): a self-relative XBR pointer of 0 is an empty slot, not a pointer outside
    the file, so config.xbr with its first string reference zeroed (Modkit's pointer graph's first, 0x1018: the
    first table's first row name) is sound."""
    config = bytearray(usa["gamedata/config.xbr"])
    field, _ = next(next(iter(Document(bytes(config)).tables.values())).refs())
    struct.pack_into("<I", config, field, 0)
    assert static.check(usa["default.xbe"], {"config.xbr": bytes(config)}) == []


def test_world_matrices_compose_each_decoded_inherit_mode_as_the_games_own_code(usa):
    """AZ-353 (HM-87): a level graph's world matrix (each parent's ``inherit``, then ``local_matrix``: the
    randomizer's ``art.nodes`` and the swap's ``core.xbr.graph`` alike) composes a chain as 0x68BE0 and 0x681E0
    do under Unicorn (``l2.transform_world``), for each inherit mode it decodes, under tilted and scaled parents:
    mode 2's upright carrier (the parent's tilt removed, the anchor kept; e5's 152 platforms on RotateX_Pivot)
    among them, which stays level under an unscaled parent."""
    import random

    from azurkit.core.xbr import graph
    from azurkit.tools.randomizer.art import nodes

    xbe = usa["default.xbe"]
    rnd = random.Random(353)

    def xform(mode):
        v = lambda a: tuple(rnd.uniform(-a, a) for _ in range(3))  # noqa: E731
        return {"t": v(10.0), "r": v(3.1), "s": tuple(rnd.uniform(0.5, 2.0) for _ in range(3)), "mode": mode,
                "sp": v(2.0), "spt": v(1.0), "rp": v(2.0), "rpt": v(1.0), "order": rnd.randrange(6)}

    chains = {modes: [xform(m) for m in modes] for modes in ((0, 0, 2), (0, 2, 2), (0, 1, 2), (0, 2, 0), (0, 0, 1),
                                                             (0, 6, 0))}
    game = {modes: l2.transform_world(xbe, chain) for modes, chain in chains.items()}
    parent, carrier = dict(xform(0), s=(1.0, 1.0, 1.0)), xform(2)   # an unscaled, tilted parent
    for mod in (nodes, graph):
        schema = mod.Schema(xbe)
        for modes, chain in chains.items():
            mine = mod.IDENTITY
            for k, x in enumerate(chain):
                mine = mod.mat_mul(mod.inherit(mine, x) if k else mine, mod.local_matrix(schema, x))
            assert max(abs(mine[r][c] - game[modes][r][c]) for r in range(4) for c in range(4)) < 1e-4, \
                (mod.__name__, modes)
        up = mod.inherit(mod.local_matrix(schema, parent), carrier)   # a scaled parent's quaternion skews it
        assert [round(up[r][2], 6) + 0.0 for r in range(3)] == [0.0, 0.0, 1.0], mod.__name__


MESH = 0x34DA000      # a body's mesh run, 52.85 MiB: past the 40 MiB budget
MESH_42 = 0x2A56000   # another's, 42.34 MiB: past T2's 36 MiB first-fit span at a1's save (Modkit's Step 2.162m)


def _packs(usa, *packs: str) -> bytes:
    """The USA XBE built with ``packs``, each at its defaults."""
    return _build(usa["default.xbe"], {name: {} for name in packs}) if packs else usa["default.xbe"]


def test_upper64_places_runs_above_64_mib_outside_the_budget_only_where_the_ram_is_free(usa):
    """qol_memory_upper64 (Modkit's Steps 2.162e and 2.162n, D520, D625) under L2's allocator 0xA4890 and free
    0xBAD10: on a 128 MiB machine whose kernel leaves VA 0x84000000 unmapped, the first mode-0 run maps phys
    0x04000000-0x07FFFFFF there (16 PDEs of 4 MiB) and each run takes the highest pages that fit, from T2's top
    down, which [0x1BF400] never counts: a freed run's pages go to the next run and the counter stays 0 (a free
    that took them off it again wrapped it at the second level change, xemu's FV-wtail). On a 64 MiB machine, or
    under a kernel that maps the range itself (PDE[0x210] set, even to the shim's own value), the runs, the
    counter and the PDEs are vanilla's. The kernel's memory calls are stand-ins and the page directory one page
    of words (Modkit's blind spots; xemu saw the mapping, rows FV-pde and FQ-qpde)."""
    vanilla, built = usa["default.xbe"], _packs(usa, "qol_memory_upper64")
    up = l2.Runs(built, 128)
    assert [up.alloc(n) for n in (0x1000, 0x2800, 0x5000)] == [0x87FFE000, 0x87FFB000, 0x87FF6000]
    assert up.pdes() == [0x040000E3 + k * 0x400000 for k in range(16)]
    up.free(0x87FFB000, 0x2800)
    assert (up.alloc(0x2000), up.alloc(0x1000), up.used) == (0x87FFC000, 0x87FFB000, 0)
    for ram, pde in ((64, 0), (128, 0x040000E3)):
        seen = []
        for xbe in (vanilla, built):
            runs = l2.Runs(xbe, ram, pde)
            run = runs.alloc(0x2800)
            used = runs.used
            runs.free(run, 0x2800)
            seen.append((run, used, runs.used, runs.pdes()))
        assert seen[0] == seen[1] == (l2.LOW_RUNS, 0x3000, 0, [pde] + [0] * 15), (ram, pde)


def test_upper64_gpu_places_the_gpu_runs_high_where_d3d_reaches_them_only_on_128_mib(usa):
    """qol_memory_upper64_gpu over qol_memory_upper64 (Modkit's Steps 2.162h, 2.162m and 2.162n; D576, D616,
    D625): a 128 MiB machine's contiguous (mode-1) runs take the heap's blocks typed GPU by their first run (PDE
    write-combined, 0x...EB), never a mode-0 run's write-back block, uncounted in [0x1BF400], and a block that
    empties takes either kind again. D3DResource_Register gives a high run's texture its offset above 64 MiB
    (vanilla's mask wraps it onto low RAM), and the DMA objects made with limit 0x03FFAFFF get 0x0FFFEFFF (T3's
    top, which xemu's offset check makes inert at 128 MiB), other limits and 64 MiB's as given. A run that fits
    the heap passes the budget compare at 0xA48DD: the 52.85 MiB mesh run, past the 40 MiB budget, takes T2 on a
    fresh heap at 128 MiB, and behind 28 MiB of mode-0 runs, where it fits nowhere high, is refused as vanilla
    refuses it. The mode-0 runs pack from T2's top down and the mode-1 runs from its bottom up, so behind a
    stand-in of the runs a1's save has placed when the body's mesh asks (CPU and GPU runs in turn, two of the
    GPU's freed) the 42.34 MiB mesh run takes the 43 MiB between them, uncounted (xemu: about 43.09 MiB there).
    On 64 MiB, or under a kernel that maps the range itself (and hands out contiguous runs there), the runs, the
    counter, the PDEs and the offsets are vanilla's. (A build without qol_memory_upper64 is refused by name:
    ``tests/test_packs.py``.)"""
    vanilla, built = usa["default.xbe"], _packs(usa, "qol_memory_upper64", "qol_memory_upper64_gpu")
    past = {}
    for name, xbe in (("vanilla", vanilla), ("built", built)):
        for ram, behind in ((128, 0), (128, 28 << 20), (64, 0)):
            runs = l2.Runs(xbe, ram)
            if behind:
                runs.alloc(behind)
            past[name, ram, behind] = (runs.alloc(MESH, mode=1), runs.used)
    assert past == {("vanilla", 128, 0): (0, 0), ("vanilla", 128, 28 << 20): (0, 28 << 20), ("vanilla", 64, 0): (0, 0),
                    ("built", 128, 0): (0x84000000, 0), ("built", 128, 28 << 20): (0, 0), ("built", 64, 0): (0, 0)}
    boot = l2.Runs(built, 128)
    run = 250 << 12
    for _ in range(4):
        boot.alloc(run)
    gpus = [boot.alloc(run, mode=1) for _ in range(4)]
    for _ in range(4):
        boot.alloc(run)
    boot.alloc(232 << 12, mode=1)
    for _ in range(6):
        boot.alloc(run)
    for gpu in gpus[:2]:
        boot.free(gpu, run, mode=1)
    assert (boot.alloc(MESH_42, mode=1), boot.used) == (0x844D0000, 0)
    up = l2.Runs(built, 128)
    cpu, gpu = up.alloc(0x1000), up.alloc(0x2800, mode=1)
    assert (cpu, gpu, up.used, up.pdes()[0], up.pdes()[15]) == (0x87FFE000, 0x84000000, 0, 0x040000EB, 0x07C000E3)
    assert (up.register(0x1000, gpu), l2.Runs(vanilla, 128).register(0x1000, gpu)) == (0x04001000, 0x00001000)
    up.free(gpu, 0x2800, mode=1)
    assert (up.alloc(0x3F00000), up.used, up.pdes()[0]) == (0x840FE000, 0, 0x040000E3)
    limits = ((128, 0x03FFAFFF), (128, 0x1F), (64, 0x03FFAFFF))
    assert [l2.Runs(built, ram).dma_limit(limit) for ram, limit in limits] == [0x0FFFEFFF, 0x1F, 0x03FFAFFF]
    for ram, pde, contig in ((64, 0, l2.LOW_CONTIG), (128, 0x040000E3, 0x84000000)):
        seen = []
        for xbe in (vanilla, built):
            runs = l2.Runs(xbe, ram, pde, contig)
            run = runs.alloc(0x2800, mode=1)
            used = runs.used
            runs.free(run, 0x2800, mode=1)
            seen.append((run, used, runs.used, runs.pdes(), runs.register(0x1000, 0x80800000)))
        assert seen[0] == seen[1] == (contig, 0x3000, 0, [pde] + [0] * 15, 0x00801000), ram


def test_upper256_maps_128_to_256_mib_only_on_256_mib_for_the_runs_t2_cannot_hold(usa):
    """qol_memory_upper256 over the two upper packs (Modkit's Steps 2.162l and 2.162m, D600): the first mode-1
    run on a 256 MiB machine (CSTATUS still reads 128) probes W2's alias 128 MiB up at 0xA48D7, finds RAM and maps
    T3 (32 PDEs of 4 MiB at VA 0x88000000, phys 0x08000000), so the GPU pack's budget hook (0xA48DD) passes a
    mode-1 run that fits T2 or T3 uncounted: T2 first, so on a fresh heap the 52.85 MiB mesh run takes T2's
    bottom; behind 28 MiB of mode-0 runs it takes T3, its blocks write-combined, and a mode-0 run spills after
    it. Register gives the mesh 0x08001000 (the 0x0FFFFFFF mask), the DMA limit is 0x0FFFEFFF, and both frees
    give T3's pages and blocks back. On 128 MiB, where W2 folds onto the alias (hardware) or the alias is a hole
    (xemu), and on 64 MiB, the probe maps nothing, W2 is put back and the runs, the counter and the PDEs are the
    default build's (the two upper packs alone): behind the 28 MiB the mesh run fits nowhere high and is
    refused, a small one goes to T2's bottom (64 MiB: both low, counted); the default build at 256 MiB probes
    nothing and plays as at 128. The probe's word above 128 MiB is a model of three answers (``l2.TOPS``)."""
    default = _packs(usa, "qol_memory_upper64", "qol_memory_upper64_gpu")
    built = _packs(usa, "qol_memory_upper64", "qol_memory_upper64_gpu", "qol_memory_upper256")
    up = l2.Runs(built, 256)
    low, mesh, spill = up.alloc(28 << 20), up.alloc(MESH, mode=1), up.alloc(40 << 20)
    assert (low, mesh, spill, up.used, up.u32(l2.T3_VERDICT)) == (0x863FF000, 0x88000000, 0x8B800000, 0, 1)
    t3 = [(0x080000EB if k < 14 else 0x080000E3) + k * 0x400000 for k in range(32)]
    assert up.pdes(3) == t3
    assert (up.register(0x1000, mesh), up.dma_limit(0x03FFAFFF)) == (0x08001000, 0x0FFFEFFF)
    up.free(mesh, MESH, mode=1)
    up.free(spill, 40 << 20)
    assert (up.alloc(40 << 20), up.pdes(3)[0], up.used) == (0x88000000, 0x080000E3, 0)
    fresh = l2.Runs(built, 256)
    assert (fresh.alloc(MESH, mode=1), fresh.pdes(3)[0], fresh.used) == (0x84000000, 0x080000E3, 0)
    rows = {}
    for ram, top in ((128, "fold"), (128, "hole"), (64, "hole"), (256, "ram")):
        for name, xbe in (("default", default), ("built", built)):
            runs = l2.Runs(xbe, ram, top=top)
            runs.alloc(28 << 20)
            rows[ram, top, name] = (runs.alloc(MESH, mode=1), runs.alloc(0x2800, mode=1), runs.used,
                                    runs.pdes(3), runs.u32(l2.UPPER_W2), runs.u32(l2.T3_VERDICT))
    t2, low = (0, 0x84000000, 0, [0] * 32, 0), (0, l2.LOW_CONTIG, (28 << 20) + 0x3000, [0] * 32, 0)
    assert rows == {(128, "fold", "default"): (*t2, 0), (128, "fold", "built"): (*t2, 2),
                    (128, "hole", "default"): (*t2, 0), (128, "hole", "built"): (*t2, 3),
                    (64, "hole", "default"): (*low, 0), (64, "hole", "built"): (*low, 0),
                    (256, "ram", "default"): (*t2, 0),   # no probe: the default build plays 256 as 128
                    (256, "ram", "built"): (0x88000000, 0x84000000, 0, t3, 0, 1)}   # T3 for the mesh, T2 first


def test_the_stream_threads_start_their_pump_and_keep_off_the_lists_another_thread_walks(usa):
    """The stream threads' fixes under L2, each against vanilla (Modkit's ``test_memory.py``):

    - AZ-687, qol_memory_budget (on in every build): with free memory near 0 at a level change the stream
      pump's CreateThread (0xB5CED) returns NULL ``n`` times; vanilla 0xB5CC0 marks the pump running anyway
      (handle 0: "Loading..." holds for good, xemu's FR-cnull), the build retries 20 ms apart until the thread
      is made (FR-cretry) and stops after 250 tries (about 5 s) with vanilla's NULL; a first try that works is
      vanilla's.
    - AZ-695, qol_alloc_race (on in every build): the load thread, freeing X from STLport's unlocked 32-byte
      list, is cut between its load of the head and its store (0xC49ED, 0xC49FD) while the sound thread's map
      pops H for a node: vanilla's map owns a block still on the list; the build's map calls the game's
      serialized heap (malloc 0x20, free of the node) and touches none of the lists' state.
    - AZ-814: when the 40 MiB budget refuses a stream's 1 MiB buffer, vanilla 0xB5490 evicts all 31 run lists
      on the opening thread, the DVD-copy thread's race with main; the build commits a read-ahead-0 stream's
      buffer (the copy thread's) past the budget, counted, and evicts nothing; a refused commit, the movie's
      stream (read-ahead 0x200000, on main) and a buffer the budget holds run vanilla's way.
    - AZ-817: when the heap refuses the copy thread's stream object (0xB5D00), vanilla's handler 0xA66A0 evicts
      on the copy thread; the build's gate has main's next frame (0x59C90) walk the lists while main runs, evicts
      at once while main sleeps on the copy (0xB14E1), holds main's wake when the copy's pulse came just before
      this open, and evicts itself as vanilla does before main's first frame or when main is silent for 500
      sleeps of 1 ms.

    The kernel's thread is a stand-in (refused, then made), the thread switches are placed by hand and the heap
    behind malloc and free isn't run (Modkit's blind spots)."""
    h, h2, x, n = l2.NODE_BLOCKS
    full, walked, race = 40 << 20, len(l2.RUN_LISTS), ("qol_alloc_race",)
    rows = [((), l2.pump_start, (1,), l2.Pump(tries=1, sleeps=0, handle=0, running=1)),
            ((), l2.pump_start, (0,), l2.Pump(1, 0, l2.PUMP_THREAD, 1)),
            (("qol_memory_budget",), l2.pump_start, (0,), l2.Pump(1, 0, l2.PUMP_THREAD, 1)),
            (("qol_memory_budget",), l2.pump_start, (2,), l2.Pump(tries=3, sleeps=2, handle=l2.PUMP_THREAD, running=1)),
            (("qol_memory_budget",), l2.pump_start, (10**6,), l2.Pump(tries=250, sleeps=249, handle=0, running=1)),
            ((), l2.node_race, (), l2.NodeRace(node=h, free=(x, h, h2), heap=(),
                                               touched=(0xAF3B0, 0xAF3BB, 0xAF322, 0xAF32D, 0xAE76C, 0xAE774))),
            (race, l2.node_race, (), l2.NodeRace(node=None, free=(x, h, h2),
                                                 heap=(("malloc", 0x20), ("malloc", 0x20), ("free", n)), touched=())),
            ((), l2.stream_buffer, (0, full, True), l2.StreamBuffer(0, full, l2.RUN_LISTS, 0)),
            (race, l2.stream_buffer, (0, full, True), l2.StreamBuffer(l2.LOW_RUNS, full + l2.COPY_BUFFER, (), 0)),
            (race, l2.stream_buffer, (0, full, False), l2.StreamBuffer(0, full, l2.RUN_LISTS, 0)),
            (race, l2.stream_buffer, (l2.MOVIE_READ_AHEAD, full, True), l2.StreamBuffer(0, full, l2.RUN_LISTS, 0)),
            (race, l2.stream_buffer, (0, 0, True), l2.StreamBuffer(l2.LOW_RUNS, l2.COPY_BUFFER, (), 0)),
            ((), l2.copy_oom, ("ticks",), l2.CopyOom((("copy", walked),), 0)),
            (race, l2.copy_oom, ("ticks",), l2.CopyOom((("main", walked),), 1)),
            (race, l2.copy_oom, ("parked",), l2.CopyOom((("copy", walked),), 0)),
            (race, l2.copy_oom, ("woken",), l2.CopyOom((("copy", walked),), 0, l2.HOLD)),
            (race, l2.copy_oom, ("silent",), l2.CopyOom((("copy", walked),), 500)),
            (race, l2.copy_oom, ("none",), l2.CopyOom((("copy", walked),), 0))]
    built = {packs: _packs(usa, *packs) for packs in {packs for packs, *_ in rows}}
    assert [(packs, fn.__name__, args, fn(built[packs], *args)) for packs, fn, args, _ in rows] == \
        [(packs, fn.__name__, args, want) for packs, fn, args, want in rows]


PHOTO_TICK_HOOK, PHOTO_CAMERA_HOOK = 0x55BB9, 0x548E3
CHEAT_TICK, CHEAT_ACTION, FREE_CAMERA_UPDATE, TEXT_CLEAR = 0x15DA0, 0x16610, 0x827E0, 0x50950
BUTTONS = ("a", "b", "x", "y", "black", "white", "lt", "rt", "l3", "r3", "start", "back")
PAD = l2.CONTROLLERS                      # ControllerState[0]: buttons +0x18, latches +0x48
DT_BITS = struct.unpack("<I", struct.pack("<f", 1 / 30))[0]
PHOTO_KEPT = {"ebx": 0x11111111, "esi": 0x22222222, "ebp": 0x33333333}
PHOTO_BASE = 0x20000000


def _photo(usa, **params) -> tuple[Sim, dict[int, int]]:
    """A Sim of the USA build of qol_photo_mode, and the landing each hook's ``CALL`` reaches, by the hook's VA."""
    xbe = bytearray(usa["default.xbe"])
    apply_pack(get_pack("qol_photo_mode"), xbe, params)
    sim = Sim(bytes(xbe))
    sim._name(l2.CONTROLLER_INDEX, "I", 0)          # the guarded pad globals, named
    return sim, {va: va + 5 + struct.unpack_from("<i", xbe, va_to_file(va) + 1)[0]
                 for va in (PHOTO_TICK_HOOK, PHOTO_CAMERA_HOOK)}


def _press(sim: Sim, held: tuple[str, ...]) -> None:
    """The pad poll: ``held`` down, every released button's latch cleared."""
    latches = bytearray(sim.uc.mem_read(PAD + 0x48, 12))
    for i, b in enumerate(BUTTONS):
        if b not in held:
            latches[i] = 0
    sim._name(PAD + 0x18, "12f12s", (*(float(b in held) for b in BUTTONS), bytes(latches)))


def _put(sim: Sim, va: int, fmt: str, value) -> None:
    sim.uc.mem_write(va, struct.pack("<" + fmt, value))


def test_l3_r3_freezes_into_the_free_camera_and_resumes_with_nothing_held_firing(usa):
    """qol_photo_mode's first hook (Modkit's D489, Step 2.160) replaces scene_state_tick's CALL of the
    cheat-owner tick (0x55BB9) and still runs it each update with EDI the owner and the scene and dt as the game
    passed them (RET 8, EBX/ESI/EBP kept, x87 empty). The update both sticks' clicks first make a chord, in
    normal play, opens the game's free camera after the tick, action 3 of 0x16610 (state 1: the world pauses),
    hides the HUD (camera +0x194) and empties the world text (0x50950), which the paused world would keep; the
    chord held on does nothing. In photo mode a new chord, or START, sets state 4 before the tick, which destroys
    the camera and returns to state 0 in that call; BACK is the game's own exit. On entry and on every exit each
    held button's press is taken (its latch set), so nothing held fires afterwards and START opens no pause menu.
    Refused: the chord a cheat code's next step makes (code 2's L3 + R3, or the second stick click of codes 0, 3,
    6, 7 and 9 pressed before the first is let go), a cutscene, a pulled pad, gem mode, a level load or save
    waiting, no world, player or request, and a chord on which the code walker finished a code; a world with no
    camera to start from (0x16610 makes none) takes nothing. The game's pieces are stubs acting as the game does
    (the tick 0x15DA0 by its state, 0x16610 making the free camera); the pad is ControllerState[0]."""
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_FPSW

    sim, landing = _photo(usa)
    owner, scene, world, request, critter, camera = (PHOTO_BASE + 0x1000 * i for i in range(6))
    sim.uc.mem_map(PHOTO_BASE, 0x6000)
    _put(sim, scene + 0x2C, "I", world)
    _put(sim, world + 0xC0, "I", critter)
    _put(sim, world + 0xD8, "I", request)
    calls: list[tuple] = []
    game = {"walker": None, "makes": True}       # a code the walker ends on this update; case 3's camera

    def state() -> int:
        return sim.u32(owner + 0x1C)

    def latched() -> set[str]:
        return {b for b, v in zip(BUTTONS, sim.uc.mem_read(PAD + 0x48, 12)) if v}

    def tick(uc, addr, size, _):                  # 0x15DA0 by the owner's state
        esp = sim.reg("esp")
        ret, at, dt = struct.unpack("<3I", uc.mem_read(esp, 12))
        s = state()
        calls.append(("tick", sim.reg("edi"), at, dt, s))
        if s == 4:
            _put(sim, owner + 0x2C, "I", 0)
            s = 0
        elif s == 1 and sim.f32(PAD + 0x44) > 0 and not uc.mem_read(PAD + 0x53, 1)[0]:
            uc.mem_write(PAD + 0x53, b"\x01")     # BACK's edge: the camera destroyed
            _put(sim, owner + 0x2C, "I", 0)
            s = 0
        elif s == 0 and game["walker"] is not None:
            s = game["walker"]
        _put(sim, owner + 0x1C, "I", s)
        uc.reg_write(UC_X86_REG_EIP, ret)
        uc.reg_write(UC_X86_REG_ESP, esp + 12)

    def action(uc, addr, size, _):                # 0x16610: case 3 makes the free camera
        esp = sim.reg("esp")
        ret, *args = struct.unpack("<4I", uc.mem_read(esp, 16))
        calls.append(("action", *args))
        if game["makes"]:
            _put(sim, camera + 0x194, "B", 0)
            _put(sim, owner + 0x2C, "I", camera)
            _put(sim, owner + 0x1C, "I", 1)
        uc.reg_write(UC_X86_REG_EIP, ret)
        uc.reg_write(UC_X86_REG_ESP, esp + 16)

    def clear(uc, addr, size, _):                 # 0x50950: the world text emptied
        calls.append(("clear",))
        esp = sim.reg("esp")
        uc.reg_write(UC_X86_REG_EIP, sim.u32(esp))
        uc.reg_write(UC_X86_REG_ESP, esp + 4)

    sim.uc.hook_add(UC_HOOK_CODE, tick, begin=CHEAT_TICK, end=CHEAT_TICK)
    sim.uc.hook_add(UC_HOOK_CODE, action, begin=CHEAT_ACTION, end=CHEAT_ACTION)
    sim.uc.hook_add(UC_HOOK_CODE, clear, begin=TEXT_CLEAR, end=TEXT_CLEAR)

    def update(*held: str) -> list:
        """One scene update with ``held`` down: the calls, ticks shown by the state each saw."""
        _press(sim, held)
        calls.clear()
        sim.call(landing[PHOTO_TICK_HOOK], args=(scene, DT_BITS), regs={"edi": owner, **PHOTO_KEPT},
                 until=l2._RETURN)
        assert sim.reg("esp") == l2._STACK_TOP - 0x100                       # RET 8
        assert {r: sim.reg(r) for r in PHOTO_KEPT} == PHOTO_KEPT and sim.reg("edi") == owner
        assert sim.uc.reg_read(UC_X86_REG_FPSW) >> 11 & 7 == 0
        assert [c[:4] for c in calls if c[0] == "tick"] == [("tick", owner, scene, DT_BITS)]
        return [c[4] if c[0] == "tick" else c[1:] if c[0] == "action" else c[0] for c in calls]

    enter = [0, (owner, 3, scene), "clear"]
    assert [update("l3"), update("r3"), update()] == [[0]] * 3            # one stick isn't the chord
    assert update("l3", "r3", "a", "start") == enter
    assert state() == 1 and sim.uc.mem_read(camera + 0x194, 1)[0] == 1
    assert latched() == {"a", "l3", "r3", "start"}
    assert [update("l3", "r3", "a", "start"), update()] == [[1], [1]]     # held on: still frozen
    assert update("l3", "r3", "a", "b", "white", "black") == [4]           # the chord again: out
    assert (state(), sim.u32(owner + 0x2C)) == (0, 0)
    assert latched() == {"a", "b", "white", "black", "l3", "r3"}
    assert [update(), update("l3", "r3"), update()] == [[0], enter, [1]]
    assert update("start") == [4] and state() == 0 and latched() == {"start"}
    assert [update(), update("l3", "r3"), update()] == [[0], enter, [1]]
    _put(sim, scene + 0x4C, "B", 1)                                      # a pulled pad's START is the game's
    assert update("start") == [1] and latched() == set()
    _put(sim, scene + 0x4C, "B", 0)
    assert update("back", "b", "white") == [1] and state() == 0          # the game's BACK exit
    assert latched() == {"back", "b", "white"}

    refusals = [(owner + 0x0C, "B", 1, 0), (scene + 0x168, "B", 1, 0),
                (scene + 0x4C, "B", 1, 0), (request + 0x10, "I", 1, 0), (request + 0x14, "I", 1, 0),
                (world + 0xC0, "I", 0, critter), (world + 0xD8, "I", 0, request), (scene + 0x2C, "I", 0, world)]
    for va, fmt, refuse, ok in refusals:
        _put(sim, va, fmt, refuse)
        assert [update(), update("l3", "r3")] == [[0], [0]], hex(va)
        _put(sim, va, fmt, ok)
    # The walker's code (+0x04) and steps matched (+0x00) when its next step is
    # code 2's L3 + R3, or the second of two stick clicks in a row (codes 0, 3,
    # 6, 7: R3 then L3; 9: L3 then R3): the chord is the code's; a step short, ours.
    for code, steps in ((0, 5), (2, 4), (3, 6), (6, 4), (7, 4), (9, 2)):
        _put(sim, owner + 0x04, "I", code)
        _put(sim, owner, "I", steps)
        assert [update(), update("l3", "r3")] == [[0], [0]], code
        _put(sim, owner, "I", steps - 1)
        assert [update(), update("l3", "r3"), update(), update("l3", "r3")] == [[0], enter, [1], [4]], code
    _put(sim, owner, "I", 0)
    for code_state in (1, 2):                                            # code 3's camera; code 0's menu
        assert update() == [0]
        game["walker"] = code_state
        assert update("l3", "r3") == [0] and state() == code_state
        game["walker"] = None
        _put(sim, owner + 0x1C, "I", 0)
    game["makes"] = False                                                # no camera to start from
    assert [update(), update("l3", "r3", "a")] == [[0], enter[:2]] and state() == 0
    assert latched() == set()


def test_the_free_camera_flies_at_fly_speed_a_quarter_on_b_four_times_on_y_and_other_cameras_keep_dt(usa):
    """qol_photo_mode's second hook replaces the frame function's call of the active camera's update, its
    vtable slot +0xCC (0x548E3: `push eax; mov ecx, ebp; call [edx+0xCC]`, EBP the camera, EAX dt; a plain RET)
    and makes it: the free camera's update (0x827E0) gets dt times the Fly speed slider, a quarter of that while
    B is held and four times while Y is (both: one), the camera in ECX; a camera with another update gets its dt
    as it was, B held or not. EBX/ESI/EDI/EBP are kept."""
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

    seen: list[tuple] = []
    other = PHOTO_BASE + 0x800                                            # another camera's update

    def update(uc, addr, size, _):
        esp = sim.reg("esp")
        ret, dt = struct.unpack("<If", uc.mem_read(esp, 8))
        seen.append((addr, sim.reg("ecx"), dt))
        uc.reg_write(UC_X86_REG_EIP, ret)
        uc.reg_write(UC_X86_REG_ESP, esp + 8)

    dt = struct.unpack("<f", struct.pack("<I", DT_BITS))[0]
    kept = {"ebx": 0x11111111, "esi": 0x22222222, "edi": 0x44444444}
    for speed in (1.0, 2.0):
        sim, landing = _photo(usa, fly_speed=speed)
        free, cam = PHOTO_BASE, PHOTO_BASE + 0x400
        sim.uc.mem_map(PHOTO_BASE, 0x1000)
        _put(sim, free, "I", free + 0x100)
        _put(sim, free + 0x100 + 0xCC, "I", FREE_CAMERA_UPDATE)
        _put(sim, cam, "I", cam + 0x100)
        _put(sim, cam + 0x100 + 0xCC, "I", other)
        sim.uc.hook_add(UC_HOOK_CODE, update, begin=FREE_CAMERA_UPDATE, end=FREE_CAMERA_UPDATE)
        sim.uc.hook_add(UC_HOOK_CODE, update, begin=other, end=other)
        for held, camera, k in (((), free, 1.0), (("b",), free, 0.25), (("y",), free, 4.0),
                                (("b", "y"), free, 1.0), ((), cam, None), (("b",), cam, None)):
            _press(sim, held)
            seen.clear()
            sim.call(landing[PHOTO_CAMERA_HOOK], regs={"ebp": camera, "eax": DT_BITS, **kept}, until=l2._RETURN)
            assert sim.reg("esp") == l2._STACK_TOP - 0x100                   # a plain RET
            assert {r: sim.reg(r) for r in kept} == kept and sim.reg("ebp") == camera
            want = (FREE_CAMERA_UPDATE, camera, dt * speed * k) if k else (other, camera, dt)
            assert seen == [want], (speed, held)


def _image(sim: Sim, xbe: bytes) -> bytes:
    base, sections = parse_xbe_sections(xbe)
    return bytes(sim.uc.mem_read(base, max(s["vaddr"] + s["vsize"] for s in sections) - base))


def _changed(before: bytes, after: bytes, base: int) -> set[int]:
    """The bytes (VAs) where ``after`` differs from ``before``."""
    return {base + i + j for i in range(0, len(after), 4096) if after[i:i + 4096] != before[i:i + 4096]
            for j in range(min(4096, len(after) - i)) if after[i + j] != before[i + j]}


def test_the_left_stick_click_flips_the_picked_sliders_between_the_build_and_vanilla(usa, monkeypatch):
    """The speed toggle (Modkit's Step 2.186, D713) under L2: its tick entry (the hook at 0x8C37D's shim, up to
    its jump to the state machine 0x8CCC0) with the pad's L3 and R3, its latch and the kernel's KeTickCount, and
    its game start hook (0x52F50, up to 0x52F56). With walk, roll distance, climb, swim, air control, the
    per-flap fuel and gravity picked, a click (L3 pressed, then let go: the flip comes at the release) writes
    vanilla's value to exactly those sliders' bytes (gravity 9.8, the jump's float, unpicked, to 9.8 x 1.5², its
    height kept: D16; the seven air-control immediates 9 and 12, the fuel 1.0, the roll's, climb's and swim's k
    1 and 10) and garret4's runSpeed 7.0, and the next click the build's (a tick with no click leaves the
    toggle's state as the image holds it); a held L3 flips once; no click flips with R3 held on any of its
    ticks (L3 + R3 is photo mode's chord), with R3 down a tick after L3 or across a world that stood still while
    L3 was down (photo mode freezes it the tick the chord forms: KeTickCount 5 s on); an unpicked slider (roll
    speed) never flips; a game start puts the build's values back. The HUD note and the game's reads of each
    value are xemu's (Modkit's sitting of Step 2.186)."""
    sliders = {"gravity": 19.6, "walk_speed_scale": 2.0, "jump_speed_scale": 1.5, "roll_speed_scale": 2.0,
               "roll_time_scale": 2.0, "climb_speed_scale": 2.0, "swim_speed_scale": 2.0, "air_control_scale": 2.0,
               "flap_entry_fuel_cost_scale": 0.5}
    picked = ("gravity", "walk_speed_scale", "roll_speed_scale", "climb_speed_scale", "swim_speed_scale",
              "air_control_scale", "flap_entry_fuel_cost_scale")
    hands, landed = {}, {}
    real_hand, real_install = pp._hand, pp._toggle_install

    def hand(xbe, label, *args, **kwargs):          # a hand-written shim's (body, data) addresses, by its label
        hands[label] = got = real_hand(xbe, label, *args, **kwargs)
        return got

    def install(xbe, *args):                        # each landing's symbols
        real_install(xbe, *args)
        landed.update(xbe.landed)
    monkeypatch.setattr(pp, "_hand", hand)
    monkeypatch.setattr(pp, "_toggle_install", install)
    params = sliders | {f"toggle_{name}": 1 for name in picked}
    xbe = bytes(_layer.compose(usa, [engine.plan(PACKS["player_physics"], gate.USA, usa, params)])[0]["default.xbe"])
    base, _ = parse_xbe_sections(xbe)
    sim = Sim(xbe)
    f32 = struct.Struct("<f").pack
    vanilla = {pp.GRAVITY.va: f32(9.8), sim.u32(pp.JUMP + 2): f32(9.8 * 1.5 * 1.5),   # a rewritten load's float
               sim.u32(pp.SWIM + 2): f32(10.0), pp.ENTRY_FUEL: f32(1.0), hands["the roll's distance"][1]: f32(1.0),
               hands["the climb's speed"][1]: f32(1.0),
               **{va: f32(12.0 if va == 0x83FAC else 9.0) for va in pp.AIR_CONTROL}}
    build = {va: bytes(sim.uc.mem_read(va, 4)) for va in vanilla}
    assert all(build[va] != vanilla[va] for va in vanilla)
    roll_time = hands["the roll's speed"][1]
    tick = pp.TOGGLE_HOOKS[0][0]
    entry = tick.va + 5 + struct.unpack("<i", sim.uc.mem_read(tick.va + 1, 4))[0]
    state = landed[tick.label]["_speed_toggle_state"]
    pc, inputs, species, clock, ticks = 0x06000000, 0x06001000, 0x06002000, 0x06003000, 0x06004000   # unguarded
    l3, r3, l3_latch = l2.CONTROLLERS + 0x38, l2.CONTROLLERS + 0x3C, l2.CONTROLLERS + 0x50
    for va in (pc, inputs, species, clock, ticks):
        sim.uc.mem_map(va, 0x1000)
    sim.uc.mem_write(next(t.thunk_va for t in sim.thunks if t.name == "KeTickCount"), struct.pack("<I", ticks))
    sim.uc.mem_write(pc + 0xC, struct.pack("<I", clock))
    sim.uc.mem_write(inputs + 0x34, struct.pack("<I", species))
    sim._name(l2.CONTROLLER_INDEX, "I", 0)
    ms = [1000]

    def tick_with(down: float, r3_down: float = 0.0, wait: int = 33) -> tuple[dict, bytes, bool, set]:
        sim._name(l3, "f", down)
        sim._name(r3, "f", r3_down)
        if not down:
            sim._name(l3_latch, "B", 0)    # the poll clears the latch while L3 is up
        ms[0] += wait
        sim.uc.mem_write(ticks, struct.pack("<I", ms[0]))
        before = _image(sim, xbe)
        sim.call(entry, regs={"eax": inputs}, args=(pc,), until=0x8CCC0)
        changed = _changed(before, _image(sim, xbe), base) - set(range(state, state + 24)) - {l3_latch}
        values = {va: bytes(sim.uc.mem_read(va, 4)) for va in vanilla}
        kept = (sim.reg("eax") == inputs and sim.arg(0) == pc   # the state machine's input and argument
                and bytes(sim.uc.mem_read(roll_time, 4)) == f32(2.0))
        return values, bytes(sim.uc.mem_read(species + 0x40, 4)), kept, changed

    slots = {va + i for va in vanilla for i in range(4)}
    at_rest = bytes(sim.uc.mem_read(state, 24))
    assert tick_with(0.0) == (build, f32(14.0), True, set())
    assert bytes(sim.uc.mem_read(state, 24)) == at_rest    # no click, no write: the image's bytes (xemu's boot check)
    assert tick_with(1.0)[:3] == (build, f32(14.0), True)            # pressed: nothing yet
    off, walk, kept, changed = tick_with(0.0)                        # let go: the click
    assert (off, walk, kept, changed - slots) == (vanilla, f32(7.0), True, set())
    assert [tick_with(down)[:2] for down in (1.0, 1.0, 1.0, 0.0)] == [(vanilla, f32(7.0))] * 3 + [(build, f32(14.0))]
    for chord in (((1.0, 1.0), (0.0, 0.0)),                          # L3 + R3 at once
                  ((0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)),  # R3 first
                  ((1.0, 0.0), (1.0, 1.0), (0.0, 0.0))):             # R3 a tick after L3
        assert [tick_with(down, r3_down)[:2] for down, r3_down in chord] == [(build, f32(14.0))] * len(chord)
    assert tick_with(1.0)[:2] == tick_with(0.0, wait=5000)[:2] == (build, f32(14.0))   # the world stood still
    assert tick_with(1.0)[:2] == (build, f32(14.0)) and tick_with(0.0)[:2] == (vanilla, f32(7.0))
    sim.call(pp.TOGGLE_HOOKS[2][0].va, until=0x52F56)                # a game start
    assert {va: bytes(sim.uc.mem_read(va, 4)) for va in vanilla} == build
