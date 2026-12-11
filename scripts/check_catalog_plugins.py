"""Install every catalogue plugin at its pinned release and prove it loads here.

The catalogue promises a plugin at a tag. ROMarr installs those tags on Linux
(Docker, Proxmox, NAS), Windows (the portable app) and macOS (Homebrew, source),
but CI only ever ran the Hub's own tests, never the plugins themselves, so a
plugin that imports a POSIX-only module, ships a case-colliding file name or
needs a newer Python than a platform has would be found by a user. This finds
it first, on whichever system runs it:

* the pinned release installs through `Registry.install`, the path ROMarr uses;
* the manifest at that tag matches what the catalogue says (slug, version,
  capabilities);
* the plugin process starts through the real host and answers `init`
  (confined by seccomp on Linux, unconfined and said so elsewhere);
* every capability the manifest names imports in a separate interpreter with
  the plugin directory on the path, exactly as the runner loads it;
* the plugin's own tests, when it has any, run with network tests deselected.
  These are reported, not gated: a plugin's tests are its author's to fix and
  some reach their upstream service.

    python scripts/check_catalog_plugins.py [--catalog catalog/plugins.json]
        [--only slug,slug] [--summary path.md] [--android]

`--android` checks the way ROMarr's Android app runs plugins: no git (each
release is fetched as the forge's archive of the pinned tag), no second
interpreter (every plugin runs on a thread of this one), and every plugin
loaded into the same process one after another, so two plugins that share a
module name must each still get their own.

Exit status is the number of plugins with a gated failure.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from rom_hub.broker.host import PluginProcess  # noqa: E402
from rom_hub.registry import Registry  # noqa: E402

IMPORT_PROBE = (
    "import importlib, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "module, _, name = sys.argv[2].partition(':')\n"
    "obj = importlib.import_module(module)\n"
    "obj = getattr(obj, name) if name else obj\n"
    "print(getattr(obj, '__name__', type(obj).__name__))\n"
)


class NoNetwork:
    """A fetcher that refuses everything: nothing checked here needs the network."""

    def __getattr__(self, name):
        def refuse(*_args, **_kwargs):
            raise RuntimeError("the catalogue check allows no plugin network traffic")
        return refuse


def tail(text: str, lines: int = 3) -> str:
    rows = [r for r in (text or "").strip().splitlines() if r.strip()]
    return " | ".join(rows[-lines:])


def load_in_process(plugin_dir: Path, entrypoint: str) -> str:
    """Import an entrypoint the way the in-process host does, in this process.

    Every plugin loads into this one interpreter, one after another, so this
    also proves each gets its own module even where an earlier plugin
    already imported one by the same name.
    """
    import importlib  # noqa: PLC0415

    from rom_hub.broker.inprocess import ImportScope  # noqa: PLC0415

    with ImportScope(plugin_dir).active():
        module, _, name = entrypoint.partition(":")
        loaded = importlib.import_module(module)
        where = getattr(loaded, "__file__", None)
        if where and not Path(where).resolve().is_relative_to(plugin_dir.resolve()):
            raise ImportError(f"{module} came from {where}, not this plugin")
        obj = getattr(loaded, name) if name else loaded
        return getattr(obj, "__name__", type(obj).__name__)


def check_plugin(entry: dict, registry: Registry, linux: bool, android: bool = False) -> dict:
    slug = entry["slug"]
    report = {"slug": slug, "ref": entry.get("ref"), "checks": [], "own_tests": "none"}

    def record(name: str, ok: bool, detail: str = "") -> bool:
        report["checks"].append({"check": name, "ok": ok, "detail": detail[:300]})
        print(f"  [{'PASS' if ok else 'FAIL'}] {slug}: {name}" + (f" -- {detail[:300]}" if detail else ""),
              flush=True)
        return ok

    started = time.monotonic()
    try:
        plugin = None
        for attempt in range(3):
            try:
                plugin = registry.install(entry["repository"], ref=entry.get("ref"))
                break
            except Exception:  # noqa: BLE001 - a forge hiccup is retried, then reported
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
    except Exception as err:  # noqa: BLE001
        record("installs at its pinned release", False, f"{err.__class__.__name__}: {err}")
        return report
    record("installs at its pinned release", True, f"{plugin.commit[:12] if plugin.commit else ''} "
           f"in {time.monotonic() - started:.0f}s")

    manifest = plugin.manifest
    record("manifest slug matches the catalogue", manifest.slug == slug, manifest.slug)
    version = getattr(manifest, "version", None)
    if version is not None and entry.get("version"):
        record("manifest version matches the catalogue", str(version) == str(entry["version"]),
               f"manifest {version}, catalogue {entry['version']}")
    listed = set(entry.get("capabilities") or [])
    declared = set(manifest.capabilities)
    record("capabilities match the catalogue", listed <= declared,
           f"catalogue lists {sorted(listed - declared)} the manifest lacks" if listed - declared
           else ", ".join(sorted(declared)))

    try:
        with PluginProcess(plugin.path, manifest, dict(plugin.config or {}), NoNetwork(),
                           timeout=60, allow_unsandboxed=android or not linux) as proc:
            confined, why = proc.sandboxed, proc.sandbox_reason
    except Exception as err:  # noqa: BLE001
        record("starts and answers the host's handshake", False, f"{err.__class__.__name__}: {err}")
    else:
        if android:
            record("starts inside the app and answers the host's handshake", not confined, why)
        elif linux:
            record("starts confined by seccomp", confined, why)
        else:
            record("starts and answers the host's handshake", True, f"unconfined here: {why}")

    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    if android:
        for capability, entrypoint in sorted(manifest.capabilities.items()):
            try:
                load_in_process(plugin.path, entrypoint)
            except BaseException as err:  # noqa: BLE001 - a plugin's import is its own
                record(f"{capability} loads in the app ({entrypoint})", False,
                       f"{err.__class__.__name__}: {err}")
            else:
                record(f"{capability} loads in the app ({entrypoint})", True)
        return report
    for capability, entrypoint in sorted(manifest.capabilities.items()):
        done = subprocess.run(  # noqa: S603
            [sys.executable, "-c", IMPORT_PROBE, str(plugin.path), entrypoint],
            cwd=plugin.path, capture_output=True, text=True, timeout=120, env=env)
        record(f"{capability} loads ({entrypoint})", done.returncode == 0, tail(done.stderr))

    tests = plugin.path / "tests"
    if tests.is_dir():
        done = subprocess.run(  # noqa: S603
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m",
             "not live and not network", "tests"],
            cwd=plugin.path, capture_output=True, text=True, timeout=600,
            env={**env, "PYTHONPATH": os.pathsep.join([str(plugin.path), str(ROOT / "src")])})
        summary = tail(done.stdout, 1)
        report["own_tests"] = ("pass" if done.returncode == 0 else
                               "none collected" if done.returncode == 5 else "fail") + f" ({summary})"
        print(f"  [INFO] {slug}: own tests {report['own_tests']}", flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--catalog", default=str(ROOT / "catalog" / "plugins.json"))
    parser.add_argument("--only", default="", help="comma-separated slugs")
    parser.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY", ""))
    parser.add_argument("--json", default="", help="write the full report here")
    parser.add_argument("--android", action="store_true",
                        help="no git and no second interpreter, as on Android")
    args = parser.parse_args()
    if args.android:
        os.environ["ROM_HUB_IN_PROCESS"] = "1"
        os.environ["ROM_HUB_NO_GIT"] = "1"

    entries = json.loads(Path(args.catalog).read_text(encoding="utf-8"))["plugins"]
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    if only:
        entries = [e for e in entries if e["slug"] in only]
    linux = sys.platform.startswith("linux")
    where = "Android mode (no git, in-process)" if args.android else sys.platform
    print(f"{len(entries)} plugins on {where} / Python {sys.version.split()[0]}", flush=True)

    reports = []
    with tempfile.TemporaryDirectory(prefix="rom hub catalogue ") as home:
        os.environ["ROM_HUB_HOME"] = home
        registry = Registry(Path(home))
        for entry in entries:
            reports.append(check_plugin(entry, registry, linux, args.android))

    failed = [r for r in reports if not all(c["ok"] for c in r["checks"])]
    lines = [f"### Catalogue plugins on {where} / Python {sys.version.split()[0]}", "",
             "| Plugin | Release | Result | Plugin's own tests |", "|---|---|---|---|"]
    for r in reports:
        bad = [c for c in r["checks"] if not c["ok"]]
        result = "ok" if not bad else "FAIL: " + "; ".join(
            f"{c['check']} ({c['detail'][:80]})" for c in bad)
        lines.append(f"| {r['slug']} | {r['ref']} | {result.replace('|', '/')} | "
                     f"{r['own_tests'].replace('|', '/')} |")
    lines.append("")
    lines.append(f"{len(reports) - len(failed)} of {len(reports)} plugins load on this system.")
    text = "\n".join(lines) + "\n"
    print(text)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write(text)
    if args.json:
        Path(args.json).write_text(json.dumps(reports, indent=1), encoding="utf-8")
    return len(failed)


if __name__ == "__main__":
    sys.exit(min(main(), 100))
