"""Where the tests install Azurik-Custom-Content from (Step 4.91a, AZ-876): every test that reads the content takes
its source here (:func:`source`), so ``scripts/fullsuite.py`` plans a stack that moves ``tests.yml``'s
``CONTENT_COMMIT`` as a change to this file, picking each test file that reaches it."""

from __future__ import annotations

import atexit
import functools
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from azurkit import sdk
from scripts import content_pin

ROOT = Path(__file__).resolve().parents[1]


def source(root: Path = ROOT) -> str:
    """``$AZURKIT_CONTENT_SOURCE`` when it is set (a gate sets it to the pin it unpacked, CI to its clone at the pin);
    else Azurik-Custom-Content at the commit ``root``'s own tests.yml pins (``content_pin.content_commit``: CI's
    ``CONTENT_COMMIT``), unpacked once a process from the clone beside the main checkout as the gate unpacks it
    (``content_pin.content_at``: a ``git archive`` of its objects), never the clone's working tree. A clone that is
    missing or lacks the commit fails the test by name, saying what to fetch; nothing here reaches the network. It
    imports :mod:`scripts.content_pin`, the standard library's alone, never the perf gate (``scripts/perf.py``), whose
    driver and the app it times would join every content reader's plan."""
    if env := os.environ.get(sdk.SOURCE_ENV):
        return env
    if (clone := content_pin.clone_of(root)) is None:
        pytest.fail(f"no Azurik-Custom-Content clone beside the main checkout: clone it there "
                    f"({content_pin.CONTENT_URL}), or set {sdk.SOURCE_ENV}", pytrace=False)
    try:
        commit, how = content_pin.content_commit(clone, root)
    except RuntimeError as exc:
        pytest.fail(f"{exc}: set {sdk.SOURCE_ENV}", pytrace=False)
    if subprocess.run(["git", "-C", str(clone), "cat-file", "-e", f"{commit}^{{commit}}"],
                      capture_output=True).returncode:
        pytest.fail(f"Azurik-Custom-Content {commit} (tests.yml's CONTENT_COMMIT, {how}) isn't in {clone}: fetch it "
                    f"(git -C {clone} fetch origin {commit}), or set {sdk.SOURCE_ENV}", pytrace=False)
    return str(_unpacked(clone, commit))


@functools.cache
def _unpacked(clone: Path, commit: str) -> Path:
    """``commit`` of ``clone`` in a new folder of its own, removed as the process ends."""
    folder = Path(tempfile.mkdtemp(prefix="azurkit-content-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return content_pin.content_at(clone, commit, folder / commit)
