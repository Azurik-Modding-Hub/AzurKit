"""Windows' download block and .NET, before the app's window (AZ-860, D1361).

A zip a browser downloads carries Windows' mark of the web (a ``Zone.Identifier`` stream, ZoneId 3), and Explorer's
Extract All copies it onto every file it extracts. The window on Windows runs pywebview in .NET Framework 4
(pythonnet's ``netfx``), whose loads from a file refuse an assembly from outside this computer's zone (pythonnet's
``Python.Runtime.dll``, pywebview's WebView2 assemblies) unless the program's config allows it; clr_loader swallows
the refusal, pythonnet then raises "Failed to resolve Python.Runtime.Loader.Initialize", and pywebview's coreclr retry
never helps, as pythonnet keeps the runtime that failed: the app stopped with a traceback. So:

- ``scripts/freeze.py`` writes ``AzurKit.exe.config`` beside the program, which allows those loads
  (``loadFromRemoteSources``) in the process's default domain, the one pythonnet loads in;
- before anything loads .NET, the frozen Windows app clears the mark from its own files (:func:`unblock`: its
  ``_internal`` folder and :data:`TOP`, never another file beside them) once one of its .NET assemblies
  (:data:`DOTNET`) carries it, ignoring a file it can't clear (a read-only or protected install, where the config
  still answers);
- then it loads .NET and pywebview's Windows platform itself (:func:`preload`), so a refusal is caught here, once,
  never inside pywebview: :func:`advice` says in plain words what to do, by what it finds, and the app opens in the
  browser, held open by the message until its OK quits it (``azurkit.app._window``).

Nothing here runs elsewhere (:func:`bundle`). The smoke mode (:data:`SMOKE`, :func:`smoke`) is CI's: the clearing
and the loading, one JSON line, and no window, box or server (``scripts/download_check.py`` runs it on copies of
the app marked as a download)."""

from __future__ import annotations

import json
import os
import sys
import traceback
from collections.abc import Callable, Mapping
from pathlib import Path

from . import logs

ZONE = ":Zone.Identifier"
"""The stream of a file that holds Windows' mark of the web (its zone: 3, the Internet's, for a download)."""
DOTNET = ("pythonnet/runtime/Python.Runtime.dll", "clr_loader/ffi/dlls/*/ClrLoader.dll", "webview/lib/*.dll")
"""The .NET assemblies the window loads, in the app's ``_internal`` folder (``sys._MEIPASS``): pythonnet's runtime,
clr_loader's two loaders, and pywebview's WebView2 and WebBrowser interop assemblies, seven in all."""
TOP = ("AzurKit.exe", "AzurKit.exe.config")
"""The app's own files beside its ``_internal`` folder: the program and its config (``scripts/freeze.py``'s)."""
SMOKE = "AZURKIT_WINDOW_SMOKE"
"""Set: the app clears the mark and loads .NET as its window would, prints :func:`smoke`'s line and exits (CI's;
before the tests' no-window mode, as it opens nothing)."""
NO_UNBLOCK = "AZURKIT_NO_UNBLOCK"
"""Set: the frozen Windows app leaves the mark where it is (the download check's runs that try the config alone)."""
FAILED = 3
"""The smoke mode's exit when .NET was refused (0 when it loaded; an uncaught exception's is 1)."""
WHY = "AzurKit couldn't open its window, because Windows wouldn't load .NET for it."
MARKED = ("Windows blocked the files that came in AzurKit's download. Right-click the AzurKit zip, choose "
          "Properties, tick Unblock and click OK, then extract the zip again.")
"""What to do while the mark is still on an assembly (the clearing couldn't take it off)."""
REPAIR = ("Install or repair .NET Framework 4.8 from Microsoft's website. If Windows Security removed one of "
          "AzurKit's files, look in its Protection history.")
"""What to do where nothing is marked: .NET itself, or a file an antivirus took."""
BROWSER = ("AzurKit is open in your browser instead. Keep this message open while you use it there; click OK to "
           "quit AzurKit.")
LOG = "app.log"   # azurkit.__main__.LOG, in the build logs' folder: the windowed app's stdout and stderr
BOX = 0x30 | 0x10000 | 0x40000
"""The message's style: MB_ICONWARNING, MB_SETFOREGROUND (it comes to the front as it opens) and MB_TOPMOST (it
stays above the browser the app opens just before it, which may come to the front after it); OK its one button."""


