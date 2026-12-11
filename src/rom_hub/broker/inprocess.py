"""Run a plugin inside the host's own interpreter, for runtimes with no other.

Every desktop and server platform starts a plugin as a separate
`python -m rom_hub_sdk.runner` process, and on Linux that process confines
itself with seccomp before any plugin code is imported. Android has no such
choice: an app's embedded Python (Chaquopy) has no interpreter executable to
start, so `subprocess` cannot launch a second Python at all.

There, and only there, the same runner loop runs on a thread inside the
app's process. Everything above the pipe is unchanged -- the host still
speaks RPP over a text stream, still re-validates every reply, and still
gates every plugin HTTP request through the manifest's network allowlist,
because the plugin still has no network of its own: `PluginContext.http`
is a proxy back to the host, and nothing else is offered.

What is lost, stated plainly so nobody reads more into this than there is:

  * No seccomp. A hostile plugin could open its own sockets, read the app's
    private files and read the app's memory. It is reported as unconfined
    (`sandboxed: False`), so the host refuses it unless the caller allows
    unsandboxed plugins, exactly as on Windows and macOS.
  * No environment isolation. `os.environ` is the app's own. ROMarr on
    Android keeps its API key out of `os.environ` for this reason.
  * A plugin that hangs cannot be killed. The host's deadline still fires
    and the call still fails, but the thread keeps running, and the import
    lock it holds keeps every other plugin from starting until the app
    restarts. `IMPORT_LOCK_TIMEOUT` turns that into a clear error rather
    than a second hang.

Plugins commonly share top-level module names (`plugin`, `source`). One
process has one `sys.modules`, so each plugin's own modules are swapped in
for the length of each call and back out afterwards, under one lock. Calls
into in-process plugins are therefore serialised: one at a time, app-wide.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import os
import subprocess
import sys
import threading
from pathlib import Path

#: How long a call waits for another in-process plugin to finish.
IMPORT_LOCK_TIMEOUT = 120.0

_IMPORT_LOCK = threading.RLock()


def required() -> bool:
    """Whether plugins must run in-process here.

    True on Android, and wherever the interpreter has no executable of its
    own to start. `ROM_HUB_IN_PROCESS=1` forces it, so the in-process path
    is tested on every CI platform rather than only on a phone.
    """
    if os.environ.get("ROM_HUB_IN_PROCESS") == "1":
        return True
    if sys.platform == "android" or hasattr(sys, "getandroidapilevel"):
        return True
    return not sys.executable


class ImportScope:
    """One plugin's private set of modules, kept out of `sys.modules`."""

    def __init__(self, plugin_dir: Path):
        self.plugin_dir = os.path.realpath(plugin_dir)
        self.modules: dict[str, object] = {}

    def _owns(self, module) -> bool:
        paths = []
        file = getattr(module, "__file__", None)
        if file:
            paths.append(file)
        paths.extend(getattr(module, "__path__", None) or [])
        root = self.plugin_dir + os.sep
        for path in paths:
            try:
                real = os.path.realpath(path)
            except (TypeError, ValueError):
                continue
            if real == self.plugin_dir or real.startswith(root):
                return True
        return False

    def _provided_names(self) -> set[str]:
        """Top-level module names this plugin's directory can be imported as."""
        names = set()
        try:
            entries = list(os.scandir(self.plugin_dir))
        except OSError:
            return names
        for entry in entries:
            stem, ext = os.path.splitext(entry.name)
            if entry.is_dir() and entry.name.isidentifier():
                names.add(entry.name)
            elif ext in {".py", ".pyc"} and stem.isidentifier():
                names.add(stem)
        return names

    @contextlib.contextmanager
    def active(self):
        """This plugin's modules and directory are importable; no other's are."""
        if not _IMPORT_LOCK.acquire(timeout=IMPORT_LOCK_TIMEOUT):
            raise RuntimeError(
                "another plugin is still running in this app and did not "
                f"finish within {IMPORT_LOCK_TIMEOUT:.0f}s; restart the app "
                "to recover"
            )
        try:
            # What a fresh interpreter would give this plugin: its own
            # modules for every name its directory provides, even where the
            # app or another plugin already imported something by that name.
            provided = self._provided_names()
            shadowed = {
                name: sys.modules.pop(name)
                for name in list(sys.modules)
                if name in self.modules or name.partition(".")[0] in provided
            }
            sys.modules.update(self.modules)
            sys.path.insert(0, self.plugin_dir)
            importlib.invalidate_caches()
            try:
                yield
            finally:
                with contextlib.suppress(ValueError):
                    sys.path.remove(self.plugin_dir)
                for name, module in list(sys.modules.items()):
                    if name in self.modules or self._owns(module):
                        self.modules[name] = sys.modules.pop(name)
                sys.modules.update(shadowed)
                importlib.invalidate_caches()
        finally:
            _IMPORT_LOCK.release()


class _Pipe:
    """A one-way text pipe between two threads of this process."""

    def __init__(self):
        read_fd, write_fd = os.pipe()
        self.reader = open(read_fd, "r", encoding="utf-8", newline="\n")  # noqa: SIM115
        self.writer = open(write_fd, "w", encoding="utf-8", newline="\n",  # noqa: SIM115
                           buffering=1)

    @staticmethod
    def _close(stream) -> None:
        with contextlib.suppress(OSError, ValueError):
            stream.close()

    def close_writer(self) -> None:
        self._close(self.writer)

    def close_reader(self) -> None:
        self._close(self.reader)


class InProcessRunner:
    """Duck-types the parts of `subprocess.Popen` that `PluginProcess` uses.

    `stdin` is what the host writes calls to, `stdout` what it reads
    replies from, and `stderr` is empty: plugin output goes to the app's own
    log. `kill()` breaks both pipes, so a host blocked on a read sees EOF,
    which is how the subprocess watchdog already unblocks it.
    """

    def __init__(self, plugin_dir: Path):
        from rom_hub_sdk.runner import run_plugin

        self.scope = ImportScope(Path(plugin_dir))
        self._to_plugin = _Pipe()
        self._to_host = _Pipe()
        self.stdin = self._to_plugin.writer
        self.stdout = self._to_host.reader
        self.stderr = io.StringIO("")
        self.returncode: int | None = None
        self._thread = threading.Thread(
            target=self._serve, args=(run_plugin,),
            name=f"rom-hub-plugin-{Path(plugin_dir).name}", daemon=True)
        self._thread.start()

    def _serve(self, run_plugin) -> None:
        try:
            run_plugin(self._to_plugin.reader, self._to_host.writer,
                       confine=False, around_call=self.scope.active,
                       add_to_path=False)
            self.returncode = 0
        except BaseException:  # noqa: BLE001 - the host reports EOF as an exit
            self.returncode = 1
        finally:
            self._to_host.close_writer()
            self._to_plugin.close_reader()

    def kill(self) -> None:
        self.returncode = -9 if self.returncode is None else self.returncode
        self._to_plugin.close_writer()
        self._to_host.close_writer()

    def wait(self, timeout: float | None = None) -> int:
        self._thread.join(timeout)
        if self._thread.is_alive():
            raise subprocess.TimeoutExpired("in-process plugin", timeout or 0)
        return self.returncode or 0

    def poll(self) -> int | None:
        return None if self._thread.is_alive() else (self.returncode or 0)
