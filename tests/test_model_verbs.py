"""devkit's model verbs, ``python -m devkit models model LEAF``
(``devkit/models/``, Step 4.15a1; Modkit's ``azurik-mod model``, its tests
ported leanly): ``dress`` dresses a variant with fields laid over its recipe
as a build dresses it (the swap's own ``tools.characters.dressed``, whose
move out of the plan G3's goldens pin) and writes what it dressed only once
the dress passed (D35), never inside the checkout (D36); ``inspect`` counts a
body and names each budget it passes; ``export`` writes a body as glTF from
the image or from a built ``characters.xbr``; ``jiggle`` and ``pose`` drive
a dressed variant's springs with X41's twin (Step 4.15a3), ``rest`` poses
its frozen mesh at other values; ``chains`` lists a body's hair and cloth
chains and the spring rows X41 builds of them (Step 4.15a2: ``check``,
``import``, ``clips`` and ``export --variant`` are pinned beside the engine
they run, in ``tests/test_model_authoring.py``). ``python -m devkit models
fx LEAF`` (Modkit's ``azurik-mod fx``) reads, plans and clones the fx
graphs. ``python -m devkit models weapon-fit`` (Modkit's
``scripts/weapon_fit.py``) picks each clip's arm turn and writes
``weapons.json``'s ``fits``; ``python -m devkit models clip-rest`` re-rests a
variant's clip files on the bones its own build places. Each reads the USA
image but weapon-fit's and clip-rest's tests."""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import math
import os
import re
import struct
from pathlib import Path

import pytest

from azurkit.core.xbr.append import NewResource, append_resources, rewrite_payloads
from azurkit.core.xbr.nodes import named_resources, parse_toc, runs
from azurkit.tools.characters import body_codec, model_inspect
from azurkit.tools.characters._player_variants import BUILTIN, UNGRADED, _mesh, _variant, recipe_sha
from azurkit.tools.characters.characters import mesh_groups, mesh_points
from azurkit.tools.characters.index_xbr import parse_index_xbr
from azurkit.tools.characters.textures import read_png
from devkit.models import dress as dressing
from devkit.models import fx, image, model

ROOT = Path(__file__).resolve().parent.parent
FEMALE_2 = "townspeople/female_2"


def _run(capsys, *argv: str) -> tuple[int, str, str]:
    """``python -m devkit models model ARGV``, in this process."""
    code = model.main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_model_dress_writes_a_variants_build_with_fields_laid_over_its_recipe(usa_iso, tmp_path, capsys):
    """``model dress`` (Modkit's Step X.65f): the probe variant (G3's
    ``probes.json`` recipe file, booblord v3's mesh and more) with
    ``--recipe``'s fields laid over it (her mesh without its subdivide and
    tail, no jiggle, arms or textures) is dressed as a build dresses it:
    ``--out`` holds the characters.xbr and index.xbr the dress wrote, their
    sizes and sha256 in ``--json`` with W24's plan as the dress made it (her
    3,427 vertices, 14 ops, 7 tucked, the 768 it moves the only LOD-0
    vertices that differ from vanilla's); no spring row of hers, her base's
    hair's three (``chains.json``: a variant with no jiggle takes its
    body's); the laid-over recipe's sha. A field no recipe takes fails by
    name and writes nothing (D35), and an ``--out`` inside the checkout or
    an image's folder, named in any letter case the disk takes for it, is
    refused (D36)."""
    cases = json.loads((ROOT / "tests" / "goldens" / "cases.json").read_text(encoding="utf-8"))["probes.json"]
    recipes = next(case["variants"] for case in cases.values() if "variants" in case)
    (variant_file := tmp_path / "variants.json").write_text(json.dumps(recipes), encoding="utf-8")
    mesh = recipes["probe"]["mesh"]
    fields = {"mesh": {**mesh, "ops": [op for op in mesh["ops"] if op["op"] not in ("subdivide", "tube")]},
              "jiggle": None, "arms": None, "textures": None}

    def dress(out: Path, laid: dict) -> tuple[int, str, str]:
        (recipe := tmp_path / f"{out.name}.json").write_text(json.dumps(laid), encoding="utf-8")
        return _run(capsys, "dress", "probe", "--variant-file", str(variant_file), "--recipe", str(recipe),
                    "--out", str(out), "--json", "--iso", str(usa_iso))

    code, said, _ = dress(out := tmp_path / "dressed", fields)
    assert code == 0
    doc, files = json.loads(said), {n: (out / n).read_bytes() for n in ("characters.xbr", "index.xbr")}
    assert doc["files"] == {n: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items()}
    own = {k: v for k, v in (recipes["probe"] | fields).items() if v is not None}
    assert (doc["body"], doc["spring_rows"], doc["recipe_sha"]) == (FEMALE_2, 3, recipe_sha(own))
    plan = doc["plan"]
    assert (plan["body"], plan["vertices"], plan["ops"], plan["tucked"]) == (FEMALE_2, 3427, 14, 7)
    vanilla = mesh_points(image.read(usa_iso, "gamedata/characters.xbr")[0], FEMALE_2)
    assert sum(a != b for a, b in zip(vanilla, mesh_points(files["characters.xbr"], FEMALE_2))) == \
        plan["positions"] == 768
    code, _, err = dress(tmp_path / "refused", {"nonsense": 1})
    assert code == 1 and "nonsense" in err and not (tmp_path / "refused").exists()
    code, _, err = dress(image.CHECKOUT / "dressed", {})
    assert code == 1 and "inside the checkout" in err and not (image.CHECKOUT / "dressed").exists()
    (folder := tmp_path / "Images").mkdir()
    (held := folder / "usa.iso").touch()
    other = tmp_path / "images"   # the same folder where the disk ignores letter case (macOS), another where not
    same = other.exists() and os.path.samefile(other, folder)
    with pytest.raises(ValueError, match="an image's folder") if same else contextlib.nullcontext():
        image.output(other / "dressed", held)


def _accessor(doc: dict, blob: bytes, i: int) -> list[tuple]:
    """A glTF accessor's rows."""
    acc = doc["accessors"][i]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    code = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[acc["componentType"]]
    at = doc["bufferViews"][acc["bufferView"]].get("byteOffset", 0) + acc.get("byteOffset", 0)
    flat = struct.unpack_from(f"<{acc['count'] * width}{code}", blob, at)
    return [flat[k:k + width] for k in range(0, len(flat), width)]


def test_model_export_takes_a_built_characters_xbr(usa_iso, tmp_path, capsys):
    """``model export --characters FILE`` (Modkit's Step X.65f): a built
    characters.xbr (vanilla's with one of barnacle's vertices moved, as a
    build's W24 moves them; ``model dress --out``'s) exports as that file
    holds it, not as the image's, its root naming the file's sha256 and not
    vanilla, through the export's checks; ``--out`` may not be that file."""
    built = bytearray(image.read(usa_iso, "gamedata/characters.xbr")[0])
    g = next(g for g in mesh_groups(bytes(built), "barnacle") if g.lod == 0)
    x = struct.unpack_from("<f", built, g.vertices)[0] + 0.25
    struct.pack_into("<f", built, g.vertices, x)
    (path := tmp_path / "characters.xbr").write_bytes(bytes(built))

    def export(out: Path, *argv: str) -> dict:
        assert _run(capsys, "export", "barnacle", "--out", str(out), "--iso", str(usa_iso), *argv)[0] == 0
        gltf = next(out.glob("*.gltf"))
        doc, blob = json.loads(gltf.read_text(encoding="utf-8")), gltf.with_suffix(".bin").read_bytes()
        a = next(p for p in doc["meshes"][0]["primitives"] if _accessor(doc, blob, p["attributes"]["_AZ_VID"])[0][0]
                 == g.index)
        first = _accessor(doc, blob, a["attributes"]["POSITION"])[0]
        return next(n["extras"]["azurik"] for n in doc["nodes"] if "azurik" in n.get("extras", {})) | {"first": first}

    got, vanilla = export(tmp_path / "built", "--characters", str(path)), export(tmp_path / "vanilla")
    assert (got["characters_sha256"], got["vanilla"]) == (hashlib.sha256(built).hexdigest()[:12], False)
    assert vanilla["vanilla"] is True and got["first"][0] == pytest.approx(x, abs=1e-6) != vanilla["first"][0]
    code, _, err = _run(capsys, "export", "barnacle", "--characters", str(path), "--out", str(path))
    assert code == 1 and "the same file as" in err


