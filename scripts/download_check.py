"""The Windows app as a player gets it from a browser (AZ-860, D1361): its zip marked with Windows' mark of the web
(a ``Zone.Identifier`` stream, ZoneId 3), extracted into a fresh folder and every file it held marked, as Explorer's
Extract All leaves it, then ``AzurKit.exe`` in its smoke mode (``azurkit.app.dotnet.SMOKE``: the clearing, .NET's
load and one JSON line; no window, message or server), four times, each on a fresh marked copy (:data:`RUNS`):

1. as shipped: .NET loads and the mark is off its assemblies after. What a player gets.
2. the clearing alone (``AzurKit.exe.config`` and its mark removed): .NET loads, and the mark is off its assemblies.
   The clearing runs before the first load of .NET and is enough without the config (run 1 would pass on the config
   alone even had the clearing come after the load).
3. the config alone (the clearing off, ``dotnet.NO_UNBLOCK``): .NET loads with every mark kept. The config is enough
   where the clearing can't take a mark off (a read-only or protected install).
4. neither, the control (the clearing off and the config removed): .NET is refused, and the app says so in plain
   words with ``dotnet.FAILED``, never a traceback. It shows this computer refuses a marked assembly as the player's
   did, so runs 2 and 3 test something and the check never passes without testing anything.

    uv run --locked python scripts/download_check.py APP_OR_ZIP [--timeout S]

APP_OR_ZIP is the frozen app's folder (``freeze.py``'s ``DIST/AzurKit``), zipped here as the release zips it
(``shutil.make_archive``), or that zip. Windows only, whose NTFS keeps the mark. It prints each run's line and exits
1 on a miss. CI's Windows legs run it on the zip they just made (``apps.yml``, ``release.yml``), and
``tests/test_hosts.py`` on its frozen app, in every push's pure tier.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Callable
from pathlib import Path

from azurkit.app import dotnet

MARK = b"[ZoneTransfer]\r\nZoneId=3\r\n"
"""What a browser writes in a download's ``Zone.Identifier`` stream (3: the Internet zone), and Extract All in the
stream of each file it extracts."""
NAME = "AzurKit"
TIMEOUT = 300.0   # s a run may take


@dataclasses.dataclass(frozen=True)
class Run:
    """A run of the smoke mode on a fresh marked copy: whether the app clears the mark and keeps its config, and the
    line's verdict (``dotnet``) and the exit it must give."""
    name: str
    unblock: bool
    config: bool
    dotnet: str
    code: int


RUNS = (Run("as shipped", True, True, "loaded", 0),
        Run("the clearing alone", True, False, "loaded", 0),
        Run("the config alone", False, True, "loaded", 0),
        Run("neither, the control", False, False, "failed", dotnet.FAILED))


@dataclasses.dataclass(frozen=True)
class Result:
    """What a run gave: its exit (None: no answer in time), its line (None: none) and what it missed."""
    run: Run
    code: int | None
    line: dict | None
    missed: list[str]


def mark(path: Path) -> None:
    """Mark ``path`` as a download: :data:`MARK` in its stream."""
    with open(f"{path}{dotnet.ZONE}", "wb") as stream:
        stream.write(MARK)


def zipped(target: Path, work: Path) -> Path:
    """``target``, a folder (the frozen app's), zipped in ``work`` as the release zips it; a zip as it is."""
    if target.is_dir():
        return Path(shutil.make_archive(str(work / target.name), "zip", target.parent, target.name))
    return target


def downloaded(archive: Path, into: Path) -> Path:
    """``archive`` as a browser and Extract All leave it in ``into`` (made here): copied there and marked, extracted
    beside it and each file it held marked; the app's folder. Refuses a file system that kept no mark."""
    into.mkdir(parents=True)
    shutil.copyfile(archive, copy := into / archive.name)
    mark(copy)
    with zipfile.ZipFile(copy) as opened:
        opened.extractall(into / "x")
    files = [path for path in (into / "x").rglob("*") if path.is_file()]
    for path in files:
        mark(path)
    with open(f"{files[0]}{dotnet.ZONE}", "rb") as stream:   # read back
        if stream.read() != MARK:
            raise SystemExit(f"{files[0]}: this file system kept no mark of the web, so nothing here is tested")
    return into / "x" / NAME


