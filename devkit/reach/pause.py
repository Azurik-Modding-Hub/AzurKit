"""The pause our long research pools take while a gate runs (Step 4.86b, D1357): between tasks, never mid-step.

While a fullsuite gate or its perf stage runs, the host's scheduling loop (outside the repository) creates the pause
file (:func:`path`) and removes it when the gate ends.  Every task an L3 worker pool runs (``l3_pool.Pool``: the reach
engine's, ``l3-certify``'s, ``l3-contact``'s, ``sim conformance``'s and the explorer's; ``rig-triggers witness``'s
pool of levels too) first waits here while the file exists, looking again every :data:`POLL_S` seconds.  Only
between tasks: L3 arms a wall-clock watchdog on every step (``devkit/sim/l3.py``'s ``_Watchdog``), and a step stopped
for time is a job's error, in a hold task the end of the whole command (``devkit/reach/engine/worker.py``), so a
worker stopped or slowed mid-step is no way to yield.  An xemu sitting's pool (the chain driver's) never waits
(``Pool(..., pause=False)``).  Each pause is counted in its process (:data:`PAUSES`, :data:`PAUSED_S`) and logged
once, a line on stderr as it starts.  Dev tooling.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ENV = "AZURKIT_PAUSE_FILE"   # the pause file's path, where set
NAME = "pool-pause"          # else this file in the user cache's AzurKit folder
POLL_S = 5.0                 # how often a waiting task looks again
PAUSES, PAUSED_S = 0, 0.0    # this process's pauses and the seconds they held its tasks


def path() -> Path:
    """The pause file: :data:`ENV`'s path where it is set, else :data:`NAME` in the user cache's ``AzurKit``
    folder (the reach engine's cache's parent)."""
    if got := os.environ.get(ENV):
        return Path(got)
    from platformdirs import user_cache_dir
    return Path(user_cache_dir("AzurKit")) / NAME


def wait(what: str = "an L3 pool task") -> float:
    """Wait while the pause file exists, looking every :data:`POLL_S` seconds: the seconds waited (0.0 at once with
    no file).  A pause is counted and logged once."""
    global PAUSES, PAUSED_S
    p = path()
    if not p.exists():
        return 0.0
    PAUSES += 1
    t0 = time.monotonic()
    print(f"{time.strftime('%H:%M:%S')} {what} in process {os.getpid()} paused while {p} exists "
          f"(pause {PAUSES} here)", file=sys.stderr, flush=True)
    while p.exists():
        time.sleep(POLL_S)
    waited = time.monotonic() - t0
    PAUSED_S += waited
    return waited