def bundle() -> tuple[Path, Path] | None:
    """The frozen Windows app's folder (its program's) and its ``_internal`` folder (``sys._MEIPASS``); None
    anywhere else, where the window loads no .NET of the app's."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    return Path(sys.executable).parent, Path(sys._MEIPASS)


def dlls(root: Path) -> list[Path]:
    """The :data:`DOTNET` assemblies in ``root``."""
    return [path for pattern in DOTNET for path in sorted(root.glob(pattern))]


def marked(path: Path | str) -> bool:
    """Whether ``path`` carries the mark of the web: its :data:`ZONE` stream opens (an open, never a stat, which may
    not take a stream's name). Off Windows, a file of that name (the tests' marks there)."""
    try:
        with open(f"{path}{ZONE}", "rb"):
            return True
    except OSError:
        return False


def unblock(folder: Path, root: Path, remove: Callable[[str], None] = os.remove) -> int:
    """Clear the mark of the web from the app's own files, every file under ``root`` (its ``_internal`` folder) and
    :data:`TOP` in ``folder`` (the program's), once one of ``root``'s :data:`DOTNET` assemblies carries it
    (pywebview's alone too: a player who unblocked pythonnet's by hand); never from another file of ``folder``, where
    a player may have put the app's files straight in Downloads or on the Desktop. A file whose mark won't go (a
    read-only or protected install) or that has none is left as it is. How many it cleared."""
    if not any(map(marked, dlls(root))):
        return 0
    cleared = 0
    for path in (*(os.path.join(folder, name) for name in TOP),
                 *(os.path.join(top, name) for top, _folders, files in os.walk(root) for name in files)):
        try:
            remove(path + ZONE)
        except OSError:   # none there (FileNotFoundError), or one that won't go
            continue
        cleared += 1
    return cleared


def preload() -> None:
    """Load .NET Framework (pythonnet's ``netfx``: pywebview's ``import clr`` then finds it loaded) and pywebview's
    Windows platform, which adds its WebView2 or WebBrowser assemblies: all the window loads of .NET, so a refusal
    of any of it raises here, never through pywebview's catches (``ImportError`` and ``WebViewException`` alone)."""
    import pythonnet
    pythonnet.load("netfx")
    import webview.platforms.winforms  # noqa: F401


def ready(folder: Path, root: Path, environ: Mapping[str, str]) -> tuple[int, Exception | None]:
    """Clear the mark (:func:`unblock`; not while :data:`NO_UNBLOCK` is set), then :func:`preload`: how many files
    it cleared, and what the load raised, or None."""
    cleared = 0 if environ.get(NO_UNBLOCK) else unblock(folder, root)
    try:
        preload()
    except Exception as exc:  # noqa: BLE001 (clr_loader's RuntimeError, a refused assembly's .NET exception, dlopen's)
        return cleared, exc
    return cleared, None


def advice(exc: BaseException, root: Path) -> str:
    """The message for ``exc``, a refusal of .NET: what to do, by what it finds (:data:`MARKED` while an assembly
    in ``root`` still carries the mark, else :data:`REPAIR`), that the app is in the browser until OK, and where
    the log is, with the exception's first line."""
    first = (str(exc).strip().splitlines() or [""])[0]
    return "\n\n".join((WHY, MARKED if any(map(marked, dlls(root))) else REPAIR, BROWSER,
                        f"The details are in {logs.folder() / LOG}:\n{type(exc).__name__}: {first}".rstrip()))


def tell(text: str, environ: Mapping[str, str]) -> None:
    """Show ``text`` in Windows' message box, titled AzurKit, until its OK; in the tests' no-window mode or the smoke
    mode never (a box would hold a runner): the text goes to stderr (the windowed app's log) instead."""
    from azurkit.app import NO_WINDOW
    if environ.get(NO_WINDOW) or environ.get(SMOKE):
        print(text, file=sys.stderr, flush=True)
        return
    import ctypes
    box = ctypes.WinDLL("user32").MessageBoxW
    box.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint)
    box(None, text, "AzurKit", BOX)


def smoke(environ: Mapping[str, str]) -> int:
    """The smoke mode: in the frozen Windows app, :func:`ready`, then one JSON line, ``{"dotnet": "loaded",
    "unblocked": N}`` (exit 0) or ``{"dotnet": "failed", "unblocked": N, "message": the message}`` (exit
    :data:`FAILED`, the traceback on stderr); anywhere else ``{"dotnet": "none", "unblocked": 0}`` (exit 0)."""
    if (where := bundle()) is None:
        print(json.dumps({"dotnet": "none", "unblocked": 0}), flush=True)
        return 0
    cleared, refused = ready(*where, environ)
    if refused is None:
        print(json.dumps({"dotnet": "loaded", "unblocked": cleared}), flush=True)
        return 0
    traceback.print_exception(refused, file=sys.stderr)
    print(json.dumps({"dotnet": "failed", "unblocked": cleared, "message": advice(refused, where[1])}), flush=True)
    return FAILED
