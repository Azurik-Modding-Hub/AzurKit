"""fullsuite: AzurKit's suite for one worktree, under a lock, in the
background, with a receipt (the twin of Modkit's ``fullsuite``).

    uv run --locked python scripts/fullsuite.py WORKTREE [--changed] [--base REF] [--perf-later [--perf-now]]
                                                [--wait SECS] [--force]
    uv run --locked python scripts/fullsuite.py WORKTREE --status [--changed] [--base REF] [--perf-later]

It first runs the lint files (:data:`LINT`) in the foreground. A failure
prints their output and queues nothing (no receipt, exit 1). The run then
detaches: it waits for the suite lock (``<receipts>/lock``), runs ``nice -n 10 uv
run --locked pytest`` in the worktree on :data:`WORKERS` workers (pytest-xdist's
``--dist loadgroup``; beside another run's flake or perf stage under macOS's
utility clamp at nice 19, :func:`beside`), killed after :func:`cap` seconds
(:data:`CAP`, more on a loaded host), and writes ``<receipts>/suite-<key>.meta``
(JSON) and ``.log``, whose tail lists the slowest tests. The script prints
the key and the meta's path; Modkit's ``waitfor`` reads that path too.
``--wait SECS`` waits up to SECS seconds. Its exit codes: 0 passed, 1 failed,
3 still running. On 3, issue the same command again: it rejoins the run.

``--changed`` runs only the test files that the worktree's changes against
``main`` (or ``--base``) pick (:func:`plan`), plus :data:`SMOKE`: the lint
files (the agent files' among them, whose scan of every tracked file for a
home path reads whatever a change touches) and the gate's test, whose USA
and Europe cases make every receipt show both tiers run (D26). A change in a folder the tests read by path
(:data:`DATA`: the goldens, the workflows, the kernels) picks its readers, and so does any other file that isn't
Python: the test files reaching a module that names it (:func:`namers`), or, under ``devkit/<area>/``, reaching
that package, and a move of ``tests.yml``'s content pin (``CONTENT_COMMIT``) every test file that reads the
content (:func:`pinned`). Only what every session runs
(:func:`graph_of`'s ``every_run``: conftest's and its plugins' top levels and hooks and all they reach) or a path no
rule covers and no module names makes it the whole suite; what only a conftest fixture runs picks the tests that
take it, and so does a change to such a module (conftest too) in functions only fixtures or tests call
(:func:`narrowed`). The meta's ``mode`` says which. A changed-area run drives the page in
:data:`CHANGED_BROWSERS` alone (``--browsers``, ``tests/conftest.py``), a
whole one in every browser (D970); the meta's ``browsers`` says which.

Once a changed-area run's pytest passes, its flake stage (Step 4.4dx2,
:func:`flake_stage`) runs each test function the changes add or edit
(:func:`edited_tests`: a changed ``def test*``, not a helper)
:data:`FLAKE_RUNS` times slowed toward CI's runners' pace (:func:`slowed`), under the
perf lock and within :data:`FLAKE_CAP`, copying the wheel and database the
run built (its build cache, ``<meta>.cache``): a test that reaches no
module- or session-scoped fixture of the suite's own (the images' paths aside)
all its runs in the first run's session (Step 4.4dx12,
``scripts/flake_repeat.py``), the others a session a run; a failure fails the receipt
with the test, the run and its output's tail, as does a case with no
passing run by the cap, and the receipt's ``flake`` block keeps the tests,
runs, each run's wall time and slowing. A whole run has none.

Two locks (D1215's P2): a run holds the suite lock for its pytest alone. Once
pytest passes, a run with a flake or perf stage takes the perf lock
(``<receipts>/perf.lock``, :data:`PERF_LOCK`; only a holder of the suite lock
takes it, so a pytest that starts while it is free has it free to its end)
and only then lets the suite lock go: the next run's pytest starts beside
those stages, under macOS's utility clamp at nice 19 (nice 19 elsewhere) while
another run holds the perf lock, so the measured stage keeps the cores.

Once pytest (and a flake stage) passes, the perf stage runs under the perf lock (D981,
``scripts/perf.py``): the player-facing ops the changes reach (perf.py's
``select``) in the app and the site in WebKit, or on main's own head every
op in every profile and browser; at nice 10, started once the
normal-priority load is under :data:`perf.LOAD_LINE` (it waits, and the
receipt's ``perf`` block says how long). A run whose changes reach no op
has no perf stage. Its timings are advisory (D1170): an op over its budget,
past 1 s with no progress, whose page froze or that the last release never
measured and errs is a perf-debt row (the block's ``debt``, printed and
appended to ``perf-debt.jsonl`` beside the receipts, :func:`ledger`), and the
block fails only on a clear regression against the last release's run
(:func:`release_reference`, ``perf.py --reference``: an op over its budget
and slower than there, or one it measured that errs), a memory peak, a
native failure or a list that grows (``perf.blocking``, which the receipt's
status and ``scripts/land.py`` read).

``--perf-later`` (the landing queue's, D1215's P1: one perf stage a batch)
runs pytest and the flake stage and leaves the perf stage ``deferred`` (the
receipt's ``perf``): its key names no selection, which is made against
``main`` when the stage runs, so a batch's entries share one perf stage.
``--perf-later --perf-now`` on the same tree runs that receipt's deferred
stage alone, its selection what the changes against main's head reach then
(``perf_base``, :func:`perf_now`); its block then covers each receipt of the
batch whose head it holds (``scripts/land.py``'s ``cover_for``). A deferred
receipt's status is 0, but ``land.py`` lands a ``src/`` or ``web/`` stack on it
only with a later receipt's perf block covering it.

Every pytest run (the gate's and the flake stage's) installs the content CI
tests with (Step 4.58b, :func:`content`): unless ``$AZURKIT_CONTENT_SOURCE``
is set, Azurik-Custom-Content at the commit the worktree's own tests.yml pins
(``CONTENT_COMMIT``), a ``git archive`` of the clone beside the main checkout
unpacked beside the receipt (``<meta>.content``, removed before and after),
never the clone's working tree; the log's first line names it, and a commit
the clone lacks and can't be fetched ends the run ``error``, naming it, no
pytest run.

Every pytest run (the gate's and the flake stage's) reruns a failed test
once (``tests/_rerun.py``, D1170): one that passes its rerun is flaky, kept
in the receipt's ``flakes`` and appended to ``flakes.jsonl`` beside the
receipts, and the run passes; one that fails twice fails it.

No run waits in flock's line for the suite lock (D1222): macOS hands a
released flock to its first waiter in the order they blocked, so a seat's
window (``$EV/tools/window``) waited behind every run queued before it. A
queued run tries the lock every :data:`POLL` seconds and takes a free one
only on its turn (:func:`turn`): it is the oldest live queued run, and it
yields to a window that waits for the lock (:data:`WANTS`) while a run took
the lock last (:data:`TURN`, :func:`last`), so a gate and a window seat
alternate; with none waiting on the other side either goes at once.

The key is built from HEAD, a hash of the uncommitted diff and the untracked
files, the base, the mode, the selection, a changed-area run's browsers and
the perf stage's arguments. When the lock comes, the run checks HEAD and
that hash again (:func:`stale`): a tree that moved while it waited (the
landing queue rebased the lane, say) ends it ``stale``, with no pytest and
exit 1; run the command again, on its new key.
A passing receipt with the same key is reused; ``--force`` runs again.
Receipts live in ``$AZURKIT_RECEIPTS``, else in ``azurkit-receipts/`` in the
repository's common git dir, shared by its worktrees. ``scripts/land.py``
reads them. Stdlib only; the run itself (:func:`runner`) is macOS and Linux's
(it locks with ``fcntl``, imported there, so the planning and receipt code the
tests import loads on Windows too, Step 4.4ci2).
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content_pin  # noqa: E402
import perf  # noqa: E402
import web_tools  # noqa: E402

#: The agent files' test reads every tracked text file (a home path, an ``$EV`` cite), whatever changed (a doc, a
#: workflow, a kernel, a comment), and the agent files themselves, which a docs-only change edits.
LINT = ("tests/test_contracts.py", "tests/test_leak_guard.py", "tests/test_agent_files.py")
SMOKE = (*LINT, "tests/test_gate.py")   # every changed-area run's; test_gate reads both images
CAP = 1800        # a run's cap on a host whose load is at most its CPU count (cap()): ~3x a whole run on 8 workers
CAP_SCALE = 2.0   # and at most this many times it, on a loaded one
DURATIONS = "--durations=12"   # the slowest tests, at the log's end (never in the keyed pytest_args)
WORKERS = 8   # pytest-xdist's workers; --dist loadgroup keeps a group (tests/conftest.py's) on one (D991)
FINAL = {"done", "capped", "error", "stale"}   # stale: its tree moved while it waited for the lock (stale())
PERF_LOCK = "perf.lock"   # the flake and perf stages' lock beside the suite's, "lock" (P2, D1215)
PERF_CAP = 4 * 3600    # the perf stage's cap (main's full record times every op in every profile)
PERF_STOP = 120        # how long perf.py, stopped at its cap, has to delete its scratch and quit what it started
PERF_WAIT = 3 * 3600   # how long it waits for the load to fall under perf.LOAD_LINE
WHOLE = {"pyproject.toml", "uv.lock", ".python-version", "tests/conftest.py", "tests/skip_allowlist.toml"}
#: Every run loads them (conftest and its pytest_plugins): what a session runs of them is whole (:func:`graph_of`).
SESSION = {"tests.conftest", "tests._byte_safe", "tests._rerun", "scripts.ci_shards"}
CONFTEST = "tests.conftest"   # its fixtures run only for the tests that take them: graph()'s "tests.conftest::NAME"
PY_DIRS = ("src", "scripts", "tests", "devkit", "nativekit", "shimkit", "assets")   # every tracked .py's but the root's
WHEEL = "tests/test_wheel.py"                      # builds the wheel from every file under src/ and installs it
#: Where a gitignored file on disk is one the run may read and HEAD lacks (a fixture whose folder ``git add`` staged
#: nothing of: ``*.xbr``, ``*.sav``, ``gamedata/``), so its tree isn't clean (:func:`snapshot`), but what tools write.
IGNORED_ROOTS = (*PY_DIRS, "web", "native")
TOOL_WRITTEN = re.compile(r"(^|/)(__pycache__|\.pytest_cache|\.import_linter_cache)/|\.py[cod]$|(^|/)\.DS_Store$"
                          r"|^src/azurkit/tools/randomizer/shipped/")   # .gitignore's: Python's, the tools', the db's
#: The test files that run every module under src/ outside the import graph: the wheel's, and those whose tests
#: take the pyodide, browser or frozen_app fixture (the wheel under Pyodide, the site in a browser, the frozen app).
SRC_TESTS = (WHEEL, "tests/test_characters.py", "tests/test_hosts.py", "tests/test_native.py",
             "tests/test_randomizer.py", "tests/test_service_worker.py", "tests/test_site.py")
DOCS = (".md", ".txt")
ABOUT = "tests/test_site.py::test_the_page_opens_dark_with_its_areas_tabs_the_packs_in_groups_and_build_always_in_view"
#: A path's own tests (a folder's ends in "/"), what reads it outside the import graph, every rule it matches: the
#: page (web/) is the site's, its service worker's, the app's (it serves it and freezes it in) and the favicons'; the
#: shipped pictures and the page's hasher are also the test that holds each to a fresh build of it (the Tracker's
#: maps, the Characters tab's pictures, ``nativekit``'s md5.wasm); the About tab restates LICENSE and NOTICE.md, and
#: the wheel carries them and README.md (pyproject's license-files and readme). A module run as a program by its path
#: (``tests/_static.py``, the site tests' file server) is read by graph() as an import.
RULES = (("web/", ("tests/test_site.py", "tests/test_service_worker.py", "tests/test_hosts.py", "tests/test_icon.py")),
         ("web/art/", ("tests/test_art.py::test_the_shipped_maps_are_what_the_tracker_draws_from_each_image",)),
         ("web/characters/",
          ("tests/test_characters.py::test_the_shipped_species_and_pictures_are_what_each_image_gives",)),
         ("web/md5.wasm", ("tests/test_native.py::test_nativekit_rebuilds_each_committed_library_to_its_bytes",)),
         ("LICENSE", (ABOUT, WHEEL)), ("NOTICE.md", (ABOUT, WHEEL)), ("README.md", (WHEEL,)))
#: The folders the tests read by path, not by import: AzurKit's goldens, the workflows, the kernels' C sources
#: (``nativekit`` builds them) and the libraries built from them (``azurkit.core.native`` loads them). Each is named
#: by the modules that hold its last name as a string (``ROOT / "tests" / "goldens"``: ``scripts/record_goldens.py``),
#: so a change in it picks the test files that reach one of them (:func:`graph`).
DATA = ("tests/goldens/", ".github/", "native/", "src/azurkit/core/_native/")
CHANGED_BROWSERS = ("chromium",)   # a changed-area run's (D970: a whole run drives the page in every browser)
SUMMARY = re.compile(r"^=+ (\d+ (?:passed|failed|errors?|skipped|deselected).*? in [\d.]+s.*?) =+$", re.M)
TIER = re.compile(r"^(vanilla|europe): (\d+) run$", re.M)
PYTEST = ("uv", "run", "--locked", "pytest")   # the worktree's own pytest (uv finds its environment)
FLAKES = "AZURKIT_FLAKES"   # tests/_rerun.py's: the file a run appends each test that passed its rerun to
CONTENT = "AZURKIT_CONTENT_SOURCE"   # sdk.SOURCE_ENV: where the tests install content from (:func:`content`)
#: The tests' one content source (Step 4.91a), a module: every test file that reads Azurik-Custom-Content reaches it,
#: so a stack that moves tests.yml's pin (``content_pin.PIN``) is planned as a change to it too (:func:`pinned`); its
#: path here would read as a program this module runs (:func:`_runs`), which picks this module's importers
CONTENT_TESTS = "tests._content"
FLAKE_LEDGER, DEBT_LEDGER = "flakes.jsonl", "perf-debt.jsonl"   # kept beside the receipts, a row a flake or debt
#: The flake stage (Step 4.4dx2): most lost CI rounds were tests a stack had just added or edited that failed only on
#: CI's slow runners, so a changed-area run runs each such test again and again at their pace.
FLAKE_RUNS = 5      # one failing a try in three passes all five 55 % of the time ((8/9)^5: a run reruns a failure once,
#                     tests/_rerun.py, as CI's does); a run is a pytest start
#: The plugin that runs a test FLAKE_RUNS times in one session (``--flake-runs``), from the worktree (Step 4.4dx12):
#: each case ``<id>[<its parameters>-flake-run-K]`` (:data:`REPEATED`), for a test that reaches no fixture of the
#: suite's own wider than a test (``flake_repeat.starts_nothing_once``); the others keep a pytest start a run.
REPEAT = ("-o", "pythonpath=.", "-p", "scripts.flake_repeat")
REPEATED = re.compile(r"(\[|-)flake-run-(\d+)\]$")
FLAKE_WORKERS = 3   # tests.yml runs the pure tier, the page's tests in it, on 3 workers on CI's Windows and Linux
FLAKE_LOOPS = 4     # busy loops at nice 10 beside taskpolicy -b: the pure tier so took 39 min here, CI's 36 (4.4ci27)
FLAKE_UTILITY_LOOPS = 12  # busy loops in its class beside the utility clamp: about CI's Intel pace at load 60 (4.4dx4)
FLAKE_QUIET = 3.0   # s: PROBE's most under taskpolicy -b for a run to start under it (slowed(); Step 4.4dx4)
PROBE = "for _ in range(600):\n    sum(range(200000))\n"   # 0.86 s here at nice 10 on an idle performance core
FLAKE_CAP = 840     # the stage's wall: a run still going at it is ended, and none starts its longest so far won't fit in
FLAKE_MANY = 20     # past this many tests, five runs can't fit the cap: each runs once, slowed, and the receipt says so
FLAKE_TAIL = 40     # a failing run's last lines in the receipt, each cut at 240 characters
FAILED = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.M)
#: A case's outcome in a verbose run's output, as xdist's workers print it (``[gw0] [ 50%] PASSED t.py::t[x]``) or
#: pytest alone (``t.py::t[x] PASSED [ 50%]``); a case's id may hold spaces (``t.py::t[a linked folder]``).
OUTCOME = re.compile(r"^\[gw\d+\] \[ *\d+%\] (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS) (\S+::.*?) *$"
                     r"|^(\S+::.*?) (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b", re.M)
#: The group a worker under ``--dist loadgroup`` adds to an xdist group's case id (``t.py::t[x]@frozen_app``,
#: ``tests/conftest.py``), which its collection without workers doesn't: past the id's last ``]``, ``/`` or ``:``,
#: or, in ``-rfE``'s summary, which reads a parametrized one's group as its parameters' (``t.py::t[x]@frozen_app]``),
#: past a ``]`` up to the last ``]``.
GROUP = re.compile(r"@[^@\[\]/:]*$|(?<=\])@[^@\[\]/:]*\]$")
#: A busy loop that ends itself once its runner is gone or at its deadline, so none outlives a killed run.
LOOP = ("import os, time\nparent, end = os.getppid(), time.time() + {secs}\n"
        "while os.getppid() == parent and time.time() < end:\n    sum(range(100000))\n")


def git(wt: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(wt), *args], capture_output=True, text=True, encoding="utf-8",
                          check=check).stdout   # Windows' code page can't read the log's UTF-8 (Step 4.4dx1)


def receipts(wt: Path) -> Path:
    if env := os.environ.get("AZURKIT_RECEIPTS"):
        return Path(env)
    return Path(git(wt, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "azurkit-receipts"


def module_of(rel: str) -> str | None:
    """The module a repository path holds (``src/azurkit/core/gate.py`` ->
    ``azurkit.core.gate``), or ``None`` for a file that isn't Python."""
    if not rel.endswith(".py"):
        return None
    parts = rel.removeprefix("src/").removesuffix(".py").split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _roots(source: str | ast.AST | list) -> list:
    return [ast.parse(source)] if isinstance(source, str) else source if isinstance(source, list) else [source]


