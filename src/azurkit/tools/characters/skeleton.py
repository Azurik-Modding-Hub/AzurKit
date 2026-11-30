"""A body's skeleton edited (Step 2.154, D443, D444): a bone added with
its name, parent and bind pose, or a bone renamed, or (Step 4.88a, D1364:
:func:`move_joints`) its joints moved without turning, in a
:class:`~azurik_mod.assets.body_codec.BodyAsset` that
:func:`~azurik_mod.assets.body_codec.write_asset` then writes.

Every table a clip, a marker or a mesh indexes stays as it was: a clip's
bone tracks, a group's palette and the pose's scratch slice name bones by
index (``docs/RE_DATA.md`` § "How a clip binds to a body"), so a new bone
goes after the last (no index moves, and the pose, which runs each
parent before its children, reaches its parent first); markers are their
own table.  A clip keys no new bone, so it holds its rest pose, which is
its bind.  A name is looked up only by name (an fx bind, the swap's
hand and staff binds, this toolkit's recipes), so a rename changes no
index; what looked a bone up by its old name no longer finds it.

**A new bone's record** (160 bytes, its parent's as the template for the
fields nothing reads, +0x58's exporter value among them): parent the
given one, no segment-scale compensation, RA and the rest rotation the
identity, JO the bone's bind rotation in its parent's bind frame (the
parent's composed bind rotation inverted, times the bind rotation
asked: the model's axes by default), the rest translation its bind
origin in that frame, scale 1, and the inverse bind the inverse of that
bind (D3D rows: the rotation's rows, then minus the origin times them),
so at rest the bone skins as the identity.  :func:`rest_worlds` composes
every bone's rest world by the engine model (0xCA470: JO x q x RA, the
rows scaled by S, a compensated child's translation times its parent's
scale) and :func:`add_bone` checks the new bone's against its inverse
bind.  A parent whose composed bind isn't rigid (a rest scale off 1 above
it) is refused: a bone under it can't hold an arbitrary bind rotation.
Plain floats with ``sqrt`` only, so a build writes the same bytes on
every machine; nothing here prints a byte or a coordinate.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Sequence

from azurkit.tools.characters.body_codec import BONE_RECORD, BodyAsset, Bone

Quat = tuple[float, float, float, float]
Vec = tuple[float, float, float]
Matrix = list[list[float]]

PARENT_MAX = 0x7FFF
"""The largest index a record's i16 parent holds."""
RIGID = 1e-5
"""How far a parent's composed bind may sit from a rotation."""


def fields(bone: Bone) -> dict:
    """A bone record's pose fields (``characters.BoneRecord``'s)."""
    f = struct.unpack_from("<18f", bone.record, 0x10)
    return {"parent": bone.parent, "compensate": bool(bone.record[0xB]), "ra": f[0:4], "jo": f[4:8],
            "t": f[8:11], "q": f[11:15], "s": f[15:18],
            "bind": struct.unpack_from("<16f", bone.record, 0x60)}


def _qmul(p, q) -> Quat:
    x1, y1, z1, w1 = p
    x2, y2, z2, w2 = q
    return (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2)


def _qnorm(q) -> Quat:
    n = math.sqrt(sum(c * c for c in q))
    if not n > 0:
        raise ValueError("a zero rotation")
    return tuple(c / n for c in q)


def _rot(q) -> Matrix:
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def _mat(r: Matrix, t, s=(1.0, 1.0, 1.0)) -> Matrix:
    return [[r[i][0] * s[0], r[i][1] * s[1], r[i][2] * s[2], t[i]] for i in range(3)] + [[0.0, 0.0, 0.0, 1.0]]


def _mul(a: Matrix, b: Matrix) -> Matrix:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def rest_worlds(asset: BodyAsset) -> list[Matrix]:
    """Each bone's rest world (4x4, column vectors, the model's frame) by
    the engine model (module docstring)."""
    return _worlds(asset)[0]


def _worlds(asset: BodyAsset) -> tuple[list[Matrix], list[Matrix]]:
    """:func:`rest_worlds`, and each bone's world before its own rest scale
    (the frame a compensated child composes with)."""
    unscaled: list[Matrix] = []
    world: list[Matrix] = []
    for b in asset.bones:
        f = fields(b)
        local = _mat(_rot(_qnorm(_qmul(_qmul(f["jo"], _qnorm(f["q"])), f["ra"]))), f["t"])
        p = f["parent"]
        if p >= 0 and f["compensate"]:
            ps = fields(asset.bones[p])["s"]
            for i in range(3):
                local[i][3] *= ps[i]
            local = _mul(unscaled[p], local)
        elif p >= 0:
            local = _mul(world[p], local)
        unscaled.append(local)
        world.append(_mat([row[:3] for row in local[:3]], [row[3] for row in local[:3]], f["s"]))
    return world, unscaled


def _world_rotation(asset: BodyAsset, k: int) -> Quat:
    """Bone ``k``'s composed bind rotation as a quaternion (its chain's
    JO q RA, root first)."""
    chain = []
    while k >= 0:
        chain.append(k)
        k = asset.bones[k].parent
    q: Quat = (0.0, 0.0, 0.0, 1.0)
    for j in reversed(chain):
        f = fields(asset.bones[j])
        q = _qnorm(_qmul(q, _qnorm(_qmul(_qmul(f["jo"], _qnorm(f["q"])), f["ra"]))))
    return q


