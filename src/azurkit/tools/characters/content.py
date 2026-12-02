"""The content folder: the files a swap reads that Azurik-Custom-Content
carries, not this repository or the wheel (D869, D965: booblord's, optional
extras), and that repository's Install and Update (Step 4.3d, D913: the
Characters tab's community entries):

- ``clips/booblord/``, ``sounds/booblord/``: booblord's own clips and
  voice (the built-in variants', ``_player_variants.CLIPS`` and ``SOUNDS``).
- ``variants/booblord/shipped/``: her whole build at the page's defaults,
  one file a release (``shipped.py``, D995), read in place of dressing her,
  and the parts a Check of each built-in and its own copy works out
  (``parts/``, one ``.azkp`` file a part, Step 4.6p), read in place of
  those stages: listed with the entry, but Install leaves them for the
  Check that asks for one (:func:`later`, ``shipped.part``).
- ``variants/<id>/variant.json``: an entry's recipes; one no built-in has
  the name of is a community-only character (:func:`community`, Step
  4.38b), worn by name after the built-ins and yours, read from its
  entry's folder only as installed.

The townsfolk's bare-hands kit (``clips/townsfolk/``, ``_player_kit.KIT``)
and the air elemental's funnel (``fx/air_elemental/``,
``_player_variants.FX_ASSETS``) are our own Blender work too, but ship in
this package beside the swap's modules (D965), so a townsfolk or an air
elemental needs no download.

The swap's modules read the content folder's below :data:`ROOT`: the
folder ``AZURKIT_CONTENT`` names, else ``content`` in the user data folder
(beside the images' links, where the app keeps what it installs). A build
that needs a file the folder lacks fails naming it. What an install copies
is held to Azurik-Custom-Content's own manifest (below), and the builds
that wear booblord to AzurKit's goldens (``tests/goldens/``, Step 4.12c).

**Azurik-Custom-Content** (D966; Azurik-Modding-Hub's at 4.4, D395): a file
has the same path in that repository and in the content folder, and its
``manifest.json`` (:func:`check`) lists each entry: ``{"format":
"azurik-custom-content", "schema_version": 1, "entries": [{"id", "kind"
("variant" or "pack"), "title", "author", "licence", "version" (a whole
number, bumped by any change to its files), "files": [{"path", "sha256",
"size"[, "licence"]}], "requires": [id][, "description"]}]}`` (a
``description``: one line of plain text, at most :data:`DESCRIPTION`
characters, for the entry's row before its Install). :func:`install` copies
an entry and those it requires into a content folder from what a host
fetched (a ``fetch(path) -> bytes`` of the source it reads: a URL or a
folder, the app's and the CLI's; the site's worker checks what its page
fetched with :func:`verify`): each file's size and sha256 checked as it
lands, and each entry read by the host's ``refusal`` (a built-in variant's
recipe, :func:`builtin_refusal`, unless the host names another), nothing
written on a fault (D35), then the files moved into place and
``installed.json`` written last. An installed copy stays at its version
(pinned) until its Update, the same install, which also removes the files
the new version dropped, and goes only up, from the source it came from,
and never over a file another installed entry holds (:func:`held_to`,
SEC-8). A manifest, a file and ``installed.json`` are
untrusted input (D992): each is capped and its paths held to the content
folder. Nothing here opens a network connection."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from azurkit import __version__
from azurkit.core import jsondepth

ENV = "AZURKIT_CONTENT"
FORMAT, SCHEMA_VERSION = "azurik-custom-content", 1
MANIFEST, INSTALLED = "manifest.json", "installed.json"
KINDS = ("variant", "pack")
SUFFIXES = {"variants": (".json", ".glb", ".gltf", ".bin", ".png", ".md", ".azkp"),
            "clips": (".glb", ".gltf", ".bin", ".md"), "sounds": (".wav", ".md"),
            "fx": (".glb", ".gltf", ".bin", ".png", ".md"), "packs": (".json", ".md")}
"""The suffixes each folder's files may have (in any letter case), as the content repository's
``scripts/check.py`` holds: a variant's recipe and the files read beside it (clips and meshes as glTF,
colours and effects' pictures) and its shipped answers (``.azkp``, ``shipped.py``: data the engine reads
only once its size and sha256 are AzurKit's own row's), clips, sounds, effects' files, a pack's JSON, and
a note (``.md``) in each; no page, script or document a browser renders (``.html``, ``.svg``, ``.js``,
``.xml``: D992's SEC-3)."""
FOLDERS = tuple(SUFFIXES)
"""The folders an entry's files lie in (a variant's recipe in ``variants/<id>/variant.json``)."""
LATER = re.compile(r"variants/[^/]+/shipped/parts/[^/]+\Z")
"""The listed files Install leaves for later (:func:`later`): a built-in's shipped Check parts."""
MAX_MANIFEST, MAX_FILE = 1 << 20, 64 << 20
MAX_ENTRIES, MAX_FILES = 1000, 10000
"""A manifest's entries and its files in all, at most (D992's SEC-6: a small manifest is untrusted input)."""
MAX_NESTING = 32   # a manifest nests 5 deep (its entries' files); deeper is refused before json parses it
MAX_ENTRY = 256 << 20
"""An entry's files, and an Install's (the entry and those it requires), at most, in bytes (D992's SEC-9)."""
XISO = b"MICROSOFT*XBOX*MEDIA"
"""An XISO image's media magic (at 0x10000 of an image, and of each of its parts): never content (D960)."""
RELEASE = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,6}){0,3}\Z")
"""An AzurKit release a manifest's top-level ``needs`` names: dotted whole numbers (``1.3.0``)."""
_ID = re.compile(r"[a-z][a-z0-9_]*\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_DEVICE = re.compile(r"(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]) *(\..*)?\Z", re.IGNORECASE)
"""A name Windows keeps for a device, with any suffix (``NUL.json``): never a file there."""
ENTRY = ("id", "kind", "title", "author", "licence", "version", "files", "requires")
DESCRIPTION = 200
"""An entry's optional ``description``: at most this many characters, one line of plain text."""
RECIPES = "variants/{}/variant.json"
"""A variant entry's recipes (``{name: recipe}``, the files they name beside it), by its id."""


