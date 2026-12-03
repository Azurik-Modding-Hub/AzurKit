"""The engine's contracts: the sdk's API is its snapshot (``tests/sdk_api.txt``,
written by ``scripts/sdk_api.py``), import-linter's (``pyproject.toml``: the
layers and the four tools' independence) and the rules it can't express,
read from the AST: ``core``, ``edits`` and ``tools`` hold no threads, processes,
subprocesses, prints or exits (the web page's worker runs them as they are;
the app-only ``tools/randomizer/live/`` is exempt), only ``tools/characters``
and the randomizer's drawing (its maps and icons: ``tools/randomizer/art/`` and
the reach model's first stage, ``tools/randomizer/draft/``) import numpy, and
nothing imports capstone, unicorn, zig, Tk, mcp or ``devkit`` (none of them ships).
Beside them, the lint set's other rule: the developer log holds no bullet twice
(``scripts/devlog.py``, Step 4.4dx1)."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import tomllib
import zipfile
from pathlib import Path

from importlinter.cli import lint_imports

from scripts import devlog, sdk_api

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "azurkit"
ENGINE = ("core/", "edits/", "tools/")
APP_ONLY = ("tools/randomizer/live/",)
ENGINE_IMPORTS = {"threading", "_thread", "multiprocessing", "concurrent", "subprocess", "asyncio"}
ENGINE_CALLS = {"print", "exit", "quit", "sys.exit", "os._exit", "os.system", "os.popen", "os.fork", "os.forkpty",
                "os.kill"}
ENGINE_CALL_PREFIXES = ("os.spawn", "os.exec", "os.posix_spawn")
NEVER = {"capstone", "unicorn", "ziglang", "tkinter", "mcp", "devkit"}
NUMPY_HOME = ("tools/characters/", "tools/randomizer/art/", "tools/randomizer/draft/")
# AZ-830: what reaches a swap's bytes rounds the same on every platform, its libm calls core/fdlibm.py's (the previews'
# drawer, draw.py, writes no built byte)
SAME_BITS = ("tools/characters/", "core/xbr/")
SAME_BITS_ASIDE = ("tools/characters/draw.py",)
LIBM = {"sin", "cos", "tan", "asin", "acos", "atan", "atan2", "exp", "expm1", "exp2", "log", "log2", "log10", "log1p",
        "pow", "cbrt", "sinh", "cosh", "tanh", "arcsin", "arccos", "arctan", "arctan2", "power", "float_power", "hypot"}


def violations(source: str, rel: str) -> list[str]:
    """``"<rel>:<line> <why>"`` for each contract the module ``rel`` (a path
    under ``src/azurkit/``) breaks."""
    engine = rel.startswith(ENGINE) and not rel.startswith(APP_ONLY)
    found = []
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names = [node.module, *(f"{node.module}.{alias.name}" for alias in node.names)]
        for name in names:
            top = name.split(".")[0]
            if top in NEVER or (top == "numpy" and not rel.startswith(NUMPY_HOME)):
                found.append(f"{rel}:{node.lineno} imports {name}")
            elif engine and (top in ENGINE_IMPORTS or name in ENGINE_CALLS
                             or name.startswith(ENGINE_CALL_PREFIXES)):
                found.append(f"{rel}:{node.lineno} imports {name}")
        if engine and isinstance(node, ast.Call):
            called = ast.unparse(node.func)
            if called in ENGINE_CALLS or called.startswith(ENGINE_CALL_PREFIXES):
                found.append(f"{rel}:{node.lineno} calls {called}")
        if rel.startswith(SAME_BITS) and rel not in SAME_BITS_ASIDE:
            if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.attr in LIBM
                    and (node.value.id in ("np", "numpy") or node.value.id == "math" and node.attr != "hypot")):
                found.append(f"{rel}:{node.lineno} calls the platform's {node.value.id}.{node.attr} (fdlibm's)")
            elif (isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(node.op, ast.Pow)
                  and not (isinstance(base := getattr(node, "left", getattr(node, "target", None)), ast.Constant)
                           and type(base.value) is int)):
                found.append(f"{rel}:{node.lineno} raises to a power by the platform's pow (fdlibm.sq, cube, pow)")
    return found


def test_the_sdk_api_is_its_snapshot():
    """Every UI calls the sdk alone, so its surface (each name in
    ``sdk.__all__``, its signature and its docstring) changes only with
    ``tests/sdk_api.txt``, whose diff shows the change."""
    assert sdk_api.SNAPSHOT.read_text(encoding="utf-8") == sdk_api.text(), "run scripts/sdk_api.py"


RECORDERS = ("gen_facts", "parts_version", "record_goldens", "record_shipped", "sdk_api", "slider_tiers", "spot_needs",
             "web_tables")
"""The scripts that write this checkout's files from its engine (the facts, the goldens and shipped pictures, the
shipped answers, parts.VERSION and its facts pin, the sdk's snapshot, the slider tiers, the spot tips, the site's table
pages)."""
OWN_VENV = ("ci_resources", "download_check", "freeze", "perf", "web_tools")
"""The scripts that import the engine and run in the worktree's own environment (CI's, the frozen app's build and its
download check, the perf gate's ``uv run`` there, the wheel's), never a recorder of its files."""


def test_each_recorder_imports_the_engine_of_its_own_checkout():
    """Step 4.46a: a recorder run by its path from another checkout (a
    seat's cwd resets to the main checkout, whose venv is main's) put that
    venv's engine first and wrote, or held, this checkout's files from it.
    Each :data:`RECORDERS` script puts its own ``src`` at ``sys.path[0]``
    before any import of the engine, and every script that imports it is
    one of them or of :data:`OWN_VENV`."""
    insert = "sys.path.insert(0, str(ROOT / 'src'))"
    users = set()
    for path in sorted((ROOT / "scripts").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        engine = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level == 0
                  and (node.module or "").partition(".")[0] == "azurkit" or isinstance(node, ast.Import)
                  and any(alias.name.partition(".")[0] == "azurkit" for alias in node.names)]
        if not engine:
            continue
        users.add(path.stem)
        if path.stem in RECORDERS:
            top = {ast.unparse(node): node.lineno for node in tree.body if isinstance(node, (ast.Expr, ast.Assign))}
            assert top.get("ROOT = Path(__file__).resolve().parent.parent", 1e9) < top.get(insert, 0) < min(
                engine), path.name
    assert sorted(users) == sorted({*RECORDERS, *OWN_VENV})


def test_the_developer_log_holds_no_bullet_twice():
    """Step 4.4dx1: ``docs/DEVLOG.md`` merges with git's union driver, which
    keeps a lane's edited bullet beside its old line; no release holds two
    bullets with one bold title or most of their words alike."""
    assert devlog.stale((ROOT / devlog.LOG).read_text(encoding="utf-8")) == []


def test_import_linter_contracts_hold(capsys):
    assert lint_imports(config_filename=str(ROOT / "pyproject.toml"), no_cache=True) == 0, capsys.readouterr().out


FIRST_IMPORT = """
import importlib, sys
for name in sys.argv[1:]:
    for loaded in [m for m in sys.modules if m == "azurkit" or m.startswith("azurkit.")]:
        del sys.modules[loaded]
    try:
        importlib.import_module(name)
    except BaseException as exc:
        print(name, type(exc).__name__, str(exc).splitlines()[:1])
"""
"""Each module named imported first, every azurkit module forgotten before it; one line for each that fails."""


def test_each_azurkit_module_imports_first_in_a_fresh_interpreter():
    """Whatever imports it first, every module of the package loads: no
    import cycle leaves a name half defined. ``randomizer.levels``,
    ``draft.geometry``, ``draft.floors`` and ``draft.wiring`` once failed
    imported first (ImportError), since their leaf imports from ``art``
    ran ``art/__init__.py``, whose eager import of ``art.maps`` read
    ``draft.geometry.CELL`` and ``levels.GENERATED`` while they were half
    loaded; ``art`` imports ``maps`` where it draws (Step 4.37l). One
    process, the package forgotten before each module (no ``__main__``)."""
    import os
    import subprocess
    import sys

    names = sorted(".".join(p.relative_to(SRC.parent).with_suffix("").parts).removesuffix(".__init__")
                   for p in SRC.rglob("*.py") if p.name != "__main__.py")
    run = subprocess.run([sys.executable, "-c", FIRST_IMPORT, *names], cwd=ROOT, env={**os.environ},
                         capture_output=True, text=True, encoding="utf-8", timeout=300)
    failed = run.stdout.splitlines()
    assert (failed, run.returncode) == ([], 0), "\n".join(failed) + "\n" + run.stderr[-4000:]


def test_every_run_keeps_only_its_failed_tests_temp_folders_and_only_the_newest_failed_sessions():
    """Step 4.5v2: pytest's defaults kept every test's ``tmp_path`` for 3
    sessions, so a gate's site tests' built images piled up (one 8-worker
    gate's held 44 GB). Every run, local or CI's (no workflow overrides it),
    keeps a passing test's folder not at all, and of the failed sessions'
    (their module- and session-wide folders too) only the newest's."""
    options = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]
    assert (options["tmp_path_retention_policy"], options["tmp_path_retention_count"]) == ("failed", 1)
    assert [p.name for p in WORKFLOWS.glob("*.yml") if "tmp_path_retention" in p.read_text(encoding="utf-8")] == []


