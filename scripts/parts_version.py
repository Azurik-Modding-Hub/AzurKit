"""Write ``parts.VERSION`` and its facts pin, ``tests/parts_facts.json``
(Step 4.92c, AZ-882): ``VERSION`` is ``2-`` and the first 12 hex digits of
the sha256 of what a dress runs (``tools/characters/parts.py``): each file of
``parts.SOURCES`` but ``NOT_SOURCES`` (``parts.py``'s own ``VERSION`` line
blanked), each compiled kernel's source a dress calls (``parts.KERNELS``,
in ``native/``) and each release's facts (``parts.FACTS``) through the pin:
of ``parts.ROWS`` the rows the pin names, as they read now, the rest whole
but ``_about``, as canonical JSON (a reflow moves nothing).

The pin is each release's row keys of ``parts.ROWS`` when ``VERSION`` was
last written, and the digest of the other sources then. A dress reads the
facts by asking for a row, and asking for one that isn't there raises, so
no part stands on a row added since (a pack's rows reach only the load
budget's check, ``parts.FACTS``): a pack's new site, function or Europe
address moves nothing, while a pinned row changed or removed, or any source
changed, makes ``VERSION`` stale, and this writes it and the pin whole again
(every row there now), so a source that asks for a new row pins it.

    uv run --locked python scripts/parts_version.py [--check]

``--check`` writes nothing and exits 1 naming what is stale. A stale
``VERSION`` moves every part's key: ``scripts/record_shipped.py --content
CLONE`` and ``scripts/record_goldens.py characters`` record again after it.
``tests/test_characters.py`` holds ``VERSION`` and the pin to this.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Mapping
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))   # this checkout's engine, whichever venv runs it
PIN = Path("tests") / "parts_facts.json"
"""The pin, under a checkout's root."""
ABOUT = ("written by scripts/parts_version.py, never by hand: the facts' rows parts.VERSION reads (those there when it "
         "was written) and the digest of the other sources then")
"""The pin's note."""
_VERSION = re.compile(r'(?m)^VERSION = "[^"\n]*"$')


def _parts():
    from azurkit.tools.characters import parts
    return parts


def files(root: Path = ROOT) -> list[Path]:
    """The code files of ``parts.SOURCES`` under ``root``'s package, but ``parts.NOT_SOURCES``, sorted."""
    parts, package = _parts(), root / "src" / "azurkit"
    found = {p for glob in parts.SOURCES for p in package.glob(glob) if p.is_file() and "__pycache__" not in p.parts}
    return sorted(p for p in found if not any(fnmatch(p.relative_to(package).as_posix(), n) for n in parts.NOT_SOURCES))


def _code(path: Path) -> bytes:
    data = path.read_bytes()
    if path.name == "parts.py" and path.parent.name == "characters":
        return _VERSION.sub('VERSION = ""', data.decode("utf-8")).encode("utf-8")
    return data


def _sources(root: Path) -> str:
    package = root / "src" / "azurkit"
    return "".join([*(f"{p.relative_to(package).as_posix()} {hashlib.sha256(_code(p)).hexdigest()}\n"
                      for p in files(root)),
                    *(f"native/{name} {hashlib.sha256((root / 'native' / name).read_bytes()).hexdigest()}\n"
                      for name in _parts().KERNELS)])


def sources(root: Path = ROOT) -> str:
    """The sha256 of the code files and the kernels' sources under ``root``: the pin's ``sources``."""
    return hashlib.sha256(_sources(root).encode()).hexdigest()


def facts(root: Path = ROOT) -> dict[str, dict]:
    """Each release's facts under ``root``, by its name (``facts.<name>.json``)."""
    package = root / "src" / "azurkit"
    return {p.name.split(".")[1]: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(package.glob(_parts().FACTS))}


def rows(doc: Mapping) -> dict[str, list[str]]:
    """Each of ``parts.ROWS`` that ``doc`` (a release's facts) has, as its row keys, sorted."""
    return {table: sorted(doc[table]) for table in _parts().ROWS if table in doc}