def test_model_inspect_counts_a_body_and_names_what_passes_its_budgets(usa_iso, tmp_path, capsys, monkeypatch):
    """``model inspect`` (Modkit's Step 2.154, D443): vanilla female_2 is 93
    bones, 6 groups, 3,427 vertices and 5,151 triangles, over 1 tall, with
    every budget met and no problem, and a payload's size is no budget; her
    own load runs are 13 runs, 0.367 MiB (the load runs
    of characters.xbr's 2,655 and fx.xbr's 2,091, every entry in one, Step
    2.158); a zero ``banm`` under her name of the warning line's size makes
    a warning, of the error line's an error, and so does a ``bake`` (what a
    player build adds) of the error line's size (at 40 MiB on a 64 MiB
    machine); for a 128 MiB machine, the default (D588), a body past the 64
    MiB line is named as one that plays right only at 128 MiB, and one run
    past the single-run line is its own error row. The verb exits 1 on the
    error, its line naming a1's edges in play and what a build adds, and at
    the 42 MiB every build writes by default (D528) only warns; a skin group
    holding three times its triangles in one strip (written raw, past the
    writer's regroup) reports its push buffer past vanilla's largest (a
    warning) and names it among the problems."""
    data, fx = image.read(usa_iso, "gamedata/characters.xbr", "gamedata/fx.xbr")
    MiB, at40 = model_inspect.MiB, model_inspect.BUDGET
    with image.swap():   # the default budget: the packs' (ports.get_pack)
        report = model_inspect.inspect(data, FEMALE_2)
        assert (report["bones"], len(report["groups"]), report["lods"][0]["vertices"],
                report["lods"][0]["triangles"]) == (93, 6, 3427, 5151)
        assert not report["problems"] and not any(b["over"] for b in report["budgets"]) and report["extent"]["height"] > 1
        assert not any("payload" in b["what"] for b in report["budgets"])
        assert report["own_runs"] == {"bytes": 385024, "runs": 13, "largest": 208896, "by_tag": {
            "bmsh": 208896, "banm": 94208, "surf": 40960, "body": 32768, "gshd": 4096, "sprv": 4096}}
        assert [(len(r.runs), len(r.orphans)) for r in map(runs, (data, fx))] == [(2655, 0), (2091, 0)]
        for size, level in ((model_inspect.OWN_WARNING, "warning"), (model_inspect.OWN_ERROR, "error")):
            big = append_resources(data, [NewResource(f"characters/{FEMALE_2}/big", "banm", bytes(size))])
            assert {b["what"]: b["level"] for b in model_inspect.inspect(big, FEMALE_2, budget=at40, ram=64)["budgets"]
                    if b["over"]} == {"own load runs bytes": level}
        assert [b["level"] for b in model_inspect.inspect(data, FEMALE_2, bake=model_inspect.OWN_ERROR, budget=at40,
                                                          ram=64)["budgets"] if b["over"]] == ["error"]
        past64 = [model_inspect.lines(model_inspect.inspect(data, FEMALE_2, bake=15 * MiB, ram=ram)) for ram in (64, 128)]
        assert [any("plays right only on a 128 MiB one" in line for line in said) for said in past64] == [False, True]
        monkeypatch.setattr(model_inspect, "RUN_ERROR_128", model_inspect.OWN_WARNING)   # its 12 MiB banm run past it
        ran = model_inspect.inspect(big, FEMALE_2, ram=128)
        assert {b["what"]: b["level"] for b in ran["budgets"] if b["over"]} == {model_inspect.RUN: "error"}
        assert any(line.startswith("  error: largest own load run bytes 12.00 MiB, past the 10.00 MiB one run may take "
                                   "on a 128 MiB machine") for line in model_inspect.lines(ran))
    (tmp_path / "characters.xbr").write_bytes(big)
    given = ("inspect", "town_female_2", "--ram", "64", "--characters", str(tmp_path / "characters.xbr"),
             "--iso", str(usa_iso))
    code, out, _ = _run(capsys, *given, "--memory-budget", "40")
    assert code == 1
    assert ("error: own load runs bytes 12.37 MiB, past the 12 MiB a body may take of the game's 40 MiB beside a "
            "level loaded from a save and its menus (14 MiB with qol_memory_budget at 42)") in out
    assert "play keeps the inventory screen whole with 12.67 MiB of a build's and loses pieces of it with 15.79" in out
    assert "no player build's clips baked in: a build adds up to 3.8 MiB" in out
    code, out, _ = _run(capsys, *given)
    assert code == 0 and "warning: own load runs bytes 12.37 MiB, past 12 MiB, within 2 MiB of the 14 MiB line" in out
    asset = body_codec.read_asset(data, FEMALE_2)
    skin = asset.lods[0].groups[1]
    skin.triangles = skin.triangles + [(b, c, a) for a, b, c in skin.triangles] + [(c, a, b) for a, b, c in skin.triangles]
    payload, lods = body_codec.encode_body(asset)
    mesh, relocated = body_codec.encode_bmsh(asset.lods[0])
    raw = rewrite_payloads(data, {asset.index: payload, asset.lods[0].bmsh: mesh},
                           relocated={asset.index: lods, asset.lods[0].bmsh: relocated})
    with image.swap():
        report = model_inspect.inspect(raw, FEMALE_2)
    assert {b["what"]: b["level"] for b in report["budgets"] if b["over"]} == {"LOD 0 group 1 push buffer bytes": "warning"}
    assert any("group 1" in p and "push buffer" in p for p in report["problems"])