def test_the_engine_holds_no_threads_processes_prints_or_exits_numpy_stays_in_its_homes_and_swaps_call_no_libm():
    caught = {   # each form the rules name, in an engine module
        "import threading": "imports threading",
        "from concurrent.futures import ThreadPoolExecutor": "imports concurrent.futures",
        "import subprocess as sp": "imports subprocess",
        "from os import fork": "imports os.fork",
        "print('x')": "calls print",
        "import sys\nsys.exit(1)": "calls sys.exit",
        "os.execv('a', [])": "calls os.execv",
        "import numpy as np": "imports numpy",
        "from capstone import Cs": "imports capstone",
        "import devkit.xemu": "imports devkit.xemu",
    }
    for source, why in caught.items():
        assert any(v.endswith(why) for v in violations(source, "core/x.py")), source
    for source, why in {"math.sin(x)": "math.sin (fdlibm's)", "np.arctan2(y, x)": "np.arctan2 (fdlibm's)",
                        "x ** 2": "pow (fdlibm.sq, cube, pow)", "x **= 0.5": "pow (fdlibm.sq, cube, pow)"}.items():
        assert any(v.endswith(why) for v in violations(source, "tools/characters/x.py")), source   # AZ-830
    assert violations("2 ** 31 + math.hypot(x, y) + fdlibm.sin(x)", "core/xbr/x.py") == []
    assert violations("np.sin(x)", "tools/characters/draw.py") == violations("np.sin(x)", "tools/mods/x.py") == []
    assert violations("import numpy\nimport threading", "tools/randomizer/live/x.py") == [
        "tools/randomizer/live/x.py:1 imports numpy"]
    assert violations("import numpy\nprint(numpy)", "cli.py") == ["cli.py:1 imports numpy"]
    assert violations("import numpy", "tools/characters/body.py") == []
    assert violations("import numpy", "tools/randomizer/art/maps.py") == []
    assert violations("import numpy", "tools/randomizer/tracking.py") == ["tools/randomizer/tracking.py:1 imports numpy"]
    found = [v for path in sorted(SRC.rglob("*.py"))
             for v in violations(path.read_text(encoding="utf-8"), path.relative_to(SRC).as_posix())]
    assert found == []


MODKIT_COMMAND = re.compile(r"azurik[-_]mod(?![\w-])")
"""Modkit's command line (``azurik-mod model clips``) and its package's paths (``azurik_mod/randomizer/...``), gone
with Modkit (D1171), not ``azurik-modding-hub``."""


def modkit_commands(source: str, rel: str) -> list[str]:
    """``"<rel>:<line>"`` for each raise of ``source`` whose message names :data:`MODKIT_COMMAND`."""
    return [f"{rel}:{node.lineno}" for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Raise)
            and any(isinstance(s, ast.Constant) and isinstance(s.value, str) and MODKIT_COMMAND.search(s.value)
                    for s in ast.walk(node))]


def test_no_refusal_in_the_engine_names_modkits_azurik_mod_command():
    """Six refusals of a recipe's glTF mesh or clip told its author to run Modkit's ``azurik-mod model clips``
    (``check``, ``import``, ``export``), gone with Modkit: they name devkit's ``python -m devkit models model ...``,
    the physics calculator's unmapped slider names AzurKit's own ``physics.py``, and no raise under ``src/azurkit``
    names Modkit's command or its package's paths, an f-string's parts included."""
    assert modkit_commands('raise ValueError(f"{w}: " "(`azurik-mod model clips` prints it)")', "x.py") == ["x.py:1"]
    assert modkit_commands('raise ValueError(f"{p}: " f"(azurik_mod/randomizer/physics.py SLIDERS)")', "x.py") == [
        "x.py:1"]
    assert modkit_commands('raise ValueError("(`python -m devkit models model clips` prints it)")\n'
                           'raise OSError("see https://azurik-modding-hub.github.io/AzurKit/")', "x.py") == []
    found = [v for path in sorted(SRC.rglob("*.py"))
             for v in modkit_commands(path.read_text(encoding="utf-8"), path.relative_to(SRC).as_posix())]
    assert found == []


SCRIPT = re.compile(r"(?<![\w/.-])scripts/\w+\.py\b")
"""A path to one of this checkout's scripts (``scripts/sdk_api.py``), not another repository's (``x/scripts/...``)."""
OWED_SCRIPTS: dict[str, str] = {}
"""Messages that still name a script the checkout lacks, each the file and the script: none since Step 4.64e, whose
re-record of the shipped parts took the last, the townsfolk kit's refusal (PENDING's known flaw 48), which now says to
reinstall AzurKit. An owed message fixed comes off this map."""


def missing_scripts(source: str, rel: str) -> list[tuple[str, int, str]]:
    """``(rel, line, script)`` for each string of ``source`` outside a docstring (a bare string statement: a module's,
    class's, function's or attribute's) that names a ``scripts/<name>.py`` the checkout lacks."""
    tree = ast.parse(source)
    docs = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    return [(rel, node.lineno, m.group()) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
            for m in SCRIPT.finditer(node.value) if not (ROOT / m.group()).is_file()]


def test_no_message_in_the_engine_names_a_script_the_checkout_lacks():
    """The planner loader's ``contact_stale`` issue told its reader to re-measure with Modkit's
    ``scripts/l3_contact.py``, a script AzurKit never had: it names devkit's ``python -m devkit reach l3-contact``,
    and no string under ``src/azurkit`` but a docstring names a ``scripts/<name>.py`` the checkout lacks, an
    f-string's parts included, but for those :data:`OWED_SCRIPTS` lists."""
    assert missing_scripts('"""scripts/gone.py"""\nx.issue("k", f"{a}", "(re-measure: scripts/l3_contact.py)")\n'
                           'raise OSError(f"{p}: " "scripts/sdk_api.py writes it, see x/scripts/gone.py")', "x.py") == [
        ("x.py", 2, "scripts/l3_contact.py")]
    found = [v for path in sorted(SRC.rglob("*.py"))
             for v in missing_scripts(path.read_text(encoding="utf-8"), path.relative_to(SRC).as_posix())]
    assert {(rel, script) for rel, _, script in found} == set(OWED_SCRIPTS.items()), found


HTML_SINKS = re.compile(r"\b(innerHTML|outerHTML|insertAdjacentHTML|createContextualFragment|parseFromString|srcdoc)\b"
                        r"|\bdocument\s*\.\s*write|javascript:", re.IGNORECASE)
"""What would parse text as HTML or run it as a URL's script in the page (D992's SEC-18)."""


def test_the_page_parses_no_text_as_html():
    """The page writes every text it shows with ``textContent`` and builds
    its nodes with the DOM's own calls: no file under ``web/`` (its
    modules, scripts and HTML) holds an HTML sink of :data:`HTML_SINKS`, so
    a name or a line from a manifest, a recipe or a mods file can't become
    markup or script on the site's origin (D992's SEC-18, kept for the
    Data, Tools, Saves and community tabs to come)."""
    for line in ("el.innerHTML = name", "x.insertAdjacentHTML('beforeend', s)", "document.write(s)",
                 "a.href = 'javascript:go()'", "new DOMParser().parseFromString(s, 'text/html')"):
        assert HTML_SINKS.search(line), line
    assert not HTML_SINKS.search("el.textContent = name; el.append(document.createElement('b'))")
    web = ROOT / "web"
    found = [f"{path.relative_to(ROOT).as_posix()}:{k} {m.group(0)}" for path in sorted(web.rglob("*"))
             if path.suffix in (".mjs", ".js", ".html")
             for k, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) for m in HTML_SINKS.finditer(line)]
    assert found == []


OWN_PLATFORM = {"fcntl", "grp", "posix", "pty", "pwd", "resource", "syslog", "termios", "tty",   # POSIX's
                "msvcrt", "nt", "winreg", "winsound", "_winapi"}                               # Windows'