def projection(doc: Mapping, pinned: Mapping) -> dict:
    """What ``VERSION`` reads of ``doc``: of each of ``parts.ROWS`` the rows ``pinned`` names that it holds, as they
    read now, and the rest whole but ``_about``."""
    tables = _parts().ROWS
    return {key: {k: value[k] for k in pinned.get(key, ()) if k in value} if key in tables else value
            for key, value in doc.items() if key != "_about"}


def pin_of(root: Path = ROOT) -> dict:
    """The pin ``root`` gets now: its sources' digest and every row there."""
    return {"sources": sources(root), "rows": {name: rows(doc) for name, doc in facts(root).items()}}


def version(root: Path = ROOT, pin: Mapping | None = None) -> str:
    """``VERSION`` for ``root`` through ``pin`` (``None``: :func:`pin_of`)."""
    pin = pin_of(root) if pin is None else pin
    lines = _sources(root) + "".join(
        f"core/facts.{name}.json " + hashlib.sha256(json.dumps(
            projection(doc, pin["rows"].get(name, {})), sort_keys=True, separators=(",", ":"),
            ensure_ascii=False).encode()).hexdigest() + "\n" for name, doc in facts(root).items())
    return f"2-{hashlib.sha256(lines.encode()).hexdigest()[:12]}"


def read_pin(root: Path = ROOT) -> dict | None:
    """``root``'s pin, or ``None`` when it has none."""
    path = root / PIN
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def held(root: Path = ROOT) -> str:
    """``parts.VERSION`` as ``root``'s ``parts.py`` holds it."""
    found = _VERSION.search((root / "src/azurkit/tools/characters/parts.py").read_text(encoding="utf-8"))
    return found.group().split('"')[1] if found else ""


def stale(root: Path = ROOT) -> list[str]:
    """What is stale under ``root``, each named: the pin missing, its sources not these (a source changed since it
    was written), a pinned row gone, ``VERSION`` not the digest through it; ``[]`` when they hold."""
    pin = read_pin(root)
    if pin is None:
        return [f"{PIN.as_posix()}: missing"]
    out = []
    if pin.get("sources") != sources(root):
        out.append(f"{PIN.as_posix()}: a source changed since it was written")
    for name, doc in facts(root).items():
        for table, keys in pin["rows"].get(name, {}).items():
            if lost := sorted(set(keys) - set(doc.get(table, {}))):
                out.append(f"{PIN.as_posix()}: {name}'s {table} {', '.join(lost[:3])}"
                           + (f" and {len(lost) - 3} more" if len(lost) > 3 else "") + " gone")
    if (got := held(root)) != (want := version(root, pin)):
        out.append(f"parts.VERSION {got!r}, not {want!r}")
    return out


def write(root: Path = ROOT) -> str:
    """Write the pin whole (every row there now) and ``VERSION`` through it under ``root``; the new ``VERSION``."""
    pin = pin_of(root)
    (root / PIN).write_text(json.dumps({"_about": ABOUT, **pin}, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                            newline="\n")   # "\n" on every host: the digest reads parts.py's bytes back
    new = version(root, pin)
    path = root / "src/azurkit/tools/characters/parts.py"
    path.write_text(_VERSION.sub(f'VERSION = "{new}"', path.read_text(encoding="utf-8"), count=1), encoding="utf-8",
                    newline="\n")
    return new


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 naming what is stale")
    args = parser.parse_args(argv)
    if not (why := stale()):
        print(f"parts.VERSION {held()!r} and {PIN.as_posix()} hold")
        return 0
    if args.check:
        print("\n".join([*why, "run scripts/parts_version.py"]), file=sys.stderr)
        return 1
    old, new = held(), write()
    print(f"parts.VERSION {old!r} -> {new!r}, {PIN.as_posix()} written: now scripts/record_shipped.py --content CLONE "
          "and scripts/record_goldens.py characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