def test_model_inspect_counts_a_recoloured_body_the_players_copy_serves_alone_as_its_build_does(usa_iso, tmp_path,
                                                                                                capsys, monkeypatch):
    """Step 4.88b (D1368): a recolour of town_child_1, whose body no level
    places a critter wearing, is served by the player's copy (``v/skin``)
    alone, so its build counts its own runs without what only the body's
    own entry reaches (AZ-761); ``model inspect`` on the built file counts
    the same and says what it left out and why (``--json``: ``left_out``).
    The vanilla file holds no copy, so nothing is left out there."""
    from azurkit.tools.characters._player_variants import load_variants

    body = "townspeople/child_1"
    variant = load_variants(json.dumps({"tinted": {"base": "town_child_1", "colours": [
        {"ops": [{"op": "hsv", "hue": 120}]}]}}), "test")["tinted"]
    with monkeypatch.context() as m:
        m.setattr(model_inspect, "lines_for", lambda budget, tier=64: (1 << 40, 0))   # the build prints its line
        dressed = dressing.dress(variant, usa_iso)
    built = bytes(dressed.game["characters.xbr"])
    line, = [s for s in dressed.log if s.startswith("  Player model budget: ")]
    (path := tmp_path / "characters.xbr").write_bytes(built)
    given = ("inspect", "town_child_1", "--characters", str(path), "--iso", str(usa_iso))
    code, said, _ = _run(capsys, *given, "--json")
    doc = json.loads(said)
    assert code == 0 and doc["own_runs"] == model_inspect.own_runs(built, body, body_entry=False)
    assert line.startswith(f"  Player model budget: its own load runs {doc['own_runs']['bytes'] / model_inspect.MiB:.2f} "
                           "MiB")
    assert doc["left_out"] == {"bytes": 229376, "copy": f"{body}/v/skin", "by_tag": {
        "bmsh": 167936, "body": 28672, "surf": 24576, "gshd": 4096, "sprv": 4096}}
    assert doc["left_out"]["bytes"] == model_inspect.own_runs(built, body)["bytes"] - doc["own_runs"]["bytes"]
    code, said, _ = _run(capsys, *given)
    assert code == 0 and ("own runs leave out 0.22 MiB (bmsh 0.16, body 0.03, surf 0.02, gshd 0.00) that only the "
                          f"body's own entry reaches: no level places a critter wearing {body}, so the game loads "
                          f"the player's copy ({body}/v/skin) without it, and a build counts its runs so") in said
    data, config = image.read(usa_iso, "gamedata/characters.xbr", "gamedata/config.xbr")
    with image.swap():
        assert "left_out" not in model_inspect.inspect(data, body, config_xbr=config, placed=frozenset)


def _probe() -> dict:
    """G3's probe variant's recipe (``probes.json``'s recipe file): booblord
    v3's mesh with a finer bust and a tail, her arms and her jiggle."""
    cases = json.loads((ROOT / "tests" / "goldens" / "cases.json").read_text(encoding="utf-8"))["probes.json"]
    return next(case["variants"] for case in cases.values() if "variants" in case)["probe"]


BACK_SASH = {"loincloth_back_1": {"freq": 4.2, "damping": 0.3}, "loincloth_back_3": {"freq": 2.3},
             "loincloth_back_4": {"freq": 1.7}}
"""v3's back sash's top link and lower two, over her shipped springs (Step
4.90j, AZ-875): v3 has no run of its own, so since Step 4.90f (D1377) her
run slot plays garret4's run baked onto her rig at its planted feet's cell
(x1.59 at 7 m/s since Step 4.90i, where her walk had played x1.22), and
her shipped links (2.6, 1.6 and 1.3 Hz at 0.35) left the back hem's run
42 % apart between 30 and 60 Hz, the top link's 17 %, and the hem's stop
3.9 mm past its idle's reach + 5 mm; stiffer so, no row is more than
7.1 % apart, the hem swings 41 mm after the stop and settles 3.8 mm
inside, and every target passes."""


def _v3(sash: bool = False) -> dict:
    """booblord v3, the recipe Modkit's model tests build on (her v4's 54
    mesh ops dress for minutes): her shipped recipe with the probe's mesh
    (less its finer bust and its tail), arms and jiggle, and none of her
    poses, textures, slots, victory_cancel, lods, places, weapon, idles or moves
    (their clips key v4's bones), nor her sounds' files (installed content's
    here); with ``sash`` her shipped ``jiggle.springs`` (her hair's and her
    sash's chains) but her ponytail's, which v3 lacks, her back sash's
    links :data:`BACK_SASH` names laid over them."""
    probe, recipe = _probe(), json.loads(BUILTIN.read_text(encoding="utf-8"))["booblord"]
    springs = recipe["jiggle"]["springs"]
    for key in ("poses", "textures", "slots", "victory_cancel", "lods", "places", "weapon", "idles", *UNGRADED):
        recipe.pop(key, None)
    moves = {k for k, clip in recipe["clips"].items() if clip.get("file") in ("moves.glb", "idles.glb")}
    recipe["clips"] = {k: clip for k, clip in recipe["clips"].items() if k not in moves}
    recipe["columns"] = {c: clip for c, clip in recipe["columns"].items() if clip not in moves}
    recipe["carry"] = [c for c in recipe["carry"] if c in recipe["columns"]]
    ops = [op for op in probe["mesh"]["ops"] if op["op"] not in ("subdivide", "tube")]
    recipe |= {"mesh": {**probe["mesh"], "ops": ops}, "arms": probe["arms"], "jiggle": probe["jiggle"]}
    if sash:
        recipe["jiggle"] = {**probe["jiggle"], "springs": [{**r, "spring": r["spring"] | BACK_SASH.get(r["role"], {})}
                                                          for r in springs if not r["bone"].startswith("ponytail")]}
    return recipe


def test_model_jiggle_previews_a_variants_springs_over_its_clips(usa_iso, tmp_path, monkeypatch, capsys):
    """``model jiggle`` (Modkit's Step 2.156, D443): booblord v3's preview
    (from a file, without her sounds) runs every physics scenario and every
    clip her slots play (her walk, garret4's run baked onto her rig at the
    rate her build's own config.xbr times it by, AZ-875, the ladder's climb
    loops in place and carried) for every spring row (her hair chain's and
    her sash's too), and every acceptance target passes at her defaults
    (idle, the run's bust, the stop's ring, the landing, the walk slots',
    30 against 60 Hz, a run from standing, her sash's walls and hems);
    ``--set bust.gain=0 --set bust.gravity=0`` leaves the bust still
    everywhere, rebuilding nothing else, and prints her springs as recipe
    JSON with that gain; beamlord, with no jiggle of its own, previews its
    body's 15 ``chains.json`` hair rows; a variant with no spring row (a
    keylord: its body lists no hair) exits 1 naming why."""
    from azurkit.tools.characters import jiggle_rt
    from azurkit.tools.characters.ports import XbrDocument

    real, kept = dressing.dress, {}   # one dress a variant: --set lays its springs over the dress's
    monkeypatch.setattr(dressing, "dress", lambda variant, iso, **k: kept.get(variant.name) or kept.setdefault(
        variant.name, real(variant, iso, **k)))
    mine = tmp_path / "v3lord.json"
    mine.write_text(json.dumps({"v3lord": _v3(sash=True), "plain": {"base": "keylord"}}), encoding="utf-8")

    def preview(*argv: str) -> tuple[int, dict | str]:
        code, out, err = _run(capsys, "jiggle", *argv, "--variant-file", str(mine), "--json", "--iso", str(usa_iso))
        return code, json.loads(out) if code == 0 else err

    code, doc = preview("v3lord")
    names = [r["name"] for r in doc["runs"]]
    sash = {f"loincloth_{side}_{k}" for side in ("front", "back") for k in range(1, 5)}
    assert code == 0 and set(jiggle_rt.SCENARIOS) <= set(names) and all(
        set(r["peak"]) == {"bust", "glutes", "hair1", "hair2", "hair3"} | sash and set(r["chain"]) == sash
        for r in doc["runs"])
    built = XbrDocument.from_bytes(bytes(kept["v3lord"].game["config.xbr"]))   # her build's own cells (W2's, W7's)
    cell = lambda table, prop: built.keyed_section(table).find_cell("garret4", prop).double_value  # noqa: E731
    run = cell("critters_critter_data", "runSpeed") / (cell("critters_engine", "scale")
                                                        * cell("critters_critter_data", "runAnimSpeed"))
    assert {"clip walk x5.41 (loop)", f"clip g4/run x{run:.3g} (loop)", "clip g4/climb_up x2 (loop)",
            "clip g4/climb_up x2 (loop, carried)"} <= set(names)
    assert len(names) > 60 and doc["targets"] == dict.fromkeys(("idle", "run", "stop", "landing", "walk", "rate",
                                                                "start", "chain"), True)
    _, still = preview("v3lord", "--clip", "none", "--set", "bust.gain=0", "--set", "bust.gravity=0")
    assert all(r["radius"]["bust"] == 0.0 and r["radius"]["glutes"] > 0.0 for r in still["runs"] if r["name"] != "idle")
    assert (still["springs"]["bust"]["gain"], still["springs"]["glutes"]["gain"]) == (0, 4.3)
    _, locks = preview("beamlord", "--clip", "none")   # no jiggle of its own: its body's chains.json rows
    assert all(set(r["peak"]) == {f"hair{i}" for i in range(1, 16)} for r in locks["runs"])
    code, err = preview("plain")
    assert code == 1 and model.NO_SPRING in err