def _base(node: ast.ImportFrom, module: str | None, package: bool) -> str | None:
    """The module a ``from ... import`` names, a relative one resolved against
    ``module`` (``package``: an ``__init__``), or None when it can't be."""
    if not node.level:
        return node.module
    if module is None:
        return None
    parts = module.split(".")[:None if package else -1]
    parts = parts[:len(parts) - node.level + 1]
    return ".".join([*parts, *([node.module] if node.module else [])]) or None


def imports(source: str | ast.AST | list, module: str | None = None, package: bool = False) -> set[str]:
    """Every module a Python source (or its nodes) imports, its parent packages
    included; a relative import resolved against ``module`` (:func:`_base`)."""
    names = set()
    for node in (n for root in _roots(source) for n in ast.walk(root)):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and (base := _base(node, module, package)):
            names |= {base, *(f"{base}.{alias.name}" for alias in node.names)}
    return {".".join(name.split(".")[:i]) for name in names for i in range(1, name.count(".") + 2)}


def reads(source: str | ast.AST) -> set[str]:
    """Each of :data:`DATA`'s folders a Python source names: one of its
    string constants is the folder's last name (``"goldens"``)."""
    names = {node.value for root in _roots(source) for node in ast.walk(root) if isinstance(node, ast.Constant)}
    return {folder for folder in DATA if folder.rstrip("/").rpartition("/")[2] in names}


def _texts(tree: ast.AST) -> frozenset[str]:
    """The strings a source holds, its docstrings aside (they tell, they read nothing)."""
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    return frozenset(node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs)


def _runs(texts: frozenset[str], rel: str) -> set[str]:
    """The modules a source (its :func:`_texts`) runs as programs by their
    paths: a string (no space) that is a Python file's path, ends in "/" and
    it, or is the name of one beside it (``Path(__file__).with_name("_static.py")``),
    whether or not the file is there (a deleted one's users still name it). A
    test file named so is pytest's to run, not a program."""
    folder, out = rel.rpartition("/")[0], set()
    for text in texts:
        if text and not any(c.isspace() for c in text):
            ends = {text, *(text[i + 1:] for i, c in enumerate(text) if c == "/"), f"{folder}/{text}".lstrip("/")}
            out |= {m for o in ends if o != rel and (m := module_of(o)) and not m.startswith("tests.test_")}
    return out


def _chains(nodes: list) -> set[str]:
    """The names the nodes read, each whole (``web_tools.missing``,
    ``close_browser``, ``web_tools`` when the module itself is passed on)."""
    walked = [n for root in nodes for n in ast.walk(root)]
    inner, out = {id(n.value) for n in walked if isinstance(n, ast.Attribute)}, set()
    for n in walked:
        if isinstance(n, (ast.Attribute, ast.Name)) and id(n) not in inner:
            parts = []
            while isinstance(n, ast.Attribute):
                parts, n = [n.attr, *parts], n.value
            if isinstance(n, ast.Name):
                out.add(".".join([n.id, *parts]))
    return out


def _main_guard(node: ast.stmt) -> bool:
    """``if __name__ == "__main__":``."""
    return (isinstance(node, ast.If) and isinstance(t := node.test, ast.Compare) and isinstance(t.left, ast.Name)
            and t.left.id == "__name__" and len(t.comparators) == 1 and isinstance(t.comparators[0], ast.Constant)
            and t.comparators[0].value == "__main__")


DYNAMIC = {"globals", "vars", "locals", "eval", "exec", "sys.modules"}   # a function reading one runs its module's all