"""Stdlib modules only one platform has: a module that imports one at its top fails to load on the other."""
TOP_IMPORT = re.compile(r"^(?:import\s+([\w., ]+)|from\s+([\w.]+)\s+import)", re.M)


def test_no_module_imports_one_platforms_own_module_at_its_top():
    """Every Python file of the checkout loads on macOS, Linux and Windows
    (CI tests all three, D1022): one that needs a module of
    :data:`OWN_PLATFORM` imports it in the function that uses it
    (``scripts/fullsuite.py``'s runner locks with ``fcntl``; Windows
    couldn't collect ``tests/test_dev_tools.py`` while the module imported
    it at its top, Step 4.4ci2)."""
    def tops(source: str) -> list[str]:   # an unindented import is a module's own (one in a block is indented)
        return [name for imported, origin in TOP_IMPORT.findall(source)
                for name in (map(str.strip, imported.split(",")) if imported else [origin])
                if name.split()[0].split(".")[0] in OWN_PLATFORM]
    assert tops("import fcntl\nimport os, pwd as p\nfrom msvcrt import getch\ndef f():\n    import termios\n") == [
        "fcntl", "pwd as p", "msvcrt"]
    found = [f"{path.relative_to(ROOT).as_posix()}: {name}" for path in sorted(ROOT.glob("*.py")) + sorted(
             p for d in ("src", "scripts", "tests", "devkit", "shimkit") for p in (ROOT / d).rglob("*.py"))
             for name in tops(path.read_text(encoding="utf-8"))]
    assert found == []


WORKFLOWS = ROOT / ".github" / "workflows"
USES = re.compile(r"^\s*(?:- )?uses:\s*(.*?)\s*$", re.M)
PINNED = re.compile(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}\s+#\s*v\d\S*\Z")
RELEASE_PERMISSIONS = {
    "check": {"contents": "read"}, "apps": {"contents": "read"}, "python": {"contents": "read"},
    "site": {"contents": "read"}, "sums": {}, "attest": {"id-token": "write", "attestations": "write"},
    "draft": {"contents": "write"}, "pypi": {"contents": "read", "attestations": "read", "id-token": "write"},
    "pages": {"pages": "write", "id-token": "write"}}
"""What each job of ``release.yml`` may do, and no more (a new job names its own)."""
DRY_RUN = {"check", "apps", "python", "site", "sums"}
"""The jobs of ``release.yml`` a dispatch runs (D1068's dry run)."""