def test_model_pose_writes_every_bones_world_with_x41s_springs_over_the_engines_pose(usa_iso, tmp_path, monkeypatch,
                                                                                      capsys):
    """``model pose`` (Modkit's Step X.65f): booblord v3's walk (a loop),
    g4/jump (a one-shot) and g4/climb_up (a climb loop, carried as the game
    draws it: its root's travel off every bone), played as ``model jiggle``
    plays them, every bone's world each tick in an .npz: a bone no spring
    row moves is the engine model's (the export's skinning) exactly, or
    carried; each row's centre not chained to another row moves off it by
    exactly the offset the twin shows, so its peak is ``jiggle``'s radius
    for that clip; at strength 0 every bone is the engine's within float32;
    a variant with no spring row exits 1 naming why and writes nothing."""
    import numpy as np

    from azurkit.tools.characters import gltf, jiggle_rt

    dressed = dressing.dress(_variant("booblord", _v3(), "built-in"), usa_iso)
    monkeypatch.setattr(dressing, "dress", lambda variant, iso, **k: dressed if variant.name == "booblord"
                        else dataclasses.replace(dressed, springs={}))   # one dress for the whole test
    springs, clips = dressed.springs, ["walk", "g4/jump", "g4/climb_up"]

    def posed(name: str, *argv: str):
        out = tmp_path / f"{name}{len(argv)}.npz"
        code, _, err = _run(capsys, "pose", name, "--clips", ",".join(clips), "--out", str(out), "--iso", str(usa_iso),
                            *argv)
        return np.load(out) if code == 0 else (code, err)

    got, still = posed("booblord"), posed("booblord", "--strength", "0")
    info, rows = gltf._read(springs["characters"], springs["body"]), springs["rows"]
    assert list(got["clips"]) == clips and list(got["bones"]) == [b.name for b in info.bones]
    assert [k for k, s in enumerate(got["sprung"]) if s] == [r.bone for r in rows]
    assert list(got["carried"]) == [False, False, True]
    root = list(got["parents"]).index(-1)
    for i, clip in enumerate(clips):
        run = [r for r in jiggle_rt.simulate(springs, clips=clip, scenarios=())
               if r.name.startswith(f"clip {clip} ")][-1]
        assert run.name.endswith("(loop, carried)") == got["carried"][i]
        worlds, source = got[f"worlds{i}"], dict(info.clips)[clip]
        engine = np.array([gltf._engine(info, source, float(t)) for t in got[f"time{i}"]])
        if got["carried"][i]:   # the engine root's travel off every bone
            engine[:, :, :3, 3] -= (engine[:, root, :3, 3] - gltf._engine(info, source, 0.0)[root][:3, 3])[:, None]
        free = np.abs(worlds[:, ~got["sprung"]] - engine[:, ~got["sprung"]]).max()
        assert free < 1e-6 if got["carried"][i] else free == 0.0
        assert np.abs(still[f"worlds{i}"] - engine).max() < 1e-6
        after = got[f"now{i}"] >= (1.0 if got["loops"][i] else 0.0)
        for r in (r for r in rows if r.chain < 0):
            centre = got["inverse_binds"][r.bone] @ [*r.centre, 1.0]
            moved = np.linalg.norm(((worlds[:, r.bone] - engine[:, r.bone]) @ centre)[:, :3], axis=1)
            assert moved[after].max() * springs["drawn"] * 1000.0 == pytest.approx(run.radius[r.role], abs=1e-3)
        assert max(run.radius.values()) > 3.0   # the springs swing
    code, err = posed("beamlord")
    assert code == 1 and model.NO_SPRING in err and not (tmp_path / "beamlord0.npz").exists()


def test_model_rest_poses_other_values_on_the_frozen_mesh_where_their_plans_put_them(usa_iso, tmp_path, capsys):
    """Modkit's Step MK.3a (D598, a shape slider's ends):
    ``mesh_edit.prepare`` keeps a spec's mesh (booblord v3's with the
    probe's subdivision over her bust, so the topology is new) and
    ``mesh_edit.positions`` runs the plan's own position steps on it: her
    values give her plan's final positions exactly, and her glutes' push 20 %
    higher (the split far from it, so her plan subdivides alike) that
    recipe's plan's; a changed number the preparation laid is refused by
    name. ``model rest`` writes each ``--values`` item's as float32
    <i>.npy, its plan's final positions, and an item with other ops writes
    nothing."""
    import numpy as np

    from azurkit.tools.characters import mesh_edit

    vanilla, probe = image.read(usa_iso, "gamedata/characters.xbr")[0], _probe()
    mesh = {**probe["mesh"], "ops": [op for op in probe["mesh"]["ops"] if op["op"] != "tube"]}
    higher = json.loads(json.dumps(mesh))
    next(op for op in higher["ops"] if op.get("name") == "glutes")["height"] *= 1.2
    base, up = (_mesh("m", m, True) for m in (mesh, higher))
    prepared = mesh_edit.prepare(vanilla, FEMALE_2, base)
    planned, raised = (mesh_edit.plan(vanilla, FEMALE_2, s) for s in (base, up))
    assert planned.added > 0 and mesh_edit.positions(prepared) == planned.final
    assert raised.added == planned.added and raised.final != planned.final
    assert mesh_edit.positions(prepared, up) == raised.final
    with pytest.raises(ValueError, match=r"mesh.ops\[0\] \(bust fine\): a number its preparation laid changed"):
        mesh_edit.positions(prepared, dataclasses.replace(up, ops=(dataclasses.replace(up.ops[0], edge=0.03),
                                                                   *up.ops[1:])))
    (mine := tmp_path / "v3lord.json").write_text(json.dumps({"v3lord": {"base": probe["base"], "mesh": mesh}}),
                                                  encoding="utf-8")

    def rest(out: Path, *items: dict) -> tuple[int, str]:
        (tmp_path / "values.json").write_text(json.dumps([{"mesh": m} for m in items]), encoding="utf-8")
        code, said, err = _run(capsys, "rest", "v3lord", "--variant-file", str(mine), "--values",
                               str(tmp_path / "values.json"), "--out", str(out), "--iso", str(usa_iso))
        return code, said + err

    code, said = rest(tmp_path / "out", mesh, higher)
    assert code == 0 and "values[1]: its rest pose in" in said
    for i, p in enumerate((planned, raised)):
        poses = np.load(tmp_path / "out" / f"{i}.npy")
        assert poses.dtype == np.float32 and np.array_equal(poses, np.array(p.final, np.float32))
    code, said = rest(tmp_path / "refused", {**mesh, "ops": mesh["ops"][1:]})
    assert code == 1 and "model rest: mesh.ops: not the prepared spec's ops" in said
    assert not (tmp_path / "refused").exists()


