"""Supervises one plugin subprocess and brokers everything privileged.

The plugin gets no RomM token, no filesystem mount, and no sockets. Every
path that leads out is gated by the same manifest allowlist before any
socket is opened:

  * `http.get`, which the plugin calls, enforced in _serve_plugin_call()
  * the `FetchPlan` returned by plan(), whose URLs the *host* fetches later,
    enforced in plan()
  * the `artwork_url` on the `MetadataPatch` returned by enrich(), which the
    host fetches later, enforced in enrich()
  * the `StreamTarget` returned by resolve_stream(), whose `url` kind is
    something a player will fetch, enforced in resolve_stream()
  * the `FetchPlan` returned by core_plan(), which is the import gate reused
    verbatim -- a core is a binary landing on disk, like a ROM
  * the `FetchPlan` returned by firmware_plan(), the same gate again -- a
    BIOS is a binary landing on disk *and* going into the library
  * the `FetchPlan` returned by asset_plan(), the same gate once more -- a
    shader, bezel, cheat file or controller profile is a file landing on
    disk in a directory an emulator reads
  * the `TorrentSource` returned by resolve_torrent(), whose `torrent_url`
    kind the host fetches and whose `magnet` kind carries trackers and web
    seeds somebody will contact -- gated here for the URL and, because a
    magnet is not http(s) and `check_url` cannot be applied to one whole,
    taken apart parameter by parameter in `torrents.check_magnet`

Adding another path without a check_url() on it would make the manifest's
`network` declaration decorative.

There is also a path that leads *in*: the subprocess environment. Popen
copies the parent's by default, so every secret the operator's shell
happens to hold would arrive inside the plugin for free. That one is
default-deny too — see `SAFE_ENV_VARS`.

And one path that leads in *by design*: `data_assets`. A plugin whose
source is a file rather than a service declares it in the manifest, and
the caller (`rom_hub.assets.ensure_assets`) fetches, hash-verifies and
caches it *before* this process is started. What arrives here is a
`{name: path}` mapping for bytes that already match a declared sha256 —
this class never fetches one, and never accepts a path the plugin named.

There is a second path in by design: `secrets`. A config field typed
`secret` (see `rom_hub.secrets`) is read from the secret store by the
caller and merged into the `init` frame's config, because a plugin needs
its API key to make its request. It travels down the stdin pipe and
**never through the environment** — the allowlist above is built from `{}`
upward precisely so nothing credential-shaped can arrive that way.

Because the host knows exactly which strings it handed over, it can take
them back out of anything it prints: `_scrub` runs over the plugin's
stderr tail and over every error message built from plugin-controlled
text. A plugin can still leak its own key by making its own request — it
has the value — but an accidental traceback carrying it does not reach the
operator's terminal, their job queue, or their bug report.
"""

import collections
import os
import subprocess
import sys
import threading
from pathlib import Path

from pydantic import ValidationError

from rom_hub.manifest import Manifest
from rom_hub.netpolicy import NetworkPolicy, PolicyViolation, check_url, network_policy
from rom_hub.protocol import ProtocolError, read_message, write_message
from rom_hub.secrets import scrub
from rom_hub.types import (
    MAX_ASSETS_PER_PLUGIN,
    MAX_CENSUS_UNITS,
    MAX_CORES_PER_PLUGIN,
    MAX_FIRMWARE_PER_PLUGIN,
    AssetArtifact,
    CensusPage,
    CensusUnit,
    CoreArtifact,
    FetchPlan,
    FirmwareArtifact,
    MetadataPatch,
    RomRef,
    SearchResult,
    StreamTarget,
    TorrentSource,
    validate_headers,
)

from . import inprocess
from .fetcher import Fetcher, HttpxFetcher

# Enough stderr to diagnose a crash, bounded so a chatty plugin cannot make
# the host's own memory its problem.
STDERR_TAIL_LINES = 100
STDERR_TAIL_CHARS = 4000