def root() -> Path:
    """The folder ``AZURKIT_CONTENT`` names, else ``content`` in the user
    data folder; the site's worker (the wheel without its dependencies, so
    no user data folder) reads ``content`` in its working folder."""
    if named := os.environ.get(ENV):
        return Path(named)
    try:
        from platformdirs import user_data_path
    except ImportError:
        return Path("content")
    return user_data_path("AzurKit", appauthor=False) / "content"


ROOT = root()
"""The content folder of this process (:func:`root`, read once)."""


def later(path: str) -> bool:
    """Whether Install leaves the listed file ``path`` for the Check that
    asks for it (Step 4.6p): a built-in's shipped Check part
    (``variants/<id>/shipped/parts/``: booblord's are 117 MB of her entry's
    133, and a Check of one recipe on one release reads a few of them),
    fetched then from the source its entry came from (:func:`source_of`)
    and held to AzurKit's own row (``shipped.part``), so Install and the
    site's page start carry none. ``web/content.mjs``'s ``later`` holds the
    same."""
    return LATER.match(path) is not None


def source_of(path: str, sha256: str, root: Path | None = None) -> str | None:
    """The source the installed entry that lists ``path`` at ``sha256``
    (``installed.json``'s record in ``root``, :data:`ROOT`) came from, where
    a file Install left (:func:`later`) is fetched; ``None`` where none
    lists it so."""
    for held in installed(root).values():
        files = held.get("files") if isinstance(held, Mapping) else None
        if isinstance(files, Mapping) and files.get(path) == sha256 and isinstance(held.get("source"), str):
            return held["source"]
    return None


def _path(where: str, value: object, suffix: bool = True) -> str:
    """``value``, a content path: relative, POSIX, under :data:`FOLDERS`, no ``..``, ``:`` or device name,
    and (``suffix``) a suffix its folder takes; ``ValueError`` names the fault."""
    if not isinstance(value, str) or not value or "\\" in value or value.startswith("/") or "//" in value:
        raise ValueError(f"{where}: path {value!r} is no relative POSIX path")
    parts = PurePosixPath(value).parts
    if ".." in parts or "." in parts or len(parts) < 2 or parts[0] not in FOLDERS:
        raise ValueError(f"{where}: path {value!r} isn't a file under {', '.join(f + '/' for f in FOLDERS)}")
    if ":" in value:   # a drive or an NTFS stream on Windows
        raise ValueError(f"{where}: path {value!r} holds a ':', which no content path does")
    if device := next((part for part in parts if _DEVICE.match(part)), None):
        raise ValueError(f"{where}: path {value!r}: {device!r} is a name Windows keeps for a device (CON, NUL, COM1)")
    if suffix and (given := PurePosixPath(value).suffix.lower()) not in SUFFIXES[parts[0]]:
        raise ValueError(f"{where}: path {value!r} is {f'a {given}' if given else 'a suffix-less'} file: "
                         f"{parts[0]}/ holds only {', '.join(SUFFIXES[parts[0]])} files")
    return value