FX_KEY = "characters/balthazar_airship/fx/fx_default"
"""The airship boss's (beamlord's base's) fx graph, TOC 115."""


def test_model_chains_lists_her_sash_and_hair_with_rows_x41_builds(usa_iso, capsys):
    """``model chains`` (Modkit's Step 2.169a, D536): town_female_2 (a
    species: the body it wears) lists her hair_1..3 under her head and her
    loincloth's two panels (booblord's tabard and tails), 4 links each to
    their end node, each link's length to its child and the vertices it
    weighs as the cloth design measured them, every clip keying each
    chain's first link; her 11 rows are rows a recipe takes, and X41 builds
    them each chained to the row above it, a level panel's travel none
    along it (no stretch) and her slanted hair's a few mm, each cloth link
    walled 5 mm off the clip's pose along its bind -up, the hair not.
    hair_3 (an end whose vertices all lie behind its origin) swings about
    booblord's tuned centre, 0.8 of hair_2 past it (D505).
    balthazar_airship's hair_base_joint, a hub of 5 locks, is listed with
    no row; a name that is no body is refused."""
    from azurkit.tools.characters import jiggle, jiggle_rt, model_chains
    from azurkit.tools.characters._player_variants import builtins
    from azurkit.tools.characters.characters import bone_records, inverse_binds

    code, said, _ = _run(capsys, "chains", "town_female_2", "--json", "--iso", str(usa_iso))
    doc = json.loads(said)
    assert (code, doc["species"], doc["body"], doc["clips"], doc["rows"]) == (0, "town_female_2", FEMALE_2, 5, 11)
    chains = {c["root"]: c for c in doc["chains"]}
    assert {r: ([li["bone"] for li in c["links"]], c["tip"], [li["vertices"] for li in c["links"]], c["keyed"])
            for r, c in chains.items()} == {
        "hair_1": (["hair_1", "hair_2", "hair_3"], None, [107, 48, 12], 5),
        "loincloth_front_1": ([f"loincloth_front_{i}" for i in range(1, 5)], "loincloth_front_5", [24, 48, 48, 72], 5),
        "loincloth_back_1": ([f"loincloth_back_{i}" for i in range(1, 5)], "loincloth_back_5", [36, 36, 48, 72], 5)}
    assert [li["length"] for li in chains["loincloth_front_1"]["links"]] == pytest.approx(
        [0.147, 0.183, 0.185, 0.381], abs=1e-3)
    assert [li["stretch"] for li in chains["hair_1"]["links"]] == pytest.approx([0.0031, 0.0071, 0.0057], abs=2e-4)
    data = image.read(usa_iso, "gamedata/characters.xbr")[0]
    records, binds = bone_records(data, FEMALE_2), inverse_binds(data, FEMALE_2)
    parents = [r.parent for r in records]
    bones = [jiggle.Bone(r["role"], r["bone"], r["parent"], (), (), (), 0.0, 0.0, 0.0, 0.0, 0.0,
                         spring=jiggle_rt.parse_spring(r["role"], r["spring"]))
             for c in doc["chains"] for r in c["rows"]]
    built = jiggle_rt.rows(jiggle_rt.spring_places([r.name for r in records], parents, binds, bones),
                           {b.role: b.spring for b in bones}, binds, parents=parents)
    assert [r.chain for r in built] == [-1, 0, 1, -1, 3, 4, 5, -1, 7, 8, 9]
    assert all(r.spring.travel[1] == 0.0 < r.spring.travel[0] for r in built[3:7])
    assert [r.spring.wall for r in built] == [None] * 3 + [(0.0, 0.0, -1.0, 0.005)] * 8
    tuned = next(b for b in builtins()["booblord"].jiggle.springs if b.bone == "hair_3").spring.centre
    assert built[2].centre == pytest.approx(tuned, abs=1e-4)
    balthazar = {c["root"]: c for c in model_chains.chains(data, "balthazar_airship")["chains"]}
    assert (balthazar["hair_base_joint"]["hub"], balthazar["hair_base_joint"]["rows"]) == (5, [])
    assert sum(len(c["rows"]) for c in balthazar.values()) == 23
    code, _, err = _run(capsys, "chains", "nobody_at_all", "--iso", str(usa_iso))
    assert code == 1 and err.startswith("model chains: ")


def test_model_chains_finds_hair_by_its_common_names_or_as_given_and_refuses_a_kind_that_is_none(usa_iso, tmp_path,
                                                                                                 capsys):
    """Step 4.88b (D1368): town_child_1's hair chain (hair_1-3 and its tip)
    renamed: pigtail, twintail, tress, lock and strand name hair (in any
    letter case, a plural too), a lookalike (block, stress) no chain; a
    chain whose names match none is one of the kind ``--chain BONE=KIND``
    gives from its first bone (any letter case), every bone under it in it;
    a kind that is none, a bone the body lacks and a spec with no kind are
    refused by name."""
    from azurkit.tools.characters import model_chains

    body = "townspeople/child_1"
    data = image.read(usa_iso, "gamedata/characters.xbr")[0]

    def renamed(word: str) -> bytes:
        asset = body_codec.read_asset(data, body)
        asset.bones = [dataclasses.replace(b, name=b.name.replace("hair", word)) for b in asset.bones]
        payload, lods = body_codec.encode_body(asset)
        return rewrite_payloads(data, {asset.index: payload}, relocated={asset.index: lods})

    for word, kind in (("pigtail", "hair"), ("twintail", "hair"), ("Tress", "hair"), ("Locks", "hair"),
                       ("strand", "hair"), ("block", None), ("stress", None)):
        assert [(c["kind"], [li["bone"] for li in c["links"]]) for c in model_chains.chains(renamed(word), body)[
            "chains"]] == ([(kind, [f"{word}_1", f"{word}_2", f"{word}_3", f"{word}_tip"])] if kind else []), word
    (path := tmp_path / "characters.xbr").write_bytes(renamed("wisp"))
    given = ("chains", "town_child_1", "--characters", str(path), "--iso", str(usa_iso))
    code, said, _ = _run(capsys, *given)
    assert code == 0 and "no hair or cloth chain by its bones' names (--chain BONE=KIND gives one its first bone " \
        "and kind)" in said
    for chain, want in (("WISP_1=hair", [("hair", "wisp_1", 4)]), ("wisp_2=cloth", [("cloth", "wisp_2", 3)]),
                        ("wisp_1=tail", "wisp_1=tail: no chain kind 'tail' (the kinds: hair, cloth)"),
                        ("nobone=hair", f"nobone=hair: {body} has no bone 'nobone'"),
                        ("wisp_1", "--chain 'wisp_1': give a chain's first bone and its kind, BONE=KIND")):
        code, said, err = _run(capsys, *given, "--chain", chain, "--json")
        if isinstance(want, str):
            assert (code, err.strip()) == (1, f"model chains: {want}"), chain
        else:
            assert (code, [(c["kind"], c["root"], len(c["links"])) for c in json.loads(said)["chains"]]) == (0, want)


def _fx(capsys, *argv: str) -> tuple[int, str]:
    """``python -m devkit models fx ARGV``, in this process: (exit code, stdout and stderr)."""
    code = fx.main(list(argv))
    out = capsys.readouterr()
    return code, out.out + out.err


