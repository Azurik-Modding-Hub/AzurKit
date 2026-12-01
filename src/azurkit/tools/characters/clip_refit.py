"""A body's clips re-fitted on its moved joints (Step 4.88a, D1364: a
recipe's ``mesh.joints``, :func:`~azurkit.tools.characters.skeleton.move_joints`).

The engine model (:func:`~azurkit.tools.characters.retarget.pose`): a
bone's place is its translation in its parent's bind frame (a clip's key,
else its record's rest), its turn JO x q x RA. A joint moved without
turning changes its rest translation alone (and the inverse binds of the
bones it carries), so each rotation and scale key means the same on the
moved joints, and a translation key keeps its motion about the rest when it
moves with the rest:

- **The re-fit** (:func:`refit_own`, in W24's write, so every reader after
  it plays them so and every copy a build takes of one copies it): each of
  the body's own clips (directly under it) that keys the place of a bone
  whose rest moved has those keys moved by the rest's move (a Hermite's
  values, its tangents as they are), and its root's height keys (the bone
  garret4's root maps to: :class:`~azurkit.tools.characters.retarget.Retarget`'s
  ``root``) scaled about the rest by the hip ratio ``r``, its moved thighs'
  bind height over vanilla's (``Retarget.hip``'s measure): ``rest' + r
  (key - rest)``, its tangents times ``r`` (a held one's kept), as B's
  bake scales garret4's root onto a shorter body; with ``r`` 1 it is the
  move. Written in place: every other byte of the clip is its own.
- **The self-check** (D35, :func:`check`): every re-fitted clip (a kit's on
  its own source body too, :func:`refit_kit`), at its keys
  and at :data:`~azurkit.tools.characters.gltf.POSE_SAMPLES` even times, poses
  each bone's world rotation within :data:`TOLERANCE` of the old clip's on
  the old joints and each bone's origin within it of the one the rule gives
  (the old clip's place plus the move, the root's height by ``r``, turned
  by the clip's rotations), and keeps every other track (rotations,
  scales, markers, the unmoved bones') as it was; a miss fails the build
  naming the clip and the bone.
- **The player's copies** (:func:`player_copies`, A4): where the game brings
  in a critter wearing the body, P2 gives its NPCs vanilla's records back; the
  re-fitted clips then go into copies only the player plays,
  ``characters/<body>/j/<clip>`` (:data:`REFIT_DIR`, X11's table and W3's
  strings naming them), and the body's own entries back to vanilla's bytes,
  so a placed body's shared clips stay vanilla's.
- **A glTF clip** (:func:`rerest`, devkit's ``clip-rest`` rule as the
  engine's): a ``.glb``'s nodes at new rests, each node's translation keys
  moved by its rest's move (a CUBICSPLINE's values, its tangents kept;
  every key of a LINEAR or STEP one), a node ``heights`` names scaled
  about its rest's height as above; rotation and scale keys left alone.

Every refusal is a :class:`ValueError` naming the clip or node and the rule.
Nothing here prints a byte or a coordinate.
"""

from __future__ import annotations

import json
import math
import struct

from azurkit.core.xbr.nodes import named_resources, parse_toc
from azurkit.tools.characters.characters import BoneRecord
from azurkit.tools.characters.retarget import (FLT_MAX, PLAYER, TARGETS, Clip, Rig, Rigs, Track, _turn, evaluate,
                                               origins_at, pose, read_clip)

REFIT_DIR = "j/"
"""A re-fitted copy's name under its body, the player's alone: ``characters/<body>/j/<clip>``."""
TOLERANCE = 1e-5
"""How far (model units, or a rotation's component) a re-fitted clip may pose from the rule."""
_THIGHS = ("left_leg_1", "right_leg_1")
"""garret4's bones whose bind height measures a leg (``Retarget.hip``'s)."""