# The environment a plugin subprocess is allowed to see. An ALLOWLIST: the
# child's environment is built from `{}` upward, never from `os.environ`
# downward.
#
# Why it has to be this shape. Popen hands the parent's whole environment to
# the child by default, and Phase 2's `import` reads the RomM password from
# exactly there -- so `os.environ["ROMM_PASSWORD"]` inside plugin code needed
# no socket, no file, and no syscall the seccomp filter can even see. The
# first fix was a denylist of the three ROMM_* names. It stopped those three
# and passed through 92 other variables, including the operator's real GitHub
# token and DeepSeek API key. The next secret is always the one nobody
# listed, and unlike a socket or a path there is no second line of defence
# behind the environment.
#
# So this is default-deny, matching what the codebase already does twice:
# `manifest.py` rejects every unknown key, `netpolicy` refuses every
# undeclared host. This is the third instance of the same rule.
#
# Nothing here is user-defined or secret-shaped; each entry is something a
# Python interpreter needs to start and import its own code:
_COMMON_ENV_VARS = (
    # Locating the interpreter's own helpers and anything it shells to.
    "PATH",
)
_WINDOWS_ENV_VARS = (
    # Windows needs these to load DLLs and resolve the system directory;
    # without SYSTEMROOT the interpreter fails to import parts of the
    # standard library at all.
    "SYSTEMROOT",
    "COMSPEC",
    "PATHEXT",
    # tempfile has no usable default on Windows without one of these.
    "TEMP",
    "TMP",
    # Windows resolves the PER-USER site-packages through APPDATA, and
    # `pip install --user` is the default outside a venv. Without it the
    # child cannot import rom_hub_sdk at all and every plugin dies at
    # startup with a bare ModuleNotFoundError. POSIX gets the equivalent
    # from HOME, which is why this only bites here. It is a path, not a
    # secret. Verified: allowlist alone -> ModuleNotFoundError;
    # + APPDATA -> imports fine; + LOCALAPPDATA -> still fails.
    "APPDATA",
)
_POSIX_ENV_VARS = (
    "HOME",
    "TMPDIR",
)

# Deliberately NOT inherited, beyond the obvious secrets:
#
#   PYTHONPATH   -- a plugin's import path must come from the interpreter
#                   the host chose, not from the shell that launched it.
#   PYTHONHOME   -- same reasoning, more forcefully.
#   LANG/LC_ALL  -- would only matter for stdio encoding, and FORCED_ENV
#                   pins that directly, so there is nothing left for them
#                   to decide.
#
# If a plugin ever legitimately needs a variable, that is a manifest
# declaration to be designed -- an explicit, reviewable grant like
# `permissions.network` -- not a hole reopened here.

SAFE_ENV_VARS = _COMMON_ENV_VARS + (
    _WINDOWS_ENV_VARS if sys.platform == "win32" else _POSIX_ENV_VARS
)

# Set by the host rather than inherited. The protocol is UTF-8 JSON over
# pipes and the host opens them with encoding="utf-8", so the child's stdio
# must agree regardless of the ambient locale -- which is also why LANG and
# LC_ALL do not need to be inherited.
FORCED_ENV = {"PYTHONIOENCODING": "utf-8"}


def plugin_environment(base: dict | None = None) -> dict:
    """Build a plugin subprocess's environment from nothing.

    Starts empty and adds only `SAFE_ENV_VARS` that are actually present,
    plus `FORCED_ENV`. A variable absent from the parent stays absent; a
    variable the host has never heard of never arrives.
    """
    source = os.environ if base is None else base
    env = {name: source[name] for name in SAFE_ENV_VARS if name in source}
    env.update(FORCED_ENV)
    return env


class PluginCallError(Exception):
    """A plugin call failed: it raised, timed out, or violated policy."""


class SandboxRefused(PluginCallError):
    """The plugin could not be confined and the policy does not permit that."""