def test_fx_verbs_read_plan_and_clone_graphs_printing_names_numbers_and_hashes_only(usa_iso, tmp_path, capsys):
    """``fx`` (Modkit's Step 2.157, D443, D446): ``list``, ``show``,
    ``closure``, ``texture``, ``templates``, ``plan`` and ``clone`` each exit
    0 on the boss's graph and the electric shield, printing names, decoded
    numbers, sizes and sha256[:12] (no hex run past 12 digits); ``plan`` of
    a user recipe names the clone, its graft and its new texture, of the air
    elemental's overlay its stand's clone (Step 2.155b) and its funnel mesh
    (Step 2.155e), of a recipe's ``effects`` row its template, values and
    the projectile W30 makes (Step 2.167b), and of a shield's or beam's its
    own graph on X38's bound key (Step 2.167c); ``clone --as`` writes
    characters.xbr and index.xbr whose new key resolves through both while
    every vanilla payload stays; ``clone`` refuses an --out in the image's
    folder (D36), writing nothing; and ``closure`` with neither a key nor
    --toc is refused in one line."""
    shield = "fx/magic/fx_shield_electric1"
    edits = {"fx": [{"record": 35, "name": "pRendererB2", "type": "pRendererB", "set": {"alpha1": 0.45},
                     "texture": {"recolor": {"ramp": [[0, 0, 0], [0.1, 0.2, 0.6], [0.9, 0.95, 1.0]]}}}],
             "fx_grafts": [{"template": "electric_shield", "parent": 5}]}
    (tmp_path / "edits.json").write_text(json.dumps(edits), encoding="utf-8")
    (tmp_path / "recipes.json").write_text(json.dumps({"stormlord": {"base": "balthazar", **edits}}), encoding="utf-8")
    cases = json.loads((ROOT / "tests" / "goldens" / "cases.json").read_text(encoding="utf-8"))["pipelines.json"]
    fixture = "tests/fixtures/effects.json"   # G3's firelord case's recipe file (Steps 2.167b, 2.167c)
    effects = next(case["files"][fixture] for case in cases.values() if fixture in case.get("files", {}))
    (tmp_path / "effects.json").write_text(json.dumps(effects), encoding="utf-8")
    png = tmp_path / "bolt.png"
    runs = {
        "list": (["list", "--match", "balthazar_airship/fx/fx_def"],
                 [f"TOC   115  {FX_KEY}  64 records, 11340 B", "1 graphs"]),
        "show": (["show", FX_KEY, "--record", "35"],
                 ["[35] pRendererB2 (pRendererB)", "blendMode 5", "+0x18: surf 111 (11136 B), DXT1 128x128"]),
        "show shield": (["show", shield, "--record", "5"],
                        ["[5] StaticField_s (shader)", "texture1FrameRate 5", "+0x18: gshd 1602 (1152 B), row 0"]),
        "closure": (["closure", FX_KEY], ["16 entries, 93160 B (characters.xbr)"]),
        "texture": (["texture", FX_KEY, "--record", "35", "--png", str(png)],
                    ["[35] pRendererB2: surf 111 (DXT1 128x128)"]),
        "show system": (["show", FX_KEY, "--record", "37"],
                        ["renderer: [35] pRendererB2", "component: [24] pBurstEmitterShape1, [39] pSinkShape2"]),
        "templates": (["templates"], ["electric_shield: fx.xbr fx/magic/fx_shield_electric1",
                                      "[12] StaticFieldBaseShape (platform)", "fireball (projectile, throw, at the hand)",
                                      "laser (beam, bound, at the hand): Laser"]),
        "plan": (["plan", "--player-character", "stormlord", "--player-variant-file", str(tmp_path / "recipes.json")],
                 ["-> characters/balthazar_airship/v/fx/fx_default (X40: the player alone)", "68 records (64 its own)",
                  "graft electric_shield (fx.xbr fx/magic/fx_shield_electric1): [64] <- [4]", "[67] <- [12]",
                  "new surf    11136 B  from fx[0].texture (from surf 111)"]),
        "plan effects": (["plan", "--player-character", "firelord", "--player-variant-file",
                          str(tmp_path / "effects.json")],
                         ["effects row fireball@", "(projectile, throw, at the hand) on basic3, finish",
                          "speed 18, arc 0.2, size 0.12, radius 0.4, life 2; colour (1.0, 0.45, 0.1)",
                          "W30: debug wearing a copy of bosses/boulder at x0.127, 1 texture(s) recoloured",
                          "blaze_blast grafted (17 records)",
                          "its break a copy of characters/bosses/fire_guardian/fx/fx_small_explosion; its hits the player's "
                          "(X42), with X32's small flash (D700)",
                          "6 named entries (characters/debug, "]),
        "plan bound": (["plan", "--player-character", "shieldlord", "--player-variant-file",
                        str(tmp_path / "effects.json")],
                       ["effects row bubble@", "(shield, bound, at the centre) on basic1",
                        "X38's bound key characters/keylord/v/fx/fx_bubble_0: 6 records (holder, holder, "
                        "electric_shield grafted on characters/key_battery/fx/fx_default), under its effectOrigin "
                        "root (the wearer's model), its holder bound to m_root",
                        "(beam, bound, at the hand) on basic2", "range auto (the build's reach)",
                        "its holder where the build places it; shown at 1 attribute(s), fading over 0.3 s"]),
        "plan stand": (["plan", "--player-character", "air_elemental"],
                       ["characters/balthazar_spider/fx/fx_default -> characters/air_elemental/v/fx/fx_stand "
                        "(X38's stand key: the player alone)", "new rdms    24140 B  from fx[21].mesh (air_funnel.glb)",
                        "19 entries appended, 319228 B"]),
        "clone": (["clone", FX_KEY, "--as", "characters/balthazar_airship/fx/fx_storm", "--edits",
                   str(tmp_path / "edits.json"), "--out", str(tmp_path / "out")],
                  ["-> characters/balthazar_airship/fx/fx_storm (characters.xbr)", "68 records"]),
    }
    iso = ["--iso", str(usa_iso)]
    for name, (argv, wanted) in runs.items():
        code, out = _fx(capsys, *argv, *(iso if argv[0] != "templates" else ()))
        assert code == 0, (name, out)
        assert [w for w in wanted if w not in out] == [], (name, out)
        assert not re.search(r"[0-9a-fA-F]{13,}", out), name
    assert read_png(png.read_bytes()).shape == (128, 128, 4)
    vanilla = image.read(usa_iso, "gamedata/characters.xbr")[0]
    built = (tmp_path / "out" / "gamedata" / "characters.xbr").read_bytes()
    old, new = parse_toc(vanilla), parse_toc(built)
    shift = new[0].file_offset - old[0].file_offset
    assert all(built[e.file_offset + shift:][:e.size] == vanilla[e.file_offset:][:e.size] for e in old)
    key = "characters/balthazar_airship/fx/fx_storm"
    assert [new[i].tag for i, n in named_resources(built).items() if n == key] == ["node"]
    assert [(r.archive, r.fourcc) for r in parse_index_xbr(
        (tmp_path / "out" / "gamedata" / "index" / "index.xbr").read_bytes()).records if r.key == key] == [
        ("characters.xbr", "node")]
    refused = usa_iso.parent / "fx-clone-refused"
    code, out = _fx(capsys, "clone", FX_KEY, "--as", key, "--out", str(refused), *iso)
    assert (code, refused.exists()) == (1, False) and out.startswith("fx clone: --out ") and "an image's folder" in out
    assert _fx(capsys, "closure", *iso) == (1, "fx closure: a KEY or --toc N\n")



