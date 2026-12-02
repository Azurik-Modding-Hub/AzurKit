"""content_pin: the content commit a tree's CI tests with and its files, read from the Azurik-Custom-Content clone
beside the main checkout (Step 4.54c; a module of its own since Step 4.91a). The perf gate (``scripts/perf.py``), the
gate's run (``scripts/fullsuite.py``'s ``content``) and a plain pytest's content readers (``tests/_content.py``) take
it from here. It imports the standard library alone, so a test file that reads the content reaches nothing more
through it: the perf gate's driver and the app it times stay out of those files' plans (``fullsuite.plan``)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

#: Where a tree's CI pins the content commit its tests run with (:func:`content_commit`)
WORKFLOW, PIN = ".github/workflows/tests.yml", re.compile(r"^\s*CONTENT_COMMIT:\s*([0-9a-f]{40})\b", re.M)
#: Azurik-Custom-Content, as tests.yml fetches it: a pinned commit the clone beside lacks is fetched from here into a
#: scratch repository of its own (:func:`content_at`), never into the clone; a transfer under 1000 bytes a second
#: for 60 s ends the fetch, as tests.yml's does (Step 4.52a), in place of the 600 s of its timeout
CONTENT_URL = "https://github.com/Azurik-Modding-Hub/Azurik-Custom-Content.git"
FETCH = ("-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=60", "fetch", "-q", "--depth", "1")


def _git(wt: Path, *args: str) -> str | None:
    done = subprocess.run(["git", "-C", str(wt), *args], capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else None


def clone_of(wt: Path) -> Path | None:
    """The Azurik-Custom-Content clone beside the main checkout, if there is one."""
    common = (_git(wt, "rev-parse", "--path-format=absolute", "--git-common-dir") or "").strip()
    guess = Path(common).parent.parent / "Azurik-Custom-Content" if common else None
    return guess if guess and (guess / "manifest.json").is_file() else None


def content_commit(clone: Path, wt: Path, rev: str | None = None) -> tuple[str, str]:
    """The content commit the tree at ``rev`` of ``wt`` (None: its working tree) is tested with, and how it was
    found: its :data:`WORKFLOW`'s ``CONTENT_COMMIT`` (``pinned``), else, for a tree from before the pin, ``clone``'s
    newest commit on its HEAD's first-parent line at or before that tree's commit (``dated``) (Step 4.54c: a release
    whose built-in booblord isn't the content's refuses to install her)."""
    path = wt / WORKFLOW
    text = (path.read_text(encoding="utf-8") if path.is_file() else None) if rev is None else (
        _git(wt, "show", f"{rev}:{WORKFLOW}"))
    if pin := PIN.search(text or ""):
        return pin.group(1), "pinned"
    date = (_git(wt, "show", "-s", "--format=%cI", rev or "HEAD") or "").strip()
    found = (_git(clone, "log", "-1", "--first-parent", "--format=%H", f"--before={date}", "HEAD") or "").strip()
    if not date or not found:
        raise RuntimeError(f"no content commit of {clone} at or before {rev or 'the worktree'}'s ({date or 'no date'})")
    return found, "dated"


def content_at(clone: Path, commit: str, into: Path) -> Path:
    """The content repository's files at ``commit`` in the new folder ``into``: a ``git archive`` of ``clone``'s
    objects, never its working tree, index or refs; a commit it lacks fetched from :data:`CONTENT_URL` into a
    scratch repository beside ``into`` (deleted once read), as tests.yml fetches it (Step 4.54c)."""
    import tarfile
    source = clone
    into.parent.mkdir(parents=True, exist_ok=True)
    if _git(clone, "cat-file", "-e", f"{commit}^{{commit}}") is None:
        source = into.with_name(f"{into.name}.git")
        for cmd in (["init", "-q", str(source)], ["-C", str(source), *FETCH, CONTENT_URL, commit]):
            subprocess.run(["git", *cmd], check=True, capture_output=True, timeout=600)
    part, tar = into.with_name(f"{into.name}.part"), into.with_name(f"{into.name}.tar")
    part.mkdir()
    try:
        subprocess.run(["git", "-C", str(source), "archive", "--format=tar", "-o", str(tar), commit], check=True,
                       capture_output=True, timeout=600)
        with tarfile.open(tar) as archive:
            archive.extractall(part, filter="data")
        part.rename(into)
    finally:
        tar.unlink(missing_ok=True)
        if source != clone:
            shutil.rmtree(source, ignore_errors=True)
    return into
