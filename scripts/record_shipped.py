"""Record the swap's shipped answers (D995; ``src/azurkit/tools/characters/
shipped.py``) from fresh dresses on the player's images, on both releases:
each species' and built-in variant's size at its defaults (``shipped.json``'s
``size`` rows), the jiggle places of a parent those dresses work out
(``places`` rows), the whole plan of each of :data:`PLANS` at the page's
defaults, the packs on by default (its ``plan`` rows, each answer an
``AZKP1`` file in a clone of Azurik-Custom-Content, ``--content``), and
every part (``tools/characters/parts.py``) a Check of each built-in variant
and of its own copy (New from this) works out there (``part`` rows, Step
4.6p: each part a file in its entry's ``variants/<entry>/shipped/parts/``,
named for its bytes' sha256, so a re-record writes only the parts that
changed; each row's ``release`` the first whose Checks work it out: the
glue after the body's parts is keyed on the release's own files, DRESS, so
Europe's W28, W39 and cut parts are rows of their own, Step 4.37m1), and
which of them each of those Checks takes (``together`` rows, Step 4.93b:
what a host downloads ahead of its dress).

    uv run --locked python scripts/record_shipped.py [--check] [--content CLONE] [--workers N]

Re-record when ``tests/test_characters.py``'s pin is red (a change to the
swap's bytes or to what it reads): each answer file is written to
``CLONE/variants/<entry>/shipped/<release>-<sha12>.azkp`` (that folder's
other answers removed), and its entry then takes them at a new version
(``azurkit content check --write`` there, the version bumped by hand).
``--check`` writes nothing and exits 1 naming each row a fresh dress
doesn't give (a part row no Check works out too) and, with ``--content``,
each answer file or part there that isn't its row's (the release check's;
a part whose file is gone, ``missing``); off the table's recording host a row holds
close enough (D1016, ``shipped.agrees``). The images are the ones the gate finds;
the plans, and the sizes of the variants that wear booblord, read her files
in the content folder (``AZURKIT_CONTENT``: ``azurkit content install
booblord``). The dresses run in ``--workers`` processes (4). No game byte
is printed: lengths and sha256[:12].
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))   # this checkout's engine, whichever venv runs it
from azurkit import sdk  # noqa: E402
from azurkit.core import gate, iso  # noqa: E402
from azurkit.tools import characters, mods  # noqa: E402
from azurkit.tools.characters import _player_variants as variants  # noqa: E402
from azurkit.tools.characters import library, part_codec, parts, picker, ports, shipped  # noqa: E402

shipped.OFF = True   # every dress fresh, in each process that imports this
PART_LEVEL = 19
"""The zstd level a shipped part is kept at (``part_codec.encode``'s; a booblord copy's parts about 4x smaller than
the app's store keeps them at)."""
PLANS = ({"species": "booblord"},)
"""The plans shipped: booblord's at the page's defaults (RS2's L1; the
built-in species' are left out of v1.0 until their total size is known)."""
_VANILLA: dict[str, ports.Vanilla] = {}


def recipes() -> list[dict]:
    """The recipes whose size is shipped: each species the Characters tab
    lists and each built-in variant, at its defaults."""
    names = [row[0] for row in picker.species_list()] + list(variants.builtins())
    return [characters.normalize({"species": name}) for name in dict.fromkeys(names)]


def _release(name: str) -> gate.Release:
    return next(r for r in gate.RELEASES if r.name == name)


def _vanilla(name: str, path: str) -> ports.Vanilla:
    """The release's image, checked once a process."""
    if name not in _VANILLA:
        stamp = gate.verify(Path(path), whole=False, releases=(_release(name),))
        _VANILLA[name] = ports.Vanilla(stamp.release, stamp.path, stamped=stamp)
    return _VANILLA[name]


def _size(job: tuple) -> tuple[dict | None, list[dict]]:
    """``(recipe, release, image)``'s size row, ``None`` for a body the swap refuses (a build of it is refused the
    same way), and the places rows of the parent its dress worked out."""
    recipe, name, path = job
    parts.OFF, shipped.SEEN = True, []   # fresh (a part taken would hide the places it stood on)
    try:
        value = characters.size(recipe, _vanilla(name, path))
    except ValueError:
        return None, []
    finally:
        seen, shipped.SEEN = shipped.SEEN, None
    return shipped.size_row(recipe, _release(name), value), [s["places"] for s in seen if "places" in s]


def _plan(job: tuple) -> tuple[dict, bytes]:
    """``(recipe, release, image)``'s plan row and its answer file, through the
    sdk's own build at the page's defaults; refused unless the file decodes
    to the answer."""
    recipe, name, path = job
    release, packs = _release(name), {p.name: {} for p in mods.PACKS.values() if p.default_on}
    parts.OFF, shipped.SEEN = True, []
    try:
        sdk._plan({"iso": path, "packs": packs, "character": recipe})
        seen = next(s for s in shipped.SEEN if "plan" in s)
    finally:
        shipped.SEEN = None
    with iso.Reader(path) as r:
        base = {f: r.read(f) for f in characters.FILES}
    blob = shipped.encode(*seen["found"], base)
    if shipped._decode(blob, base, recipe)[1] != seen["plan"]["answer"]:
        raise SystemExit(f"{shipped.name('plan', seen['plan'])}: its file doesn't decode to its answer")
    owner = sorted(shipped.entries(recipe))
    if len(owner) != 1:
        raise SystemExit(f"{shipped.name('plan', seen['plan'])}: reads {len(owner)} content entries, not one")
    sha = hashlib.sha256(blob).hexdigest()
    rel = f"variants/{owner[0]}/shipped/{release.name}-{sha[:12]}.azkp"
    return seen["plan"] | {"blob": {"path": rel, "sha256": sha, "size": len(blob)}}, blob


def _together(rows: dict, checks: list[tuple[dict, bool]], release: str) -> list[dict]:
    """The ``together`` row of each of ``checks`` (``(given, dresses)``,
    the Checks :func:`_checks` made fresh): its ``release``, what its size
    reads (``_player_variants.size_reads``, the anchor a later Check of the
    same body, its colours or sounds edited, finds it by) and the names of
    the part rows (``rows``) it asks for (``parts.ASKED``) when asked
    again with every part those Checks worked out held but the ones no row
    ships (a player's Check works those out, which may ask others) and a
    size (a built-in's own answers its Check by its ``size`` row), as a
    player's Check with what ships in reach asks: a fresh one also asks
    what a part it takes would have asked (a W36 taken asks no cut). None
    for a Check that doesn't dress (``dresses`` false: a built-in whose
    plan ships at the page's defaults, :data:`PLANS`, takes it whole), nor
    one that asks no part a row ships."""
    held = {name: slot for name, slot in parts._SLOTS.items() if name in rows or name.startswith("size:")}
    parts.clear()
    for name, (part, size) in held.items():
        parts._hold(name, part, size)
    out = []
    for given, dresses in checks:
        if not dresses:
            continue
        sdk._CHECKED.clear()   # asked again: not the last Check's answer
        parts.ASKED = set()
        try:
            sdk.variant_check(given)
            asked = parts.ASKED
        finally:
            parts.ASKED = None
        if names := sorted(name for name in asked if name in rows):
            out.append({"release": release, "reads": variants.size_reads(sdk._edited(given, "variant_check")[1]),
                        "parts": names})
    return out


def _checks(job: tuple) -> tuple[str, list[dict], dict[str, bytes], str, list[dict]]:
    """``(built-in, release, image)``'s Check and its own copy's (New from
    this, in a library of the process's own), at the page's defaults, each
    as the Variants editor asks it (``sdk.variant_check``) and fresh: the
    content entry its parts ship in, the row (but its ``blob``) of each part
    their dresses worked out, and each one's bytes (``part_codec``'s at
    :data:`PART_LEVEL`), refused unless they read back to its answer. A
    Check that refuses ships none of its own (they would only speed a
    refusal); the built-in's own size part ships nowhere (its ``size`` row
    answers a Check of it by name first), its copy's (Step 4.93a, keyed by
    what its dress reads, ``_player_variants.size_reads``) only where the
    built-in reads one content entry, whose parts it is with; the
    release's iso sha256; and each Check's ``together`` row
    (:func:`_together`)."""
    import shutil
    import tempfile

    builtin, name, path = job
    packs = {p.name: {} for p in mods.PACKS.values() if p.default_on}
    owner = sorted(shipped.entries({"species": builtin}))
    parts.clear()   # each part this job's Checks use worked out here, so heard
    parts.OFF, parts.ROOM, library.ROOT = False, 1 << 40, Path(tempfile.mkdtemp(prefix="azurkit-record-"))
    rows = {}

    def check(given: dict, sized: bool) -> None:
        shipped.SEEN = []
        try:
            refused = sdk.variant_check(given)["refusal"]
            rows.update({s["part"]["part"]: s["part"] for s in shipped.SEEN if "part" in s and not refused
                         and (sized or not s["part"]["part"].startswith("size:"))})
        finally:
            shipped.SEEN = None
    try:
        own = {"iso": path, "name": builtin, "packs": packs}
        check(own, False)
        copy = f"{builtin}_own"
        sdk.variant_save({"name": builtin, "recipe": sdk.variant_open({"name": builtin})["recipe"], "as": copy})
        folder = library.root() / copy
        recipe = json.loads((folder / library.RECIPE).read_text(encoding="utf-8"))[copy]
        copied = {"iso": path, "name": copy, "recipe": recipe, "folder": str(folder), "packs": packs}
        check(copied, len(owner) == 1)
        blobs = {key: part_codec.encode(parts._SLOTS[key], PART_LEVEL) for key in rows}
        together = _together(rows, [(own, {"species": builtin} not in PLANS), (copied, True)],
                             _release(name).iso_sha256) if rows else []
    finally:
        shutil.rmtree(library.ROOT, ignore_errors=True)
    if rows and len(owner) != 1:
        raise SystemExit(f"{builtin}'s parts: it reads {len(owner)} content entries, not one")
    for key, row in rows.items():
        if part_codec.digest(part_codec.decode(blobs[key])) != row["answer"]:
            raise SystemExit(f"{shipped.name('part', row)} of {builtin}: its bytes don't read back to its answer")
    parts.clear()
    return owner[0] if rows else "", list(rows.values()), blobs, _release(name).iso_sha256, together


def _key(row: dict) -> tuple:
    if "part" in row:
        return (row["part"],)
    return row["release"], json.dumps(row["recipe"], sort_keys=True)


def _differs(kind: str, old: dict | None, new: dict | None, exact: bool) -> bool:
    """Whether a row (but its file) a fresh dress gave isn't the table's (:func:`shipped.agrees`)."""
    if old is None or new is None:
        return True
    answer = shipped.ANSWERS[kind]
    return ({k: v for k, v in old.items() if k != answer} != {k: v for k, v in new.items() if k != answer}
            or not shipped.agrees(kind, old[answer], new[answer], exact))


def _together_rows(checked: list[tuple]) -> list[dict]:
    """:func:`_checks`' ``together`` rows, one a release and size reads
    (a copy and its colour variant's read alike: the parts both take), in
    order."""
    joined: dict[tuple[str, str], set[str]] = {}
    for *_, together in checked:
        for row in together:
            joined.setdefault((row["release"], row["reads"]), set()).update(row["parts"])
    return [{"release": release, "reads": reads, "parts": sorted(names)}
            for (release, reads), names in sorted(joined.items())]


def _files(checked: list[tuple[str, list[dict], dict[str, bytes], str, list[dict]]]
           ) -> tuple[dict[str, bytes], list[dict]]:
    """The parts' files (``{path: bytes}``: each entry's in its
    ``shipped/parts/``, named for their sha256) and rows from
    :func:`_checks`' answers, each naming the first release whose Checks
    worked it out (``release``, as :data:`gate.RELEASES` orders them: the
    pin's dresses on USA ask USA's); refused naming each part two Checks worked
    out to two answers (a part is a function of its key: never so on one host)."""
    files, rows, answers, heard = {}, {}, {}, {}
    for entry, made, blobs, release, _ in checked:
        for row in made:
            sha = hashlib.sha256(blobs[row["part"]]).hexdigest()
            path = f"variants/{entry}/shipped/parts/{sha[:16]}.azkp"
            files[path] = blobs[row["part"]]
            rows[row["part"], path] = row | {"blob": {"path": path, "sha256": sha, "size": len(files[path])}}
            answers.setdefault(row["part"], set()).add(row["answer"])
            heard.setdefault(row["part"], set()).add(release)
    if twice := [shipped.name("part", {"part": key}) for key, found in sorted(answers.items()) if len(found) > 1]:
        raise SystemExit(f"two Checks worked out {', '.join(twice)} to two answers")
    first = {key: next(r.iso_sha256 for r in gate.RELEASES if r.iso_sha256 in found) for key, found in heard.items()}
    return files, [rows[k] | {"release": first[k[0]]} for k in sorted(rows)]


def _parts_held(rows, content: Path) -> list[str]:
    """Each of the ``part`` rows ``rows`` whose file in the clone ``content``
    isn't the row's (``--check``'s, the release check's): one that is gone
    named ``missing``, one whose bytes aren't the row's by its bytes."""
    drift = []
    for row in rows:
        path = row["blob"]["path"]
        if not (content / path).is_file():
            drift.append(f"{shipped.name('part', row)}'s file {path} in {content}: missing")
            continue
        blob = shipped._blob(row["blob"], content)
        try:
            same = blob is not None and part_codec.digest(part_codec.decode(blob)) == row["answer"]
        except ValueError:
            same = False
        if not same:
            drift.append(f"{shipped.name('part', row)}'s bytes in {path} in {content}")
    return drift


def _named(release: str) -> str:
    return next((r.name for r in gate.RELEASES if r.iso_sha256 == release), release[:12])


def text(table: dict) -> str:
    return json.dumps(table, indent=1, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 naming each row that differs")
    ap.add_argument("--content", type=Path, metavar="CLONE",
                    help="a clone of Azurik-Custom-Content: the answer files' (needed to record)")
    ap.add_argument("--workers", type=int, default=4, help="processes for the dresses (4)")
    args = ap.parse_args(argv)
    if not args.check and args.content is None:
        ap.error("recording writes the answer files into a content clone: give --content")
    paths = {}
    for release in gate.RELEASES:
        if (path := gate.find(release)) is None:
            raise SystemExit(f"recording needs the {release.label} image: {gate.missing(release)}")
        paths[release.name] = str(path)
    if lost := [r["species"] for r in PLANS if not shipped.entries(r)]:
        raise SystemExit(f"the content folder holds no {', '.join(lost)}: azurkit content install {lost[0]}")
    start = time.perf_counter()
    with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        checked = [pool.submit(_checks, (b, name, path)) for b in variants.builtins() for name, path in paths.items()]
        planned = [pool.submit(_plan, (r, name, path)) for r in PLANS for name, path in paths.items()]
        sized = [pool.submit(_size, (r, name, path)) for name, path in paths.items() for r in recipes()]
        plans = [f.result() for f in planned]
        done = [f.result() for f in sized]
        checks = [f.result() for f in checked]
        files, part_rows = _files(checks)
    sizes = [row for row, _ in done if row is not None]
    places = {_key(row): row for _, heard in done for row in heard}
    made = {"host": shipped.host(), "keys": parts.VERSION, "places": sorted(places.values(), key=_key),
            "plan": sorted((row for row, _ in plans), key=_key), "size": sorted(sizes, key=_key),
            "part": part_rows, "together": _together_rows(checks)}
    held, drift = shipped.table(), []
    for kind in ("places", "plan", "size", "part"):
        new = {_key(r): {k: v for k, v in r.items() if k != "blob"} for r in made[kind]}
        old = {_key(r): {k: v for k, v in r.items() if k != "blob"} for r in held.get(kind, ())}
        drift += [shipped.name(kind, (new.get(k) or old[k])) for k in sorted(new.keys() | old.keys())
                  if _differs(kind, old.get(k), new.get(k), held.get("host") == shipped.host())]
    together = {(r["release"], r["reads"]): r["parts"] for r in held.get("together", ())}
    for row in made["together"]:   # which parts each Check takes (Step 4.93b)
        if together.pop((row["release"], row["reads"]), None) != row["parts"]:
            drift.append(f"together of {row['reads'].rpartition(':')[2][:12]} on {_named(row['release'])}")
    drift += [f"together of {reads.rpartition(':')[2][:12]} on {_named(release)}" for release, reads in together]
    if held.get("keys") != parts.VERSION:   # rows of other code's keys (Step 4.37m1): none is asked
        drift.append(f"{shipped.TABLE.name}'s keys {held.get('keys')!r}, not parts.VERSION {parts.VERSION!r}")
    if args.check:
        for row in held.get("plan", ()) if args.content else ():
            with iso.Reader(paths[next(r.name for r in gate.RELEASES if r.iso_sha256 == row["release"])]) as r:
                base = {f: r.read(f) for f in characters.FILES}
            blob = shipped._blob(row["blob"], args.content)
            if blob is None or shipped._decode(blob, base, row["recipe"])[1] != row["answer"]:
                drift.append(f"{shipped.name('plan', row)}'s file {row['blob']['path']} in {args.content}")
        drift += _parts_held(held.get("part", ()), args.content) if args.content else []
    else:
        for folder in {(args.content / path).parent for path in files}:
            for old in folder.glob("*.azkp"):   # a part no Check works out any more
                if old.relative_to(args.content).as_posix() not in files:
                    old.unlink()
        for path, blob in files.items():
            (out := args.content / path).parent.mkdir(parents=True, exist_ok=True)
            if not out.is_file() or out.read_bytes() != blob:
                out.write_bytes(blob)
        print(f"wrote: {len(files)} parts in {', '.join(sorted({p.rsplit('/', 1)[0] for p in files}))} "
              f"({sum(map(len, files.values())):,} bytes)")
        for row, blob in plans:
            out = args.content / row["blob"]["path"]
            out.parent.mkdir(parents=True, exist_ok=True)
            for old in out.parent.glob(f"{out.name.split('-')[0]}-*.azkp"):
                if old != out:
                    old.unlink()
            out.write_bytes(blob)
            print(f"wrote: {row['blob']['path']} ({len(blob):,} bytes, {row['blob']['sha256'][:12]})")
        if text(made) != (shipped.TABLE.read_text(encoding="utf-8") if shipped.TABLE.is_file() else None):
            shipped.TABLE.write_text(text(made), encoding="utf-8", newline="\n")
            print(f"wrote: {shipped.TABLE.name} ({len(made['plan'])} plans, {len(made['size'])} sizes, "
                  f"{len(made['places'])} places, {len(made['part'])} parts, {len(made['together'])} together)")
    for line in drift:
        print(f"{'differs' if args.check else 'changed'}: {line}")
    print(f"{len(plans)} plans and {len(sizes)} sizes in {time.perf_counter() - start:.0f} s")
    return 1 if args.check and drift else 0


if __name__ == "__main__":
    sys.exit(main())