def test_weapon_fit_turns_each_clip_to_its_fewest_excess_ticks_above_the_floor_and_writes_only_fitted_rows(tmp_path):
    """``python -m devkit models weapon-fit`` (Modkit's ``scripts/weapon_fit.py``,
    W35's rows): each clip takes the turn with the fewest ticks a prop lies in
    the chest past garret4's own in that clip, the worse prop's, among the
    turns that keep every prop above his floor (min(his lowest, 0) - 1 cm;
    every turn when none does), ties to the smaller turn, and no row when
    unturned is best. ``--write`` puts a fitted row into ``fits``, one line
    each in name order (a variant's with its sha), drops a target's row when
    no clip turns, leaves a target it couldn't dress as it was and writes
    nothing that wouldn't load. Its measure dresses a body for minutes, so it
    was run by hand instead: on townspeople/male_6 it gives the shipped row."""
    from azurkit.tools.characters import _player_weapons as pw
    from devkit.__main__ import main as devkit
    from devkit.models import weapon_fit

    staff = {"a": {(0, 0): (9, 0.0), (10, 0): (3, 0.0), (0, 15): (1, 0.0), (20, 0): (0, -0.5)},
             "b": {(0, 0): (0, 0.0), (10, 0): (0, 0.0)},
             "c": {(0, 0): (5, -1.0), (0, 15): (1, -1.0)}}
    hoe = {"a": {(0, 0): (9, 0.0), (10, 0): (6, 0.0), (0, 15): (6, 0.0), (20, 0): (0, 0.0)},
           "b": {(0, 0): (3, 0.0), (10, 0): (3, 0.0)},
           "c": {(0, 0): (5, -1.0), (0, 15): (2, -1.0)}}
    his = {"axion_staff": {"a": (1, 0.0), "b": (3, 0.0), "c": (0, 0.0)},
           "farmers_hoe": {"a": (2, -0.05), "b": (0, 0.0), "c": (0, 0.0)}}
    clips, lines = weapon_fit.choose("t", {"farmers_hoe": hoe, "axion_staff": staff}, his)
    assert clips == {"a": [10, 0], "c": [0, 15]}
    assert lines[0] == ("  t a: excess 8 unturned, 4 at out 10 fwd 0; garret4's own axion_staff 1 (floor -0.010), "
                        "farmers_hoe 2 (floor -0.060)")
    assert lines[2].count("(under the floor)") == 2 and lines[3] == (
        "  t: excess ticks 16 unturned, 9 fitted; 2 clips turned")

    path = tmp_path / "weapons.json"
    path.write_bytes(pw.WEAPONS_FILE.read_bytes())
    before = json.loads(path.read_text(encoding="utf-8"))["fits"]
    weapon_fit.write([{"body": "townspeople/male_6", "sha": None, "clips": {"attack_9": [10, 15]}},
                      {"body": "booblord", "sha": "0123456789ab", "clips": clips},
                      {"body": "keylord", "sha": None, "clips": {}},
                      {"body": "balthazar_airship", "sha": None, "clips": {}, "error": True}], path)
    text = path.read_text(encoding="utf-8")
    fits = json.loads(text)["fits"]
    assert fits == {**{k: v for k, v in before.items() if k != "keylord"},
                    "townspeople/male_6": {"clips": {"attack_9": [10, 15]}},
                    "booblord": {"sha": "0123456789ab", "clips": clips}}
    assert [line.split('"')[1] for line in text.split('"fits": {\n')[1].splitlines()[:-2]] == sorted(fits)
    pw.load_weapons(text)
    with pytest.raises(ValueError, match=r"fits\.Bad"):
        weapon_fit.write([{"body": "Bad", "sha": None, "clips": clips}], path)
    assert path.read_text(encoding="utf-8") == text
    with pytest.raises(SystemExit) as usage:
        devkit(["models", "weapon-fit"])
    assert usage.value.code == 2


def test_garret4_reference_holds_the_hoe_on_his_staff_carriers_and_gives_each_clip_its_deep_ticks(usa_iso):
    """weapon-fit's reference (Step 4.15a7): garret4 holding a prop he doesn't own (the farmer's hoe, a loose
    prop) holds it as his build does, on his staff's carriers with his staff cut, where Modkit's script copied it
    without them and stopped at "garret4 has no bone 'wpn_tip'"; each clip asked for gives its deep ticks and
    the prop's lowest z, in the order asked, the hoe's its own and not his staff's (whose attack_3 reaches into
    his chest)."""
    from devkit.models import weapon_fit

    data = image.read(usa_iso, "gamedata/characters.xbr")[0]
    clips = ["attack_3", "attack_9", "smash_attack_3"]
    hoe, staff = (weapon_fit.garret4_reference(data, w, clips) for w in ("farmers_hoe", "axion_staff"))
    assert [list(hoe), list(staff)] == [clips, clips]
    assert all(type(ticks) is int and ticks >= 0 and math.isfinite(low) for ticks, low in [*hoe.values(),
                                                                                           *staff.values()])
    assert staff["attack_3"][0] > 0 and hoe != staff