def smoked(app: Path, run: Run, timeout: float, runner: Callable[..., subprocess.CompletedProcess]) -> Result:
    """``run`` on ``app``, a marked copy: its config removed with its mark unless it keeps it, ``AzurKit.exe`` in the
    smoke mode (the clearing off unless it clears), then its line and its assemblies' marks held to what ``run``
    wants."""
    if not run.config:   # its mark first: off Windows the tests' marks are files of the stream's name
        config = app / f"{NAME}.exe.config"
        for path in (f"{config}{dotnet.ZONE}", str(config)):
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)
    env = {key: value for key, value in os.environ.items() if key != dotnet.NO_UNBLOCK} | {dotnet.SMOKE: "1"}
    if not run.unblock:
        env[dotnet.NO_UNBLOCK] = "1"
    try:
        done = runner([str(app / f"{NAME}.exe")], capture_output=True, encoding="utf-8", errors="replace", env=env,
                      cwd=app, timeout=timeout)
    except subprocess.TimeoutExpired:
        return Result(run, None, None, [f"no answer in {timeout:g} s"])
    try:
        line = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        tail = (done.stderr.strip().splitlines() or ["nothing"])[-1]
        return Result(run, done.returncode, None, [f"no line (its stderr ended: {tail})"])
    missed = []
    if (line.get("dotnet"), done.returncode) != (run.dotnet, run.code):
        missed.append(f"wanted .NET {run.dotnet} and exit {run.code}")
    assemblies = dotnet.dlls(app / "_internal")
    still = sum(map(dotnet.marked, assemblies))
    if not assemblies:
        missed.append("it holds none of the window's .NET assemblies")
    elif run.unblock and (still or line.get("unblocked", 0) < len(assemblies)):
        missed.append(f"the clearing left the mark on {still} of its {len(assemblies)} .NET assemblies "
                      f"and cleared {line.get('unblocked')} files")
    elif not run.unblock and (still != len(assemblies) or line.get("unblocked") != 0):
        missed.append("the mark went from its .NET assemblies with the clearing off")
    if run.dotnet == "failed" and str(line.get("message")).split("\n\n")[:3] != [dotnet.WHY, dotnet.MARKED,
                                                                                    dotnet.BROWSER]:
        missed.append("its message isn't the plain one for a download Windows blocked")
    return Result(run, done.returncode, line, missed)


def check(target: Path, work: Path, timeout: float = TIMEOUT,
          runner: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> list[Result]:
    """:data:`RUNS` on ``target`` (the app's folder or zip), each in a folder of ``work`` it removes after; ``runner``:
    how to run a program (``subprocess.run``'s form). Prints each run's line and what it missed."""
    archive, results = zipped(target, work), []
    for number, run in enumerate(RUNS, 1):
        result = smoked(downloaded(archive, work / str(number)), run, timeout, runner)
        shutil.rmtree(work / str(number), ignore_errors=True)
        print(f"{run.name}: exit {result.code}, {json.dumps(result.line)}"
              + "".join(f"\n  missed: {miss}" for miss in result.missed), flush=True)
        results.append(result)
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target", type=Path, help="the frozen app's folder (DIST/AzurKit), or its zip")
    ap.add_argument("--timeout", type=float, default=TIMEOUT, help=f"seconds a run may take (default {TIMEOUT:g})")
    args = ap.parse_args(argv)
    if sys.platform != "win32":
        raise SystemExit("the download check runs on Windows alone, whose NTFS keeps the mark of the web")
    with tempfile.TemporaryDirectory(prefix="azurkit-download.", ignore_cleanup_errors=True) as work:
        results = check(args.target.resolve(), Path(work), args.timeout)
    return 1 if any(result.missed for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