def _scope(tree: ast.Module, module: str, package: bool) -> dict:
    """A module's parts for :func:`_reach`: what its top level imports and reads
    (its classes whole, its functions' decorators and defaults), each top-level
    function's own imports and reads, and the names its imports bind."""
    aliases: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):   # "import a.b" binds a, "import a.b as c" binds c to a.b
            for a in node.names:
                aliases.setdefault(a.asname or a.name.partition(".")[0], set()).add(
                    a.name if a.asname else a.name.partition(".")[0])
        elif isinstance(node, ast.ImportFrom) and (base := _base(node, module, package)):
            for a in node.names:
                aliases.setdefault(a.asname or a.name, set()).add(f"{base}.{a.name}")
    top, funcs = [], {}
    for node in tree.body:
        if _main_guard(node):   # its program's, not run on import
            continue
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            top.append(node)
            continue
        top += [*node.decorator_list, *node.args.defaults, *filter(None, node.args.kw_defaults)]
        marks = [d.func if isinstance(d, ast.Call) else d for d in node.decorator_list]
        autouse = any(isinstance(d, ast.Call) and any(k.arg == "autouse" and not (isinstance(k.value, ast.Constant)
                      and k.value.value is False) for k in d.keywords) for d in node.decorator_list)
        funcs[node.name] = {"imports": imports(node.body, module, package), "chains": _chains(node.body),
                            "decorated": bool(marks),
                            "params": {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)},
                            "fixture": not autouse and any(c == "fixture" or c.endswith(".fixture")
                                                           for c in _chains(marks))}
    return {"imports": imports(top, module, package), "chains": _chains(top), "funcs": funcs, "aliases": aliases}


def _resolve(scopes: dict, module: str, chain: str, depth: int = 0) -> list[tuple[str, str | None]]:
    """What ``chain`` read in ``module`` names: ``(module, function)``,
    ``(module, "*")`` for a module passed on whole, ``(module, None)`` for
    anything else of one (a class, a value: its top level)."""
    head, _, rest = chain.partition(".")
    if head in scopes[module]["funcs"]:
        return [(module, head)]
    out = []
    for target in scopes[module]["aliases"].get(head, ()) if depth < 8 else ():
        full = [*target.split("."), *filter(None, rest.split("."))]
        if found := next((i for i in range(len(full), 0, -1) if ".".join(full[:i]) in scopes), None):
            mod = ".".join(full[:found])
            out += [(mod, "*")] if found == len(full) else [
                (mod, None), *_resolve(scopes, mod, ".".join(full[found:]), depth + 1)]
    return out


def _reach(scopes: dict, modules=(), units=(), seen: tuple = (frozenset(), frozenset())) -> tuple[set, set]:
    """``(modules, functions)`` a run executes from ``modules`` (imported) and
    ``units`` (called), past ``seen``: an imported module runs its top level, its
    pytest hooks and its decorated functions (but conftest's fixtures), a called
    function its imports and every function and module it names."""
    seen_m, seen_u = set(seen[0]), set(seen[1])
    todo = [("m", m) for m in modules] + [("u", u) for u in units]
    while todo:
        kind, item = todo.pop()
        if kind == "m":
            for name in (".".join(item.split(".")[:i]) for i in range(1, item.count(".") + 2)):
                if name in seen_m:
                    continue
                seen_m.add(name)
                if (s := scopes.get(name)) is None:
                    continue
                todo += [("m", m) for m in s["imports"]]
                todo += [("u", u) for c in s["chains"] for u in _resolve(scopes, name, c)]
                todo += [("u", (name, f)) for f, fn in s["funcs"].items() if f.startswith("pytest_") or f in (
                    "__getattr__", "__dir__") or fn["decorated"] and not (name == CONFTEST and fn["fixture"])]
        elif item not in seen_u:
            seen_u.add(item)
            mod, f = item
            todo.append(("m", mod))
            if mod not in scopes or f is None:
                continue
            every = scopes[mod]["funcs"]
            if f == "*" or (fn := every.get(f)) is None:
                todo += [("u", (mod, g)) for g in every] if f == "*" else []
                continue
            todo += [("m", m) for m in fn["imports"]]
            todo += [("u", u) for c in fn["chains"] for u in _resolve(scopes, mod, c)]
            todo += [("u", (mod, g)) for g in every] if fn["chains"] & DYNAMIC else []
    return seen_m, seen_u