def check(manifest: bytes | str | Mapping) -> dict:
    """``manifest`` (its text, at most :data:`MAX_MANIFEST` bytes, or the
    object) checked and normalized: its format and schema version (another
    is refused by name), each entry's fields (an id unique and an
    identifier, a kind of :data:`KINDS`, a version a whole number, the ids
    it requires known, with no cycle), each file's path (relative, POSIX,
    under :data:`FOLDERS`, a suffix its folder takes (:data:`SUFFIXES`), no
    ``..``, no ``:`` or name Windows keeps for a device, claimed by one
    entry only, letter case aside), sha256 (64 hex digits) and size (a
    whole number up to :data:`MAX_FILE`; an entry's files up to
    :data:`MAX_ENTRY` in all), and at most :data:`MAX_ENTRIES` entries and
    :data:`MAX_FILES` files in all; its top-level ``needs`` (``{id:
    "1.3.0"}``, the oldest AzurKit an entry's version fits) kept where it
    holds any, each id a listed entry's and each release dotted whole
    numbers (:data:`RELEASE`). Top-level, as a released AzurKit refuses an
    entry key it doesn't know but reads past a top-level one (PENDING 2.6,
    Step 4.59b). ``ValueError`` names the first fault, in time linear in the
    manifest (its requires walked once, :func:`needs`)."""
    if isinstance(manifest, (bytes, str)):
        raw = manifest.encode() if isinstance(manifest, str) else manifest
        if len(raw) > MAX_MANIFEST:
            raise ValueError(f"manifest: {len(raw):,} bytes, past the {MAX_MANIFEST:,} a manifest may hold")
        try:
            text = raw.decode(json.detect_encoding(raw), "surrogatepass")   # as json.loads reads bytes
            if jsondepth.deeper(text, MAX_NESTING):   # before json parses it: its own limit differs by platform
                raise ValueError("manifest: not JSON (nested too deep)")
            manifest = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"manifest: not JSON ({exc})") from None
    if not isinstance(manifest, Mapping):
        raise ValueError("manifest: not a JSON object")
    if manifest.get("format") != FORMAT:
        raise ValueError(f"manifest: format {manifest.get('format')!r} isn't {FORMAT!r}")
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"manifest: schema_version {manifest.get('schema_version')!r} isn't one AzurKit reads "
                         f"({SCHEMA_VERSION}): update AzurKit")
    if not isinstance(entries := manifest.get("entries"), list):
        raise ValueError("manifest: entries is no list")
    if len(entries) > MAX_ENTRIES:
        raise ValueError(f"manifest: {len(entries):,} entries, past the {MAX_ENTRIES:,} a manifest may hold")
    out, claimed, seen, count = [], {}, set(), 0
    for k, given in enumerate(entries, 1):
        where = f"manifest: entry {k}"
        if not isinstance(given, Mapping) or not set(ENTRY) <= set(given) <= {*ENTRY, "description"}:
            raise ValueError(f"{where}: an object of {', '.join(ENTRY)}, exactly, and maybe a description")
        where = f"manifest: entry {given['id']!r}"
        if not isinstance(given["id"], str) or not _ID.match(given["id"]):
            raise ValueError(f"{where}: an id is a lower-case identifier")
        if given["id"] in seen:
            raise ValueError(f"{where}: two entries have that id")
        seen.add(given["id"])
        if given["kind"] not in KINDS:
            raise ValueError(f"{where}: kind {given['kind']!r} is none of {', '.join(KINDS)}")
        for field in ("title", "author", "licence"):
            if not isinstance(given[field], str) or not given[field].strip():
                raise ValueError(f"{where}: {field} is no text")
        if "description" in given and not (isinstance(text := given["description"], str) and text.strip()
                                           and len(text) <= DESCRIPTION and text.isprintable()):
            raise ValueError(f"{where}: description is no line of plain text of at most {DESCRIPTION} characters")
        if type(given["version"]) is not int or given["version"] < 1:
            raise ValueError(f"{where}: version {given['version']!r} is no whole number from 1")
        if not isinstance(given["files"], list) or not isinstance(given["requires"], list):
            raise ValueError(f"{where}: files and requires are lists")
        if not all(isinstance(r, str) for r in given["requires"]):
            raise ValueError(f"{where}: requires is a list of ids")
        if (count := count + len(given["files"])) > MAX_FILES:
            raise ValueError(f"{where}: past the {MAX_FILES:,} files a manifest may list in all")
        files = []
        for f in given["files"]:
            if not isinstance(f, Mapping) or not {"path", "sha256", "size"} <= set(f) <= {"path", "sha256", "size",
                                                                                         "licence"}:
                raise ValueError(f"{where}: a file is an object of path, sha256, size and maybe licence")
            path = _path(where, f["path"])
            if path.lower() in claimed:   # one file on a case-blind disk (APFS, NTFS), as scripts/check.py holds
                raise ValueError(f"{where}: {path} is entry {claimed[path.lower()]!r}'s too")
            claimed[path.lower()] = given["id"]
            if not isinstance(f["sha256"], str) or not _SHA.match(f["sha256"]):
                raise ValueError(f"{where}: {path}'s sha256 is no 64 lower-case hex digits")
            if type(f["size"]) is not int or not 0 <= f["size"] <= MAX_FILE:
                raise ValueError(f"{where}: {path}'s size {f['size']!r} is no whole number up to {MAX_FILE:,}")
            if "licence" in f and not (isinstance(f["licence"], str) and f["licence"].strip()):
                raise ValueError(f"{where}: {path}'s licence is no text")
            files.append({k: f[k] for k in ("path", "sha256", "size", "licence") if k in f})
        if (size := sum(f["size"] for f in files)) > MAX_ENTRY:
            raise ValueError(f"{where}: its files are {size:,} bytes, past the {MAX_ENTRY:,} an entry may hold")
        out.append({**{k: given[k] for k in ENTRY if k not in ("files", "requires")}, "files": files,
                    "requires": list(given["requires"]), **{k: given[k] for k in ("description",) if k in given}})
    ids = {e["id"]: e for e in out}
    for e in out:
        if lost := [r for r in e["requires"] if r not in ids]:
            raise ValueError(f"manifest: entry {e['id']!r} requires {', '.join(map(repr, lost))}, which it lists not")
    _walk(list(ids), ids)   # a cycle is named
    if not isinstance(wanted := manifest.get("needs", {}), Mapping):
        raise ValueError("manifest: needs is no object of entries' ids and the AzurKit each needs")
    for name, release in wanted.items():
        if name not in ids:
            raise ValueError(f"manifest: needs names {name!r}, an entry it lists not")
        if not isinstance(release, str) or not RELEASE.match(release):
            raise ValueError(f"manifest: needs: entry {name!r}'s AzurKit {release!r} is no release of dotted whole "
                             "numbers (1.3.0)")
    return {"format": FORMAT, "schema_version": SCHEMA_VERSION, "entries": out} | (
        {"needs": dict(wanted)} if wanted else {})