def _release_jobs() -> dict[str, str]:
    """``release.yml``'s jobs, ``{id: its lines}``, comments left out."""
    text = re.sub(r"(?m)^\s*#.*\n", "", (WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
    parts = re.split(r"(?m)^  ([a-z]+):\n", "\n" + text.split("\njobs:\n")[1])
    return dict(zip(parts[1::2], parts[2::2]))


def test_the_release_workflow_runs_only_on_a_v_tag_its_published_draft_or_a_dispatch_with_every_action_pinned_by_sha():
    """``release.yml`` (D1022, D885): its name and the pypi job's environment
    are what PyPI's pending publisher reads; it starts only on a v* tag, on
    a release's publishing and on a dispatch (D1068's dry run), never on a
    branch's push or a pull request; the first run ends in a draft and only
    the second uploads or deploys; each job holds :data:`RELEASE_PERMISSIONS`
    under an empty top; it reads no secret and no game image. Every action
    of every workflow is pinned by a commit's sha, its release beside it."""
    text = re.sub(r"(?m)^\s*#.*\n", "", (WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
    head, jobs = text.split("\njobs:\n")
    assert head[head.index("on:\n"):head.index("permissions:")].split() == [
        "on:", "push:", "tags:", '["v*"]', "release:", "types:", "[published]", "workflow_dispatch:"]
    assert "permissions: {}" in head
    assert not re.search(r"secrets\.|gamedata|\.iso\b|AZURKIT_ISO|pull_request|workflow_run|branches:|inputs:", text, re.I)
    bodies = _release_jobs()
    assert {name: dict(re.findall(r"^      ([a-z-]+): (read|write)$", body[body.index("permissions:"):], re.M))
            for name, body in bodies.items()} == RELEASE_PERMISSIONS
    assert re.findall(r"(?m)^    environment: (\w+)$", jobs) == ["pypi"] and "environment: pypi" in bodies["pypi"]
    assert "pypa/gh-action-pypi-publish@" in bodies["pypi"] and "actions/deploy-pages@" in bodies["pages"]
    assert "--draft" in bodies["draft"] and "release create" in bodies["draft"]
    unpinned = [f"{path.name}: {use}" for path in sorted(WORKFLOWS.glob("*.yml"))
                for use in USES.findall(path.read_text(encoding="utf-8")) if not PINNED.fullmatch(use)]
    assert unpinned == []


DOWNLOAD = re.compile(r"\bgit clone\b|\bgit -C \S+ (?:-c \S+ )*(?:checkout|fetch)\b|\bplaywright install-deps\b")
"""A workflow's setup downloads with no retry of their own: a clone, a fetch, a partial clone's checkout (which may
fetch its files' blobs) and apt under Playwright's install-deps."""


def test_each_workflow_setup_download_with_no_retry_of_its_own_runs_through_one_bounded_retry_that_fails_by_name():
    """Step 4.4ci46: run 42255487123's Linux job failed when apt under
    ``playwright install-deps`` lost two packages to a mirror that closed the
    connection. In every workflow, a step that runs a :data:`DOWNLOAD`
    sources ``scripts/ci_retry.sh`` first and runs each as ``retry "WHAT"
    COMMAND``, on that line or in a function of the step's that a retry line
    names, whose commands are joined by ``&&`` (bash's -e is off inside it)
    and whose clone first deletes what a failed one left. ``retry`` tries 6
    times (``--tries=N``: N), each wait 30 s longer than the last, 7.5 min of
    waits (Step 4.5t: an outage of GitHub's release downloads lasted minutes),
    then fails the step naming WHAT and the last exit code."""
    helper = (ROOT / "scripts" / "ci_retry.sh").read_text(encoding="utf-8")
    assert "  local tries=6 what try=1 status=0\n  case $1 in --tries=*) tries=${1#--tries=}; shift ;; esac\n" in helper
    assert re.search(r'(?m)^  while \[ "\$try" -le "\$tries" \]; do\n    "\$@" && return 0\n    status=\$\?\n', helper)
    assert "      sleep $((try * 30))\n    fi\n    try=$((try + 1))\n  done\n" in helper
    assert helper.endswith('  echo "::error::$what failed $tries times (exit $status)"\n  return "$status"\n}\n')
    retried = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for step in re.split(r"(?m)^      - ", path.read_text(encoding="utf-8"))[1:]:
            lines = [line.strip() for line in step.splitlines() if not line.strip().startswith("#")]
            if not any(DOWNLOAD.search(line) for line in lines):
                continue
            calls = {m[2]: m[1] for line in lines if (m := re.match(r'retry (?:--tries=\d+ )?"([^"]+)" (\S+)', line))}
            bodies, name = {}, None
            for at, line in enumerate(lines):
                if start := re.match(r"(\w+)\(\) \{", line):
                    name = start[1]
                    bodies[name] = [re.sub(r"\s+#.*", "", line)]   # its comment left out
                elif name:
                    bodies[name].append(line)
                if DOWNLOAD.search(line):
                    where = f"{path.name}: {line}"
                    assert ". scripts/ci_retry.sh" in lines[:at], where
                    assert re.match(r'retry (--tries=\d+ )?"', line) or name in calls, where
                if name and (line == "}" or line.endswith("; }")):
                    name = None
            for function in calls.keys() & bodies.keys():
                body = "\n".join(bodies[function])
                commands = re.split(r"\s+&&\s+", body.split("{", 1)[1].rsplit("}", 1)[0].strip().rstrip(";"))
                assert not any(re.search(r";|\n", command) for command in commands), body
                for command in commands:
                    if "git clone" in command:
                        target = re.search(r' ("[^"]+")$', command)
                        assert target and commands[0] == f"rm -rf {target[1]}", body
            retried += [(path.name, what) for what in calls.values()]
    assert sorted(retried) == [("tests.yml", "Azurik-Custom-Content's clone"),
                               ("tests.yml", "the browsers' system libraries (playwright install-deps)"),
                               ("tests.yml", "the browsers' system libraries (playwright install-deps)"),
                               ("tests.yml", "the game data's $file"),
                               ("tests.yml", "the game data's tree")]


UV_SYNC = 'retry "uv sync" uv sync --locked --no-build'
"""Every workflow's one form of a sync (Step 4.4ci55)."""


def test_every_workflows_uv_sync_builds_nothing_and_runs_through_the_bounded_retry_before_any_uv_run():
    """Step 4.4ci55: run 42335356378's Intel job lost its ``uv sync`` to a
    request uv's own 3 retries gave up on after 48.8 s. Each workflow's
    every sync is :data:`UV_SYNC` (no ``uv sync`` in any other form), in a
    step that sources ``scripts/ci_retry.sh`` first, so it tries 6 times
    and fails by name; ``--no-build`` runs no package's own code and fails
    a package with no wheel by name. In each job a ``uv run`` (which syncs
    what isn't) comes only after that job's sync; a ``uv run --no-project``
    (Step 4.4dx5's matrix job: the standard library alone) syncs nothing."""
    synced = {}
    for path in sorted(WORKFLOWS.glob("*.yml")):
        text = re.sub(r"(?m)^\s*#.*\n", "", path.read_text(encoding="utf-8"))
        jobs = re.split(r"(?m)^  [\w-]+:\n", text.split("\njobs:\n", 1)[1])[1:]
        for job in jobs:
            code = [line.strip() for line in job.splitlines() if not re.match(r"\s*(- )?name:", line)]
            syncs = [at for at, line in enumerate(code) if "uv sync" in line]
            assert [code[at] for at in syncs] == [UV_SYNC] * len(syncs), path.name
            assert all(code[at - 1] == ". scripts/ci_retry.sh" for at in syncs), path.name
            runs = [at for at, line in enumerate(code) if "uv run" in line and "uv run --no-project" not in line]
            assert not runs or (syncs and syncs[0] < runs[0]), f"{path.name}: {code[runs[0]]}"
            synced[path.name] = synced.get(path.name, 0) + len(syncs)
    assert synced == {"apps.yml": 1, "checks.yml": 2, "pins.yml": 0, "release.yml": 3, "tests.yml": 2}


WEB_CACHE = """          key: ${{ steps.web-tools.outputs.key }}
          path: |
            ${{ steps.web-tools.outputs.pyodide }}
            ${{ steps.web-tools.outputs.browsers }}
"""
"""The web tools' cache's key and folders, alike in its restore and its save (``web_tools.cache``)."""


def test_ci_keeps_what_web_tools_fetches_in_a_cache_keyed_by_its_versions_os_and_kept_files_a_missed_restore_emptied(
        monkeypatch):
    """Step 4.5t: run 42467070736's jobs (911040d) failed as GitHub's release
    downloads answered Pyodide's core 504 for minutes. In each ``tests.yml``
    job that runs ``scripts/web_tools.py``, a step before its fetch
    restores :data:`WEB_CACHE` (``actions/cache/restore``), the next removes
    its two folders on a miss alone (a restore cut short in its extraction
    leaves part files, never kept or saved), and the step after the fetch
    saves it on a miss alone, its key and two folders printed into the job's
    outputs by ``web_tools.py --cache`` the step before: Pyodide's folder and
    Playwright's browsers', nothing else, both saved before any step reads a
    secret or the tier's folder (no key or image is on the runner yet); no
    other step of any workflow names a cache action. The key names the exact
    versions (Pyodide's, its packages, the locked playwright's) and the host,
    and moves when what is kept does (a file of Pyodide's, an engine's name
    or its install, as Chromium's headless shell alone) with no version moved."""
    from importlib.metadata import version
    import platform

    from scripts import web_tools
    text = (WORKFLOWS / "tests.yml").read_text(encoding="utf-8")
    jobs = re.split(r"(?m)^  ([\w-]+):\n", text.split("\njobs:\n", 1)[1])
    cached = []
    for name, job in zip(jobs[1::2], jobs[2::2]):
        steps = re.split(r"(?m)^      - ", job)[1:]
        fetches = [at for at, step in enumerate(steps)
                   if "        run: uv run --locked python scripts/web_tools.py\n" in step]
        if not fetches:
            continue
        [at] = fetches
        key, restore, empty, save = steps[at - 3], steps[at - 2], steps[at - 1], steps[at + 1]
        assert "id: web-tools\n" in key and \
            'run: uv run --locked python scripts/web_tools.py --cache >> "$GITHUB_OUTPUT"\n' in key, name
        assert "id: web-cache\n" in restore and "uses: actions/cache/restore@" in restore, name
        assert "if: steps.web-cache.outputs.cache-hit != 'true'\n" in save and "uses: actions/cache/save@" in save, name
        assert empty.endswith("        if: steps.web-cache.outputs.cache-hit != 'true'\n        env:\n"
                              "          PYODIDE: ${{ steps.web-tools.outputs.pyodide }}\n"
                              "          BROWSERS: ${{ steps.web-tools.outputs.browsers }}\n"
                              '        run: rm -rf "$PYODIDE" "$BROWSERS"\n'), name
        assert restore.endswith(f"with:\n{WEB_CACHE}") and re.sub(r"(?m)^ *#.*\n", "", save).endswith(
            f"with:\n{WEB_CACHE}"), name
        assert not [s for s in steps[:at + 2] if re.search(r"secrets\.|TIER_ROOM|\.iso\b", s)], name
        cached.append(name)
    assert cached == ["pure", "vanilla"]
    caches = [f"{path.name}: {use}" for path in sorted(WORKFLOWS.glob("*.yml"))
              for use in USES.findall(path.read_text(encoding="utf-8")) if use.startswith("actions/cache")]
    assert len(caches) == 4 and all(use.startswith("tests.yml: actions/cache/") for use in caches), caches
    made = web_tools.cache(ROOT)
    assert {(ROOT / made[name]).resolve() for name in ("pyodide", "browsers")} == {
        web_tools.pyodide_dir(ROOT).resolve(), web_tools.browsers_dir(ROOT).resolve()} and set(made) == {
        "key", "pyodide", "browsers"}
    assert {f"pyodide{web_tools.VERSION}", *web_tools.PACKAGES, f"playwright{version('playwright')}",
            platform.machine()} <= set(made["key"].split("-")), made["key"]
    chromium = web_tools.BROWSERS["chromium"]
    for name, value in (("FILES", web_tools.FILES[:-1]), ("install_args", lambda engine: [engine]),
                        ("BROWSERS", web_tools.BROWSERS | {"chromium": ("chromium", chromium[1])})):
        with monkeypatch.context() as patched:
            patched.setattr(web_tools, name, value)
            assert web_tools.cache(ROOT)["key"] != made["key"], name
    assert web_tools.cache(ROOT)["key"] == made["key"]


GITHUB_ED25519 ="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl"
"""github.com's published ed25519 host key (``GET https://api.github.com/meta``'s ``ssh_keys``), the key
ssh.github.com serves on port 443 too."""


def test_the_game_datas_fetches_go_over_ssh_on_githubs_https_port_to_one_pinned_host_and_a_dead_connection_ends_its_try():
    """Step 4.4ci50: run 42313664434's Intel job lost port 22 to github.com
    for minutes (a connect timed out, a fetch was cut) and its third try sat
    2 h 11 min on a dead connection, so the job ended before any test. Every
    fetch of the game data (the clone, and each file's blob through its
    origin) goes to ``ssh://git@ssh.github.com:443/``, GitHub's documented
    route over its HTTPS port, and no workflow names the port-22 route; the
    one known host is ``[ssh.github.com]:443`` with :data:`GITHUB_ED25519`,
    checked strictly; ssh gives up a connect after 30 s and a connection
    silent 60 s, so ``scripts/ci_retry.sh``'s next try runs; and the vanilla
    job's egress block names ssh.github.com:443 and no port 22."""
    text = (WORKFLOWS / "tests.yml").read_text(encoding="utf-8")
    step = next(s for s in re.split(r"(?m)^      - ", text) if "${{ secrets.GAMEDATA_DEPLOY_KEY }}" in s)
    code = re.sub(r"(?m)^\s*#.*\n", "", step)
    assert re.findall(r"(?:ssh://)?git@[\w.:/-]+", code) == [
        "ssh://git@ssh.github.com:443/Azurik-Modding-Hub/AzurKit-gamedata.git"]
    assert not [path.name for path in WORKFLOWS.glob("*.yml")
                if re.search(r"git@github\.com[:/]", path.read_text(encoding="utf-8"))]
    assert re.findall(r'echo "([^"]*)" (>>?) "\$hosts"', code) == [(f"[ssh.github.com]:443 {GITHUB_ED25519}", ">")]
    ssh = re.search(r'export GIT_SSH_COMMAND="ssh -i \$key ((?:-o \w+=\S+ ?)+)"\n', code)
    assert dict(re.findall(r"-o (\w+)=(\S+)", ssh[1])) == {
        "IdentitiesOnly": "yes", "UserKnownHostsFile": "$hosts", "StrictHostKeyChecking": "yes",
        "ConnectTimeout": "30", "ServerAliveInterval": "15", "ServerAliveCountMax": "4"}
    hosts = re.search(r"allowed-endpoints: >-\n((?: {12}.*\n)+)", text.split("\n  vanilla:\n", 1)[1])[1].split()
    assert "ssh.github.com:443" in hosts and not [host for host in hosts if host.endswith(":22")]


def test_every_https_fetch_in_a_workflow_ends_a_stalled_transfer():
    """Step 4.52a (ci50's other half): the game data's ssh ends a silent
    connection (above), but Azurik-Custom-Content's HTTPS fetch had no
    bound, so a stalled transfer could wait out the vanilla job's 330
    minutes. Every git clone or fetch of an ``https://`` URL in a workflow
    gives up under 1000 bytes a second for 60 s (``http.lowSpeedLimit``,
    ``http.lowSpeedTime``), so ``scripts/ci_retry.sh``'s next try runs."""
    bounds = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip().startswith("#"):
                bounds += [(path.name, dict(re.findall(r"-c http\.(lowSpeed\w+)=(\S+)", command)))
                           for command in re.split(r"\s*(?:&&|\|\||;)\s*", line)
                           if DOWNLOAD.search(command) and "https://" in command]
    assert bounds and all(bound == {"lowSpeedLimit": "1000", "lowSpeedTime": "60"} for _, bound in bounds), bounds


def test_the_game_data_comes_a_file_a_fetch_each_retried_alone_and_its_checkout_after_that_fetch_fetches_nothing():
    """Step 4.5e: runs 42313664434 (Intel) and 42387860921 (Apple Silicon)
    lost the macOS runner's whole network for minutes 2.5 min into the Europe
    folder's one 2.1 GiB fetch (a sparse set's), and each of its 3 tries,
    1.5 min of waits apart, started that fetch over inside the outage. The
    clone holds the commit and its trees, no sparse set is left, and the
    root's three small files, then each file of the release's folder
    (``ls-tree``: a part is 90 MiB), come through ``part``, a retry of its
    own of 6 tries, 7.5 min of waits. Step 4.5h: ``part`` fetches the files'
    blobs in a ``git fetch`` of their own (the command git's lazy fetch runs,
    with no background maintenance left to hold the folder the step deletes)
    and then checks them out with lazy fetching off, since Git for Windows'
    FSCache, on across a checkout's files, served that checkout the object
    folder's listing from before its own lazy fetch, so it never saw the blob
    just fetched (the bdcf682 candidate's two Windows jobs: "unable to read
    sha1 file of .gitattributes", exit 255, all 6 tries)."""
    text = (WORKFLOWS / "tests.yml").read_text(encoding="utf-8")
    step = next(s for s in re.split(r"(?m)^      - ", text) if "${{ secrets.GAMEDATA_DEPLOY_KEY }}" in s)
    code = re.sub(r"(?m)^\s*#.*\n", "", step)
    assert "sparse" not in code
    assert re.findall(r"git clone (.*)", code) == [
        '--quiet --depth 1 --filter=blob:none --no-checkout '
        'ssh://git@ssh.github.com:443/Azurik-Modding-Hub/AzurKit-gamedata.git "$gd" &&']
    assert re.findall(r"(?m)^(.*)\bgit -C (.*) (checkout|fetch)\b(.*)$", code) == [
        ("              ", '"$gd" -c fetch.negotiationAlgorithm=noop', "fetch",
         " --quiet --no-tags --no-write-fetch-head --recurse-submodules=no --filter=blob:none --no-auto-maintenance"
         " origin $blobs &&"),
        ("              GIT_NO_LAZY_FETCH=1 ", '"$gd"', "checkout", ' --quiet HEAD -- "$@"')]
    assert re.search(r'(?m)^ +tree\(\) \{\n +rm -rf "\$gd" &&\n +git clone .*&&\n'
                     r' +part \.gitattributes reassemble\.py manifest\.json\n +\}\n', code)
    assert re.search(r'(?m)^ +part\(\) \{ .*\n +blobs="\$\(git -C "\$gd" rev-parse "\$\{@/#/HEAD:\}"\)" &&\n'
                     r' +git -C "\$gd" -c .* fetch .* origin \$blobs &&\n +GIT_NO_LAZY_FETCH=1 git .*\n +\}\n', code)
    assert re.findall(r"(?m)^ +(retry .*)$", code) == [
        'retry --tries=6 "the game data\'s tree" tree', 'retry --tries=6 "the game data\'s $file" part "$file"']
    loop = re.search(r'(?m)^ +files="\$\(git -C "\$gd" ls-tree -r --name-only HEAD -- "\$1"\)"\n(?: +.*\n)?'
                     r' +for file in \$files; do\n +retry --tries=6 "the game data\'s \$file" part "\$file"\n', code)
    assert loop


def test_a_dispatched_dry_run_builds_and_checksums_the_release_but_reaches_no_attestation_draft_pypi_or_pages():
    """D1068 (Step 4.4ci8): each job's ``if:`` and ``needs`` read under each
    event that starts ``release.yml``. A dispatch on main runs check, the
    three apps, the wheel and sdist, the site and ``SHA256SUMS``, none of
    them holding an id-token or a write, and never attest (Sigstore's
    public log), the draft, pypi or pages; a v* tag's push still runs
    everything to the draft, and the published draft's run check, the site,
    pypi and pages. No job overrides a skipped need (``always()``)."""
    bodies = _release_jobs()
    assert not re.search(r"always\(\)|failure\(\)|cancelled\(\)", "".join(bodies.values()))
    names = {"github.repository": "'Azurik-Modding-Hub/AzurKit'", "&&": " and ", "||": " or "}

    def runs(event: str, ref: str) -> set[str]:
        went: set[str] = set()
        for name, body in bodies.items():   # each job after those it needs
            when = re.search(r"(?m)^    if: (?:>-\n((?:      .*\n)+)|(.*)\n)", body)
            rule = " ".join("".join(when.groups(default="")).split()) if when else "True"
            for word, value in names.items() | {"github.event_name": repr(event), "github.ref": repr(ref)}.items():
                rule = rule.replace(word, value)
            need = re.search(r"(?m)^    needs: \[?([\w, ]+)\]?$", body)
            if eval(rule, {"__builtins__": {}, "startsWith": str.startswith}) and all(
                    n.strip() in went for n in (need[1].split(",") if need else ())):
                went.add(name)
        return went

    dry = runs("workflow_dispatch", "refs/heads/main")
    assert dry == DRY_RUN
    assert all(how == "read" for name in dry for how in RELEASE_PERMISSIONS[name].values())
    assert runs("push", "refs/tags/v0.9.0") == dry | {"attest", "draft"}
    assert runs("release", "refs/tags/v0.9.0") == {"check", "site", "pypi", "pages"}


def test_each_release_job_starts_behind_harden_runner_the_dry_runs_blocking_all_but_their_hosts_the_rest_auditing():
    """Step 4.4ci9: every job of ``release.yml`` starts with harden-runner,
    pinned as ``tests.yml``'s. The jobs a dry run reaches (:data:`DRY_RUN`)
    block every host but those they name; attest, draft, pypi and pages,
    which no dry run reaches, only audit, so a host no run has seen can't
    fail the first tag's run (their insights name the hosts for a block)."""
    pin = re.search(r"uses: (step-security/harden-runner@.*)", (WORKFLOWS / "tests.yml").read_text(encoding="utf-8"))[1]
    first = {name: body.split("    steps:\n", 1)[1].split("\n      - ", 1)[0] for name, body in _release_jobs().items()}
    assert {name: f"uses: {pin}\n" in step for name, step in first.items()} == dict.fromkeys(first, True)
    policy = {name: re.search(r"egress-policy: (\w+)", step)[1] for name, step in first.items()}
    assert policy == {name: "block" if name in DRY_RUN else "audit" for name in first}
    hosts = {name: re.findall(r"(?m)^ {12}(.*)$", step) for name, step in first.items()}
    assert all(re.fullmatch(r"[a-z0-9.-]+:\d+", host) for name in DRY_RUN for line in hosts[name] for host in line.split())
    assert [name for name in first if bool(hosts[name]) != (name in DRY_RUN)] == []


UV_RUNNERS = {"aarch64-apple-darwin": "tar.gz", "x86_64-pc-windows-msvc": "zip", "x86_64-unknown-linux-gnu": "tar.gz"}
"""uv's artifact for each runner the workflows run on, and its archive's format (no Intel Mac's since Step 4.67a)."""


def test_every_setup_uv_step_reads_its_manifest_inline_the_record_of_the_uv_it_installs_alike_in_every_workflow():
    """Step 4.4ci43: setup-uv v10.3.3 reads uv's manifest from
    releases.astral.sh in at most 5 s, its body too, and retries only a
    request that got no headers, so one slow answer failed a job (run
    42236495854's Intel job). Every setup-uv step of every workflow names
    ``manifest-file: ${{ env.SETUP_UV_MANIFEST }}``, a ``data:`` URL in the
    workflow's env that setup-uv reads without a request: one record, the
    version every step installs, an artifact for each runner from uv's own
    GitHub release with its sha256, and no ``#`` or ``%`` (a URL's fragment
    or escape would change it); the same record in every workflow."""
    manifests = set()
    for path in sorted(WORKFLOWS.glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        steps = [step for step in re.split(r"(?m)^(?=      - )", text)
                 if re.search(r"(?m)^ +(?:- )?uses: astral-sh/setup-uv@", step)]
        assert len(steps) == text.count("uses: astral-sh/setup-uv@"), path.name
        if not steps:
            continue
        named = r"(?m)^          manifest-file: \$\{\{ env\.SETUP_UV_MANIFEST \}\}$"
        assert all(re.search(named, step) for step in steps), path.name
        versions = {re.search(r'(?m)^          version: "([^"]+)"$', step)[1] for step in steps}
        block = re.search(r"(?m)^env:\n(?:  .*\n)*?  SETUP_UV_MANIFEST: >-\n((?:    .*\n)+)", text)
        manifest = " ".join(line.strip() for line in block[1].splitlines())   # YAML's folding
        assert manifest.startswith("data:application/x-ndjson,") and not set("#%") & set(manifest), path.name
        record = json.loads(manifest.split(",", 1)[1])
        assert {record["version"]} == versions, path.name
        version = record["version"]
        assert {a["platform"]: a["url"] for a in record["artifacts"]} == {
            platform: f"https://github.com/astral-sh/uv/releases/download/{version}/uv-{platform}.{form}"
            for platform, form in UV_RUNNERS.items()}, path.name
        assert all(a["archive_format"] == UV_RUNNERS[a["platform"]] and re.fullmatch(r"[0-9a-f]{64}", a["sha256"])
                   for a in record["artifacts"]), path.name
        manifests.add(manifest)
    assert len(manifests) == 1


def test_the_uv_the_workflows_install_meets_pyprojects_required_version_and_builds_with_its_own_uv_build():
    """Step 4.44a (D1216): CI's uv moved with this Mac's to 0.13.7. The one
    uv every workflow installs (the test above holds each step to its
    record) is inside ``[tool.uv] required-version``, else every uv command
    refuses the project, and inside the build-system's ``uv_build`` range, so
    a build (``uv build``, a sync's install of the project) runs that uv's
    own backend without the "does not contain the current uv version"
    warning uv 0.13.7 printed against ``uv_build<0.13``."""
    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.utils import canonicalize_name
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    (backend,) = map(Requirement, project["build-system"]["requires"])
    assert canonicalize_name(backend.name) == "uv-build" and project["build-system"]["build-backend"] == "uv_build"
    (version,) = {found for path in WORKFLOWS.glob("*.yml") for found in re.findall(
        r'data:application/x-ndjson,\{"version": "([^"]+)"', path.read_text(encoding="utf-8"))}
    assert version in SpecifierSet(project["tool"]["uv"]["required-version"]) and version in backend.specifier


def test_a_lane_branch_named_for_a_runner_runs_its_rows_and_linuxs_pure_tier_and_every_other_push_runs_every_row(
        monkeypatch, tmp_path, capsys):
    """Step 4.4dx9 (D1123's scope): two lanes' runs sat their 7 macOS jobs each on main's 5 slots, and one waited
    44-121 min. ``tests.yml``'s first job (``scripts/ci_matrix.py``, run here as CI runs it, its ``$GITHUB_OUTPUT``
    read back) gives a lane branch whose name ends in ``-arm64``, ``-windows`` or ``-linux`` that runner's rows of
    main's (a macOS runner's pure tier in its part 1) and Linux's pure tier, nothing else; main, a lane branch named
    otherwise (``-intel`` too since Intel Macs' runner went, Step 4.67a), a pull request and a fork's push run what
    they ran before, so main runs everything."""
    from scripts import ci_matrix

    def rows(event: str, ref: str, repository: str = ci_matrix.REPOSITORY) -> dict[str, list[dict]]:
        out = tmp_path / f"output{len(list(tmp_path.iterdir()))}"
        for name, value in (("GITHUB_EVENT_NAME", event), ("GITHUB_REPOSITORY", repository), ("GITHUB_REF", ref),
                            ("GITHUB_OUTPUT", str(out))):
            monkeypatch.setenv(name, value)
        assert ci_matrix.main() == 0 and capsys.readouterr().out.startswith("pure: ")
        return {kind: json.loads(got) for kind, got in re.findall(r"(?m)^(pure|vanilla)=(.*)$", out.read_text())}

    every, pull = rows("push", "refs/heads/main"), rows("pull_request", "refs/pull/9/merge")
    assert {row["label"] for row in every["vanilla"]} == set(ci_matrix.RUNNERS) and not pull["vanilla"]
    for branch, label in (("p2/4.4ci47-webkit-arm64", "macos-arm64"), ("p2/4.4dx9-lanes-windows", "windows-x86_64"),
                          ("p2/4.4dx9-lanes-linux", "linux-x86_64"), ("p2/4.4x-macos-arm64", "macos-arm64")):
        got = rows("push", f"refs/heads/{branch}")
        assert got == {"pure": [row for row in every["pure"] if row["label"] in (label, "linux-x86_64")],
                       "vanilla": [row for row in every["vanilla"] if row["label"] == label]}, branch
        tiers = [row["label"] for row in got["pure"]] + [row["label"] for row in got["vanilla"] if "pure" in row]
        assert sorted(tiers) == sorted({label, "linux-x86_64"}), (branch, tiers)
    for branch in ("p2/4.4dx5-mac-slots", "p2/4.4ci47-arm64-crash", "p2/4.4x-ARM64", "p2/arm64", "p2/4.4x-arm64x",
                   "p2/4.4ci48-memory-intel"):
        assert rows("push", f"refs/heads/{branch}") == every, branch
    assert rows("push", "refs/heads/p2/4.4x-arm64", "someone/AzurKit") == pull


PROXY_TOOLS_MODULE = "d1539d95e1a713c068ca81d42e047b2c76568964cf277596d4e19efb22f476be"
"""The sha256 of ``proxy_tools/__init__.py`` in proxy-tools 0.1.0's sdist on PyPI (``proxy_tools-0.1.0.tar.gz``,
sha256 ``ccb3751f529c…``), its one release."""


def test_every_locked_package_but_the_project_has_a_wheel_and_proxy_tools_is_the_one_its_sdist_builds():
    """Step 4.4ci55: proxy-tools, pywebview's, has only an sdist, so every
    ``uv sync --locked`` built it, asking PyPI's index for setuptools, the
    one index ask a locked sync made: run 42335356378's Intel job failed on
    it before any test. Each package ``uv.lock`` pins but the project has a
    wheel, and proxy-tools' is ``vendor/``'s, the one file there, at the
    lock's sha256: its sdist's module unchanged, its METADATA's licence MIT."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    assert [p["name"] for p in lock if not p.get("wheels")] == ["azurkit"]
    vendored = [p for p in lock if "path" in p["source"]]
    assert [(p["name"], p["source"]["path"]) for p in vendored] == [
        ("proxy-tools", "vendor/proxy_tools-0.1.0-py3-none-any.whl")]
    wheel = ROOT / vendored[0]["source"]["path"]
    assert [path.name for path in wheel.parent.iterdir()] == [wheel.name]
    assert [w["hash"] for w in vendored[0]["wheels"]] == [f"sha256:{hashlib.sha256(wheel.read_bytes()).hexdigest()}"]
    with zipfile.ZipFile(wheel) as zf:
        meta = "proxy_tools-0.1.0.dist-info/"
        assert sorted(zf.namelist()) == [*(f"{meta}{name}" for name in ("METADATA", "RECORD", "WHEEL", "top_level.txt")),
                                         "proxy_tools/__init__.py"]
        assert hashlib.sha256(zf.read("proxy_tools/__init__.py")).hexdigest() == PROXY_TOOLS_MODULE
        assert "\nLicense: MIT\n" in zf.read(f"{meta}METADATA").decode()


# Step 4.28b: Modkit's suite guards and the encoding rule, ported lean.


def _called(node: ast.AST) -> str:
    """``f`` for a call ``f(...)`` or ``x.f(...)``; "" for anything else."""
    func = getattr(node, "func", None)
    return getattr(func, "attr", getattr(func, "id", "")) if isinstance(node, ast.Call) else ""


def _source_text(node: ast.AST, names: set[str]) -> bool:
    """Whether ``node`` holds ``inspect.getsource``'s text (or a name in
    ``names``, bound to it): its call, a method of its text or a call taking
    it positionally (``re.search``, ``all``, ``dedent``), not one that only
    takes it by keyword (``run(python=...)`` ships it to run)."""
    if _called(node) == "getsource" or isinstance(node, ast.Name) and node.id in names:
        return True
    if isinstance(node, ast.Call):
        return _source_text(node.func, names) or any(_source_text(arg, names) for arg in node.args)
    return any(_source_text(child, names) for child in ast.iter_child_nodes(node))


def suite_lint(trees: dict[str, ast.Module]) -> list[str]:
    """``"<file>:<line> <test>: <why>"`` for each test of ``trees`` (a file
    name's AST; ``tests/_*.py``'s helpers among them) that passes whatever
    the code it checks does: one asserting nothing, only ``len(x) >= 0``,
    only under an ``if`` or only a non-zero exit (AZ-073), one asserting on
    ``inspect.getsource`` text (AZ-066), and a skip on a constant condition
    in any file, conftest and the helpers too (AZ-065). An assertion is an ``assert``, a raise but SkipTest's, an
    ``assert*`` or ``fail*`` call, ``pytest.raises`` or ``warns``, or a call
    of a helper (a function of ``trees``) that makes one; a nested ``def``
    asserts only when called, a lambda only as a call's argument."""
    funcs = [n for tree in trees.values() for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("test")]
    helpers: set[str] = set()

    def asserts(node: ast.AST, by_helper: bool = True) -> bool:
        if isinstance(node, ast.Raise):
            return node.exc is None or "SkipTest" not in ast.unparse(node.exc)
        name = _called(node)
        return isinstance(node, ast.Assert) or bool(name) and (
            name.startswith(("assert", "fail")) or name in {"raises", "warns", "deprecated_call"}
            or by_helper and name in helpers)

    while (found := {f.name for f in funcs if any(map(asserts, ast.walk(f)))}) - helpers:
        helpers |= found
    hits = []
    for file, tree in trees.items():
        hits += [f"{file}:{n.lineno} {_called(n)}({ast.unparse(n.args[0])}): a skip on a constant condition"
                 for n in ast.walk(tree) if _called(n) in {"skipIf", "skipUnless", "skipif"} and n.args
                 and isinstance(n.args[0], ast.Constant)]   # conftest's and the helpers' marks too
        if not file.startswith("test_"):
            continue
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) or not fn.name.startswith("test"):
                continue
            made: list[tuple[ast.AST, bool]] = []   # each assertion, and whether it is under an if

            def visit(node: ast.AST, under_if: bool, parent: ast.AST | None) -> None:
                if asserts(node):
                    made.append((node, under_if))
                if (node is not fn and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                        or isinstance(node, ast.Lambda) and not isinstance(parent, (ast.Call, ast.keyword))):
                    return
                branch = isinstance(node, ast.If) and not all(   # an if/else asserting in both arms asserts
                    any(map(asserts, ast.walk(ast.Module(arm, [])))) for arm in (node.body, node.orelse))
                for child in ast.iter_child_nodes(node):
                    visit(child, under_if or (branch and child is not node.test), node)

            visit(fn, False, None)
            sourced: set[str] = set()
            for _ in range(2):   # and a name bound to a method of its text
                sourced |= {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and _source_text(n.value, sourced)
                            for t in n.targets if isinstance(t, ast.Name)}
            calls = [n for n, _ in made if isinstance(n, ast.Call)]
            if any(_source_text(part, sourced) for n, _ in made if asserts(n, by_helper=False)
                   for part in ([n.test] if isinstance(n, ast.Assert) else [*getattr(n, "args", ()),
                                *(k.value for k in getattr(n, "keywords", ()))])):
                why = "asserts on inspect.getsource text"
            elif not made:
                why = "asserts nothing"
            elif any(_called(c) == "assertGreaterEqual" and len(c.args) == 2 and _called(c.args[0]) == "len"
                     and isinstance(c.args[1], ast.Constant) and c.args[1].value == 0 for c in calls):
                why = "asserts len(...) >= 0"
            elif all(under for _, under in made) and not any(
                    isinstance(n, ast.Raise) or _called(n).startswith("fail") for n, _ in made):
                why = "asserts only under an if"   # `if bad: pytest.fail()` checks; `if ok: assert` doesn't
            elif any(_called(c) == "assertNotEqual" and "returncode" in ast.unparse(c) for c in calls) and not any(
                    isinstance(n, ast.Attribute) and n.attr in ("stdout", "stderr") for n in ast.walk(fn)):
                why = "checks only for a non-zero exit code"
            else:
                continue
            hits.append(f"{file}:{fn.lineno} {fn.name}: {why}")
    return hits


def test_no_test_passes_whatever_the_code_it_checks_does():
    """Modkit's AZ-065, AZ-066 and AZ-073: ``skipif(False)`` never skips (and
    ``True`` always does), a test asserting on ``inspect.getsource`` text
    passes once the code it guards is gone but a comment names it, and a
    test that asserts nothing, only ``len(x) >= 0``, only under an ``if`` or
    only a non-zero exit (any crash makes one) passes whatever the code
    does. No test does any of these (:func:`suite_lint`); the probe holds
    the lint's own edges."""
    probe = ("def test_raises():\n"
             "    with pytest.raises(ValueError): int('x')\n"
             "def test_if_else():\n"
             "    if win: assert a == 1\n"
             "    else: assert a == 2\n"
             "def test_by_a_callback():\n"
             "    run(lambda: checked(1))\n"
             "def checked(x):\n"
             "    assert x\n"
             "def test_skip_raise(self):\n"
             "    if not ok: raise unittest.SkipTest('x')\n"
             "def test_uncalled_stub():\n"
             "    def stub(): assert False\n"
             "def test_only_if_ok():\n"
             "    if ok: assert x\n"
             "def test_source():\n"
             "    text = inspect.getsource(f).strip()\n"
             "    assert 'x' in text\n"
             "def test_runs_the_source():\n"
             "    assert run(python=inspect.getsource(f)) == 0\n"
             "@pytest.mark.skipif(False, reason='never')\n"
             "def test_never_skipped():\n"
             "    assert f()\n"
             "def test_dedented():\n"
             "    text = textwrap.dedent(inspect.getsource(f))\n"
             "    assert 'x' in text\n"
             "def test_searched():\n"
             "    assert re.search('x', inspect.getsource(f))\n"
             "def test_all_in():\n"
             "    assert all(n in inspect.getsource(f) for n in names)\n")
    helper = "slow = pytest.mark.skipif(True, reason='always')\n"
    assert suite_lint({"test_probe.py": ast.parse(probe), "_helpers.py": ast.parse(helper)}) == [
        "test_probe.py:21 skipif(False): a skip on a constant condition",
        "test_probe.py:10 test_skip_raise: asserts nothing",
        "test_probe.py:12 test_uncalled_stub: asserts nothing",
        "test_probe.py:14 test_only_if_ok: asserts only under an if",
        "test_probe.py:16 test_source: asserts on inspect.getsource text",
        "test_probe.py:24 test_dedented: asserts on inspect.getsource text",
        "test_probe.py:27 test_searched: asserts on inspect.getsource text",
        "test_probe.py:29 test_all_in: asserts on inspect.getsource text",
        "_helpers.py:1 skipif(True): a skip on a constant condition"]
    trees = {p.name: ast.parse(p.read_text(encoding="utf-8"), str(p)) for p in sorted((ROOT / "tests").glob("*.py"))}
    assert suite_lint(trees) == []


def test_no_test_module_is_named_after_the_pass_that_wrote_it():
    """Modkit's AZ-106 (D37): a test lives in the file of the behaviour area
    it pins, never in one named after a delivery wave, a tier, a bug-hunt
    batch or a pins pass; an id stays in its docstring."""
    wave = re.compile(r"test_(tier\d|next_wave|deep_pass|optimizations|audit_regressions|bughunt_|(last_)?pins\b|"
                      r"pins_|step_?\d|wave)")
    assert [p.name for p in sorted((ROOT / "tests").glob("test_*.py")) if wave.match(p.name)] == []


def text_io_without_encoding(source: str) -> list[int]:
    """The lines of ``source`` that read or write text in the locale's
    encoding: ``read_text`` or ``write_text``, or ``open`` in a text mode,
    with no ``encoding`` given by keyword or by position."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or any(k.arg == "encoding" for k in node.keywords):
            continue
        func, given = node.func, len(node.args)
        if isinstance(func, ast.Attribute) and func.attr in ("read_text", "write_text"):
            if given < (1 if func.attr == "read_text" else 2):
                lines.append(node.lineno)
        elif isinstance(func, ast.Name) and func.id == "open" and given < 4:
            mode = node.args[1] if given > 1 else next((k.value for k in node.keywords if k.arg == "mode"), None)
            if not (isinstance(mode, ast.Constant) and "b" in str(mode.value)):
                lines.append(node.lineno)
    return lines


def test_every_text_read_and_write_names_its_encoding():
    """Modkit's AZ-191: a text read or write in the locale's encoding reads
    a UTF-8 file holding ``→`` as cp1252 on Windows (UnicodeDecodeError on
    byte 0x8f) and writes one in it. Every one in the code (the package,
    devkit, shimkit, nativekit, the scripts, the icon's renderer and
    bootstrap.py) names its encoding; CI's Windows runs catch only what the
    tests read."""
    sources = [p for top in ("src", "devkit", "shimkit", "nativekit", "scripts", "assets")
               for p in sorted((ROOT / top).rglob("*.py"))] + sorted(ROOT.glob("*.py"))
    assert [f"{p.relative_to(ROOT).as_posix()}:{line}" for p in sources
            for line in text_io_without_encoding(p.read_text(encoding="utf-8"))] == []


# The text writes that may end their lines as the host does: none of them writes a file git tracks (its functions, and
# what they write)
OWN_LINE_ENDS = {
    "scripts/ci_matrix.py": ({"main"}, "the job's output file"),
    "scripts/ci_resources.py": ({"room_main"}, "the job's environment file"),
    "scripts/freeze.py": ({"freeze"}, "the app's commit stamp, in the build's scratch folder"),
    "scripts/fullsuite.py": ({"flake_stage", "hand_over", "ledger", "perf_busy", "perf_now", "perf_stage", "run", "runner",
                              "save", "took"}, "receipts, ledgers, locks and logs, in the git folder"),
    "scripts/land.py": ({"land"}, "the landings' log, in the git folder"),
    "scripts/perf.py": ({"drive"}, "a run's samples, in its scratch folder"),
    "scripts/record_goldens.py": ({"_job", "character"}, "a case's recipe, in a scratch folder"),
    "scripts/web_tools.py": ({"kept"}, "a lock"),
    "devkit/reach/l3_certify.py": ({"_write"}, "a run's results, in its evidence folder"),
    "devkit/reach/l3_contact.py": ({"_write"}, "a run's results, in its evidence folder"),
}
DEVKIT_RECORDERS = ("models/weapon_fit.py", "rando/author.py", "re/ghidra_snapshot.py", "re/new_shim.py",   # devkit's
                    "re/node_types.py", "reach/l3_certify.py", "reach/l3_contact.py")   # that write a tracked text file


def text_writes_with_the_hosts_line_ends(tree: ast.AST, inside: str = "<module>") -> list[tuple[int, str]]:
    """The line and the function of each text write in ``tree`` (``write_text``, or an open in a writing text mode)
    whose ``newline`` isn't given as ``"\\n"`` (or ``""``), so on Windows it ends its lines with ``"\\r\\n"``."""
    found = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.Call) and not any(
                k.arg == "newline" and isinstance(k.value, ast.Constant) and k.value.value in ("", "\n")
                for k in node.keywords):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            given = [*node.args[:2], *(k.value for k in node.keywords if k.arg == "mode")]
            modes = [a.value for a in given if isinstance(a, ast.Constant) and re.fullmatch("[rwxabt+]+", str(a.value))]
            if name == "write_text" or (name in ("open", "fdopen", "NamedTemporaryFile", "TemporaryFile") and any(
                    "b" not in mode and set(mode) & set("wxa+") for mode in modes)):
                found.append((node.lineno, inside))
        named = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        found += text_writes_with_the_hosts_line_ends(node, node.name if named else inside)
    return found


def test_every_text_write_in_the_scripts_and_devkits_recorders_ends_its_lines_the_same_on_every_host():
    """AZ-885: on Windows a text write ends its lines ``"\\r\\n"`` unless it says ``newline="\\n"``, so a script that
    writes a file git tracks writes other bytes there (``scripts/parts_version.py`` did, and read back another digest
    than it had written). Each text write in ``scripts/`` and in devkit's recorders says it, but the scratch, log, lock
    and receipt writes ``OWN_LINE_ENDS`` lists by function; a listed function with no such write fails too."""
    found: dict[tuple[str, str], list[int]] = {}
    for path in [*sorted((ROOT / "scripts").rglob("*.py")), *(ROOT / "devkit" / rel for rel in DEVKIT_RECORDERS)]:
        for line, inside in text_writes_with_the_hosts_line_ends(ast.parse(path.read_text(encoding="utf-8"))):
            found.setdefault((path.relative_to(ROOT).as_posix(), inside), []).append(line)
    listed = {(rel, name) for rel, (names, _) in OWN_LINE_ENDS.items() for name in names}
    bad = [f"{rel}:{line} (in {name}) gives no newline" for (rel, name), lines in sorted(found.items())
           if (rel, name) not in listed for line in lines]
    assert not bad, "\n".join(bad)
    assert sorted(listed - found.keys()) == []


# --- Step 4.28f: Modkit's unpinned lint, ported -----------------------------------------------------------------


def test_devlog_entries_are_well_formed_and_each_appears_once():
    """Each developer-log entry is its own file, ``docs/devlog/<section>/<step>-<slug>.md``
    (Modkit's Step 2.212, D970): one well-formed bullet, held once (not in two files, nor
    released in DEVLOG.md already), and none under DEVLOG.md's [Unreleased] the old way
    (``scripts/devlog.py``'s ``problems``, which a release's join refuses on too)."""
    found = devlog.problems()
    assert not found, "the developer log's entries:\n" + "\n".join(found)


# --- Step 4.30: Modkit's dead-code guard (AZ-105), ported ---------------------------------------------------------

CODE = ("src/", "devkit/", "shimkit/", "nativekit/")   # the code the guard holds: the package and the dev side
ENTRY_POINTS = {"main", "__getattr__", "__dir__"}   # named by pyproject's entry points or the module protocol


def _named(tree: ast.Module, used) -> None:
    """Count in ``used`` each name, attribute, import and string of ``tree`` but its ``__all__``'s."""
    in_all = {id(n) for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets) for n in ast.walk(node.value)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            used[n.id] += 1
        elif isinstance(n, ast.Attribute):
            used[n.attr] += 1
        elif isinstance(n, ast.alias):
            used[n.name] += 1
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in in_all:
            used[n.value] += 1


def test_every_module_level_function_is_named_somewhere_besides_its_own_def():
    """Modkit's AZ-105: every undecorated (or only ``@contextmanager``)
    module-level function of the code (:data:`CODE`) is named somewhere in
    the tracked tree besides its own ``def`` and an ``__all__`` entry: in a
    Python file as a name, an attribute, an import or a string, or called
    in a Markdown file (``name(``: a tool a seat or a reader calls by hand,
    as the xemu harness's are). Decorator-registered functions are out of
    scope. One nothing names is dead (D10): delete it. The other Python
    files are parsed only when they hold a name the code left unnamed."""
    import collections
    import subprocess

    files = [f for f in subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.py", "*.md"], capture_output=True,
                                       text=True, check=True, encoding="utf-8").stdout.split("\n") if f]
    defs, used = [], collections.Counter()
    for rel in (f for f in files if f.endswith(".py") and f.startswith(CODE)):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        defs += [(rel, node.lineno, node.name) for node in tree.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and all(isinstance(d, ast.Name) and d.id == "contextmanager" for d in node.decorator_list)]
        _named(tree, used)
    for rel in (f for f in files if not f.startswith(CODE) or f.endswith(".md")):
        text = (ROOT / rel).read_text(encoding="utf-8")
        if rel.endswith(".md"):
            used.update(re.findall(r"([A-Za-z_]\w*)\(", text))
        elif any(name in text for _, _, name in defs if not used[name]):
            _named(ast.parse(text), used)
    dead = sorted(f"{rel}:{line} {name}" for rel, line, name in defs if not used[name] and name not in ENTRY_POINTS)
    assert dead == [], "module-level functions nothing names:\n" + "\n".join(dead)
