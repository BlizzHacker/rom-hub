"""Plugin subprocess entrypoint.

Started by the host as `python -m rom_hub_sdk.runner`. Reads the plugin
directory and entrypoints from the handshake, then serves capability calls
until stdin closes.
"""

import contextlib
import importlib
import sys
import traceback
from typing import Any

from rom_hub.protocol import read_message, write_message
from rom_hub.sandbox import SandboxUnavailable, install as install_sandbox
from rom_hub.types import (
    AssetArtifact,
    CensusUnit,
    CoreArtifact,
    FirmwareArtifact,
    RomRef,
    SearchResult,
)

from .context import HttpClient, PluginContext


class StdioChannel:
    """Duplex channel over the process's own stdin/stdout."""

    def __init__(self, stdin, stdout):
        self._stdin = stdin
        self._stdout = stdout

    def send(self, msg: dict) -> None:
        write_message(self._stdout, msg)

    def await_result(self, call_id: str) -> Any:
        while True:
            msg = read_message(self._stdin)
            if msg is None:
                raise RuntimeError("host closed the connection mid-call")
            if msg.get("id") != call_id:
                continue
            if msg["kind"] == "error":
                raise RuntimeError(msg["error"]["message"])
            return msg["result"]


def _load(entrypoint: str, ctx: PluginContext):
    module_name, _, class_name = entrypoint.partition(":")
    module = importlib.import_module(module_name)
    return getattr(module, class_name)(ctx)


def _sandbox_state() -> dict:
    """Install confinement if possible; describe the outcome either way.

    Called during init, before any plugin module is imported. Never raises:
    the host decides whether an unsandboxed plugin may proceed.
    """
    try:
        install_sandbox()
    except SandboxUnavailable as exc:
        return {"sandboxed": False, "sandbox_reason": str(exc)}
    return {"sandboxed": True, "sandbox_reason": "seccomp filter installed"}