def _rigid(m: Matrix) -> bool:
    r = [row[:3] for row in m[:3]]
    return all(abs(sum(r[k][i] * r[k][j] for k in range(3)) - (1.0 if i == j else 0.0)) <= RIGID
               for i in range(3) for j in range(3))


def _check_name(asset: BodyAsset, name: str) -> None:
    if not name or not name.isascii() or "\0" in name:
        raise ValueError(f"bone name {name!r}: non-empty ASCII without a NUL")
    if name in asset.bone_names:
        raise ValueError(f"{asset.name} has a bone {name!r} already")


def add_bone(asset: BodyAsset, name: str, parent: str | None, origin: Sequence[float],
             rotation: Sequence[float] = (0.0, 0.0, 0.0, 1.0)) -> int:
    """A bone ``name`` added after the last one, under ``parent`` (a
    bone's name; ``None`` a root), its bind origin ``origin`` and bind
    rotation ``rotation`` ((x, y, z, w), the model's frame) as asked
    (module docstring); its index.  :class:`ValueError` for a taken or
    bad name, an unknown parent, one whose bind isn't rigid, or a bind
    that doesn't compose back to the one asked."""
    _check_name(asset, name)
    if len(asset.bones) + 1 > PARENT_MAX:
        raise ValueError(f"{asset.name}: {len(asset.bones) + 1} bones, past the {PARENT_MAX} an i16 parent names")
    o = tuple(float(c) for c in origin)
    rq = _qnorm(tuple(float(c) for c in rotation))
    if len(o) != 3 or len(rq) != 4 or not all(math.isfinite(c) for c in (*o, *rq)):
        raise ValueError(f"bone {name!r}: its origin needs three finite numbers and its rotation four")
    worlds = rest_worlds(asset)
    if parent is None:
        p, template = -1, asset.bones[0].record if asset.bones else bytes(BONE_RECORD)
        pq, pw = (0.0, 0.0, 0.0, 1.0), _mat(_rot((0.0, 0.0, 0.0, 1.0)), (0.0, 0.0, 0.0))
    else:
        p = asset.bone(parent)
        if not _rigid(worlds[p]):
            raise ValueError(f"bone {name!r}: its parent {parent!r}'s bind carries a scale, so no bind rotation "
                             "under it is exact: choose a parent with rest scale 1 above it")
        template, pq, pw = asset.bones[p].record, _world_rotation(asset, p), worlds[p]
    r = [row[:3] for row in pw[:3]]
    d = [o[i] - pw[i][3] for i in range(3)]
    t = tuple(sum(r[k][i] * d[k] for k in range(3)) for i in range(3))     # R_parent^T (o - parent origin)
    jo = _qnorm(_qmul((-pq[0], -pq[1], -pq[2], pq[3]), rq))
    br = _rot(rq)
    rows = [br[0][0], br[0][1], br[0][2], 0.0, br[1][0], br[1][1], br[1][2], 0.0, br[2][0], br[2][1], br[2][2], 0.0,
            -sum(o[k] * br[k][0] for k in range(3)), -sum(o[k] * br[k][1] for k in range(3)),
            -sum(o[k] * br[k][2] for k in range(3)), 1.0]
    rec = bytearray(template)
    struct.pack_into("<h", rec, 8, p)
    rec[0xA], rec[0xB] = 0, 0
    struct.pack_into("<4f", rec, 0x10, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<4f", rec, 0x20, *jo)
    struct.pack_into("<3f", rec, 0x30, *t)
    struct.pack_into("<4f", rec, 0x3C, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<3f", rec, 0x4C, 1.0, 1.0, 1.0)
    struct.pack_into("<16f", rec, 0x60, *rows)
    asset.bones.append(Bone(name, bytes(rec)))
    k = len(asset.bones) - 1
    w = rest_worlds(asset)[k]
    m = struct.unpack_from("<16f", rec, 0x60)
    err = max(max(abs(w[i][3] - o[i]) for i in range(3)),
              max(abs(w[i][j] - br[i][j]) for i in range(3) for j in range(3)),
              max(abs(m[4 * i + j] - br[i][j]) for i in range(3) for j in range(3)),
              max(abs(m[12 + j] + sum(o[i] * br[i][j] for i in range(3))) for j in range(3)))
    if err > 1e-5:
        asset.bones.pop()
        raise ValueError(f"bone {name!r}: its record composes {err:.2g} off the bind asked")
    return k


KEEP = 1e-6
"""How far (model units) a listed bone's origin may sit from where its kept
rest puts it and still keep its record (a table that lists every bone moves
only the ones it moves)."""


def _identity_off(world: Matrix, bind) -> float:
    """How far ``world`` times the inverse bind ``bind`` (D3D rows) sits
    from the identity, an entry's most."""
    inv = [[bind[4 * c + r] for c in range(4)] for r in range(4)]
    return max(abs(sum(world[i][j] * inv[j][k] for j in range(4)) - (1.0 if i == k else 0.0))
               for i in range(4) for k in range(4))


def move_joints(asset: BodyAsset, origins: dict[str, Sequence[float]]) -> dict[str, Vec]:
    """Each bone ``origins`` names (bone name -> its bind origin, the
    model's frame) moved there without turning (Step 4.88a, D1364), in
    place: parents first, its rest translation the origin in its parent's
    bind frame (a compensated child's divided by its parent's rest scale),
    and every bone whose bind origin moves with it (the bones under it keep
    their offsets from their parents) its inverse bind's translation
    rewritten, its rotation rows kept, so each skins as the identity at
    rest (within 1e-5, as :func:`add_bone` checks).  JO, RA, the rest
    rotation and scale stay, so a clip's rotation keys mean the same on the
    moved joints.  A listed bone within :data:`KEEP` of where its kept rest
    puts it keeps its record.  Gives each bone whose rest translation moved
    its move (the record's new value less its old, its parent's frame).
    :class:`ValueError` names an unknown bone, an origin that isn't three
    finite numbers, a parent whose bind isn't rigid, a record that doesn't
    skin as the identity at rest, or one that doesn't compose back to the
    place asked (the asset is left as it was)."""
    index = {b.name: k for k, b in enumerate(asset.bones)}
    asked: dict[int, Vec] = {}
    for name, origin in origins.items():
        if name not in index:
            raise ValueError(f"joints: {asset.name} has no bone {name!r}")
        o = tuple(float(c) for c in origin)
        if len(o) != 3 or not all(math.isfinite(c) for c in o):
            raise ValueError(f"joints.{name}: its origin needs three finite numbers")
        asked[index[name]] = o
    if any(b.parent >= k for k, b in enumerate(asset.bones)):
        raise ValueError(f"joints: {asset.name}'s bones aren't each after their parent")
    before = list(asset.bones)
    old, _ = _worlds(asset)
    moved: dict[str, Vec] = {}
    try:
        for k in sorted(asked):
            world, unscaled = _worlds(asset)
            f = fields(asset.bones[k])
            p = f["parent"]
            o = asked[k]
            if max(abs(o[i] - world[k][i][3]) for i in range(3)) <= KEEP:
                continue
            if p < 0:
                t = o
            else:
                frame = unscaled[p] if f["compensate"] else world[p]
                if not _rigid(frame):
                    raise ValueError(f"joints.{asset.bones[k].name}: the bind of its parent {asset.bones[p].name!r} "
                                     "carries a scale, so no place under it is exact")
                r = [row[:3] for row in frame[:3]]
                d = [o[i] - frame[i][3] for i in range(3)]
                t = tuple(sum(r[j][i] * d[j] for j in range(3)) for i in range(3))
                if f["compensate"]:
                    ps = fields(asset.bones[p])["s"]
                    if any(not s for s in ps):
                        raise ValueError(f"joints.{asset.bones[k].name}: its parent's rest scale is 0")
                    t = tuple(t[i] / ps[i] for i in range(3))
            rec = bytearray(asset.bones[k].record)
            struct.pack_into("<3f", rec, 0x30, *t)
            asset.bones[k] = Bone(asset.bones[k].name, bytes(rec))
            new_t = struct.unpack_from("<3f", rec, 0x30)
            moved[asset.bones[k].name] = tuple(a - b for a, b in zip(new_t, f["t"]))
        new, _ = _worlds(asset)
        for k, b in enumerate(asset.bones):
            if old[k] == new[k] and k not in asked:
                continue
            rec = bytearray(b.record)
            m = struct.unpack_from("<16f", rec, 0x60)
            if any(abs(new[k][i][3] - old[k][i][3]) > 0.0 for i in range(3)):
                o = [new[k][i][3] for i in range(3)]
                struct.pack_into("<3f", rec, 0x90, *(-sum(o[i] * m[4 * i + j] for i in range(3)) for j in range(3)))
                asset.bones[k] = Bone(b.name, bytes(rec))
            err = _identity_off(new[k], struct.unpack_from("<16f", rec, 0x60))
            if err > 1e-5:   # a body whose records don't skin as the identity at rest (two vanilla bodies)
                raise ValueError(f"joints: {b.name}'s record doesn't skin as the identity at rest ({err:.2g} off), "
                                 "so no joint of it moves exactly")
            err = max(abs(new[k][i][3] - asked[k][i]) for i in range(3)) if k in asked else 0.0
            if err > 1e-5:
                raise ValueError(f"joints.{b.name}: its record composes {err:.2g} off the place asked")
    except ValueError:
        asset.bones[:] = before
        raise
    return moved


def rename_bone(asset: BodyAsset, old: str, new: str) -> None:
    """Bone ``old`` renamed ``new``; :class:`ValueError` for an unknown
    bone or a taken or bad name."""
    k = asset.bone(old)
    if new == old:
        return
    _check_name(asset, new)
    asset.bones[k] = Bone(new, asset.bones[k].record)


__all__ = ["KEEP", "PARENT_MAX", "add_bone", "fields", "move_joints", "rename_bone", "rest_worlds"]