class PluginProcess:
    def __init__(
        self,
        plugin_dir: Path,
        manifest: Manifest,
        config: dict,
        fetcher: Fetcher,
        timeout: float = 30.0,
        allow_unsandboxed: bool = False,
        data_assets: dict[str, str] | None = None,
        secrets: dict[str, str] | None = None,
    ):
        self.plugin_dir = Path(plugin_dir)
        self.manifest = manifest
        self.network_policy = network_policy(manifest)
        self.config = config
        # Kept apart from `config` on purpose: anything that inspects a live
        # PluginProcess's config -- a debugger, a repr, a future dump -- sees
        # the plain settings. The merge happens once, into the `init` frame.
        self.secrets = dict(secrets or {})
        self._redactions = tuple(
            value
            for value in self.secrets.values()
            if isinstance(value, str) and value
        )
        self.fetcher = fetcher
        self.timeout = timeout
        self.allow_unsandboxed = allow_unsandboxed
        # Resolved and verified by the caller. Absent is legal and means
        # "this plugin gets no assets" -- a capability that needs one then
        # refuses with its own message, which is better than this class
        # guessing that a fetch would have been wanted here.
        self.data_assets = dict(data_assets or {})
        self.sandboxed = False
        self.sandbox_reason = "not started"
        self._proc: subprocess.Popen | inprocess.InProcessRunner | None = None
        self._counter = 0
        self._timed_out = False
        self._on_progress = None
        self._dead = False
        self._stderr_tail: collections.deque[str] = collections.deque(
            maxlen=STDERR_TAIL_LINES
        )
        self._stderr_thread: threading.Thread | None = None

    def __enter__(self) -> "PluginProcess":
        self.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def _next_id(self) -> str:
        self._counter += 1
        return f"h{self._counter}"

    def _scrub(self, text: str) -> str:
        """Take every secret this process was given back out of `text`.

        Applied to everything built from plugin-controlled text before it
        can reach an exception message, and therefore the terminal, the job
        queue's `error` column, and whatever the operator pastes into an
        issue.
        """
        return scrub(text, self._redactions)

    def _fail(
        self, message: str, kind: type[PluginCallError] = PluginCallError
    ) -> PluginCallError:
        """The only way this class builds a failure. Use it for every raise.

        Every raise site goes through here so that adding a new one cannot
        quietly bypass redaction -- the same "one choke point" reasoning
        `paths.dest_in_job_dir` and `netpolicy.check_url` are built on.

        `kind` exists so `SandboxRefused` is not a second, unscrubbed door:
        its message is built from `sandbox_reason`, which arrives in the
        subprocess's own `init` reply and is therefore peer-supplied like
        everything else here.

        `test_every_failure_this_class_reports_goes_through_the_scrubber`
        reads this module's source and fails if a bare constructor appears,
        which is how a new capability finds out about this rule.
        """
        return kind(self._scrub(message))

    def start(self) -> None:
        if inprocess.required():
            # Android: no second interpreter can be started. Same protocol,
            # same checks on every reply, on a thread instead of a process;
            # it reports itself unconfined, so the policy below still decides.
            self._proc = inprocess.InProcessRunner(self.plugin_dir)
        else:
            self._proc = subprocess.Popen(
                [sys.executable, "-m", "rom_hub_sdk.runner"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                bufsize=1,
                cwd=str(self.plugin_dir),
                env=plugin_environment(),
            )
        # stderr must be drained for as long as the process lives. The host
        # blocks reading stdout, so if nobody reads stderr the plugin's first
        # ~64 KB of ordinary logging fills that pipe, its write blocks, it
        # never answers, and the host reports a timeout that points nowhere
        # near the cause. DEVNULL would also fix the deadlock, at the price of
        # the only debugging signal a plugin author has.
        self._stderr_thread = threading.Thread(
            target=self._drain_stderr, args=(self._proc.stderr,), daemon=True
        )
        self._stderr_thread.start()
        reply = self._call(
            "init",
            {
                "plugin_dir": str(self.plugin_dir),
                "entrypoints": self.manifest.capabilities,
                # The one place a secret is merged in. Down the stdin pipe,
                # never through the environment.
                "config": {**self.config, **self.secrets},
                "data_assets": self.data_assets,
            },
        )
        self.sandboxed = bool(reply.get("sandboxed", False))
        self.sandbox_reason = reply.get("sandbox_reason", "no reason reported")
        if not self.sandboxed and not self.allow_unsandboxed:
            self.close()
            raise self._fail(
                f"refusing to run plugin {self.manifest.slug} unsandboxed: "
                f"{self.sandbox_reason}. Its declared network allowlist cannot "
                f"be enforced against a hostile plugin here. Set "
                f"ROM_HUB_ALLOW_UNSANDBOXED=1 to override for development.",
                SandboxRefused,
            )

    def _drain_stderr(self, stream) -> None:
        """Consume stderr forever, keeping only the tail. Never raises."""
        try:
            for line in stream:
                self._stderr_tail.append(line)
        except (OSError, ValueError):
            pass  # the pipe went away with the process; nothing left to drain

    def _stderr_snapshot(self) -> str:
        """The tail of stderr, after giving the drain a moment to catch up."""
        if self._stderr_thread is not None:
            self._stderr_thread.join(timeout=1.0)
        # Scrubbed here rather than at each use: a plugin that prints its own
        # API key while crashing is the most likely accidental disclosure
        # there is, and this is the one funnel every stderr byte passes.
        return self._scrub("".join(self._stderr_tail)[-STDERR_TAIL_CHARS:].strip())

    def _mark_dead(self) -> None:
        """This process can serve no further calls; its pipes are unusable.

        close() still reaps it -- being dead is not being reaped.
        """
        self._dead = True
        if self._proc is not None:
            try:
                self._proc.kill()
            except (OSError, ValueError):
                pass

    def _kill_for_timeout(self) -> None:
        """Watchdog. Killing the process unblocks the host's pending read."""
        self._timed_out = True
        self._mark_dead()

    def _call(self, method: str, params: dict):
        if (
            self._dead
            or self._proc is None
            or self._proc.stdin is None
            or self._proc.stdout is None
        ):
            raise self._fail("plugin process is not running")

        # A verdict from an earlier deadline is not evidence about this call.
        self._timed_out = False
        call_id = self._next_id()
        try:
            write_message(
                self._proc.stdin,
                {"kind": "call", "id": call_id, "method": method, "params": params},
            )
        except (BrokenPipeError, OSError, ValueError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug}: cannot send {method!r}: {exc}"
            ) from exc

        # A blocking read on a subprocess pipe cannot be given a deadline
        # portably, so the deadline is enforced by killing the peer: the
        # read then returns EOF and we report the timeout.
        watchdog = threading.Timer(self.timeout, self._kill_for_timeout)
        watchdog.daemon = True
        watchdog.start()
        try:
            while True:
                try:
                    msg = read_message(self._proc.stdout)
                except (ProtocolError, ValueError) as exc:
                    if self._timed_out:
                        break
                    # A rejected or unparseable frame can leave the stream
                    # mid-message, and there is no resyncing it -- see the
                    # size cap in protocol.py. The process is finished.
                    self._mark_dead()
                    raise self._fail(
                        f"plugin {self.manifest.slug}: {exc}"
                    ) from exc

                if msg is None:
                    break

                if msg["kind"] == "call":
                    if not self._serve_plugin_call(msg):
                        # The reply pipe is gone. Leaving the loop lands on
                        # the timeout/exited reporting below, which is the
                        # accurate diagnosis; re-raising the OSError here
                        # would not be.
                        break
                    continue

                if msg.get("id") != call_id:
                    continue

                if msg["kind"] == "error":
                    raise self._fail(
                        f"plugin {self.manifest.slug}: {msg['error']['message']}"
                    )
                return msg["result"]
        finally:
            watchdog.cancel()
            # Read the verdict once, here, rather than letting a watchdog that
            # fires during teardown change the answer underneath the caller.
            timed_out = self._timed_out

        # Every path out of the loop is terminal for this process.
        self._mark_dead()
        if timed_out:
            raise self._fail(
                f"plugin {self.manifest.slug} timed out after {self.timeout}s "
                f"during {method!r} and was killed"
            )
        raise self._fail(
            f"plugin {self.manifest.slug} exited during {method!r}: "
            f"{self._stderr_snapshot() or 'no stderr'}"
        )

    def _serve_plugin_call(self, msg: dict) -> bool:
        """Answer one plugin-initiated call. False if the reply could not be sent.

        This runs synchronously inside _call's read loop, so a plugin that
        issues host-bound calls without consuming the replies fills the reply
        pipe, blocks the host here, and then blocks itself on its own stdout.
        The watchdog's kill is what unblocks this write -- correctly -- but it
        unblocks it by breaking the pipe, and the resulting OSError is not the
        PluginCallError the caller was promised.
        """
        assert self._proc is not None and self._proc.stdin is not None
        # read_message has already guaranteed id/method/params, but this whole
        # block indexes peer-controlled data, so it stays inside the try:
        # defence in depth costs nothing here.
        call_id = msg.get("id")
        try:
            method = msg["method"]
            params = msg.get("params") or {}
            if method == "progress":
                self._report_progress(params)
                result = {}
            elif method in ("http.get", "http.post"):
                result = self._serve_http_call(method, params)
            else:
                raise self._fail(f"unsupported host method {method!r}")
            reply = {"kind": "result", "id": call_id, "result": result}
        except (PolicyViolation, PluginCallError) as exc:
            reply = {"kind": "error", "id": call_id, "error": {"message": str(exc)}}
        except Exception as exc:  # noqa: BLE001
            reply = {
                "kind": "error",
                "id": call_id,
                "error": {"message": f"{type(exc).__name__}: {exc}"},
            }
        try:
            write_message(self._proc.stdin, reply)
        except (BrokenPipeError, OSError, ValueError):
            return False
        return True

    def _serve_http_call(self, method: str, params: dict) -> dict:
        """Apply the existing network policy to one plugin HTTP operation."""
        url = params["url"]
        # The enforcement point. Nothing below runs for a blocked URL.
        check_url(url, self.network_policy)
        req_headers = params.get("headers")
        safe_headers = validate_headers(req_headers) if req_headers else None
        fetch_options = {}
        if isinstance(self.network_policy, NetworkPolicy) and isinstance(self.fetcher, HttpxFetcher):
            fetch_options["allow_solver"] = False
        if method == "http.get":
            if safe_headers:
                fetch_options["headers"] = safe_headers
            status, text = self.fetcher.get(url, params.get("params") or {}, **fetch_options)
        else:
            post_fn = getattr(self.fetcher, "post", None)
            if post_fn is None:
                raise self._fail("configured fetcher does not support http.post")
            status, text = post_fn(
                url,
                params=params.get("params") or None,
                json=params.get("json"),
                data=params.get("data"),
                headers=safe_headers,
                **fetch_options,
            )
        return {"status_code": status, "text": text}

    def _report_progress(self, params: dict) -> None:
        """Validate and redact a bounded, non-network progress message."""
        done, total = params.get("done"), params.get("total")
        message = params.get("message")
        if (type(done) is not int or type(total) is not int
                or not 0 <= done <= total <= 1_000_000 or not isinstance(message, str)):
            raise self._fail("invalid sync progress")
        if self._on_progress is not None:
            self._on_progress(done, total, self._scrub(message)[:300])

    def sync(self, on_progress=None) -> dict:
        """Run the declared sync once under the normal broker watchdog."""
        if "sync" not in self.manifest.capabilities:
            raise self._fail("plugin does not declare sync")
        self._on_progress = on_progress
        try:
            result = self._call("sync", {})
        finally:
            self._on_progress = None
        if not isinstance(result, dict):
            raise self._fail("sync must return an object")

        def redact(value):
            if isinstance(value, str):
                return self._scrub(value)
            if isinstance(value, dict):
                scrubbed = {}
                for key, item in value.items():
                    safe_key = self._scrub(key)
                    if safe_key in scrubbed:
                        raise self._fail("sync result contains duplicate keys after redaction")
                    scrubbed[safe_key] = redact(item)
                return scrubbed
            if isinstance(value, list):
                return [redact(item) for item in value]
            return value

        return redact(result)

    def search(
        self, query: str, platform: str | None, limit: int
    ) -> list[SearchResult]:
        raw = self._call(
            "search", {"query": query, "platform": platform, "limit": limit}
        )
        if not isinstance(raw, list):
            raise self._fail(
                f"plugin {self.manifest.slug} returned {type(raw).__name__}, "
                "expected a list"
            )
        results = []
        for item in raw[:limit]:
            try:
                result = SearchResult(**item)
            except (ValidationError, TypeError) as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} returned an invalid result: {exc}"
                ) from exc
            result.plugin = self.manifest.slug
            results.append(result)
        return results

    def plan(self, result: SearchResult) -> FetchPlan:
        """Ask the plugin what to fetch. The host, not the plugin, fetches it.

        A FetchPlan is the second channel by which a plugin can make the host
        reach a host: ctx.http asks directly, this hands over URLs and asks
        the host to go get them. Both are gated by the same allowlist, or the
        manifest's `network` declaration means nothing for imports.
        """
        return self._gated_plan(self._call("plan", {"result": result.model_dump()}))

    def _gated_plan(self, raw) -> FetchPlan:
        """Re-establish a FetchPlan host-side and allowlist every URL in it.

        Shared by `plan()` (a ROM), `core_plan()` (an emulator core),
        `firmware_plan()` (a BIOS) and `asset_plan()` (a shader, bezel,
        cheat file or controller profile), because those are the same
        privileged act with a different destination: a plugin naming URLs
        the host will fetch. One implementation, so a gate added to one is
        a gate on all four.
        """
        # The plugin is under no obligation to have used FetchPlan to build
        # this; the runner only calls model_dump() on whatever it returned.
        # So the shape is re-established here, on the trusted side.
        if not isinstance(raw, dict):
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid FetchPlan: "
                f"expected an object, got {type(raw).__name__}"
            )
        try:
            plan = FetchPlan(**raw)
        except (ValidationError, TypeError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid FetchPlan: {exc}"
            ) from exc
        # Every file, not just the first: a plan whose opening entry is
        # legitimate must not be able to carry an undeclared host in behind
        # it. One violation refuses the whole plan, so no import can start on
        # the valid half of a plan whose other half was rejected.
        for index, f in enumerate(plan.files):
            try:
                check_url(f.url, self.network_policy)
            except PolicyViolation as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} FetchPlan rejected "
                    f"(file {index}, {f.filename!r}): {exc}"
                ) from exc
        return plan

    def cores(self) -> list[CoreArtifact]:
        """The emulator cores this plugin offers. A catalogue, nothing more.

        Nothing here is fetched: `core_plan()` is what turns one of these
        into URLs, and that goes through the same gate a ROM import does.
        """
        raw = self._call("list_cores", {})
        if not isinstance(raw, list):
            raise self._fail(
                f"plugin {self.manifest.slug} returned {type(raw).__name__}, "
                "expected a list of cores"
            )
        if len(raw) > MAX_CORES_PER_PLUGIN:
            raise self._fail(
                f"plugin {self.manifest.slug} offered {len(raw)} cores, over the "
                f"{MAX_CORES_PER_PLUGIN} limit"
            )
        cores = []
        for item in raw:
            try:
                cores.append(CoreArtifact(**item))
            except (ValidationError, TypeError) as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} returned an invalid core: {exc}"
                ) from exc
        return cores

    def core_plan(self, core: CoreArtifact) -> FetchPlan:
        """Ask the plugin what to fetch for one core. The host fetches it.

        Same type and same gate as an import plan, deliberately: a core is
        a binary from the internet landing on the operator's disk, which is
        every bit as privileged as a ROM is.
        """
        return self._gated_plan(self._call("plan_core", {"core": core.model_dump()}))

    def firmware(self) -> list[FirmwareArtifact]:
        """The BIOS/firmware this plugin offers. A catalogue, nothing more.

        Nothing here is fetched: `firmware_plan()` is what turns one of
        these into URLs, and that goes through the same gate a ROM import
        does.
        """
        raw = self._call("list_firmware", {})
        if not isinstance(raw, list):
            raise self._fail(
                f"plugin {self.manifest.slug} returned {type(raw).__name__}, "
                "expected a list of firmware"
            )
        if len(raw) > MAX_FIRMWARE_PER_PLUGIN:
            raise self._fail(
                f"plugin {self.manifest.slug} offered {len(raw)} firmware "
                f"items, over the {MAX_FIRMWARE_PER_PLUGIN} limit"
            )
        items = []
        for item in raw:
            try:
                items.append(FirmwareArtifact(**item))
            except (ValidationError, TypeError) as exc:
                # The one that actually mattered: a ValidationError quotes
                # the offending input, and the input is whatever the plugin
                # returned -- so an echoed credential would have landed in
                # the operator's terminal verbatim.
                raise self._fail(
                    f"plugin {self.manifest.slug} returned an invalid firmware "
                    f"artifact: {exc}"
                ) from exc
        return items

    def firmware_plan(self, firmware: FirmwareArtifact) -> FetchPlan:
        """Ask the plugin what to fetch for one firmware item. Host fetches.

        Same type and same gate as an import plan and a core plan,
        deliberately: a BIOS is a binary from the internet landing on the
        operator's disk, and then going into their library, which is every
        bit as privileged as a ROM.
        """
        return self._gated_plan(
            self._call("plan_firmware", {"firmware": firmware.model_dump()})
        )

    def assets(self) -> list[AssetArtifact]:
        """The support files this plugin offers. A catalogue, nothing more.

        Nothing here is fetched: `asset_plan()` is what turns one of these
        into URLs, and that goes through the same gate a ROM import does.
        """
        raw = self._call("list_assets", {})
        if not isinstance(raw, list):
            raise self._fail(
                f"plugin {self.manifest.slug} returned {type(raw).__name__}, "
                "expected a list of assets"
            )
        if len(raw) > MAX_ASSETS_PER_PLUGIN:
            raise self._fail(
                f"plugin {self.manifest.slug} offered {len(raw)} assets, over "
                f"the {MAX_ASSETS_PER_PLUGIN} limit"
            )
        items = []
        for item in raw:
            try:
                items.append(AssetArtifact(**item))
            except (ValidationError, TypeError) as exc:
                # Scrubbed, and this one is not a formality: a pydantic
                # ValidationError quotes the offending input back, so an
                # asset whose fields were built from a configured secret
                # would otherwise echo it into the operator's terminal.
                raise self._fail(
                    f"plugin {self.manifest.slug} returned an invalid asset: "
                    f"{exc}"
                ) from exc
        return items

    def asset_plan(self, asset: AssetArtifact) -> FetchPlan:
        """Ask the plugin what to fetch for one asset. The host fetches it.

        Same type and same gate as an import plan, a core plan and a
        firmware plan, deliberately: a shader or a bezel is a file from the
        internet landing on the operator's disk, and the fact that it is
        small and not executable is not a reason to check it less.
        """
        return self._gated_plan(
            self._call("plan_asset", {"asset": asset.model_dump()})
        )

    def census_scope(self) -> list[CensusUnit]:
        """Every unit this source is made of. A description, nothing more.

        No URL crosses this boundary, so there is no allowlist gate to
        apply -- but the *shape* is re-established host-side like every
        other capability's return value, because `CensusUnit`'s validator
        is what refuses an exclusion with no reason attached, and a
        validator that only ran inside the subprocess would be a rule the
        plugin enforces on itself.
        """
        raw = self._call("census_scope", {})
        if not isinstance(raw, list):
            raise self._fail(
                f"plugin {self.manifest.slug} returned {type(raw).__name__}, "
                "expected a list of census units"
            )
        if len(raw) > MAX_CENSUS_UNITS:
            raise self._fail(
                f"plugin {self.manifest.slug} described {len(raw)} census "
                f"units, over the {MAX_CENSUS_UNITS} limit"
            )
        units = []
        seen: set[str] = set()
        for item in raw:
            try:
                unit = CensusUnit(**item)
            except (ValidationError, TypeError) as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} returned an invalid census "
                    f"unit: {exc}"
                ) from exc
            if unit.unit_id in seen:
                # The unit id is the catalogue's primary key and the thing
                # a resumed build looks itself up by. Two units sharing one
                # would silently make the second overwrite the first's
                # progress, and the completeness report would then be
                # arithmetic over a corpus that never existed.
                raise self._fail(
                    f"plugin {self.manifest.slug} described the census unit "
                    f"{unit.unit_id!r} twice; unit ids must be unique because "
                    f"they are what a resumed build keys on"
                )
            seen.add(unit.unit_id)
            units.append(unit)
        return units

    def census_page(self, unit: CensusUnit, cursor: str | None) -> CensusPage:
        """One bounded page of one unit, re-validated on this side.

        The cursor is opaque and is handed back to the plugin verbatim, so
        it is bounded by `CensusPage`'s own field limit rather than trusted
        -- an unbounded continuation token would be a way for a plugin to
        make the host store arbitrary strings for it.
        """
        raw = self._call(
            "census_page",
            {"unit": unit.model_dump(), "cursor": cursor},
        )
        if not isinstance(raw, dict):
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid CensusPage: "
                f"expected an object, got {type(raw).__name__}"
            )
        try:
            return CensusPage(**raw)
        except (ValidationError, TypeError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid CensusPage: "
                f"{exc}"
            ) from exc

    def enrich(self, rom: RomRef) -> MetadataPatch:
        """Ask the plugin what to change about a rom. The host changes it.

        Third channel of the same kind as `plan()`: a MetadataPatch can
        carry an `artwork_url` that the *host* will fetch, so it gets the
        same allowlist gate. Everything else in the patch is re-validated
        here too -- the runner only calls model_dump() on whatever the
        plugin returned, so the field allowlists in MetadataPatch are only
        real on this side of the pipe.
        """
        raw = self._call("enrich", {"rom": rom.model_dump()})
        if not isinstance(raw, dict):
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid MetadataPatch: "
                f"expected an object, got {type(raw).__name__}"
            )
        try:
            patch = MetadataPatch(**raw)
        except (ValidationError, TypeError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid MetadataPatch: "
                f"{exc}"
            ) from exc
        if patch.artwork_url is not None:
            try:
                check_url(patch.artwork_url, self.network_policy)
            except PolicyViolation as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} MetadataPatch rejected "
                    f"(artwork_url): {exc}"
                ) from exc
        return patch

    def resolve_stream(self, result: SearchResult) -> StreamTarget:
        """Ask the plugin where an item can be played. The host only checks.

        Thin on purpose: streaming is `romm-stream`'s job, so the host
        validates the answer and returns it rather than opening anything.
        The check is still not optional -- a `url` target is something that
        will be fetched by whatever is pointed at it, so it goes through
        the same allowlist as every other URL a plugin hands over.
        """
        raw = self._call("resolve", {"result": result.model_dump()})
        if not isinstance(raw, dict):
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid StreamTarget: "
                f"expected an object, got {type(raw).__name__}"
            )
        try:
            target = StreamTarget(**raw)
        except (ValidationError, TypeError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid StreamTarget: "
                f"{exc}"
            ) from exc
        if target.kind == "url":
            try:
                check_url(target.target, self.manifest.network)
            except PolicyViolation as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} StreamTarget rejected: {exc}"
                ) from exc
        return target

    def resolve_torrent(self, result: SearchResult) -> TorrentSource:
        """Ask the plugin where an item's torrent is. The host fetches it.

        The gate here covers the `torrent_url` kind, and it is the same
        `check_url` a `FetchPlan` URL gets -- the host is about to
        download this, so it is exactly as privileged as a ROM URL, and
        `HttpDownloader` re-checks every redirect hop on the way.

        A `magnet` is **not** checked here, and that is a deliberate
        split rather than a gap. `check_url` permits `https` and nothing
        else, so it can say nothing useful about a `magnet:` URI; running
        it would either refuse every magnet or invite somebody to widen
        `ALLOWED_SCHEMES`, which would weaken the gate for the five
        capabilities that depend on it being https-only. A magnet is
        instead taken apart in `torrents.check_magnet` -- info-hash
        validated, trackers gated by host, web seeds gated by `check_url`
        proper, every other parameter refused -- and *that* runs before
        anything is done with it. The reasoning is written out there.
        """
        raw = self._call("resolve_torrent", {"result": result.model_dump()})
        if not isinstance(raw, dict):
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid TorrentSource: "
                f"expected an object, got {type(raw).__name__}"
            )
        try:
            source = TorrentSource(**raw)
        except (ValidationError, TypeError) as exc:
            raise self._fail(
                f"plugin {self.manifest.slug} returned an invalid TorrentSource: "
                f"{exc}"
            ) from exc
        if source.kind == "torrent_url":
            try:
                check_url(source.source, self.network_policy)
            except PolicyViolation as exc:
                raise self._fail(
                    f"plugin {self.manifest.slug} TorrentSource rejected: {exc}"
                ) from exc
        return source

    def close(self) -> None:
        if self._proc is None:
            return
        try:
            if self._proc.stdin:
                self._proc.stdin.close()
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait(timeout=5)
        except (OSError, ValueError):
            # Already killed by the watchdog; the pipe is gone.
            pass
        finally:
            # The drain sees EOF once the process is gone. Join before
            # closing so the thread is not reading a closed pipe.
            if self._stderr_thread is not None:
                self._stderr_thread.join(timeout=5)
                self._stderr_thread = None
            for stream in (self._proc.stdout, self._proc.stderr):
                if stream:
                    stream.close()
            self._proc = None