def filled(manifest: Mapping, read: Callable[[str], bytes]) -> dict:
    """``manifest`` (an object, unchecked) with each listed file's sha256
    and size those of ``read(path)``'s bytes (a contributor's ``azurkit
    content check --write``), then :func:`check` ed."""
    entries = [dict(e, files=[dict(f, **_measured(read(f["path"]))) for f in e.get("files", [])])
               if isinstance(e, Mapping) and isinstance(e.get("files"), list)
               and all(isinstance(f, Mapping) and isinstance(f.get("path"), str) for f in e["files"]) else e
               for e in manifest.get("entries", [])] if isinstance(manifest.get("entries"), list) else None
    return check(dict(manifest, entries=entries))


def _measured(data: bytes) -> dict:
    return {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def needs(entry: str, entries: Mapping[str, Mapping]) -> list[str]:
    """``entry`` and each entry it requires, transitively, those required
    first (``entries``: id -> a checked entry); ``ValueError`` names a cycle
    or an unknown id."""
    return _walk([entry], entries)


def _walk(starts: list[str], entries: Mapping[str, Mapping]) -> list[str]:
    """Each of ``starts`` and what it requires, transitively, those required
    first, each once: one walk with a done set and a stack of its own (no
    recursion), so a lattice of requires costs its size and a chain of any
    depth is walked (D992's SEC-6)."""
    order: list[str] = []
    done: set[str] = set()
    for start in starts:
        if start in done:
            continue
        if start not in entries:
            raise ValueError(f"manifest: no entry {start!r}")
        path, on, stack = [start], {start}, [iter(entries[start]["requires"])]
        while stack:
            name = next(stack[-1], None)
            if name is None:
                stack.pop()
                done.add(last := path.pop())
                on.discard(last)
                order.append(last)
            elif name in on:
                loop = path[path.index(name):] + [name]
                shown = loop if len(loop) <= 8 else [*loop[:3], f"... {len(loop) - 6:,} more ...", *loop[-3:]]
                raise ValueError(f"manifest: entry {name!r} requires itself ({' -> '.join(shown)})")
            elif name not in done:
                if name not in entries:
                    raise ValueError(f"manifest: no entry {name!r}")
                path.append(name)
                on.add(name)
                stack.append(iter(entries[name]["requires"]))
    return order


Refusal = Callable[[Mapping, Mapping[str, bytes]], str | None]
"""A host's reading of an entry it installs (``refusal(entry, files)``: why it
can't be installed, or ``None``; ``files`` its checked files' bytes by path):
:func:`builtin_refusal` by default, the sdk's for a pack (Step 4.3k)."""


def writes(chosen: Iterable[Mapping], entry: str, record: Mapping) -> list[Mapping]:
    """The entries of ``chosen`` an install of ``entry`` writes: it, and each
    it requires that ``record`` (:func:`installed`) doesn't hold at its version."""
    return [e for e in chosen if e["id"] == entry or _record(record, e["id"]).get("version") != e["version"]]


def _release(version: str) -> tuple[int, ...]:
    """``version``'s leading dotted whole numbers (``1.3.0rc1``: 1.3.0), its
    trailing zeros dropped, so 1.3 and 1.3.0 are one release."""
    found = re.match(r"[0-9]+(?:\.[0-9]+)*", version)
    parts = [int(p) for p in found.group().split(".")] if found else []
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _too_new(e: Mapping, release: str | None) -> str | None:
    """Why entry ``e``'s version doesn't fit this AzurKit (``__version__``;
    the oldest it fits ``release``), or ``None``."""
    if release is None or _release(__version__) >= _release(release):
        return None
    return f"v{e['version']} needs AzurKit {release} or newer; this is {__version__}: update AzurKit"


def fits(manifest: Mapping, entry: str, record: Mapping) -> None:
    """Refuse by name, before anything is fetched, an install of ``entry``
    of ``manifest`` (checked) that writes an entry (it, or one it requires
    that ``record``, :func:`installed`, doesn't hold at its version:
    :func:`writes`) whose version its ``needs`` holds to a newer AzurKit,
    naming it; an installed copy stays as it is."""
    if not (wanted := manifest.get("needs")):
        return
    entries = {e["id"]: e for e in manifest["entries"]}
    for e in sorted(writes([entries[name] for name in needs(entry, entries)], entry, record),
                    key=lambda e: e["id"] != entry):   # the entry's own first
        if (line := _too_new(e, wanted.get(e["id"]))) is not None:
            raise ValueError(f"{entry}: {line}" if e["id"] == entry
                             else f"{entry}: it requires {e['id']}, whose {line}")


def held_to(chosen: Iterable[Mapping], record: Mapping, source: str | None = None) -> None:
    """Refuse by name an install of ``chosen`` that takes an entry of
    ``record`` (:func:`installed`) below its installed version or, with a
    ``source``, from another source than the one it came from (SEC-8): the
    manifest that lists the files is what names their checksums, so a fetched
    manifest can't be let roll an entry back or move it elsewhere. So is one
    that writes over a file another installed entry holds at another sha256
    (letter case aside: one file on APFS and NTFS), naming both entries, so
    an entry's record keeps naming what its files are."""
    chosen = list(chosen)
    ours = {e["id"] for e in chosen}
    theirs = {path.lower(): (name, sha) for name in record if name not in ours
              for path, sha in _files(_record(record, name)).items() if isinstance(path, str)}
    for e in chosen:
        held = _record(record, e["id"])
        version, origin = held.get("version"), held.get("source")
        if isinstance(version, int) and e["version"] < version:
            raise ValueError(f"{e['id']}: v{e['version']} is older than the v{version} installed: an Update only goes up")
        if source is not None and origin and origin != source:
            raise ValueError(f"{e['id']}: it was installed from {origin}, not {source}: an Update comes from where it "
                             "was installed (clear the installed content to take it from elsewhere)")
        for f in e["files"]:
            name, sha = theirs.get(f["path"].lower(), (None, None))
            if name is not None and sha != f["sha256"]:
                raise ValueError(f"{e['id']}: {f['path']} is installed entry {name!r}'s file, at another sha256: "
                                 "clear the installed content to take it")


def verify(manifest: Mapping, entry: str, files: Mapping[str, bytes], refusal: Refusal | None = None) -> list[dict]:
    """The entries an install of ``entry`` writes (it and those it requires,
    :func:`needs`, those already in ``files``' reach), each file of theirs
    in ``files`` checked: its size and sha256 as the manifest lists them,
    no XISO image or part of one (D960), and each entry as ``refusal``
    reads it (:data:`Refusal`; ``None``: a built-in variant's recipe the
    engine's, :func:`builtin_refusal`), the whole install at most
    :data:`MAX_ENTRY`; a file Install leaves for later (:func:`later`) only
    if it is given. ``ValueError`` names the entry, the path and, for a
    sha256, both values' first 12 digits."""
    manifest = check(manifest)
    entries = {e["id"]: e for e in manifest["entries"]}
    chosen = _chosen(entry, entries)
    for e in chosen:
        landed = [f for f in e["files"] if f["path"] in files or not later(f["path"])]
        for f in landed:
            _checked(e, f, files.get(f["path"]))
        if (why := (refusal or builtin_refusal)(e, {f["path"]: files[f["path"]] for f in landed})) is not None:
            raise ValueError(f"{e['id']}: {why}")
    return chosen


def _chosen(entry: str, entries: Mapping[str, Mapping]) -> list[dict]:
    """The entries an install of ``entry`` reaches (:func:`needs`), at most :data:`MAX_ENTRY` in all."""
    chosen = [entries[name] for name in needs(entry, entries)]
    if (size := sum(f["size"] for e in chosen for f in e["files"])) > MAX_ENTRY:
        raise ValueError(f"{entry}: an install of it and the entries it requires is {size:,} bytes, past the "
                         f"{MAX_ENTRY:,} one may write")
    return chosen


def _checked(e: Mapping, f: Mapping, data) -> bytes:
    """``data``, a file ``f`` of entry ``e`` as fetched (``None``: not), checked against the manifest."""
    if data is None:
        raise ValueError(f"{e['id']}: {f['path']} wasn't fetched")
    data = bytes(data)
    if len(data) != f["size"]:
        raise ValueError(f"{e['id']}: {f['path']} is {len(data):,} bytes, not the manifest's {f['size']:,}")
    if (got := hashlib.sha256(data).hexdigest()) != f["sha256"]:
        raise ValueError(f"{e['id']}: {f['path']}'s sha256 {got[:12]} isn't the manifest's {f['sha256'][:12]}")
    if XISO in data:
        raise ValueError(f"{e['id']}: {f['path']} holds an Xbox disc image's magic: never content (D960)")
    return data


class _Landed(Mapping):
    """The files ``paths`` below ``folder``, each read when it is asked for:
    an entry's files, as a host's ``refusal`` reads them once Install has
    checked them."""

    def __init__(self, folder: Path, paths: list[str]):
        self.folder, self.paths = folder, paths

    def __getitem__(self, path: str) -> bytes:
        if path not in self.paths:
            raise KeyError(path)
        return (self.folder / path).read_bytes()

    def __iter__(self):
        return iter(self.paths)

    def __len__(self) -> int:
        return len(self.paths)


def builtin_refusal(entry: Mapping, files: Mapping[str, bytes]) -> str | None:
    """Why a variant entry's recipe can't stand for the engine's built-in of
    a name it holds, or ``None``: the five variants build from the engine's
    own table (Step 4.12c kept them built-ins; ``_player_variants.load_variants`` refuses
    a recipe file naming one), so each recipe of the entry's ``variant.json``
    with a built-in's name must be that built-in's, its sha its sha."""
    if entry["kind"] != "variant":
        return None
    recipe = f"variants/{entry['id']}/variant.json"
    if recipe not in files:
        return None
    from azurkit.tools.characters import _player_variants as variants

    try:
        doc = json.loads(bytes(files[recipe]))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return f"{recipe} is no JSON ({exc})"
    if not isinstance(doc, dict):
        return f"{recipe} is no object of recipes"
    built = variants.builtins()
    for name in doc:
        if name in built:
            recipe_of, _ = variants.recipe_of(doc, name, "built-in")
            if (sha := variants.recipe_sha(recipe_of)) != built[name].sha:
                return (f"{recipe}'s {name} is recipe {sha}, not the built-in {name}'s {built[name].sha}: AzurKit "
                        "builds the built-in until the recipes move out of it")
    return None


@dataclass(frozen=True)
class Community:
    """A recipe an installed variant entry holds under a name no built-in
    has (:func:`community`): its name, its entry's id and version, and its
    ``Variant`` or why it can't be worn."""

    name: str
    entry: str
    version: int
    variant: object
    refusal: str | None


_COMMUNITY: dict[tuple, list[Community]] = {}   # an entry's recipes, by what they stand on (:func:`_entry_recipes`)


def community(root: Path | None = None) -> list[Community]:
    """The community-only characters: each recipe of an installed variant
    entry's ``variants/<id>/variant.json`` (:data:`RECIPES`) whose name no
    built-in has (one that does is that built-in's, held to it at Install,
    :func:`builtin_refusal`), by entry, read only once its file is the one
    ``installed.json`` records (its sha256) and, for one the entry holds,
    each file of its folder too (an altered or moved file is refused by
    name), as a recipe file is read (the files it names beside it, in its
    entry's folder, each one the entry lists: never a path outside it).
    One named as a species, as one of yours (the library's folder of that
    name: yours is what a build wears, :func:`_player_variants.resolve`'s
    order) or by two entries is refused by name, never worn in their
    place."""
    from azurkit.tools.characters import _player_variants as variants
    from azurkit.tools.characters import library

    root = root or ROOT
    record = installed(root)
    rows = [row for name in sorted(record) if _ID.match(name) and RECIPES.format(name) in _files(_record(record, name))
            for row in _entry_recipes(root, name, _record(record, name))]
    holders: dict[str, list[str]] = {}
    for r in rows:
        holders.setdefault(r.name, []).append(r.entry)
    species, out = library.species(), []
    for r in rows:
        if not variants._NAME.match(r.name):
            why = "a variant's name is a lower-case letter, then lower-case letters, digits and _"
        elif r.name in species:
            why = "a species has that name, so a character can't name the variant"
        elif (library.root() / r.name).is_dir():
            why = "one of yours has that name, which a build wears in its place (rename yours to wear this one)"
        elif len(holders[r.name]) > 1:
            why = f"community entries {', '.join(holders[r.name])} each hold it, so none is worn"
        else:
            why = None
        out.append(r if why is None or r.refusal is not None and variants._NAME.match(r.name)
                   else Community(r.name, r.entry, r.version, None, f"variant {r.name!r}: {why}"))
    return out


def variant(name: str, root: Path | None = None):
    """The community-only character ``name`` (:func:`community`), or ``None``
    (no installed entry holds it, or a species has the name: the species is
    worn, as ``library.find`` leaves it); :class:`ValueError` names why one
    that holds it can't be worn."""
    from azurkit.tools.characters import library

    if name in library.species():
        return None
    found = next((r for r in community(root) if r.name == name), None)
    if found is not None and found.refusal is not None:
        raise ValueError(found.refusal)
    return None if found is None else found.variant


def entry_of(source: str, root: Path | None = None) -> tuple[str, int] | None:
    """The installed variant entry (its id and version) whose recipes file
    ``source`` (a ``Variant``'s) is, or ``None``: what a build keeps of a
    community character's source in place of its folder."""
    root, path = root or ROOT, Path(source)
    if path.name != PurePosixPath(RECIPES).name or path.parent.parent != root / "variants":
        return None
    held = _record(installed(root), path.parent.name)
    return (path.parent.name, held.get("version")) if RECIPES.format(path.parent.name) in _files(held) else None


def _files(held: Mapping) -> Mapping:
    """An entry's installed record's ``files`` (``{}``: none AzurKit can read)."""
    return files if isinstance(files := held.get("files"), Mapping) else {}


def _entry_recipes(root: Path, entry: str, held: Mapping) -> list[Community]:
    """:func:`community`'s rows of ``entry`` (installed as ``held``), but the
    names a species, yours or another entry takes, read again only once
    what they stand on changes (``held`` and its folder's files' sizes and
    modification times)."""
    folder = PurePosixPath(RECIPES.format(entry)).parent
    files = {path: sha for path, sha in _files(held).items() if isinstance(path, str) and isinstance(sha, str)
             and PurePosixPath(path).parent.is_relative_to(folder) and not later(path)}
    stats = []
    for path in sorted(files):
        try:
            at = (root / path).stat()
            stats.append((path, at.st_size, at.st_mtime_ns))
        except OSError:
            stats.append((path, None, None))
    key = (str(root), entry, json.dumps(held, sort_keys=True, default=str), tuple(stats))
    if key not in _COMMUNITY:
        if len(_COMMUNITY) > 64:
            _COMMUNITY.clear()
        _COMMUNITY[key] = _read_recipes(root, entry, held.get("version"), files)
    return _COMMUNITY[key]


def _altered(root: Path, entry: str, path: str, sha: str) -> str | None:
    """Why ``entry``'s installed file ``path`` isn't the one its record holds at ``sha``, or ``None``."""
    try:
        _path(INSTALLED, path, suffix=False)
        if (size := (root / path).stat().st_size) > MAX_FILE:
            return f"community entry {entry!r}: {path} is {size:,} bytes, past the {MAX_FILE:,} a content file may hold"
        got = hashlib.sha256((root / path).read_bytes()).hexdigest()
    except ValueError as exc:
        return str(exc)
    except OSError:
        return f"community entry {entry!r}: {path} isn't in the content folder (moved or deleted): Install it again"
    if got != sha:
        return (f"community entry {entry!r}: {path} isn't the file installed (its sha256 {got[:12]}, installed "
                f"{sha[:12]}): Install it again")
    return None


def _read_recipes(root: Path, entry: str, version, files: Mapping[str, str]) -> list[Community]:
    """:func:`_entry_recipes`' rows, read from the content folder ``root``
    (``files``: the installed sha256 of each file of the entry's folder);
    a recipes file not as installed is never read (D992): one row, under
    the entry's id, refuses it."""
    from azurkit.tools.characters import _player_variants as variants
    from azurkit.tools.characters import library

    recipes = RECIPES.format(entry)
    file, built = root / recipes, variants.builtins()
    version = version if type(version) is int else 0
    if (why := _altered(root, entry, recipes, files[recipes])) is not None:
        return [Community(entry, entry, version, None, f"variant {entry!r}: {why}")]
    try:
        text = file.read_text(encoding="utf-8")
        doc = None if jsondepth.deeper(text, library.NESTING) else json.loads(text)
    except (OSError, UnicodeDecodeError, ValueError):
        doc = None
    if not isinstance(doc, dict):
        why = f"community entry {entry!r}: {recipes} is no JSON object of recipes"
    names = [n for n in (doc if isinstance(doc, dict) else {entry: None}) if n not in built]
    if why is None and names:   # one it holds: every file of its folder as installed, before any is read
        why = next(filter(None, (_altered(root, entry, path, sha) for path, sha in sorted(files.items())
                                 if path != recipes)), None)
    out = []
    for name in names:
        if why is not None:
            out.append(Community(name, entry, version, None, f"variant {name!r}: {why}"))
            continue
        try:
            recipe, parent = variants.recipe_of(doc, name, str(file))
            found = variants._variant(name, recipe, str(file), parent)
            lost = [] if variants.files_shipped(found) else [   # from a built-in: its files are the built-in's
                f for f in library.named_files(recipe) if f"{PurePosixPath(recipes).parent}/{f}" not in files]
            if lost:
                raise ValueError(f"variant {name!r} ({recipes}): it names {', '.join(map(repr, lost))}, which "
                                 f"community entry {entry!r} doesn't list")
            out.append(Community(name, entry, version, found, None))
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            said = str(exc).replace(str(file), recipes).replace(str(file.parent), str(PurePosixPath(recipes).parent))
            out.append(Community(name, entry, version, None, said))
    return out


def installed(root: Path | None = None) -> dict:
    """``{id: {"version", "source", "files": {path: sha256}}}`` of the
    entries installed in ``root`` (:data:`ROOT`), from its
    ``installed.json``; ``{}`` with none or one AzurKit can't read."""
    try:
        found = json.loads(((root or ROOT) / INSTALLED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def install(manifest: Mapping, entry: str, fetch: Callable[[str], bytes], root: Path | None = None,
            source: str = "", refusal: Refusal | None = None) -> dict:
    """Install ``entry`` of ``manifest`` (and each entry it requires that
    isn't installed at its version) into ``root`` (:data:`ROOT`), reading
    each file through ``fetch``: each file checked as it lands
    (:func:`verify`'s checks) and written to ``root/.part-<id>/``, so one
    file at a time is held, then each entry read by ``refusal`` (as
    :func:`verify` reads it) from what landed, and a fault writes nothing
    (the parts and every folder it made removed, D35; D992's SEC-9); once
    every file is checked, the files each entry's last version held that
    this one doesn't are removed (letter case aside, none another entry
    holds), then its files moved into place, and ``installed.json`` written last, each
    entry's version, ``source`` and files' sha256. An installed entry is
    Updated the same way, held to :func:`held_to` before anything is
    fetched. A file Install leaves for later (:func:`later`) is listed in
    the record but neither fetched nor read back. Returns :func:`installed`'s
    record."""
    root = root or ROOT
    manifest = check(manifest)
    entries = {e["id"]: e for e in manifest["entries"]}
    had = installed(root)
    chosen = _chosen(entry, entries)
    todo = [e["id"] for e in writes(chosen, entry, had)]
    held_to([entries[name] for name in todo], had, source)
    made, parts = [p for p in (root, *root.parents) if not p.exists()], []   # removed deepest first on a fault
    try:
        for e in chosen:
            now = [f for f in e["files"] if not later(f["path"])]
            paths = [f["path"] for f in now]
            if e["id"] not in todo:   # installed at its version: its files read back
                for f in now:
                    _checked(e, f, _held(root, f))
                landed = _Landed(root, paths)
            else:
                parts.append(part := root / f".part-{e['id']}")
                shutil.rmtree(part, ignore_errors=True)
                for f in now:
                    data = _checked(e, f, fetch(f["path"]))
                    (part / f["path"]).parent.mkdir(parents=True, exist_ok=True)
                    (part / f["path"]).write_bytes(data)
                    del data
                landed = _Landed(part, paths)
            if (why := (refusal or builtin_refusal)(e, landed)) is not None:
                raise ValueError(f"{e['id']}: {why}")
    except BaseException:
        for part in parts:
            shutil.rmtree(part, ignore_errors=True)
        for folder in made:
            with contextlib.suppress(OSError):
                folder.rmdir()
        raise
    root.mkdir(parents=True, exist_ok=True)
    record = dict(had)
    for name in todo:
        part = root / f".part-{name}"
        others = {path.lower() for key in record if key != name for path in _removable(record, key)}
        for path in sorted(_removable(had, name) - {f["path"] for f in entries[name]["files"]}):
            if path.lower() not in others:   # another entry's file, letter case aside: one file on APFS and NTFS
                (root / path).unlink(missing_ok=True)
        for f in entries[name]["files"]:   # after the dropped files go, so a rename by letter case keeps its file
            if later(f["path"]):
                continue
            (root / f["path"]).parent.mkdir(parents=True, exist_ok=True)
            os.replace(part / f["path"], root / f["path"])
        shutil.rmtree(part, ignore_errors=True)
        record[name] = {"version": entries[name]["version"], "source": source,
                        "files": {f["path"]: f["sha256"] for f in entries[name]["files"]}}
    part = root / f"{INSTALLED}.part"
    part.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(part, root / INSTALLED)
    return record


def _record(record: Mapping, name: str) -> Mapping:
    """``installed.json``'s record of entry ``name`` (``{}``: none, or none AzurKit can read)."""
    return held if isinstance(held := record.get(name), Mapping) else {}


def _files(held: Mapping) -> Mapping:
    """An entry's installed record's ``files`` (``{}``: none AzurKit can read)."""
    return files if isinstance(files := held.get("files"), Mapping) else {}


def _removable(record: Mapping, name: str) -> set[str]:
    """The paths ``installed.json`` lists for entry ``name`` that lie in the
    content folder (:func:`_path`, any suffix: a file an older version
    listed goes even if its folder now refuses that suffix): only those
    does an Update remove, so a path a hand-edited record holds outside the
    content folder is never touched (D992's SEC-15)."""
    files = _record(record, name).get("files")
    out = set()
    for path in files if isinstance(files, Mapping) else ():
        with contextlib.suppress(ValueError):
            out.add(_path(INSTALLED, path, suffix=False))
    return out


def _held(root: Path, f: Mapping) -> bytes:
    """An installed required entry's file, read back for :func:`verify`."""
    try:
        return (root / f["path"]).read_bytes()
    except OSError:
        return b""


def states(manifest: Mapping | None, record: Mapping) -> list[dict]:
    """Each entry of ``manifest`` (checked; ``None``: none fetched) with what
    the content folder's ``record`` (:func:`installed`) makes of it:
    ``state`` ``"install"``, ``"installed"`` (at the manifest's version) or
    ``"update"`` (an older version installed, kept until its Update; a
    newer one installed is ``"installed"``: no Update goes down, SEC-8), and
    ``installed`` (the version held, or ``None``); an entry installed that the
    manifest no longer lists comes last, ``"installed"``; an entry's
    ``description``, when it has one, is kept. With the manifest's
    ``needs``, each listed entry has its ``needs`` where it has one, and one
    whose Install or Update :func:`fits` refuses is ``"newer"``, its line in
    ``why`` (an installed copy at its version stays ``"installed"``): one
    walk, those required first, so a lattice of requires costs its size
    (D992's SEC-6)."""
    out = []
    for e in (manifest or {}).get("entries", []):
        held = record.get(e["id"], {}).get("version")
        out.append({k: e[k] for k in (*ENTRY, "description") if k in e} | {
            "state": "install" if held is None else "installed" if isinstance(held, int) and held >= e["version"]
            else "update",
            "installed": held})
    listed = {e["id"] for e in out}
    out += [{"id": name, "kind": "variant" if any(p.startswith("variants/") for p in held.get("files", {})) else "pack",
             "title": name, "author": "", "licence": "", "version": held.get("version"), "requires": [],
             "files": [{"path": path, "sha256": sha} for path, sha in held.get("files", {}).items()],
             "state": "installed", "installed": held.get("version")}
            for name, held in record.items() if name not in listed and isinstance(held, Mapping)]
    if not manifest or not (wanted := manifest.get("needs")):
        return out
    entries = {e["id"]: e for e in manifest["entries"]}
    own = {name: line for name, release in wanted.items() if (line := _too_new(entries[name], release)) is not None}

    below: dict[str, str | None] = {}   # the too-new entry an install of each writes as one it requires, if any

    def through(r: str) -> str | None:   # r, too new and written (not held at its version, as writes), or below
        held = record.get(r)
        written = not isinstance(held, Mapping) or held.get("version") != entries[r]["version"]
        return r if r in own and written else below[r]
    for name in _walk(list(entries), entries) if own else ():
        below[name] = next(filter(None, map(through, entries[name]["requires"])), None)
    for row in out[:len(entries)]:   # the listed entries' rows, in its order; an unlisted installed one's after
        name = row["id"]
        row |= {"needs": wanted[name]} if name in wanted else {}
        why = own.get(name) or (f"it requires {below[name]}, whose {own[below[name]]}" if below.get(name) else None)
        if why and row["state"] != "installed":
            row |= {"state": "newer", "why": why}
    return out