def run_plugin(stdin, stdout, *, confine: bool = True, around_call=None,
               add_to_path: bool = True) -> None:
    """Serve calls from `stdin` until it closes.

    The defaults are the subprocess runner's. `rom_hub.broker.inprocess`
    runs this same loop on a thread inside the host where no second
    interpreter can be started (Android): it passes `confine=False`, since
    seccomp would confine the whole app, and an `around_call` context that
    gives each call this plugin's own modules and import path.
    """
    channel = StdioChannel(stdin, stdout)
    scope = around_call or contextlib.nullcontext
    instances: dict[str, Any] = {}
    ctx: PluginContext | None = None
    entrypoints: dict[str, str] = {}

    while True:
        msg = read_message(stdin)
        if msg is None:
            return
        if msg["kind"] != "call":
            continue

        call_id = msg["id"]
        method = msg["method"]
        params = msg.get("params") or {}

        try:
            with scope():
                if method == "init":
                    if add_to_path:
                        sys.path.insert(0, params["plugin_dir"])
                    entrypoints = params["entrypoints"]
                    # `data_assets` is host-resolved: every path in it points
                    # at bytes the host already verified against the sha256 in
                    # this plugin's own manifest. A host that predates data
                    # assets sends none, and the plugin sees an empty mapping.
                    assets = params.get("data_assets")
                    if not isinstance(assets, dict):
                        assets = {}
                    ctx = PluginContext(
                        config=params.get("config") or {},
                        http=HttpClient(channel),
                        data_assets={str(k): str(v) for k, v in assets.items()},
                    )
                    # Confine BEFORE any plugin code can be imported by _load().
                    result: Any = {"ok": True, **(_sandbox_state() if confine else {
                        "sandboxed": False,
                        "sandbox_reason": "runs inside the app: this platform "
                                          "cannot start a separate Python, so "
                                          "the plugin is not confined",
                    })}
                elif method == "sync":
                    if ctx is None:
                        raise RuntimeError("init must be called before sync")
                    if "sync" not in instances:
                        instances["sync"] = _load(entrypoints["sync"], ctx)
                    result = instances["sync"].sync()
                elif method == "search":
                    if ctx is None:
                        raise RuntimeError("init must be called before search")
                    if "search" not in instances:
                        instances["search"] = _load(entrypoints["search"], ctx)
                    results = instances["search"].search(
                        params["query"], params.get("platform"), params.get("limit", 50)
                    )
                    result = [r.model_dump() for r in results]
                elif method == "plan":
                    if ctx is None:
                        raise RuntimeError("init must be called before plan")
                    if "importer" not in instances:
                        instances["importer"] = _load(entrypoints["importer"], ctx)
                    plan = instances["importer"].plan(SearchResult(**params["result"]))
                    # Whatever shape this dump has, the host re-validates it and
                    # re-checks every URL against the allowlist. Nothing decided
                    # on this side of the pipe is load-bearing.
                    result = plan.model_dump()
                elif method == "list_cores":
                    if ctx is None:
                        raise RuntimeError("init must be called before list_cores")
                    if "cores" not in instances:
                        instances["cores"] = _load(entrypoints["cores"], ctx)
                    result = [c.model_dump() for c in instances["cores"].list()]
                elif method == "plan_core":
                    if ctx is None:
                        raise RuntimeError("init must be called before plan_core")
                    if "cores" not in instances:
                        instances["cores"] = _load(entrypoints["cores"], ctx)
                    core_plan = instances["cores"].plan(CoreArtifact(**params["core"]))
                    # Re-validated and re-gated host-side by the same code that
                    # gates an import plan.
                    result = core_plan.model_dump()
                elif method == "list_firmware":
                    if ctx is None:
                        raise RuntimeError("init must be called before list_firmware")
                    if "firmware" not in instances:
                        instances["firmware"] = _load(entrypoints["firmware"], ctx)
                    result = [f.model_dump() for f in instances["firmware"].list()]
                elif method == "plan_firmware":
                    if ctx is None:
                        raise RuntimeError("init must be called before plan_firmware")
                    if "firmware" not in instances:
                        instances["firmware"] = _load(entrypoints["firmware"], ctx)
                    firmware_plan = instances["firmware"].plan(
                        FirmwareArtifact(**params["firmware"])
                    )
                    # Re-validated and re-gated host-side by the same code that
                    # gates an import plan and a core plan.
                    result = firmware_plan.model_dump()
                elif method == "list_assets":
                    if ctx is None:
                        raise RuntimeError("init must be called before list_assets")
                    if "assets" not in instances:
                        instances["assets"] = _load(entrypoints["assets"], ctx)
                    result = [a.model_dump() for a in instances["assets"].list()]
                elif method == "plan_asset":
                    if ctx is None:
                        raise RuntimeError("init must be called before plan_asset")
                    if "assets" not in instances:
                        instances["assets"] = _load(entrypoints["assets"], ctx)
                    asset_plan = instances["assets"].plan(
                        AssetArtifact(**params["asset"])
                    )
                    # Re-validated and re-gated host-side by the same code that
                    # gates an import plan, a core plan and a firmware plan.
                    result = asset_plan.model_dump()
                elif method == "census_scope":
                    if ctx is None:
                        raise RuntimeError("init must be called before census_scope")
                    if "census" not in instances:
                        instances["census"] = _load(entrypoints["census"], ctx)
                    result = [u.model_dump() for u in instances["census"].scope()]
                elif method == "census_page":
                    if ctx is None:
                        raise RuntimeError("init must be called before census_page")
                    if "census" not in instances:
                        instances["census"] = _load(entrypoints["census"], ctx)
                    # The unit is round-tripped through the host, which stored
                    # it after `census_scope` validated it. Rebuilding it here
                    # is what gives the plugin a typed object rather than the
                    # raw dict the host happens to have persisted.
                    page = instances["census"].enumerate(
                        CensusUnit(**params["unit"]), params.get("cursor")
                    )
                    # Re-validated host-side like every other capability's
                    # return value; the host is what checks kept + skipped
                    # against the declared total.
                    result = page.model_dump()
                elif method == "resolve":
                    if ctx is None:
                        raise RuntimeError("init must be called before resolve")
                    if "stream" not in instances:
                        instances["stream"] = _load(entrypoints["stream"], ctx)
                    target = instances["stream"].resolve(
                        SearchResult(**params["result"])
                    )
                    # Re-validated host-side like every other capability's
                    # return value; a `url` target is allowlist-checked there.
                    result = target.model_dump()
                elif method == "resolve_torrent":
                    if ctx is None:
                        raise RuntimeError("init must be called before resolve_torrent")
                    if "torrent" not in instances:
                        instances["torrent"] = _load(entrypoints["torrent"], ctx)
                    source = instances["torrent"].resolve(
                        SearchResult(**params["result"])
                    )
                    # Re-validated host-side like every other capability's
                    # return value. A `torrent_url` is allowlist-checked there
                    # and re-checked on every redirect hop; a `magnet` is taken
                    # apart parameter by parameter. Nothing decided on this
                    # side of the pipe is load-bearing.
                    result = source.model_dump()
                elif method == "enrich":
                    if ctx is None:
                        raise RuntimeError("init must be called before enrich")
                    if "metadata" not in instances:
                        instances["metadata"] = _load(entrypoints["metadata"], ctx)
                    patch = instances["metadata"].enrich(RomRef(**params["rom"]))
                    # Same as `plan`: the host re-validates the whole patch and
                    # re-checks the artwork URL against the allowlist.
                    result = patch.model_dump()
                else:
                    raise RuntimeError(f"unknown method {method!r}")

            write_message(stdout, {"kind": "result", "id": call_id, "result": result})
        except Exception as exc:  # noqa: BLE001 - surfaced to the host verbatim
            write_message(
                stdout,
                {
                    "kind": "error",
                    "id": call_id,
                    "error": {
                        "message": f"{type(exc).__name__}: {exc}",
                        "traceback": traceback.format_exc(),
                    },
                },
            )


def main() -> None:
    run_plugin(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