# --------------------------------------------------------------------------- the rigs
def moved_rig(rig: Rig, joints) -> Rig:
    """``rig`` with ``joints``' records ((index, name, record), a mesh
    plan's) in place of its own: their rests and bind places."""
    bones, positions = list(rig.bones), list(rig.positions)
    for k, name, record in joints:
        if k >= len(bones) or bones[k].name != name:
            raise ValueError(f"{rig.name} has no bone {name!r} at {k}")
        f = struct.unpack_from("<18f", record, 0x10)
        bones[k] = BoneRecord(name, struct.unpack_from("<h", record, 8)[0], bool(record[0xB]), f[0:4], f[4:8],
                              f[8:11], f[11:15], f[15:18])
        m = struct.unpack_from("<16f", record, 0x60)
        r0, r1, r2, t = m[0:3], m[4:7], m[8:11], m[12:15]
        det = _dot(r2, _cross(r0, r1))
        positions[k] = tuple(-_dot(t, _cross(u, v)) / det for u, v in ((r1, r2), (r2, r0), (r0, r1)))
    return Rig(rig.name, tuple(bones), tuple(positions), rig.world, rig.markers)


def _dot(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def hips(characters_xbr: bytes, old: Rig, new: Rig) -> tuple[int | None, float]:
    """The root bone the height scale takes (the one garret4's root maps
    to) and the hip ratio ``r`` (the moved thighs' bind height over their
    old one; module docstring), or ``(None, 1.0)`` on a body the bake maps
    no role of (:data:`~azurkit.tools.characters.retarget.TARGETS`)."""
    if old.name.casefold() not in TARGETS or old.name.casefold() == PLAYER:
        return None, 1.0
    rigs = Rigs(characters_xbr)
    g4 = rigs.rig(PLAYER)
    roles = rigs.roles(old, g4, TARGETS[old.name.casefold()])
    g_root = next(g for g, b in enumerate(g4.bones) if b.parent < 0)
    root = next((k for k, g in roles.items() if g == g_root and old.bones[k].parent < 0), None)
    thighs = [k for k, g in roles.items() if g4.bones[g].name.casefold() in _THIGHS]
    below = sum(old.positions[k][2] for k in thighs)
    if root is None or not thighs or not below:
        return root, 1.0
    return root, sum(new.positions[k][2] for k in thighs) / below


# --------------------------------------------------------------------------- the binary clips
def _tracks_at(data, at: int):
    """The bone tracks of the ``banm`` at ``at`` as (target, component, the
    offset of its keys, its key count)."""
    count, ptr = struct.unpack_from("<ii", data, at)
    base = at + 4 + ptr
    out = []
    for k in range(count):
        rec = base + 0x14 * k
        n = struct.unpack_from("<i", data, rec + 4)[0]
        keys = rec + 8 + struct.unpack_from("<i", data, rec + 8)[0]
        target, comp = struct.unpack_from("<ii", data, rec + 0xC)
        out.append((target, comp, keys, n))
    return out


def _moving(rig: Rig, moves: dict[int, tuple], root: int | None, ratio: float):
    """Each (bone, component) whose keys the re-fit changes: (its move, the
    height scale, the old rest) of every component a moved rest moves, and
    the root's height where ``ratio`` isn't 1."""
    out = {}
    for k, d in moves.items():
        for c in range(3):
            if d[c]:
                out[k, c] = (d[c], 1.0, rig.bones[k].t[c])
    if root is not None and ratio != 1.0:
        out[root, 2] = (moves.get(root, (0.0, 0.0, 0.0))[2], ratio, rig.bones[root].t[2])
    return out


def _f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def refit_clip(data: bytearray, at: int, moving: dict) -> bool:
    """The ``banm`` at ``at`` in ``data`` re-fitted in place (module
    docstring): each key of a track ``moving`` names moved (and scaled);
    whether any was."""
    done = False
    for target, comp, keys, n in _tracks_at(data, at):
        rule = moving.get((target, comp))
        if rule is None:
            continue
        d, r, rest = rule
        for j in range(n):
            t, v, i, o = struct.unpack_from("<4f", data, keys + 16 * j)
            v = rest + d + r * (v - rest)
            if r != 1.0:
                i = i * r if math.isfinite(i) else i
                o = o if not abs(o) <= FLT_MAX else o * r
            struct.pack_into("<4f", data, keys + 16 * j, t, v, i, o)
        done = True
    return done


def rigs(vanilla: bytes, characters_xbr: bytes, body: str) -> tuple[Rig, Rig]:
    """``body``'s rig in ``vanilla`` and in the built ``characters_xbr``
    (W24's moved records), the built one holding vanilla's bones alone
    (bones a build adds after vanilla's play no part)."""
    old, now = Rig.read(vanilla, body), Rig.read(characters_xbr, body)
    return old, Rig(old.name, now.bones[:len(old.bones)], now.positions[:len(old.bones)], old.world, old.markers)


def _rule(vanilla: bytes, old: Rig, new: Rig) -> dict:
    deltas = {k: tuple(b - a for a, b in zip(o.t, n.t)) for k, (o, n) in enumerate(zip(old.bones, new.bones))
              if o.t != n.t}
    root, ratio = hips(vanilla, old, new)
    return _moving(old, deltas, root, ratio)


def rule(vanilla: bytes, characters_xbr: bytes, body: str) -> dict:
    """The re-fit's rule for ``body`` (:func:`refit`'s ``moving``): its
    joints in ``vanilla`` against the built ``characters_xbr``'s
    (:func:`rigs`)."""
    return _rule(vanilla, *rigs(vanilla, characters_xbr, body))


def refit_kit(where: str, clips: dict[str, Clip], vanilla: bytes, characters_xbr: bytes,
              body: str) -> dict[str, Clip]:
    """A kit's ``clips`` on its own source ``body`` (keyed on its vanilla
    joints) re-fitted on the built ``characters_xbr``'s by :func:`rule`
    (:func:`refit`), each checked as W24's own are (:func:`check`, named
    ``where`` and its name). :class:`ValueError` names a clip the check
    fails (D35)."""
    old, new = rigs(vanilla, characters_xbr, body)
    moving, got = _rule(vanilla, old, new), {}
    for name, clip in clips.items():
        got[name] = refit(clip, moving)
        check(f"{where}{name}", old, clip, new, got[name], moving)
    return got


def refit(clip: Clip, moving: dict) -> Clip:
    """``clip`` (keyed on the vanilla joints) re-fitted on the moved ones
    by ``moving`` (:func:`rule`) as :func:`refit_clip` re-fits one in
    place: a kit's clip on its own source body (Step 4.88a, :func:`refit_kit`)."""
    bones = []
    for tr in clip.bones:
        got = moving.get((tr.target, tr.comp))
        if got is None:
            bones.append(tr)
            continue
        d, r, rest = got
        bones.append(Track(tr.target, tr.comp, tuple(
            (t, _f32(rest + d + r * (v - rest)), _f32(i * r) if r != 1.0 and math.isfinite(i) else i,
             _f32(o * r) if r != 1.0 and abs(o) <= FLT_MAX else o) for t, v, i, o in tr.keys), tr.modes))
    return Clip(clip.length, tuple(bones), clip.markers)


def own_clips(characters_xbr, body: str) -> dict[str, int]:
    """Each clip directly under ``characters/<body>`` (its own, no
    subdirectory's) by name, its TOC index."""
    toc, names = parse_toc(characters_xbr), named_resources(characters_xbr)
    prefix = f"characters/{body}/".casefold()
    return {name[len(prefix):]: i for i, name in sorted(names.items())
            if name.casefold().startswith(prefix) and "/" not in name[len(prefix):] and toc[i].tag == "banm"}


def refit_own(edited: bytearray, stored: bytes, body: str, joints, moves) -> tuple[str, ...]:
    """W24's re-fit (Step 4.88a, D1364): every clip of the body's own in
    ``edited`` that keys a bone the mesh plan's ``joints`` and ``moves``
    (:class:`~azurkit.tools.characters.mesh_edit.MeshPlan`'s) moved,
    re-fitted in place and checked (:func:`check`); the vanilla ``stored``
    archive gives the old joints. The clips' names, sorted.
    :class:`ValueError` names a clip the check fails (D35)."""
    old = Rig.read(stored, body)
    new = moved_rig(old, joints)
    index = {b.name: k for k, b in enumerate(old.bones)}
    deltas = {index[name]: tuple(d) for name, d in moves}
    root, ratio = hips(stored, old, new)
    moving = _moving(old, deltas, root, ratio)
    if not moving:
        return ()
    toc = parse_toc(edited)
    done = []
    for name, i in own_clips(edited, body).items():
        at = toc[i].file_offset
        before = bytes(edited[at:at + toc[i].size])
        if not refit_clip(edited, at, moving):
            continue
        check(f"{body}/{name}", old, read_clip(before, 0), new, read_clip(edited, at), moving)
        done.append(name)
    return tuple(sorted(done))


def _times(clip: Clip) -> list[float]:
    from azurkit.tools.characters.gltf import POSE_SAMPLES

    times = {clip.length * i / (POSE_SAMPLES - 1) for i in range(POSE_SAMPLES)}
    times |= {key[0] for tr in clip.bones for key in tr.keys}
    return sorted(t for t in times if math.isfinite(t) and 0.0 <= t <= clip.length + 1e-6)


def check(where: str, old_rig: Rig, old: Clip, new_rig: Rig, new: Clip, moving: dict) -> None:
    """D35's self-check of a re-fitted clip (module docstring):
    :class:`ValueError` names the clip ``where`` and the bone or track off."""
    if old.length != new.length or old.markers != new.markers or len(old.bones) != len(new.bones):
        raise ValueError(f"W24: {where}: the re-fit changed its length, markers or tracks")
    for a, b in zip(old.bones, new.bones):
        if (a.target, a.comp) not in moving and a != b:
            raise ValueError(f"W24: {where}: the re-fit changed {old_rig.bones[a.target].name}'s track {a.comp}")
    times = _times(old)
    got = origins_at(new_rig, new, times)
    keyed = {(tr.target, tr.comp): tr.keys for tr in old.bones if tr.comp <= 2}
    for n, t in enumerate(times):
        was, now = pose(old_rig, old, t), pose(new_rig, new, t)
        for k, (p, q) in enumerate(zip(was, now)):
            if min(max(abs(x - y) for x, y in zip(p, q)), max(abs(x + y) for x, y in zip(p, q))) > TOLERANCE:
                raise ValueError(f"W24: {where}: the re-fit turned {old_rig.bones[k].name} at t={t:.3f}")
        want: list[tuple[float, float, float]] = []
        for k, b in enumerate(old_rig.bones):
            local = []
            for c in range(3):
                v = evaluate(keyed[k, c], t) if (k, c) in keyed else b.t[c]
                d, r, rest = moving.get((k, c), (0.0, 1.0, b.t[c]))
                local.append(rest + d + r * (v - rest))
            want.append(tuple(local) if b.parent < 0 else
                        tuple(o + x for o, x in zip(want[b.parent], _turn(was[b.parent], local))))
        for k, (w, g) in enumerate(zip(want, got[n])):
            off = max(abs(x - y) for x, y in zip(w, g))
            if off > TOLERANCE:
                raise ValueError(f"W24: {where}: the re-fit puts {old_rig.bones[k].name} {off:.1e} off its place at "
                                 f"t={t:.3f}")


# --------------------------------------------------------------------------- the player's copies (A4)
def player_copies(characters_xbr: bytes, index_xbr: bytes, vanilla: bytes, body: str, names
                  ) -> tuple[bytes, bytes]:
    """``characters.xbr`` and ``index.xbr`` with each of the body's own
    clips ``names`` (W24's re-fit's) copied as ``characters/<body>/j/<name>``
    as the build left it (the player's), and the clip itself back to
    ``vanilla``'s bytes (its NPCs'). :class:`ValueError` names a clip the
    vanilla archive or the build lacks."""
    from azurkit.core.xbr.append import NewResource, append_resources, rewrite_payloads
    from azurkit.tools.characters.index_xbr import IndexRecord, add_index_records

    if not names:
        return characters_xbr, index_xbr
    mine, theirs = own_clips(characters_xbr, body), own_clips(vanilla, body)
    toc, vtoc = parse_toc(characters_xbr), parse_toc(vanilla)
    new, rewrite = [], {}
    for name in sorted(names):
        if name not in mine or name not in theirs:
            raise ValueError(f"P2: {body} has no clip {name!r} to keep vanilla's for its NPCs")
        e, v = toc[mine[name]], vtoc[theirs[name]]
        new.append(NewResource(f"characters/{body}/{REFIT_DIR}{name}".casefold(), "banm",
                               bytes(characters_xbr[e.file_offset:e.file_offset + e.size])))
        rewrite[mine[name]] = bytes(vanilla[v.file_offset:v.file_offset + v.size])
    out = append_resources(rewrite_payloads(bytes(characters_xbr), rewrite), new)
    return out, add_index_records(index_xbr, [IndexRecord(r.name, "characters.xbr", r.tag) for r in new])


def player_names(fills: dict[int, tuple[str, float]], clips, names, base_clips) -> dict[int, tuple[str, float]]:
    """X11's ``fills`` with each slot that would play one of the body's
    re-fitted clips ``names`` (one ``fills`` names, or one the body fills
    by the slot's own name, ``clips`` its clips) naming its copy
    (:data:`REFIT_DIR`), its time kept."""
    refit = {n.casefold(): n for n in names}
    out = {k: ((REFIT_DIR + refit[c.casefold()]) if c.casefold() in refit else c, length)
           for k, (c, length) in fills.items()}
    own = {c.casefold() for c in clips}
    for k, name in enumerate(base_clips):
        if k not in out and name in refit and name in own:
            out[k] = (REFIT_DIR + refit[name], 0.0)
    return out


# --------------------------------------------------------------------------- glTF clips
_GLB, _JSON, _BIN = b"glTF", 0x4E4F534A, 0x004E4942
_FLOAT = 5126


def read_glb(data: bytes) -> tuple[dict, bytes]:
    """A ``.glb``'s JSON document and its BIN chunk; :class:`ValueError` for
    anything else (a ``.gltf``, another version, a torn file)."""
    if data[:4] != _GLB or len(data) < 20:
        raise ValueError("not a .glb (a re-rest rewrites a .glb's own chunk)")
    version, length = struct.unpack_from("<II", data, 4)
    size, kind = struct.unpack_from("<II", data, 12)
    if version != 2 or length != len(data) or kind != _JSON or 20 + size > len(data):
        raise ValueError("a .glb that isn't glTF 2's (its version, length or first chunk)")
    doc, at, chunk = json.loads(data[20:20 + size].decode("utf-8")), 20 + size, b""
    if at + 8 <= len(data):
        size2, kind2 = struct.unpack_from("<II", data, at)
        if kind2 != _BIN or at + 8 + size2 > len(data):
            raise ValueError("a .glb whose second chunk isn't its BIN")
        chunk = data[at + 8:at + 8 + size2]
    if any("uri" in b for b in doc.get("buffers", [])) or len(doc.get("buffers", [])) > 1:
        raise ValueError("a .glb with a buffer outside its BIN chunk")
    return doc, chunk


def write_glb(doc: dict, chunk: bytes) -> bytes:
    """``doc`` and ``chunk`` as a ``.glb`` (the JSON padded with spaces and
    the BIN with zeros to four bytes, as glTF has it)."""
    text = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    chunk = bytes(chunk) + b"\0" * (-len(chunk) % 4)
    parts = struct.pack("<II", len(text), _JSON) + text + (struct.pack("<II", len(chunk), _BIN) + chunk if chunk
                                                           else b"")
    return _GLB + struct.pack("<II", 2, 12 + len(parts)) + parts


def _floats(values) -> list[float]:
    return [_f32(float(v)) for v in values]


def _apart(a, b) -> float:
    """How far two rotations are apart, a component's (q and -q are one)."""
    return min(max(abs(x - y) for x, y in zip(a, b)), max(abs(x + y) for x, y in zip(a, b)))


def node_rests(data: bytes) -> dict[str, tuple]:
    """Each named node of the ``.glb`` ``data``: (translation, rotation, scale)."""
    doc, _ = read_glb(data)
    return {str(n.get("name", "")): (tuple(n.get("translation", (0.0, 0.0, 0.0))),
                                     tuple(n.get("rotation", (0.0, 0.0, 0.0, 1.0))),
                                     tuple(n.get("scale", (1.0, 1.0, 1.0))))
            for n in doc.get("nodes", []) if "matrix" not in n}


def body_rests(characters_xbr: bytes, body: str) -> dict[str, tuple]:
    """Each bone of ``characters/<body>`` at its rest as the export writes
    its node (``gltf._rest_trs``: a helper by its rest scale; a scale a
    clip keys makes no rest of another)."""
    from azurkit.tools.characters import gltf as gx
    from azurkit.tools.characters.characters import bone_records, inverse_binds

    bones = bone_records(characters_xbr, body)
    info = gx._Body(body, 0, bones, inverse_binds(characters_xbr, body), (), gx._helpers(bones, ()))
    return {b.name: gx._rest_trs(info, k) for k, b in enumerate(bones)}


def moved_rests(vanilla: bytes, characters_xbr: bytes, body: str) -> tuple[dict, dict, dict]:
    """The rests a recipe's joints moved (Step 4.88a, D1364), as a glTF
    clip's nodes hold them: each moved bone's in ``vanilla`` and in the
    built ``characters_xbr`` ({name: (translation, rotation, scale)}), and
    the height scale of its root ({name: r}, :func:`hips`)."""
    was, now = body_rests(vanilla, body), body_rests(characters_xbr, body)
    names = [n for n in was if n in now and _floats(was[n][0]) != _floats(now[n][0])]
    old, new = Rig.read(vanilla, body), Rig.read(characters_xbr, body)
    root, ratio = hips(vanilla, old, new)
    heights = {old.bones[root].name: ratio} if root is not None and ratio != 1.0 else {}
    names = sorted(set(names) | set(heights))
    return {n: was[n] for n in names}, {n: now[n] for n in names}, heights


def on_rests(data: bytes, moved: tuple[dict, dict, dict], tolerance: float = TOLERANCE) -> bytes:
    """A recipe's glTF clip file ``data`` on the moved joints (Step 4.88a,
    D1364; ``moved``, :func:`moved_rests`): as it is where each moved
    bone's node is at its moved rest, re-rested (:func:`rerest`, its root's
    height scaled too) where each is at its vanilla one.
    :class:`ValueError` names a node at neither, a file with some of each,
    or a ``.gltf`` on vanilla's (a re-rest rewrites a ``.glb``)."""
    from azurkit.core import jsondepth
    from azurkit.tools.characters.mesh_edit import GLTF_NESTING

    was, now, heights = moved
    if data[:4] == _GLB:
        nodes = {name: rest[0] for name, rest in node_rests(data).items()}
    else:
        text = data.decode("utf-8")
        if jsondepth.deeper(text, GLTF_NESTING):
            raise ValueError(f"its JSON nests deeper than {GLTF_NESTING}")
        doc = json.loads(text)
        nodes = {str(n.get("name", "")): tuple(n.get("translation", (0.0, 0.0, 0.0)))
                 for n in (doc.get("nodes", []) if isinstance(doc, dict) else []) if isinstance(n, dict)}
    at_new, at_old = [], []
    for name in sorted(n for n in was if n in nodes and _floats(was[n][0]) != _floats(now[n][0])):
        t = _floats(nodes[name])
        if max(abs(a - b) for a, b in zip(t, _floats(now[name][0]))) <= tolerance:
            at_new.append(name)
        elif max(abs(a - b) for a, b in zip(t, _floats(was[name][0]))) <= tolerance:
            at_old.append(name)
        else:
            raise ValueError(f"node {name}: its rest is neither the moved joints' nor vanilla's (author it on one)")
    if not at_old:
        return data
    if at_new:
        raise ValueError(f"nodes {', '.join(at_old)} rest on vanilla's joints and {', '.join(at_new)} on the moved "
                         "ones: author it on one")
    return rerest(data, {n: now[n] for n in was if n in nodes}, tolerance, heights)[0]


def rerest(data: bytes, rests: dict[str, tuple], tolerance: float = TOLERANCE,
           heights: dict[str, float] | None = None) -> tuple[bytes, dict[str, tuple], tuple[str, ...]]:
    """The ``.glb`` ``data`` with each node ``rests`` names (bone name ->
    (translation, rotation, scale)) at that rest and its translation
    channels' keys moved by the rest's move (a CUBICSPLINE's values, its
    tangents as they are; every key of a LINEAR or STEP one), a node
    ``heights`` names (name -> r) its height (z, the model's frame under
    the export's root) scaled about its rest's, ``rest' + r (key - rest)``,
    a CUBICSPLINE's tangents times ``r`` too; every other byte's meaning
    kept. Gives the new bytes, each re-rested node's move (its parent's
    frame, float32 as the file holds it) and the names of those whose keys
    moved with it. :class:`ValueError` names a node whose rest would turn or
    scale (past ``tolerance``), a keys accessor another channel shares, or
    one that isn't plain float32."""
    heights = heights or {}
    doc, chunk = read_glb(data)
    buf = bytearray(chunk)
    named = {str(n.get("name", "")): i for i, n in enumerate(doc.get("nodes", []))}
    moves: dict[int, tuple] = {}
    out: dict[str, tuple] = {}
    for name, (t, r, s) in rests.items():
        if name not in named:
            continue
        node = doc["nodes"][named[name]]
        if "matrix" in node:
            raise ValueError(f"node {name}: a matrix, not a translation, rotation and scale")
        old_t = _floats(node.get("translation", (0.0, 0.0, 0.0)))
        old_r, old_s = node.get("rotation", (0.0, 0.0, 0.0, 1.0)), node.get("scale", (1.0, 1.0, 1.0))
        new_t, new_r, new_s = _floats(t), _floats(r), _floats(s)
        if _apart(old_r, new_r) > tolerance or max(abs(x - y) for x, y in zip(old_s, new_s)) > tolerance:
            raise ValueError(f"node {name}: its rest would turn or scale (a re-rest moves a rest, its keys after it)")
        node["translation"], node["rotation"], node["scale"] = new_t, new_r, new_s
        moves[named[name]] = (old_t, new_t, heights.get(name, 1.0))
        out[name] = tuple(b - a for a, b in zip(old_t, new_t))
    uses: dict[int, set] = {}
    for anim in doc.get("animations", []):
        for c in anim["channels"]:
            s = anim["samplers"][c["sampler"]]
            uses.setdefault(s["input"], set()).add(("input",))
            uses.setdefault(s["output"], set()).add((c["target"].get("node"), c["target"]["path"]))
    shifted, keyed = set(), set()
    for anim in doc.get("animations", []):
        for c in anim["channels"]:
            node, path = c["target"].get("node"), c["target"]["path"]
            if node not in moves or path != "translation":
                continue
            s = anim["samplers"][c["sampler"]]
            a = s["output"]
            if uses[a] != {(node, path)}:
                raise ValueError(f"node {doc['nodes'][node].get('name')}: its translation keys' accessor {a} is "
                                 "another channel's too")
            if a not in shifted:
                _shift(doc, buf, a, moves[node], s.get("interpolation", "LINEAR") == "CUBICSPLINE")
                shifted.add(a)
                keyed.add(str(doc["nodes"][node].get("name")))
    return write_glb(doc, bytes(buf)), out, tuple(sorted(keyed))


def _shift(doc: dict, buf: bytearray, index: int, move: tuple, cubic: bool) -> None:
    """Accessor ``index``'s keys (a CUBICSPLINE's values: every third
    element from the second; its tangents, scaled by a height's ``r``)
    re-rested by ``move`` ((old rest, new rest, r)), its ``min`` and
    ``max`` after them."""
    old, new, r = move
    a = doc["accessors"][index]
    if a.get("sparse") or a.get("componentType") != _FLOAT or a.get("type") != "VEC3" or "bufferView" not in a:
        raise ValueError(f"accessor {index}: not plain float32 VEC3 keys")
    view = doc["bufferViews"][a["bufferView"]]
    stride, base, count = view.get("byteStride", 12), view.get("byteOffset", 0) + a.get("byteOffset", 0), a["count"]
    start = view.get("byteOffset", 0)
    end = start + view["byteLength"]
    if end > len(buf) or base < start or base + (count - 1) * stride + 12 > end:
        raise ValueError(f"accessor {index}: past its buffer view")
    values = []
    for j in range(count):
        at = base + j * stride
        v = list(struct.unpack_from("<3f", buf, at))
        if not cubic or j % 3 == 1:
            v = [new[c] + (r if c == 2 else 1.0) * (v[c] - old[c]) for c in range(3)]
        elif r != 1.0:
            v[2] *= r
        struct.pack_into("<3f", buf, at, *v)
        values.append(struct.unpack_from("<3f", buf, at))
    if "min" in a:
        a["min"] = [min(v[c] for v in values) for c in range(3)]
    if "max" in a:
        a["max"] = [max(v[c] for v in values) for c in range(3)]


__all__ = ["REFIT_DIR", "TOLERANCE", "body_rests", "check", "hips", "moved_rests", "moved_rig", "node_rests", "on_rests",
           "own_clips", "player_copies", "player_names", "read_glb", "refit", "refit_clip", "refit_own", "rerest", "rule",
           "write_glb"]
