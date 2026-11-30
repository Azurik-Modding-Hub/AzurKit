"""``python -m devkit models clip-rest``: a variant's clip files re-rested on
the bones its own build places or its joints move (the booblord pass's E3;
Step 4.88a, D1364), so its recipe needs no ``places`` and its files rest on
its moved joints.

A clip file holds every bone's rest, and a build reads it only where each
node's rest is the dressed body's within 1e-5 (``clip_import``'s check). A
variant's jiggle bones are placed where the vertices they take sit
(``jiggle.rig``), so a reshaped mesh moves them and its clips stop holding;
a recipe's ``places`` pins them where another mesh's build put them
(booblord_high's are booblord's); a recipe's ``mesh.joints`` moves its
body's joints (and the jiggle bones its ops then place). This verb dresses
the variant's mesh and jiggle twice on the vanilla body, as a build's first
stages do (``_player_character._variant_body``: W24, W29 and W30), as its
files hold on today (:func:`dresses`: as its recipe places its jiggle
bones, or with no ``mesh.joints``) and as its own build does, then writes
each ``.glb`` its ``gltf`` clip rows name (in its clip folder: the content
folder's for a built-in) with every node whose rest moved at its new rest,
the engine's re-rest (``clip_refit.on_rests``, the rule a build applies in
memory to a file on vanilla's joints): that bone's translation keys moved
by as much (a key is the bone's place, so the move keeps its motion about
its rest; a rotation or scale key is the same at any rest), and the root's
height keys about its rest by the hip ratio (its moved thighs' bind height
over the old one's), as a build re-fits the body's own clips. A rest that
turns, a keys accessor another channel shares, or a node at neither rest
(or a file with some of each) is refused by name; a file already on the
new rests is written as it is.

Before it writes, it reads every animation of each new file on the new body
(the build's own read and 1e-5 check) and of the old file on the old one, and
compares the clips: every track of a bone whose rest didn't move must be
the old clip's, or (the build thins a bone's turns by how far its farthest
child sits, which a moved bone under it changes) pose that bone within
twice the thinning's tolerance of the old clip (its world matrix; its world
rotation alone where joints moved, which move its place by design), else it
prints the clip and bone and writes nothing (exit 1).
It prints each re-rested bone's move (mm), the root's height ratio, each
clip's tracks compared, each new file's size and sha256, and the ``clips``
rows that take them. Names, counts and hashes only (the files are game
assets: never commit or share them but as the content repository's).

    uv run --locked python -m devkit models clip-rest booblord --recipe pick.json --out DIR [--variant-file PATH] [--iso PATH]
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path

from azurkit.tools.characters.clip_refit import read_glb   # the engine's (Step 4.88a)
from devkit.models import image


def _f32(values) -> list[float]:
    return [struct.unpack("<f", struct.pack("<f", float(v)))[0] for v in values]


@dataclasses.dataclass(frozen=True)
class Compared:
    """One animation's clips compared: the tracks of the bones whose rest
    didn't move (equal, all), the re-rested bones' (equal, all) and the
    names of the others whose tracks differ."""

    others: tuple[int, int]
    placed: tuple[int, int]
    differ: tuple[str, ...]


def drift(old_info, old, new_info, new, bones, turns: bool = False) -> float:
    """The most (a world matrix entry; with ``turns``, its rotation's)
    ``bones`` (indices) sit apart when the clips ``old`` on ``old_info``
    and ``new`` on ``new_info`` (``gltf._read`` bodies) play, at each key
    time of their tracks and the export's evenly spread samples."""
    from azurkit.tools.characters import gltf

    if not bones:
        return 0.0
    times = {old.length * i / (gltf.POSE_SAMPLES - 1) for i in range(gltf.POSE_SAMPLES)}
    times |= {k[0] for c in (old, new) for t in c.bones if t.target in bones for k in t.keys}
    most = 0.0
    for t in sorted(x for x in times if x <= old.length + 1e-6):
        a, b = gltf._engine(old_info, old, t), gltf._engine(new_info, new, t)
        most = max(most, max(float(abs((a[k] - b[k])[:3, :3] if turns else a[k] - b[k]).max()) for k in bones))
    return most


def compare(old, new, placed: set[int], names) -> Compared:
    """The clip ``new`` (``clip_import.ImportedClip``) against ``old``,
    track by track ((bone, component)); ``placed`` the re-rested bones'
    indices, ``names`` every bone's name."""
    a = {(t.target, t.comp): t for t in old.clip.bones}
    b = {(t.target, t.comp): t for t in new.clip.bones}
    keys = set(a) | set(b)
    others = [k for k in keys if k[0] not in placed]
    mine = [k for k in keys if k[0] in placed]
    differ = sorted({names[k[0]] for k in others if a.get(k) != b.get(k)})
    return Compared((sum(a.get(k) == b.get(k) for k in others), len(others)),
                    (sum(a.get(k) == b.get(k) for k in mine), len(mine)), tuple(differ))


def _joints(variant) -> tuple:
    """``variant``'s ``mesh.joints`` (Step 4.88a, D1364), or none."""
    return variant.mesh.joints if variant.mesh is not None else ()


def dresses(variant):
    """The two dresses this verb compares, (as its files hold on today, as
    its own build does): with a ``mesh.joints`` (Step 4.88a, D1364) the
    variant without them (its files on vanilla's joints) and as it is; else
    as its recipe places its jiggle bones and with no ``places``.
    ``ValueError`` names a variant with neither a jiggle nor joints, or one
    whose jiggle bones another recipe places even with no ``places``
    (``from`` it, or sized by shapes)."""
    from azurkit.tools.characters import _player_variants as variants

    joints = _joints(variant)
    if variant.jiggle is None and not joints:
        raise ValueError(f"{variant.name} has no jiggle and no mesh.joints: no bone of its clips is placed by its "
                         "mesh or moved")
    own = dataclasses.replace(variant, places=None)
    if variant.jiggle is not None and (parent := variants.placing(own)) is not None:
        raise ValueError(f"{variant.name}'s jiggle bones are placed by {parent.name}'s build even with no places "
                         "(a recipe from another, or one its shapes size): re-rest that one's clips")
    if not joints:
        return variant, own
    mesh = dataclasses.replace(variant.mesh, joints=())
    plain = dataclasses.replace(variant.plain, joints=()) if variant.plain is not None else None
    return dataclasses.replace(variant, mesh=mesh if mesh.gltf or mesh.ops or mesh.drop else None, plain=plain), own


def bodies(variant, iso: Path) -> tuple[bytes, bytes, str, float]:
    """``variant``'s body on the vanilla ``iso`` after W24, W29 and W30 as
    its files hold on today and as its own build does (:func:`dresses`),
    the body's name and the seconds both took; ``ValueError`` names what
    :func:`dresses` refuses or a step that fails."""
    from azurkit.tools.characters import _player_character as pc
    from azurkit.tools.characters import gltf

    pair = dresses(variant)
    characters, config = image.read(iso, "gamedata/characters.xbr", "gamedata/config.xbr")
    if not gltf.vanilla_characters(characters):
        raise ValueError(f"{iso}'s characters.xbr isn't vanilla (D27)")
    body, _ = gltf.resolve_body(characters, config, variant.base)
    start, made = time.monotonic(), []
    for v in pair:   # W30 too: a mesh that lays new UVs refuses a dress without its paint
        made.append(pc._variant_body(characters, characters, body, v)[0])
    return made[0], made[1], body, time.monotonic() - start


def _files(variant) -> tuple[Path, dict[str, str]]:
    """``variant``'s clip folder and each file its ``gltf`` rows name, with
    the sha256 they name (one a file; ``ValueError`` for none, two)."""
    from azurkit.tools.characters._player_variants import clip_folder

    shas: dict[str, str] = {}
    for name, row in variant.clips.items():
        if isinstance(row, dict) and row.get("generator") == "gltf":
            if shas.setdefault(row["file"], row["sha256"]) != row["sha256"]:
                raise ValueError(f"{variant.name}: clip {name} names {row['file']} at another sha256")
    if not shas:
        raise ValueError(f"{variant.name} has no gltf clip")
    return clip_folder(variant), shas


def _rested(data: bytes, moved: tuple[dict, dict, dict]) -> tuple[list[str], list[str]]:
    """The nodes of the ``.glb`` ``data`` whose rests ``moved``
    (``clip_refit.moved_rests``) re-rests, and those of them whose places
    it keys."""
    doc, _ = read_glb(data)
    nodes = [str(n.get("name", "")) for n in doc.get("nodes", [])]
    rested = sorted(set(nodes) & set(moved[0]))
    keyed = {nodes[c["target"]["node"]] for a in doc.get("animations", []) for c in a.get("channels", [])
             if c["target"].get("path") == "translation" and "node" in c["target"]}
    return rested, sorted(keyed & set(rested))


def run(variant, iso: Path, out: Path) -> tuple[list[str], int]:
    """:mod:`this verb <devkit.models.clip_rest>` on ``variant``: its lines,
    and 0, or 1 where a clip's other bones moved (then nothing is written)."""
    from azurkit.tools.characters import clip_import, clip_refit, gltf

    bound = 2 * clip_import.THIN_TOLERANCE
    folder, shas = _files(variant)
    joints = bool(_joints(variant))
    old_body, new_body, body, seconds = bodies(variant, iso)
    moved = clip_refit.moved_rests(old_body, new_body, body)   # every bone whose rest moved, the root's heights
    olds, news, heights = moved
    old_info, new_info = gltf._read(old_body, body), gltf._read(new_body, body)
    bone_names = [b.name for b in new_info.bones]
    placed = {bone_names.index(n) for n in olds if n in bone_names}
    lines = [f"{variant.name} ({body}): {len(olds)} bones re-rested, from "
             + ("its vanilla joints to its mesh.joints" if joints else "where its recipe places its jiggle bones to "
                "where its own build does") + f", in {seconds:.0f} s"]
    lines.append("  moves (mm): " + ", ".join(
        f"{n} {1000 * math.dist(_f32(olds[n][0]), _f32(news[n][0])):.1f}" for n in olds))
    if heights:
        lines.append("  the root's height keys about its rest x the hip ratio: " + ", ".join(
            f"{n} {r:.4f}" for n, r in heights.items()))
    part = Path(tempfile.mkdtemp(prefix=f".{out.name}.part-", dir=out.parent))
    try:
        rows, failed = {}, False
        for file, sha in sorted(shas.items()):
            path = folder / file
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(f"{path}: its sha256 isn't the recipe's {sha[:12]}")
            try:
                new = clip_refit.on_rests(data, moved)   # the engine's re-rest (Step 4.88a), as a build's in memory
                rested, keyed = _rested(data, moved)
            except ValueError as exc:   # a refusal names the file it came from (D35, D992)
                raise ValueError(f"{file}: {exc}") from None
            (part / file).write_bytes(new)
            was = {c.name: c for c in clip_import.read_clips(old_body, body, path)}
            got = {c.name: c for c in clip_import.read_clips(new_body, body, part / file)}
            new_sha = hashlib.sha256(new).hexdigest()
            lines.append(f"  {file}: {len(data):,} B sha256 {sha[:12]} -> {len(new):,} B sha256 {new_sha[:12]}; "
                         + ("already on its own build's rests" if new is data else
                            f"{len(rested)} nodes re-rested, the places keyed on {len(keyed)} moved with them"
                            + (f" ({', '.join(keyed)})" if keyed else "")))
            for name in sorted(got):
                c = compare(was[name], got[name], placed, bone_names)
                apart = drift(old_info, was[name].clip, new_info, got[name].clip,
                              {bone_names.index(n) for n in c.differ}, turns=joints)
                failed |= apart > bound
                lines.append(f"    {name:16s} other bones' tracks {c.others[0]}/{c.others[1]} equal, re-rested "
                             f"bones' {c.placed[0]}/{c.placed[1]}"
                             + (f"; thinned apart: {', '.join(c.differ)}, posed within {apart:.1e}"
                                + (f", past {bound:.0e}: DIFFER" if apart > bound else "") if c.differ else ""))
            rows.update({n: {**r, "sha256": new_sha} for n, r in variant.clips.items()
                         if isinstance(r, dict) and r.get("generator") == "gltf" and r["file"] == file})
        if failed:
            shutil.rmtree(part)
            lines.append("a clip's other bones moved: nothing written")
            return lines, 1
        if out.exists():
            out.rmdir()
        part.rename(out)
    except BaseException:
        shutil.rmtree(part, ignore_errors=True)
        raise
    lines.append(f"wrote {', '.join(str(out / f) for f in sorted(shas))}")
    lines.append(f'recipe rows{"" if joints else " (with places dropped)"}: "clips": '
                 f'{json.dumps(rows, separators=(", ", ": "))}')
    return lines, 0


def main(argv: list[str] | None = None) -> int:
    from azurkit.tools.characters._player_variants import laid_over, resolve

    ap = argparse.ArgumentParser(prog="python -m devkit models clip-rest", description=__doc__.split("\n\n")[0])
    ap.add_argument("variant", help="a built-in variant (booblord) or one of --variant-file's")
    ap.add_argument("--out", required=True, metavar="DIR", help="a new or empty folder for the re-rested files")
    ap.add_argument("--variant-file", default=None, metavar="PATH", help="a JSON file of variant recipes")
    ap.add_argument("--recipe", default=None, metavar="FILE",
                    help="a JSON object of recipe fields laid over the variant's (null drops one)")
    ap.add_argument("--iso", help="the vanilla image (default: the one AzurKit finds)")
    args = ap.parse_args(argv)
    try:
        variant = resolve(args.variant, args.variant_file)
        if variant is None:
            raise ValueError(f"{args.variant!r} is no variant")
        if args.recipe:
            variant = laid_over(variant, json.loads(Path(args.recipe).read_text(encoding="utf-8")))
        iso = image.find(args.iso)
        out = image.output(args.out, iso)
        lines, code = run(variant, iso, out)
    except (OSError, ValueError) as exc:
        print(f"clip-rest: {exc}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return code
