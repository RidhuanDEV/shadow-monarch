"""Compare original bytes under an advisory writer lock before atomic publication."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import hashlib
import os
import stat
import tempfile
from pathlib import Path


def snapshot(path: Path) -> bytes | None:
    if path.is_symlink() or path.absolute() != path.resolve():
        raise ValueError(f"Linked or noncanonical target: {path}")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


@contextmanager
def writer_lock(path: Path) -> Iterator[None]:
    """Cooperating local writers share a stable lock inode across target replacements."""
    if path.is_symlink() or path.absolute() != path.resolve():
        raise ValueError(f"Linked or noncanonical target: {path}")
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(path.resolve())))).hexdigest()
    lock = Path(tempfile.gettempdir()) / ("shadow-publish-" + key + ".lock")
    if lock.is_symlink():
        raise ValueError("Linked lock")
    with lock.open("a+b") as guard:
        if os.name == "nt":
            import msvcrt
            guard.seek(0)
            msvcrt.locking(guard.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(guard, fcntl.LOCK_EX)
        yield


def publish(path: Path, payload: bytes, expected: bytes | None, simulate_fail: bool = False) -> None:
    with writer_lock(path):
        publish_locked(path, payload, expected, simulate_fail)


def publish_locked(path: Path, payload: bytes, expected: bytes | None, simulate_fail: bool = False) -> None:
    if snapshot(path) != expected:
        raise ValueError(f"CONCURRENCY_CONFLICT: reload {path}")
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix="." + path.name + ".",
                                         delete=False) as tmp:
            tmp_name = tmp.name
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        if simulate_fail:
            raise OSError("Simulated mid-write failure")
        if expected is not None:
            os.chmod(tmp.name, stat.S_IMODE(path.stat().st_mode))
        if snapshot(path) != expected:
            raise ValueError(f"CONCURRENCY_CONFLICT: reload {path}")
        os.replace(tmp.name, path)
    finally:
        if tmp_name is not None:
            Path(tmp_name).unlink(missing_ok=True)