def test_clip_rest_moves_each_moved_bones_rest_and_its_keyed_places_by_as_much_and_nothing_else(monkeypatch):
    """``python -m devkit models clip-rest`` (the booblord pass's E3; Step
    4.88a, D1364: the engine's ``clip_refit.rerest``, every moved node):
    ``rerest`` puts each named node at its new rest and moves its
    translation keys by as much (a CUBICSPLINE's values, its tangents kept;
    each LINEAR key) with their accessor's bounds, a jiggle bone's and a
    bone's that isn't one alike, and a node ``heights`` names (the root)
    has its height keys scaled about its rest (its tangents' heights too);
    every other accessor's bytes (rotations, the times) stay as they were; a
    rest that would turn, a keys accessor two nodes share and a file that
    isn't a .glb are refused by name. ``dresses`` compares a recipe with
    ``mesh.joints`` without them and with them (its ops kept), and refuses
    one with neither a jiggle nor joints. ``compare`` names the other bones
    whose tracks differ, and ``drift`` how far apart only the bones it is
    given pose (with ``turns``, their world rotations only: joints move
    their places by design), against the verb's bound (twice the thinning's
    tolerance). Its dress runs W24, W29 and W30 twice (about 75 s for
    booblord), so the verb was run by hand: on booblord's clips for the
    pass's pick, every other bone's tracks equal in 12 of 13, sit_cross's
    head and neck thinned apart and posed within 2.6e-4; its run on moved
    joints beside a jiggle is ``test_model_authoring``'s."""
    from types import SimpleNamespace

    from azurkit.tools.characters import clip_refit
    from azurkit.tools.characters.retarget import Track
    from devkit.__main__ import main as devkit
    from devkit.models import clip_rest

    arrays = [[0.0, 0.5],                                                                # 0: the times
              [0.1, 0.0, 0.0, 0.1, 0.2, 0.3, 0.2, 0.0, 0.0] * 2,                     # 1: breast's CUBICSPLINE places
              [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0] * 2,      # 2: breast's turns
              [0.0, 0.0, 0.0, 1.0] * 2,                                              # 3: spine's turns
              [0.0, 0.4, 0.0, 0.0, 0.5, 0.0],                                        # 4: squish's LINEAR places
              [0.0, 0.0, 0.2, 0.0, 0.0, 1.0, 0.0, 0.0, 0.3,                          # 5: spine's CUBICSPLINE places
               0.0, 0.0, -0.1, 0.01, 0.0, 1.05, 0.0, 0.0, 0.4]]
    blob, views, accessors = b"", [], []
    for i, a in enumerate(arrays):
        width = (1, 3, 4, 4, 3, 3)[i]
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": 4 * len(a)})
        accessors.append({"bufferView": i, "componentType": 5126, "count": len(a) // width,
                          "type": ("SCALAR", "VEC3", "VEC4", "VEC4", "VEC3", "VEC3")[i]})
        blob += struct.pack(f"<{len(a)}f", *a)
    accessors[4] |= {"min": [0.0, 0.4, 0.0], "max": [0.0, 0.5, 0.0]}
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
           "nodes": [{"name": "spine", "translation": [0.0, 0.0, 1.0], "children": [1, 2]},
                     {"name": "breast", "translation": [0.1, 0.2, 0.3], "rotation": [0.0, 0.0, 0.0, 1.0],
                      "scale": [1.0, 1.0, 1.0]},
                     {"name": "squish", "translation": [0.0, 0.4, 0.0]}],
           "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accessors,
           "animations": [{"name": "a", "samplers": [{"input": 0, "output": o, "interpolation": how}
                                                     for o, how in ((1, "CUBICSPLINE"), (2, "CUBICSPLINE"),
                                                                    (3, "LINEAR"), (4, "LINEAR"), (5, "CUBICSPLINE"))],
                           "channels": [{"sampler": s, "target": {"node": n, "path": p}}
                                        for s, n, p in ((0, 1, "translation"), (1, 1, "rotation"),
                                                        (2, 0, "rotation"), (3, 2, "translation"),
                                                        (4, 0, "translation"))]}]}
    data = clip_refit.write_glb(doc, blob)
    still = ((0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0))
    rests = {"breast": ((0.15, 0.2, 0.25), *still), "squish": ((0.0, 0.41, 0.0), *still),
             "spine": ((0.0, 0.0, 0.9), *still), "no_such_node": ((0,) * 3,) * 3}
    new, moves, keyed = clip_refit.rerest(data, rests, heights={"spine": 0.9})
    got, chunk = clip_refit.read_glb(new)

    def values(i):
        v = got["bufferViews"][i]
        return list(struct.unpack_from(f"<{v['byteLength'] // 4}f", chunk, v["byteOffset"]))

    f32 = clip_rest._f32
    assert keyed == ("breast", "spine", "squish") and set(moves) == {"breast", "spine", "squish"}
    assert [got["nodes"][k]["translation"] for k in range(3)] == [f32(t) for t in ((0, 0, 0.9), (0.15, 0.2, 0.25),
                                                                                    (0.0, 0.41, 0.0))]
    move = [b - a for a, b in zip(f32((0.1, 0.2, 0.3)), f32((0.15, 0.2, 0.25)))]
    places = f32(arrays[1])
    for key in (1, 4):   # a CUBICSPLINE's value (the middle of in, value, out), its tangents as they were
        places[3 * key:3 * key + 3] = f32(x + d for x, d in zip(places[3 * key:3 * key + 3], move))
    assert values(1) == places
    assert values(4) == f32([0.0, 0.4 + (f32([0.41])[0] - f32([0.4])[0]), 0.0, 0.0, 0.5 + (f32([0.41])[0] - f32(
        [0.4])[0]), 0.0]) and got["accessors"][4]["min"][1] == values(4)[1]
    low, was = f32([0.9])[0], f32(arrays[5])   # the root's height about its rest x 0.9, its tangents' heights x 0.9
    assert values(5) == f32([0, 0, was[2] * 0.9, 0, 0, low + 0.9 * (was[5] - 1.0), 0, 0, was[8] * 0.9,
                             0, 0, was[11] * 0.9, was[12], 0, low + 0.9 * (was[14] - 1.0), 0, 0, was[17] * 0.9])
    assert [values(i) for i in (0, 2, 3)] == [f32(arrays[i]) for i in (0, 2, 3)]

    turned = {"breast": ((0.1, 0.2, 0.3), (0.0, 0.0, 0.38268343, 0.9238795), (1.0, 1.0, 1.0))}
    with pytest.raises(ValueError, match="node breast: its rest would turn"):
        clip_refit.rerest(data, turned)
    doc["animations"][0]["samplers"][3]["output"] = 1
    with pytest.raises(ValueError, match="accessor 1 is another channel's too"):
        clip_refit.rerest(clip_refit.write_glb(doc, blob), rests)
    with pytest.raises(ValueError, match="not a .glb"):
        clip_refit.rerest(json.dumps(doc).encode(), rests)

    scale = {"op": "scale", "bone": "spine_2", "radius": [0.1, 0.1, 0.1], "factors": [1.1, 1.1, 1.1]}
    for mesh in ({"joints": {"spine_2": [0, 0.1, 1]}}, {"joints": {"spine_2": [0, 0.1, 1]}, "ops": [scale]}):
        moved = _variant("moved", {"base": "town_child_1", "mesh": mesh}, "test")
        old, own = clip_rest.dresses(moved)
        assert (own.mesh, own.places) == (moved.mesh, None) and (old.mesh is None if "ops" not in mesh else
                                 (old.mesh.joints, old.mesh.ops) == ((), moved.mesh.ops)), mesh
    with pytest.raises(ValueError, match="plain has no jiggle and no mesh.joints"):
        clip_rest.dresses(_variant("plain", {"base": "town_child_1", "mesh": {"ops": [scale]}}, "test"))

    def clip(*tracks):
        return SimpleNamespace(clip=SimpleNamespace(bones=tuple(Track(b, c, ((0.0, v, 0.0, 0.0),)) for b, c, v in
                                                                tracks)))
    c = clip_rest.compare(clip((0, 3, 1.0), (1, 0, 0.1), (2, 0, 0.4)), clip((0, 3, 1.0), (1, 0, 0.15), (2, 0, 0.5)),
                          {1}, ["spine", "breast", "squish"])
    assert (c.others, c.placed, c.differ) == ((1, 2), (0, 1), ("squish",))

    import numpy as np

    from azurkit.tools.characters import clip_import, gltf

    old, new = SimpleNamespace(length=1.0, bones=()), SimpleNamespace(length=1.0, bones=())
    apart = {0: 5e-3, 1: 1e-4, 2: 1.0}   # bone 2, not asked about, is a jiggle bone's move

    def engine(info, played, t):
        out = {k: np.full((4, 4), d if played is new else 0.0) for k, d in apart.items()}
        out[3] = np.eye(4)
        out[3][:3, 3] = 0.5 if played is new else 0.0   # bone 3: moved by a joint, not turned
        return out
    monkeypatch.setattr(gltf, "_engine", engine)
    bound = 2 * clip_import.THIN_TOLERANCE
    assert clip_rest.drift(None, old, None, new, {0, 1}) == pytest.approx(5e-3) and 5e-3 > bound
    assert clip_rest.drift(None, old, None, new, {1}) == pytest.approx(1e-4) and 1e-4 <= bound
    assert clip_rest.drift(None, old, None, new, set()) == 0.0
    assert clip_rest.drift(None, old, None, new, {3}) == 0.5 and clip_rest.drift(None, old, None, new, {3},
                                                                                turns=True) == 0.0
    with pytest.raises(SystemExit) as usage:
        devkit(["models", "clip-rest"])
    assert usage.value.code == 2