def _names(tree: ast.AST, fixtures: set[str]) -> set[str]:
    """The conftest fixtures a source may take: a parameter or a string of that
    name, or where it asks for one by a name it computes, each the name may be
    (``request.getfixturevalue(f"{release}_iso")``: those ending in ``_iso``;
    one with no constant ends: every one)."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.add(node.value)
        elif isinstance(node, ast.Call) and isinstance(call := node.func, ast.Attribute) \
                and call.attr == "getfixturevalue":
            for arg in (a for a in node.args if not isinstance(a, ast.Constant)):
                parts = arg.values if isinstance(arg, ast.JoinedStr) and arg.values else [None]
                ends = [v.value if isinstance(v, ast.Constant) else "" for v in (parts[0], parts[1:] and parts[-1])]
                found |= {f for f in fixtures if f.startswith(ends[0]) and f.endswith(ends[-1])
                          and len(f) >= len(ends[0]) + len(ends[-1])}
    return found & fixtures


class Graph(dict):
    """:func:`graph_of`'s ``{module: what it uses}``; :attr:`every_run`: the
    modules (and DATA folders) every run's session executes or reads, whatever
    tests it selects; :attr:`session_units`: the ``(module, function)`` it calls;
    :attr:`fixture_units`: each other one a conftest fixture calls, to the
    fixtures (``tests.conftest::NAME``) that do; :attr:`texts`: each module's
    strings (:func:`_texts`), which :func:`namers` reads."""
    every_run: frozenset[str] = frozenset()
    session_units: frozenset[tuple[str, str]] = frozenset()
    fixture_units: dict[tuple[str, str], set[str]]
    texts: dict[str, frozenset[str]]


def graph_of(files: dict[str, str]) -> Graph:
    """``{module: the modules it imports or runs by path, the DATA folders it
    reads and the conftest fixtures it may take}`` over ``files`` (``{path:
    source}``). A conftest fixture is a module of its own
    (``tests.conftest::NAME``) using what only it runs: its body's imports and
    the functions it names, past the session's. :attr:`Graph.every_run` is what
    :data:`SESSION`'s modules run as each session loads them (:func:`_reach`):
    conftest's and its plugins' top levels, what those import, their hooks and
    the functions and modules those name, however deep."""
    mods = {rel: module_of(rel) for rel in files}
    trees = {rel: ast.parse(text) for rel, text in files.items()}
    scopes = {mods[rel]: _scope(tree, mods[rel], rel.endswith("__init__.py")) for rel, tree in trees.items()}
    texts = {mods[rel]: _texts(tree) for rel, tree in trees.items()}
    runs = {mods[rel]: _runs(texts[mods[rel]], rel) for rel in trees}
    deps = Graph({mods[rel]: imports(tree, mods[rel], rel.endswith("__init__.py")) | reads(tree) | runs[mods[rel]]
                  for rel, tree in trees.items()})
    deps.texts = texts
    seen = _reach(scopes, modules=SESSION)   # and the folders and programs its modules name by path
    deps.every_run = frozenset(seen[0] | {f for m in seen[0] & deps.keys() for f in deps[m] & set(DATA) | runs[m]})
    deps.session_units, deps.fixture_units = frozenset(seen[1]), {}
    fixtures = {f for f, fn in scopes[CONFTEST]["funcs"].items() if fn["fixture"]} if CONFTEST in scopes else set()
    for f in fixtures:
        own = _reach(scopes, units=[(CONFTEST, f)], seen=seen)
        deps[f"{CONFTEST}::{f}"] = (own[0] - seen[0]) | {
            f"{CONFTEST}::{g}" for g in scopes[CONFTEST]["funcs"][f]["params"] & fixtures - {f}}
        for unit in own[1] - seen[1]:
            deps.fixture_units.setdefault(unit, set()).add(f"{CONFTEST}::{f}")
    for rel, tree in trees.items():
        if mods[rel] != CONFTEST:
            deps[mods[rel]] |= {f"{CONFTEST}::{f}" for f in _names(tree, fixtures)}
    return deps


def graph(wt: Path) -> Graph:
    """:func:`graph_of` over every Python file under :data:`PY_DIRS` and at the root."""
    paths = [p for d in PY_DIRS for p in (wt / d).rglob("*.py")] + sorted(wt.glob("*.py"))
    return graph_of({p.relative_to(wt).as_posix(): p.read_text(encoding="utf-8") for p in paths})


def parts(rel: str, old: str | None, new: str | None) -> list[str]:
    """A module's change from ``old`` to ``new`` as the top-level functions it
    changes (``rel::NAME``; none for its docstring, comments or layout alone),
    or ``[rel]`` when anything else differs: its top level (imports, classes,
    values, its ``__main__`` block, its functions' decorators and defaults
    but literal ones, which run as it loads: removing ``autouse`` would leave
    the head tree's takers short of the tests the fixture ran for), a function
    gone or defined twice, or either side missing or unparsable."""
    def runs(node):   # a literal (120, -1, ("a", 2)) runs nothing as its module loads
        try:
            ast.literal_eval(node)
        except (ValueError, TypeError, RecursionError):
            return True
        return False

    def split(text):
        body = ast.parse(text).body
        body = body[1:] if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) else body
        funcs = [n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        made = {n.name: m for n in funcs if (m := [ast.dump(d) for d in (
            *n.decorator_list, *n.args.defaults, *filter(None, n.args.kw_defaults)) if runs(d)])}
        return [ast.dump(n) for n in body if n not in funcs], made, {n.name: ast.dump(n) for n in funcs}, len(funcs)
    try:
        (*top_a, fa, na), (*top_b, fb, nb) = split(old), split(new)
    except (SyntaxError, TypeError, ValueError):   # TypeError: a side missing
        return [rel]
    if top_a != top_b or len(fa) != na or len(fb) != nb or fa.keys() - fb.keys():
        return [rel]
    return [f"{rel}::{name}" for name in sorted(fb) if fa.get(name) != fb[name]]


def narrowed(wt: Path, base: str, changed: list[str], deps: dict) -> list[str]:
    """``changed`` with each module every session runs (``deps.every_run``) as
    the functions its change against ``base`` changes (:func:`parts`)."""
    out = []
    for rel in changed:
        if module_of(rel) in getattr(deps, "every_run", ()):
            new = (wt / rel).read_text(encoding="utf-8") if (wt / rel).is_file() else None
            out += parts(rel, git(wt, "show", f"{base}:{rel}", check=False) or None, new)
        else:
            out.append(rel)
    return out


def namers(rel: str, deps: dict) -> set[str]:
    """The modules that may read ``rel``, a file that isn't Python, by its
    path: one of whose strings (:attr:`Graph.texts`) holds its file name as a
    whole word (``"ci_retry.sh"``, ``". scripts/ci_retry.sh"``), and, in a
    folder below the top level, one that names that folder (a part between
    "/"s: ``ROOT / "player_model"`` lists it) or sits in it (its package reads
    its data by ``__file__``, a name it computes). A top-level folder or the
    root holds unrelated modules (``scripts/``, ``tests/``): neither names the
    files in it. A plain dict has no strings: no module names anything."""
    folder, _, name = rel.rpartition("/")
    word = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w-])")
    own = folder.rpartition("/")[2] if "/" in folder else None
    package = module_of(f"{folder}/__init__.py") if own else None
    return {m for m, texts in getattr(deps, "texts", {}).items()
            if own and package in (m, m.rpartition(".")[0])
            or any(name in t and word.search(t) or own and own in t and own in t.split("/") for t in texts)}


def plan(changed: list[str], deps: dict[str, set[str]]) -> list[str] | None:
    """The test files (or tests) to run for the ``changed`` paths, or ``None``
    for the whole suite: each changed test file, each test file that imports a
    changed module directly or through others (or runs it by its path, or takes
    a conftest fixture that runs it: :func:`graph_of`), each that reaches a
    module reading a changed :data:`DATA` folder (``deps``' folder entries) or
    naming a changed file that isn't Python (:func:`namers`; a deleted one's
    users still name it; one under ``devkit/<area>/`` is that package's, which
    reads its data by ``__file__``: ``devkit/re/data/x.toml`` picks what
    reaches ``devkit.re``, a module in it or one naming ``x.toml``, as
    ``bootstrap.py`` names ``tools.toml``), :data:`SRC_TESTS` for a change under src/, the tests of each
    :data:`RULES` row a path matches, and :data:`SMOKE`; nothing more for other docs. A
    change to the suite's configuration, to what every session runs
    (``deps.every_run``, a file one of its modules names too; for a plain
    dict, :data:`SESSION` and all it imports), to a path no rule covers that
    no module names (a Python file outside :data:`PY_DIRS` and the root,
    which :func:`graph` doesn't read, is one) or a deleted module no module
    still names is the whole suite (a renamed one is
    its old path deleted, :func:`prepare` lists both; a deleted test file
    drops only its own tests). The session checks the app's no-window mode in a Python of its
    own, so the app isn't what every session runs. A function of such a module
    (``path::NAME``, :func:`narrowed`) the session doesn't call picks its
    module's importers and the takers of the conftest fixtures that call it;
    any other path holding "::" (a file's own name) is the whole suite."""
    picked, touched, later = set(SMOKE), set(), set()
    for rel in changed:
        if "::" in rel:   # narrowed()'s part of an every_run module, or else a path whose name holds "::"
            path, _, name = rel.partition("::")
            if module_of(path) not in getattr(deps, "every_run", ()) or not name.isidentifier() \
                    or (module_of(path), name) in deps.session_units:
                return None
            later |= {module_of(path), *deps.fixture_units.get((module_of(path), name), ())}
            picked.update(SRC_TESTS if path.startswith("src/") else ())
            continue
        if rel in WHOLE or rel.endswith(".py") and "/" in rel and rel.partition("/")[0] not in PY_DIRS:
            return None   # a Python file graph() doesn't read: what it imports and what runs it are unknown
        if own := {test for path, tests in RULES if rel == path or path.endswith("/") and rel.startswith(path)
                   for test in tests}:
            picked.update(own)
            continue
        if folder := next((folder for folder in DATA if rel.startswith(folder)), None):
            touched.add(folder)   # its readers are the modules whose deps name it
            picked.update(SRC_TESTS if rel.startswith("src/") else ())
            continue
        if rel.endswith(DOCS) or rel in (".gitignore", perf.CEILINGS):   # the perf list: the perf stage reads it
            continue
        if (module := module_of(rel)) is None:
            head = rel.split("/")
            if head[0] == "devkit" and len(head) > 2 and (package := f"devkit.{head[1]}") in deps:   # its own data
                touched |= {m for m in deps if m == package or m.startswith(f"{package}.")} \
                    | namers(rel.rpartition("/")[2], deps)   # and a module outside it naming the file
                continue
            if not (named := namers(rel, deps)):
                return None   # no module names it: who reads it isn't known
            touched |= named
            picked.update(SRC_TESTS if rel.startswith("src/") else ())
            continue
        if module not in deps and not module.startswith("tests.test_") and not any(
                module in uses for uses in deps.values()):
            return None   # a deleted module no module names: who ran it isn't in the head tree
        touched.add(module)
        picked.update(SRC_TESTS if rel.startswith("src/") else ())
    if (every := getattr(deps, "every_run", None)) is None:
        every, todo = set(), list(SESSION)
        while todo:
            if (m := todo.pop()) not in every:
                every.add(m)
                todo += deps.get(m, ())
    if touched & every:
        return None
    touched |= later
    while more := {m for m, uses in deps.items() if m not in touched and uses & touched}:
        touched |= more
    picked |= {f"{m.replace('.', '/')}.py" for m in touched if m.startswith("tests.test_") and m in deps}
    return sorted(t for t in picked if t.partition("::")[0] == t or t.partition("::")[0] not in picked)


def test_defs(source: str) -> dict[str, str]:
    """``{name: its source}`` of each module-level test function (pytest's
    ``test`` prefix) in ``source``, its decorators included."""
    lines = source.splitlines()
    return {node.name: "\n".join(lines[min(d.lineno for d in [node, *node.decorator_list]) - 1:node.end_lineno])
            for node in ast.parse(source).body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test")}


def edited_tests(wt: Path, base: str, changed: list[str]) -> list[str]:
    """The test functions (``tests/test_x.py::test_y``) the ``changed``
    paths add or edit against ``base``: each of a changed test file's whose
    source in the worktree isn't word for word ``base``'s (a new one, a
    renamed one, an edited body or decorator). A helper's or a fixture's
    change, a test only moved and a deleted file add none."""
    found = []
    for rel in changed:
        name = rel.rpartition("/")[2]
        if rel.startswith("tests/") and name.startswith("test_") and name.endswith(".py") and (wt / rel).is_file():
            old = test_defs(git(wt, "show", f"{base}:{rel}", check=False))
            found += [f"{rel}::{test}" for test, source in test_defs((wt / rel).read_text(encoding="utf-8")).items()
                      if old.get(test) != source]
    return sorted(found)


def cap(load5: float | None = None, cpus: int | None = None) -> int:
    """A run's cap in seconds: :data:`CAP` scaled by the host's 5-minute load
    per CPU as it starts, x1 to x:data:`CAP_SCALE` (Modkit's Step X.82b).
    The page tests in WebKit are most of the whole suite, and they slow down
    as the host's load rises (Step 4.1g2)."""
    load5 = os.getloadavg()[1] if load5 is None else load5
    return round(CAP * min(CAP_SCALE, max(1.0, load5 / (cpus or os.cpu_count() or 1))))


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load(meta: Path) -> dict | None:
    return json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else None


def save(meta: Path, m: dict) -> None:
    tmp = meta.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(meta)


def alive(pid: int | None) -> bool:
    try:
        return bool(pid) and os.kill(pid, 0) is None
    except OSError:
        return False


def state(m: dict) -> str:
    """The receipt's state, or ``orphaned`` when its runner died before it finished."""
    return "orphaned" if m["state"] not in FINAL and not alive(m.get("runner_pid")) else m["state"]


def flake_passed(m: dict) -> bool:
    """Whether the receipt's flake stage passed, or it has none (a whole run, or no test added or edited)."""
    return not m.get("flake_tests") or (m.get("flake") or {}).get("passed") is True


def deferred(m: dict) -> bool:
    """Whether the receipt's perf stage waits for its batch's (``--perf-later``, D1215: :func:`perf_now`)."""
    return (m.get("perf") or {}).get("deferred") is True


def waits(m: dict) -> bool:
    """Whether the receipt's deferred perf stage can run now (``--perf-now``): its pytest and flake stage passed,
    and it is done, or a ``--perf-now`` runner died on it."""
    return (deferred(m) and m.get("exit_code") == 0 and flake_passed(m)
            and (state(m) == "done" or state(m) == "orphaned" and bool(m.get("perf_now"))))


def status_code(m: dict | None) -> int:
    if m is None:
        return 2
    st = state(m)
    if st in ("queued", "running", "flake", "perf"):
        return 3
    perf_ok = not m.get("perf_args") or deferred(m) or not perf.blocking(m.get("perf"))   # D1170: debt fails nothing
    return 0 if st == "done" and m["exit_code"] == 0 and flake_passed(m) and perf_ok else 1


def describe(m: dict, meta: Path) -> str:
    line = f"fullsuite {m['key']}: {state(m)}" + (f", exit {m['exit_code']}" if m.get("exit_code") is not None else "")
    line += f" [{m['subject']}, {m['mode']}{', ' + str(len(m['pytest_args'])) + ' files' if m['pytest_args'] else ''}"
    line += f"{', ' + ' '.join(m['browsers']) if isinstance(m.get('browsers'), list) else ''}]"
    if state(m) in ("stale", "error"):
        line += f"\n  {m.get('note')}"
    elif m.get("summary") is not None or state(m) in FINAL:
        line += (f"\n  {m.get('summary') or 'no summary line'}; vanilla: {m.get('vanilla_run')} run; "
                 f"europe: {m.get('europe_run')} run; wall {m.get('wall_s')} s of its cap {m.get('cap_s')} s "
                 f"(load {m.get('load')}" + ("; beside another run's flake or perf stage, " + " ".join(beside())
                                              if m.get("beside") else "") + ")")
    if m.get("flake_tests"):
        f = m.get("flake") or {}
        line += (f"\n  flake {len(m['flake_tests'])} tests x {f.get('runs', FLAKE_RUNS)} slowed: " + (
            "not run" if not f else f"{'passed' if f.get('passed') else 'failed'}, {f.get('done')} runs in "
                                    f"{f.get('wall_s')} s" + (f" (each {', '.join(map(str, f['walls']))} s)"
                                                              if f.get("walls") else "")
                                    + (f" ({len(f['repeated'])} of them all {f.get('runs')} in the first run's "
                                       "session)" if f.get("repeated") else "")
                                    + (f" ({f['note']})" if f.get("note") else "")))
        for failure in f.get("failures", [])[:12]:
            line += f"\n    {failure['test']} " + (f"capped: no passing run within {f.get('cap_s')} s"
                                                   if failure.get("capped") else f"failed in run {failure['run']}")
        line += "".join(f"\n      {tail}" for tail in (f.get("failures") or [{}])[0].get("tail", [])[-12:])
    if m.get("flakes"):
        line += f"\n  flaky: {len(m['flakes'])} passed on their one rerun (recorded in {FLAKE_LEDGER}, D1170)"
        line += "".join(f"\n    {f['test']}: {f['why']}" for f in m["flakes"][:12])
    if m.get("perf_args") and deferred(m):
        line += (f"\n  perf {' '.join(m['perf_args'])} (against main then): deferred to its batch's perf stage "
                 f"(--perf-later, D1215); land.py takes it with a later receipt's perf block that covers it"
                 + (f"\n    {m['perf']['note']}" if m["perf"].get("note") else ""))
    elif m.get("perf_args"):
        p = m.get("perf") or {}
        line += (f"\n  perf {' '.join(m['perf_args'])}" + (f" against {m['perf_base'][:12]}" if m.get("perf_later")
                                                         and m.get("perf_base") else "") + ": " + ("not run" if not p else
                 f"{'failed' if perf.blocking(p) else 'passed'}, {len(p.get('cases', {}))} cases in {p.get('wall_s')} s "
                 f"after {p.get('load_wait_s')} s waiting for the load"
                 + (f", {len(p['one_sample'])} on one sample under 1 s (D1215)" if p.get("one_sample") else ""))
                 + "".join(f"\n    {f}" for f in (perf.blocking(p) if p else [])[:12]))
        if p.get("debt"):
            line += f"\n  perf debt: {len(p['debt'])} rows, failing nothing (in {DEBT_LEDGER}, D1170)"
            line += "".join(f"\n    {perf.debt_line(row)}" for row in p["debt"][:12])
    return line + f"\n  meta {meta}\n  log {meta.with_suffix('.log')}"


def snapshot(wt: Path) -> tuple:
    """The worktree's HEAD, uncommitted diff (``git diff HEAD --binary``),
    untracked files, a hash of them (each untracked file's path and bytes,
    each ignored one's path, size and time) and the gitignored files under
    :data:`IGNORED_ROOTS` but those tools write (:data:`TOOL_WRITTEN`,
    Step 4.46a): the tree a run's key names (:func:`prepare`) and its runner
    checks again when the lock comes (:func:`stale`)."""
    head = git(wt, "rev-parse", "HEAD").strip()
    diff = subprocess.run(["git", "-C", str(wt), "diff", "HEAD", "--binary"], capture_output=True, check=True).stdout
    untracked = sorted(filter(None, git(wt, "ls-files", "-z", "--others", "--exclude-standard").split("\0")))
    ignored = sorted(rel for rel in git(wt, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--",
                                        *IGNORED_ROOTS).split("\0") if rel and not TOOL_WRITTEN.search(rel))
    digest = hashlib.sha256(diff)
    for rel in untracked:
        digest.update(rel.encode() + b"\0" + ((wt / rel).read_bytes() if (wt / rel).is_file() else b""))
    for rel in ignored:   # an extracted tree may be big: its size and time, not its bytes
        st = (wt / rel).stat() if (wt / rel).is_file() else None
        digest.update(f"{rel}\0{st and st.st_size}\0{st and st.st_mtime_ns}\0".encode())
    return head, diff, untracked, digest, ignored


def selected(wt: Path, base: str | None, untracked: list[str], changed: list[str] | None = None) -> list[str]:
    """The perf stage's arguments for the worktree's changes against ``base`` (``changed``, else read): the ops
    their paths reach (``perf.select``), none when they reach none or there is no base."""
    if changed is None:
        changed = sorted(set(git(wt, "diff", "--no-renames", "--name-only", base).split() + untracked)) if base else []
    pairs = perf.select(changed)
    return ["--select", ",".join(sorted(f"{h}:{g}" for h, g in pairs))] if pairs else []


def pinned(wt: Path, base: str, changed: list[str]) -> list[str]:
    """``changed`` and, where the worktree's tests.yml pins another content commit than ``base``'s
    (``content_pin.PIN``: CI's ``CONTENT_COMMIT``), :data:`CONTENT_TESTS`, so :func:`plan` picks every test file that
    reads the content (Step 4.91a); a tests.yml edit that keeps its pin adds nothing."""
    if content_pin.WORKFLOW not in changed:
        return changed
    path = wt / content_pin.WORKFLOW
    pins = [m.group(1) if (m := content_pin.PIN.search(text or "")) else None for text in (
        git(wt, "show", f"{base}:{content_pin.WORKFLOW}", check=False),
        path.is_file() and path.read_text(encoding="utf-8"))]
    return [*changed, f"{CONTENT_TESTS.replace('.', '/')}.py"] if pins[0] != pins[1] else changed


def prepare(wt: Path, changed_area: bool, base_ref: str, perf_later: bool = False) -> dict:
    """The run's receipt fields before it runs: its key, mode, pytest
    arguments, browsers (``"all"``: every one, ``tests/conftest.py``'s
    default), a changed-area run's flake stage's tests, the perf stage's
    arguments and the commit its selection's changes are against
    (``perf_base``: the base; with ``perf_later``, main, chosen again when the
    stage runs, so the key names no selection), and the tree and arguments
    its runner checks and names when the lock comes (:func:`stale`)."""
    head, diff, untracked, state_hash, ignored = snapshot(wt)
    tree = state_hash.hexdigest()
    base = git(wt, "rev-parse", "--verify", "-q", f"{base_ref}^{{commit}}", check=False).strip() or None
    selection = None
    changed = sorted(set(git(wt, "diff", "--no-renames", "--name-only", base).split() + untracked)) if base else []
    if changed_area and base:
        selection = plan(narrowed(wt, base, pinned(wt, base, changed), deps := graph(wt)), deps)
    mode, browsers = ("full", "all") if selection is None else ("changed", list(CHANGED_BROWSERS))
    flake = edited_tests(wt, base, changed) if mode == "changed" else []   # a whole run has no flake stage
    main = git(wt, "rev-parse", "--verify", "-q", "refs/heads/main", check=False).strip()
    perf_base = (main or None) if perf_later else base
    if mode == "full" and head == main and not diff and not untracked:
        perf_args, perf_base = ["--all"], head   # main's full run: every op, every profile and browser
    else:
        perf_args = selected(wt, perf_base, untracked) if perf_later else selected(wt, base, untracked, changed)
    keyed = [mode, None, None] if selection is None else [mode, base, selection, browsers]   # a whole run's as before
    keyed += [{"flake": FLAKE_RUNS, "tests": flake}] if flake else []
    state_hash.update(json.dumps(keyed + (["perf-later"] if perf_later else [perf_args] if perf_args else [])).encode())
    return {"key": f"{head[:12]}-{state_hash.hexdigest()[:12]}", "head": head, "base": base, "mode": mode,
            "pytest_args": selection or [], "browsers": browsers, "perf_args": perf_args, "flake_tests": flake,
            "perf_base": perf_base, "perf_later": perf_later, "clean": not diff and not untracked and not ignored,
            **({"ignored": ignored[:20]} if ignored else {}), "tree": tree,
            "args": [*(["--changed"] if changed_area else []), "--base", base_ref,
                     *(["--perf-later"] if perf_later else [])], "worktree": str(wt),
            "branch": git(wt, "branch", "--show-current").strip(), "subject": git(wt, "log", "-1", "--format=%s").strip()}


def _env(cache: Path | None = None) -> dict[str, str]:
    """This environment for a run in another worktree: uv finds that one's
    own; with ``cache``, the folder its wheel and database builds keep their
    files in (``web_tools.CACHE``)."""
    return {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | ({web_tools.CACHE: str(cache)} if cache else {})


def content(wt: Path, folder: Path) -> tuple[str | None, str]:
    """The content source a run's pytest and flake stage take (Step 4.58b), None to leave their environment's, and the
    log's line naming it and where it came from: ``$AZURKIT_CONTENT_SOURCE`` when set; else Azurik-Custom-Content at the
    commit ``wt``'s own tests.yml pins (``content_pin.content_commit``: CI's ``CONTENT_COMMIT``), unpacked into the
    new folder ``folder`` from the clone beside the main checkout (``content_pin.content_at``: a ``git archive`` of its
    objects, never its working tree, index or refs; a commit it lacks fetched into a scratch repository there), so a
    run here tests the content CI does, not whatever the clone has checked out (main 54ee900f passed here on the
    clone's v10 and failed CI on its pinned v11); with no clone, None (a test that needs one says so).
    ``RuntimeError`` names a commit it can't unpack or fetch."""
    if source := os.environ.get(CONTENT):
        return None, f"fullsuite: content from ${CONTENT}: {source}"
    if (clone := content_pin.clone_of(wt)) is None:
        return None, "fullsuite: content: no Azurik-Custom-Content clone beside the main checkout"
    commit, how = content_pin.content_commit(clone, wt)
    whence = f"a git archive of {clone}" if subprocess.run(   # where content_pin.content_at takes it from
        ["git", "-C", str(clone), "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True).returncode == 0 \
        else f"fetched from {content_pin.CONTENT_URL} (not in {clone})"
    try:
        into = content_pin.content_at(clone, commit, folder / commit)
    except Exception as exc:   # whatever stops it (the fetch, the archive, its unpacking) stops the run by name
        raise RuntimeError(f"content {commit} ({how}) can't be read from {clone} or fetched from "
                           f"{content_pin.CONTENT_URL}: {type(exc).__name__}: {str(exc)[:300]}: no pytest ran") from exc
    return str(into), f"fullsuite: content {commit[:12]} ({how}), {whence}: {into}"


def lint(wt: Path) -> tuple[bool, str]:
    done = subprocess.run(["uv", "run", "--locked", "pytest", "-q", *LINT], cwd=wt, capture_output=True, text=True,
                          timeout=240, env=_env())
    return done.returncode == 0, done.stdout + done.stderr


def command(m: dict) -> list[str]:
    """The run's pytest command: its selection (none: the whole suite), a
    changed-area run's browsers, on :data:`WORKERS` workers, and the slowest
    tests at the log's end; at nice 10, or :func:`beside` another run's flake
    or perf stage (the receipt's ``beside``)."""
    browsers = [f"--browsers={','.join(m['browsers'])}"] if isinstance(m.get("browsers"), list) else []
    return [*(beside() if m.get("beside") else niced(10)), *PYTEST, *m["pytest_args"], *browsers,
            f"--numprocesses={WORKERS}", "--dist=loadgroup", DURATIONS]


def beside() -> list[str]:
    """The prefix of a pytest that runs while another run's flake or perf stage holds the perf lock (P2, D1215):
    macOS's utility clamp (``taskpolicy -c utility``) under nice 19, nice 19 elsewhere, so the measured stage keeps
    the cores."""
    return [*(["taskpolicy", "-c", "utility"] if sys.platform == "darwin" else []), *niced(19)]


def perf_busy(folder: Path) -> bool:
    """Whether another run holds the perf lock in ``folder`` (its flake or perf stage runs): a try at its flock that
    would wait. Asked by a holder of the suite lock, the only one that may take the perf lock, so the answer holds
    while the asker's pytest runs (or the lock only goes free)."""
    import fcntl   # POSIX's, as runner()'s

    with open(folder / PERF_LOCK, "a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(lock, fcntl.LOCK_UN)
        return False


def hand_over(meta: Path, m: dict, suite) -> object:
    """The perf lock taken (it waits for another run's flake and perf stages), then the suite lock ``suite`` let go,
    so the next run's pytest starts beside this run's stages (P2, D1215); the perf lock's open file, which the caller
    closes once its stages are done."""
    import fcntl

    save(meta, m | {"waiting": "the perf lock"})
    lock = open(meta.parent / PERF_LOCK, "a", encoding="utf-8")
    fcntl.flock(lock, fcntl.LOCK_EX)
    fcntl.flock(suite, fcntl.LOCK_UN)
    save(meta, m)
    return lock


def niced(level: int) -> list[str]:
    """The prefix that runs a command at nice ``level`` (none on Windows, which has no nice)."""
    return ["nice", "-n", str(level)] if os.name == "posix" else []


def slowings() -> list[tuple[list[str], list[str], int]]:
    """The flake runs' slowings, slowest first: each run's prefix, its busy
    loops' prefix and how many. On macOS its background policy
    (``taskpolicy -b``: the efficiency cores alone, at the lowest CPU and I/O
    priority) under nice 19 beside :data:`FLAKE_LOOPS` at nice 10, then its
    utility clamp (``taskpolicy -c utility``) under nice 19 beside
    :data:`FLAKE_UTILITY_LOOPS` in that class; elsewhere nice 19 beside
    :data:`FLAKE_LOOPS` at nice 10."""
    if sys.platform != "darwin":
        return [(niced(19), niced(10), FLAKE_LOOPS)]
    utility = ["taskpolicy", "-c", "utility", *niced(19)]
    return [(["taskpolicy", "-b", *niced(19)], niced(10), FLAKE_LOOPS), (utility, utility, FLAKE_UTILITY_LOOPS)]


def slowed() -> tuple[tuple[list[str], list[str], int], dict[str, float | None]]:
    """The slowing (:func:`slowings`) for a flake run, and what chose it:
    the first whose :data:`PROBE` (a fixed CPU-bound loop timed under it)
    ends within :data:`FLAKE_QUIET`, else the last; ``{prefix: the probe's
    s, None past the bound}``. ``taskpolicy -b`` keeps CI's pace on a quiet
    box (Step 4.4ci27), but on a busy one its processes starve behind every
    other's: its one-time builds took over 900 s where they take 8 s, and at
    load 45 two runs of two tests that pass in 48 s ended at 240-300 s with
    1 case of 6 passed and 3 failed (Step 4.4dx4). The utility clamp keeps
    them from starving, but reaches CI's Intel pace only near load 60: at
    load 43 those tests took 63 s, their CPU-heavy cases 27-37 s, at load
    58 166 s and 99-119 s, where CI's Intel runner (gone since 1.3.1) took
    77-84 s (its cases a median 3.4 times this box's gate run's)."""
    options, probed = slowings(), {}
    for option in options[:-1]:
        t0 = time.time()
        try:
            subprocess.run([*option[0], sys.executable, "-I", "-c", PROBE], stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=FLAKE_QUIET)
            probed[" ".join(option[0])] = round(time.time() - t0, 2)
            return option, probed
        except subprocess.TimeoutExpired:
            probed[" ".join(option[0])] = None
    return options[-1], probed


def case_id(said: str) -> str:
    """A case's id as its collection names it: a worker's, without its group (:data:`GROUP`)."""
    return GROUP.sub("", said)


def split(case: str) -> tuple[str, int | None]:
    """A case's id without its repeat in one session (:data:`REPEAT`) and
    the repeat's number, or ``None`` for a case run once a session."""
    if found := REPEATED.search(case):
        return case[:found.start()] + ("]" if found[1] == "-" else ""), int(found[2])
    return case, None


def flake_command(tests: list[str], prefix: list[str], runs: int = 1) -> list[str]:
    """A flake run's pytest command: the tests in every browser their
    parameters name (no ``--browsers``), each that takes no fixture a
    session starts once ``runs`` times (:data:`REPEAT`), under ``prefix``
    (:func:`slowed`), on :data:`FLAKE_WORKERS`, each case's outcome on a
    line as it ends (``-v``, :data:`OUTCOME`)."""
    return [*prefix, *PYTEST, *REPEAT, f"--flake-runs={runs}", *tests, "-v", "-rfE",
            f"--numprocesses={FLAKE_WORKERS}", "--dist=loadgroup"]


def descendants(pid: int) -> list[int]:
    """The processes under ``pid``: its children, theirs and so on, by their parent ids (POSIX ``ps``'s; on
    Windows ``ci_resources.tree``'s walk of the OS's table, which skips a child older than its parent, as Windows
    hands an ended process's id to a new one)."""
    if os.name != "posix":
        import ci_resources   # this folder's, on the path above

        return [row[0] for _, row in ci_resources.tree(ci_resources.table(), pid)[1:]]
    rows = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout.split()
    children: dict[int, list[int]] = {}
    for child, parent in zip(rows[::2], rows[1::2]):
        children.setdefault(int(parent), []).append(int(child))
    found, todo = [], [pid]
    while todo:
        found += (more := children.get(todo.pop(), []))
        todo += more
    return found


def end(proc: subprocess.Popen) -> int:
    """End a run started in a session of its own: it, every process under it
    (its workers and drivers, and the browsers Playwright starts in
    sessions of their own) and its session's group; its exit code. On
    Windows it returns once each of them has ended: a killed process holds
    its files open till then, and a run's own process is often a launcher
    (a venv's ``python.exe``, ``uv``) that ends before the interpreter under
    it, whose hold on the run's output failed the flake stage's delete of
    it (WinError 32 on GitHub's Windows runner, Step 4.5i)."""
    if os.name != "posix":   # Windows: taskkill ends its tree; each process under it is held, ended and waited for
        import _winapi

        held = []   # each held open, so its id names it till it has ended
        for pid in descendants(proc.pid):
            try:
                held.append(_winapi.OpenProcess(0x00100001, False, pid))   # SYNCHRONIZE | PROCESS_TERMINATE
            except OSError:   # it ended since the listing
                pass
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        code = proc.wait()
        for handle in held:
            try:   # one out of taskkill's walk, which reaches only a live parent's children
                _winapi.TerminateProcess(handle, 1)
            except OSError:   # it has ended
                pass
            _winapi.WaitForSingleObject(handle, _winapi.INFINITE)
            _winapi.CloseHandle(handle)
        return code
    for pid in [proc.pid, *descendants(proc.pid)]:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    return proc.wait()


#: The suite lock's turns (D1222), beside it in the receipts folder: who took it last that ran, one line, ``gate <key>``
#: (a run) or ``window <ticket n>`` (a seat's window); and a window waiting for it, ``window <ticket n> pid <pid>``,
#: its holder rewriting the file as it polls.
TURN, WANTS = "lock.turn", "lock.window"
POLL = 0.5     # s between a queued run's tries at the suite lock
FRESH = 10.0   # s: a window's wait (WANTS) its holder hasn't rewritten for this long, or whose pid is gone, is none


def epoch(stamp: object) -> float | None:
    """A receipt's ISO time (``now()``'s) as seconds since the epoch, or None."""
    try:
        return dt.datetime.fromisoformat(stamp).timestamp() if isinstance(stamp, str) else None
    except ValueError:
        return None


def processes(pids) -> dict[int, tuple[str, str]]:
    """Each of ``pids`` that runs: its state (``ps``'s ``stat``: ``T`` stopped) and command line, from one ``ps``
    (none where it can't run)."""
    pids = sorted({pid for pid in pids if isinstance(pid, int) and not isinstance(pid, bool) and pid > 0})
    if not pids:
        return {}
    try:
        out = subprocess.run(["ps", "-ww", "-o", "pid=,stat=,command=", "-p", ",".join(map(str, pids))],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    procs = {}
    for line in out.splitlines():
        pid, stat, command = (line.split(None, 2) + ["", ""])[:3]
        if pid.isdigit():
            procs[int(pid)] = (stat, command)
    return procs


def waiting(meta: Path, m: dict, procs: dict) -> bool:
    """Whether ``m`` is a queued run whose runner waits for the suite lock: it runs, not stopped, and its command
    line names ``fullsuite.py`` and the meta (a stale meta whose pid another process took is no run)."""
    stat, command = procs.get(m.get("runner_pid"), ("", ""))
    return (m.get("state") == "queued" and stat[:1] not in ("", "T", "Z") and "fullsuite.py" in command
            and meta.name in command)


def place(meta: Path, m: dict) -> tuple[float, str]:
    """A queued run's place among the runs (gates keep their queued order): when it was queued (``queued_at``; an
    older lane's run has only ``created_at``), then its meta's name."""
    return epoch(m.get("queued_at") or m.get("created_at")) or 0.0, meta.name


def metas(folder: Path, since: float | None = None, states: tuple[str, ...] = ()):
    """The receipts in ``folder`` as ``(meta, fields)``: those written since ``since`` alone when given, and those in
    ``states`` alone when given, a look at the text first (each free lock reads the folder, and parsing every
    receipt took most of a turn's time)."""
    for meta in folder.glob("suite-*.meta"):
        try:
            if since is not None and meta.stat().st_mtime <= since:
                continue
            text = meta.read_text(encoding="utf-8")
            if not states or any(f'"state": "{state}"' in text for state in states):
                yield meta, json.loads(text)
        except (OSError, ValueError):
            continue


def last(folder: Path) -> str | None:
    """Which side took the suite lock last and ran, ``"gate"`` or ``"window"`` (None: no record): :data:`TURN`'s,
    unless a run started after it was written (``started_at``, a deferred stage's ``perf_started_at``), as an
    older lane's run, which writes no turn, does."""
    try:
        side, since = (folder / TURN).read_text(encoding="utf-8").split()[0], (folder / TURN).stat().st_mtime
    except (OSError, IndexError):
        side, since = None, None
    starts = [t for _, m in metas(folder, since) for t in map(epoch, (m.get("started_at"), m.get("perf_started_at")))
              if t is not None]
    return "gate" if starts and (since is None or max(starts) > since) else side


def window_waits(folder: Path) -> bool:
    """Whether a seat's window waits for the suite lock: :data:`WANTS` names a pid that lives and its holder
    rewrote it in the last :data:`FRESH` seconds."""
    try:
        text, age = (folder / WANTS).read_text(encoding="utf-8"), time.time() - (folder / WANTS).stat().st_mtime
    except OSError:
        return False
    pid = re.search(r"\bpid (\d+)", text)
    return age < FRESH and pid is not None and alive(int(pid[1]))


def turn(meta: Path, m: dict) -> bool:
    """Whether the free suite lock is this queued run's to take (D1222): no older queued run waits for it
    (:func:`waiting`, :func:`place`), and no seat's window waits for it (:func:`window_waits`) while a run took it
    last (:func:`last`). A window yields the same way to a waiting run when a window took it last, so they
    alternate."""
    ahead = [(other, o) for other, o in metas(meta.parent, states=("queued",))
             if other != meta and o.get("state") == "queued" and place(other, o) < place(meta, m)]
    procs = processes(o.get("runner_pid") for _, o in ahead)
    if any(waiting(other, o, procs) for other, o in ahead):
        return False
    return not (window_waits(meta.parent) and last(meta.parent) == "gate")


def took(lock, meta: Path, m: dict) -> str | None:
    """The suite lock (``lock``, its open file) taken on this run's :func:`turn`, tried every :data:`POLL` seconds
    and never waited for in flock's line, where a blocked waiter would pass every later taker (D1222); then why its
    tree moved (:func:`stale`), or None, and :data:`TURN` this run's: a stale run takes no turn."""
    import fcntl   # POSIX's: only the run locks (the module loads on Windows)

    while True:
        try:   # free? (a try that would wait fails at once); then whose turn it is, read with the lock let go
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(lock, fcntl.LOCK_UN)
            if turn(meta, m):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
        except BlockingIOError:
            pass
        time.sleep(POLL)
    if moved := stale(m):
        return moved
    tmp = meta.parent / f".{TURN}.{os.getpid()}.tmp"
    tmp.write_text(f"gate {m['key']}\n", encoding="utf-8")
    tmp.replace(meta.parent / TURN)
    return None


def runner(meta: Path) -> int:
    """The detached run: take the lock on its turn (:func:`took`), then
    :func:`run`, or, when its tree moved while it waited (:func:`stale`),
    end ``stale`` with no pytest."""
    deadline = time.time() + 60
    while (m := load(meta)) is None or m.get("runner_pid") != os.getpid():   # its queuer names it first
        if time.time() > deadline:
            return 1
        time.sleep(0.05)
    with open(meta.parent / "lock", "w", encoding="utf-8") as lock:
        if (moved := took(lock, meta, m)) and m.get("perf_now"):   # its deferred stage waits on: the receipt stands as it was
            save(meta, m | {"state": "done", "perf_now": False, "perf": m["perf"] | {"note": moved}})
        elif moved:
            save(meta, m | {"state": "stale", "finished_at": now(), "note": moved})
        elif m.get("perf_now"):
            perf_now(meta, m, lock)
        else:
            run(meta, m, lock)
    return 0


def stale(m: dict) -> str | None:
    """Why a run's worktree is no longer the tree its key names, or None:
    its HEAD or its tree (:func:`snapshot`) moved since :func:`prepare`, as
    when the landing queue rebased the lane while the run waited for the
    lock, so pytest would test one tree under another's key (Step 4.43a)."""
    wt = Path(m["worktree"])
    try:
        head, _, _, digest, _ = snapshot(wt)
    except (OSError, subprocess.CalledProcessError):
        return f"its worktree {wt} can't be read: no pytest ran"
    if head == m["head"] and digest.hexdigest() == m.get("tree"):
        return None
    moved = f"its HEAD {m['head'][:12]} -> {head[:12]}" if head != m["head"] else "its uncommitted changes"
    return (f"its worktree moved while it waited for the lock ({moved}): no pytest ran; run it again: "
            f"scripts/fullsuite.py {wt} {' '.join(m.get('args') or [])}".rstrip())


def run(meta: Path, m: dict, suite=None) -> dict:
    """Run pytest, then its :func:`stages`, and write the receipt. The run
    and its flake stage share one build cache (``<meta>.cache``, removed
    after), so the stage's slowed runs copy the wheel and database the run
    built (``web_tools.kept``), and one content (:func:`content`,
    ``<meta>.content``, removed before and after); content it can't unpack
    ends the run ``error``, with no pytest. With ``suite`` (the runner's suite lock,
    held), pytest runs :func:`beside` another run's stages when one holds the
    perf lock, and stages to run take that lock and let ``suite`` go first
    (:func:`hand_over`)."""
    load5 = os.getloadavg()[1] if hasattr(os, "getloadavg") else 0.0
    m |= {"state": "running", "started_at": now(), "load": round(load5, 1), "cap_s": cap(load5),
          "beside": suite is not None and perf_busy(meta.parent)}
    save(meta, m)
    t0, capped, cache, unpacked = time.time(), False, meta.with_suffix(".cache"), meta.with_suffix(".content")
    (flakes := meta.with_suffix(".flakes")).unlink(missing_ok=True)
    shutil.rmtree(unpacked, ignore_errors=True)   # a killed runner's (SIGKILL, SIGTERM, a reboot) would stop the unpack
    try:
        with open(meta.with_suffix(".log"), "a", encoding="utf-8") as log:
            try:
                source, said = content(Path(m["worktree"]), unpacked)
            except RuntimeError as exc:
                log.write(f"fullsuite: {exc}\n")
                save(meta, m := m | {"state": "error", "finished_at": now(), "note": str(exc)})
                return m
            log.write(said + "\n")
            log.flush()
            m |= {"content": said.removeprefix("fullsuite: ")} | ({"content_source": source} if source else {})
            proc = subprocess.Popen(command(m), cwd=m["worktree"], stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True, env=_env(cache) | {FLAKES: str(flakes)} | _content(m))
            try:
                code = proc.wait(timeout=m["cap_s"])
            except subprocess.TimeoutExpired:
                code, capped = end(proc), True
        text = meta.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        tiers = dict(TIER.findall(text))
        summary = SUMMARY.findall(text)
        m |= {"exit_code": code, "wall_s": round(time.time() - t0, 1), "summary": summary[-1] if summary else None,
              "vanilla_run": int(tiers["vanilla"]) if "vanilla" in tiers else None,
              "europe_run": int(tiers["europe"]) if "europe" in tiers else None}
        if code == 0 and not capped:
            ahead = suite is not None and (m.get("flake_tests") or m.get("perf_args") and not m.get("perf_later"))
            held = hand_over(meta, m, suite) if ahead else None
            try:
                m = stages(meta, m)
            finally:
                if held is not None:
                    held.close()   # closing it lets the perf lock go
        m = ledger(meta, m)
    finally:
        shutil.rmtree(cache, ignore_errors=True)
        shutil.rmtree(unpacked, ignore_errors=True)
    m |= {"state": "capped" if capped else "done", "finished_at": now()}
    save(meta, m)
    return m


def _content(m: dict) -> dict[str, str]:
    """The environment a run's pytest and flake stage take its content by (:func:`content`), none to keep theirs."""
    return {CONTENT: m["content_source"]} if m.get("content_source") else {}


def ledger(meta: Path, m: dict) -> dict:
    """The receipt with its run's flaky tests (``<meta>.flakes``, written by
    ``tests/_rerun.py`` in the gate's run and the flake stage's), each of them
    and each perf-debt row appended to its ledger beside the receipts
    (:data:`FLAKE_LEDGER`, :data:`DEBT_LEDGER`) with the run's key, head and
    branch (D1170: a flake or a debt is a lane, never a block)."""
    found = meta.with_suffix(".flakes")
    lines = found.read_text(encoding="utf-8").splitlines() if found.is_file() else []
    found.unlink(missing_ok=True)
    flakes = {test: why for test, _, why in (line.partition("\t") for line in lines) if test}
    m = m | {"flakes": [{"test": test, "why": why} for test, why in sorted(flakes.items())]}
    whose = {"at": now(), "key": m.get("key"), "head": m.get("head"), "branch": m.get("branch"), "mode": m.get("mode")}
    for name, rows in ((FLAKE_LEDGER, m["flakes"]), (DEBT_LEDGER, (m.get("perf") or {}).get("debt", []))):
        if rows:
            with open(meta.parent / name, "a", encoding="utf-8") as out:
                out.writelines(json.dumps(whose | row, sort_keys=True) + "\n" for row in rows)
    return m


def release_reference(folder: Path, wt: Path) -> Path | None:
    """The receipt a perf stage on ``wt`` judges a regression against (D1170:
    the previous release's): of the newest ``v*`` tag ``wt``'s HEAD holds,
    the newest receipt on its commit whose perf block has verdicts (a run of
    every op in every profile, ``--all``, first), else the release's before;
    None when no release has one (every op new: nothing on time blocks)."""
    runs = []
    for meta in folder.glob("suite-*.meta"):
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (m.get("perf") or {}).get("cases"):
            runs.append((m.get("head"), m.get("perf_args") == ["--all"], m.get("finished_at") or "", meta))
    for tag in git(wt, "tag", "--merged", "HEAD", "--list", "v*", "--sort=-v:refname", check=False).split():
        commit = git(wt, "rev-parse", "--verify", "-q", f"{tag}^{{commit}}", check=False).strip()
        if found := [run[1:] for run in runs if run[0] == commit]:
            return max(found)[2]
    return None


def stages(meta: Path, m: dict) -> dict:
    """The receipt after the stages that follow a passing pytest: the flake
    stage, then, once it passed (or with none), the perf stage, or with
    ``--perf-later`` its place: ``deferred`` (D1215, :func:`perf_now`)."""
    if m.get("flake_tests"):
        save(meta, m := m | {"state": "flake"})
        m["flake"] = flake_stage(meta, m)
    if m.get("perf_args") and flake_passed(m) and m.get("perf_later"):
        m["perf"] = {"deferred": True}
    elif m.get("perf_args") and flake_passed(m):
        save(meta, m := m | {"state": "perf"})
        m["perf"] = perf_stage(meta, m)
    return m


def perf_now(meta: Path, m: dict, suite=None) -> dict:
    """A deferred receipt's perf stage, run alone under the perf lock (``--perf-later
    --perf-now``, D1215's P1: one perf stage a batch, on its last entry): its
    selection what the worktree's changes against main's head reach now
    (``perf_base``; none reached: a block of no cases), its debt rows
    appended to the ledger, the receipt's pytest and flake fields kept; a
    stage that never ran (the load, perf.py's crash) leaves it deferred,
    with a note, so it can run again."""
    wt = Path(m["worktree"])
    base = git(wt, "rev-parse", "--verify", "-q", "refs/heads/main^{commit}", check=False).strip() or None
    m |= {"state": "perf", "perf_started_at": now(), "perf_base": base, "perf_args": selected(wt, base, snapshot(wt)[2])}
    save(meta, m)
    held = hand_over(meta, m, suite) if suite is not None else None   # P2's order: the suite lock first, as a run's
    try:
        m["perf"] = (perf_stage(meta, m) if m["perf_args"] else
                     {"passed": True, "cases": {}, "pairs": [], "note": "its changes against main reach no op"})
    finally:
        if held is not None:
            held.close()
    if "cases" not in m["perf"]:   # the stage never ran (the load, perf.py's crash): the receipt waits on, deferred
        m["perf"] = {"deferred": True, "note": "its --perf-now stage didn't run: " + "; ".join(
            m["perf"].get("failures") or ["no result"])}
    whose = {"at": now(), "key": m.get("key"), "head": m.get("head"), "branch": m.get("branch"), "mode": m.get("mode")}
    if rows := m["perf"].get("debt", []):
        with open(meta.parent / DEBT_LEDGER, "a", encoding="utf-8") as out:
            out.writelines(json.dumps(whose | row, sort_keys=True) + "\n" for row in rows)
    m |= {"state": "done", "perf_now": False, "perf_finished_at": now()}
    save(meta, m)
    return m


def flake_stage(meta: Path, m: dict) -> dict:
    """The flake block: ``m["flake_tests"]`` run :data:`FLAKE_RUNS` times
    (once past :data:`FLAKE_MANY` tests) by :func:`flake_command`, each
    under the slowing :func:`slowed` picks as it starts, beside that
    slowing's busy loops, each run's output appended to the log and its wall
    time and slowing kept. A test that reaches no fixture a session sets up
    once (``flake_repeat.starts_nothing_once``) has all its runs in the first one's
    session, its K-th a case of its own (:func:`split`); the later runs
    are the others' alone (the block's ``repeated`` names the first). Nothing built once is built
    slowed: the runs copy the wheel and database the gate's run built (its
    cache, ``<meta>.cache``: ``web_tools.kept``), and their cases are
    collected first at the gate's nice 10 (a collection past the cap is
    ended as a run is). It stops at the first failing run, naming each
    test it failed, with the run it failed in (a repeat's own) and the output's tail. The stage's wall is
    :data:`FLAKE_CAP`: no run starts that its longest run so far won't
    fit in, and a run still going at it is ended with every process under
    it (:func:`end`): each case it failed so far fails the block (one that
    passed an earlier run too), and each case with no passing run by then
    fails it by name, capped."""
    tests, t0 = m["flake_tests"], time.time()
    deadline, out = t0 + FLAKE_CAP, meta.with_suffix(".flake.out")
    env = _env(meta.with_suffix(".cache")) | _content(m) | {
        "PYTHONUNBUFFERED": "1",   # each outcome's line out before an end
        FLAKES: str(meta.with_suffix(".flakes"))}   # its reruns' too (D1170)
    block = {"tests": tests, "runs": 1 if len(tests) > FLAKE_MANY else FLAKE_RUNS, "done": 0, "failures": [],
             "walls": [], "slowed": [], "workers": FLAKE_WORKERS, "cap_s": FLAKE_CAP}
    if block["runs"] < FLAKE_RUNS:
        block["note"] = f"{len(tests)} tests, past {FLAKE_MANY}: one slowed run each"
    with subprocess.Popen([*niced(10), *PYTEST, *REPEAT, f"--flake-runs={block['runs']}", "--collect-only", "-q",
                           *tests], cwd=m["worktree"], text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env,
                          start_new_session=True) as listing:   # a session of its own: end() reaches uv's python
        try:
            ids, err = listing.communicate(timeout=FLAKE_CAP)
            code, said = listing.returncode, ids + err
        except subprocess.TimeoutExpired:
            end(listing)
            code, ids, said = f"past {FLAKE_CAP} s", "", "".join(listing.communicate())   # what it said so far
    if code or not (collected := [split(case) for case in re.findall(r"^(\S+::.*?) *$", ids, re.M)]):
        tail = [line[:240] for line in said.splitlines()[-FLAKE_TAIL:]]
        block["failures"] = [{"test": f"(their collection: exit {code})", "run": 0, "tail": tail}]
        return block | {"passed": False, "wall_s": round(time.time() - t0, 1)}
    cases = list(dict.fromkeys(case for case, _ in collected))
    once = sorted({case.partition("[")[0] for case, k in collected if k is None})   # a session a run
    block["repeated"] = sorted({case.partition("[")[0] for case, k in collected if k is not None})
    block["cases"], passed, tail, ended = len(cases), set(), [], False
    loop, loops = LOOP.format(secs=FLAKE_CAP + 60), []
    try:
        for run in range(1, block["runs"] + 1):
            if run > 1 and not once:   # every test had its runs in the first one's session
                break
            if block["walls"] and time.time() + max(block["walls"]) > deadline:
                block["note"] = f"{run - 1} of {block['runs']} runs within the stage's {FLAKE_CAP} s"
                break
            (prefix, beside, count), probed = slowed()
            slowing = f"{' '.join(prefix)}, {count} loops at {' '.join(beside) or 'its own priority'}"
            block["slowed"].append({"slowing": slowing, "probes": probed})
            loops = [subprocess.Popen([*beside, sys.executable, "-c", loop], stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(count)]
            t1, ended = time.time(), False
            command = flake_command(tests, prefix, block["runs"]) if run == 1 else flake_command(once, prefix)
            with open(out, "w", encoding="utf-8") as sink:
                proc = subprocess.Popen(command, cwd=m["worktree"], stdout=sink, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL, start_new_session=True, env=env)
                try:
                    code = proc.wait(timeout=max(0.1, deadline - time.time()))
                except subprocess.TimeoutExpired:
                    code, ended = end(proc), True
            block["walls"].append(round(time.time() - t1, 1))
            for proc in loops:   # a loop has no children: its own kill ends it (none if it ended by itself)
                proc.kill()
                proc.wait()
            text = out.read_text(encoding="utf-8", errors="replace")
            outcomes = [(*split(case_id(b or c)), a or d) for a, b, c, d in OUTCOME.findall(text)]
            passed |= {case for case, _, said in outcomes if said == "PASSED"}
            how = f"exit {code}" + (f", ended at the stage's {FLAKE_CAP} s" if ended else "")
            with open(meta.with_suffix(".log"), "a", encoding="utf-8") as log:
                log.write(f"\n==== flake run {run} of {block['runs']}, slowed ({block['slowed'][-1]['slowing']}; probes "
                          f"{probed}), {how} in {block['walls'][-1]} s ====\n{text}")
            tail = [line[:240] for line in text.splitlines()[-FLAKE_TAIL:]]
            if ended:   # its failures so far fail the block: one that passed an earlier run is a flake all the same
                named = {}
                for case, k, said in outcomes:
                    if said in ("FAILED", "ERROR"):
                        named.setdefault(case, k or run)   # a repeat's own run, else the session's
                block["failures"] = [{"test": test, "run": at, "tail": tail} for test, at in named.items()]
                block["note"] = f"run {run} ended at the stage's {FLAKE_CAP} s"
                break
            block["done"] = run if once else block["runs"]
            if code:
                named = {}
                for case, k in (split(case_id(test)) for test in FAILED.findall(text)):
                    named.setdefault(case, k or run)
                block["failures"] = [{"test": test, "run": at, "tail": tail}
                                     for test, at in (named or {f"(the run: {how})": run}).items()]
                break
        named = {failure["test"] for failure in block["failures"]}
        if (ended or not named) and (left := [case for case in cases if case not in passed | named]):
            block["failures"] += [{"test": case, "run": len(block["walls"]), "tail": tail, "capped": True}
                                  for case in left]
            block["note"] = "; ".join(filter(None, (block.get("note"), f"capped: {len(left)} of {len(cases)} cases "
                                                    f"without a passing run within the stage's {FLAKE_CAP} s")))
    finally:
        for proc in loops:   # a loop has no children: its own kill ends it (none if it ended by itself)
            proc.kill()
            proc.wait()
        out.unlink(missing_ok=True)
    return block | {"passed": not block["failures"], "wall_s": round(time.time() - t0, 1)}


def perf_stage(meta: Path, m: dict) -> dict:
    """The perf block: ``scripts/perf.py`` on the worktree once the
    normal-priority load is under :data:`perf.LOAD_LINE` (polled every 30 s,
    up to :data:`PERF_WAIT`), at nice 10, its output appended to the log. At
    :data:`PERF_CAP` it is stopped (SIGTERM), so it deletes its scratch and
    quits the app and browsers it started, and ended (:func:`end`) if it
    hasn't within :data:`PERF_STOP`."""
    t0 = time.time()
    while (load5 := perf.normal_load()) >= perf.LOAD_LINE:
        if time.time() - t0 > PERF_WAIT:
            return {"passed": False, "failures": [f"the load stayed at {load5} (>= {perf.LOAD_LINE}) for "
                                                  f"{PERF_WAIT} s: no perf run"], "load_wait_s": round(time.time() - t0)}
        time.sleep(30)
    waited, out = round(time.time() - t0, 1), meta.with_suffix(".perf.json")
    out.unlink(missing_ok=True)
    against = release_reference(meta.parent, Path(m["worktree"]))   # D1170: a regression against the last release's
    with open(meta.with_suffix(".log"), "a", encoding="utf-8") as log:
        log.write(f"\n==== perf {' '.join(m['perf_args'])} (normal-priority load {load5}, waited {waited} s) ====\n")
        log.flush()
        proc = subprocess.Popen(["nice", "-n", "10", "uv", "run", "--locked", "python", "scripts/perf.py", m["worktree"],
                                 *m["perf_args"], *(["--reference", str(against)] if against else []),
                                 "--json", str(out)], cwd=m["worktree"], stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True, env=_env())
        try:
            proc.wait(timeout=PERF_CAP)
        except subprocess.TimeoutExpired:   # perf.py's SIGTERM handler runs its finallys (scratch, app, browsers)
            os.kill(proc.pid, signal.SIGTERM)   # nice execs uv, which passes it on to perf.py once
            try:
                proc.wait(timeout=PERF_STOP)
            except subprocess.TimeoutExpired:
                end(proc)   # as the flake stage's cap: every process under it, then its group
    block = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "passed": False, "failures": [f"perf.py wrote no result (exit {proc.returncode}): see the log"]}
    return block | {"load_wait_s": waited, "load": load5}


def wait(meta: Path, secs: float) -> dict | None:
    deadline = time.time() + secs
    while (m := load(meta)) and status_code(m) == 3 and time.time() < deadline:
        time.sleep(min(2.0, max(0.0, deadline - time.time())))
    return load(meta)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fullsuite", description=__doc__.split("\n\n")[0])
    ap.add_argument("worktree", type=Path, nargs="?")
    ap.add_argument("--changed", action="store_true", help="the changed area and the lint files (plan())")
    ap.add_argument("--base", default="main", help="what --changed compares against (default main)")
    ap.add_argument("--wait", type=float, metavar="SECS", help="wait up to SECS for the result")
    ap.add_argument("--status", action="store_true", help="print the receipt for this tree and mode, run nothing")
    ap.add_argument("--force", action="store_true", help="run again even when a passing receipt has the key")
    ap.add_argument("--perf-later", action="store_true",
                    help="pytest and the flake stage now; the perf stage deferred to its batch's (D1215)")
    ap.add_argument("--perf-now", action="store_true",
                    help="with --perf-later: run this tree's deferred perf stage now, against main")
    ap.add_argument("--run", type=Path, help=argparse.SUPPRESS)   # the detached runner
    args = ap.parse_args(argv)
    if args.run:
        return runner(args.run)
    if args.worktree is None:
        ap.error("WORKTREE is required")
    if args.perf_now and not args.perf_later:
        ap.error("--perf-now runs a --perf-later receipt's deferred perf stage: give both")
    wt = args.worktree.resolve()
    fields = prepare(wt, args.changed, args.base, args.perf_later)
    folder = receipts(wt)
    folder.mkdir(parents=True, exist_ok=True)
    meta = folder / f"suite-{fields['key']}.meta"
    m = load(meta)
    if args.status:
        print(describe(m, meta) if m else f"fullsuite {fields['key']}: no receipt")
        return status_code(m)
    if args.perf_now and (m is None or status_code(m) != 3 and not waits(m)):
        print(describe(m, meta) if m else f"fullsuite {fields['key']}: no receipt: gate it with --perf-later first")
        return status_code(m) if m else 2
    if args.perf_now and status_code(m) != 3:   # its deferred perf stage, alone, under the lock
        proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--run", str(meta)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)
        save(meta, m := m | {"state": "queued", "queued_at": now(), "perf_now": True, "runner_pid": proc.pid})
    elif m is None or (status_code(m) != 3 and (args.force or status_code(m) != 0)):
        ok, out = lint(wt)
        if not ok:
            print(out[-6000:], end="")
            print("fullsuite: the lint files fail: fix them and queue again (no receipt)", file=sys.stderr)
            return 1
        if m is not None:
            meta.rename(meta.with_suffix(".meta.prev"))
        meta.with_suffix(".log").unlink(missing_ok=True)
        proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--run", str(meta)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)
        save(meta, m := fields | {"state": "queued", "created_at": (stamp := now()), "queued_at": stamp, "exit_code": None,
                                  "runner_pid": proc.pid})
    if args.wait is not None:
        m = wait(meta, args.wait)
    print(describe(m, meta))
    return status_code(m)


if __name__ == "__main__":
    sys.exit(main())
