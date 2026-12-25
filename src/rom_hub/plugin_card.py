"""One description of a plugin, shared by the rom-hub CLI and ROMarr.

A plugin used to read differently depending on where you met it: the
catalogue gave a sentence, ROMarr's dashboard gave settings with no help
unless the README happened to have a table in the right shape, and the
CLI gave a slug and a version. This module is the single place that turns
a plugin's manifest, its catalogue entry and its README into the same card
everywhere:

* what it is and what it does, in plain words per capability
  (``CAPABILITY_GUIDE``);
* every setting with its type, default and meaning, the meaning read from
  the README's settings table (``readme_settings``);
* what changed in the installed version (``whats_new``);
* whether the catalogue lists a newer version (``update_available``);
* where its documentation lives.

It also holds the checks that keep a plugin's repository in that shape
(``lint``), so a plugin author can run ``rom-hub plugin lint .`` and get the
same answer a reviewer would.

Standard library only: ROMarr imports this from a plain install, including
its Android build, where plugins run inside the app.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

#: What each capability does, and where to use it. Plain words, because this
#: is what an operator reads right after installing. ROMarr's dashboard and
#: ``rom-hub plugin info`` both show it, so the two never disagree.
CAPABILITY_GUIDE: dict[str, tuple[str, list[str]]] = {
    "sync": ("Refreshes the plugin's configured sources", [
        "Save settings to sync automatically, or select Sync now to refresh using the saved settings.",
    ]),
    "search": ("Finds games", [
        "Try a search to see results from this plugin.",
        "Eligible downloads can appear in Interactive Search and be grabbed from Wanted.",
    ]),
    "importer": ("Downloads what it finds", [
        "Grabbing a result imports safely through ROM Hub (executables and disguised installers are automatically blocked for console ROMs).",
        "Copy or hand off resolved links in your host app (such as ROMarr's JDownloader 2 or Browser handoff) when you prefer manual downloading.",
        "Needs a ROM Hub download client. Use \"Set up ROM Hub downloads\" on the plugins page if you have none.",
    ]),
    "metadata": ("Adds details to games already in your library", [
        "Enrich a game by its id. This writes to your library.",
        "A RomM game's id is the number in its URL, for example /rom/61640.",
        "No match? Give the exact name or hash the plugin uses (for a zipped ROM, RomM's "
        "hash is of the zip, not the ROM inside it).",
    ]),
    "cores": ("Lists emulator cores and tools", [
        "List what it offers. Install one with: rom-hub cores install <plugin> <core>.",
    ]),
    "assets": ("Lists emulator add-ons (cheats, overlays, controller profiles)", [
        "List what it offers. Install one with: rom-hub assets install <plugin> <asset>.",
    ]),
    "firmware": ("Lists BIOS and firmware files it can provide", [
        "List what it offers. Install one with: rom-hub firmware install <plugin> <id>.",
    ]),
    "stream": ("Plays or opens items in the browser", [
        "Select Open in browser when a result offers a browser handoff.",
        "Sign in to the source in the same browser if the source requires it.",
    ]),
    "torrent": ("Hands torrents to your download client", [
        "Grabbing a result sends its torrent or magnet link to the configured client.",
    ]),
    "census": ("Counts what a source holds", [
        "Build a catalogue with: rom-hub census build <plugin>.",
    ]),
}

#: The README's settings table: | `key` | type | default | meaning |
_SETTING_ROW = re.compile(r"^\|\s*`([A-Za-z0-9_]+)`\s*\|(.*)\|\s*$", re.M)
#: "## What's new in 0.3.0" (also "What changed in", the older wording).
_WHATS_NEW = re.compile(
    r"^##\s+What(?:'|’)?s new in v?(?P<v>[0-9][0-9A-Za-z.\-+]*)\s*$"
    r"|^##\s+What changed in v?(?P<w>[0-9][0-9A-Za-z.\-+]*)\b.*$",
    re.M,
)
_HEADING = re.compile(r"^#{1,2}\s+\S", re.M)
_BRAND_BLOCK = re.compile(r"<table><tr><td>.*?</td></tr></table>\s*", re.S)
_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)")

#: Where official plugin source lives. GitHub is a private mirror only; an
#: install line that points there sends people somewhere they cannot reach.
OFFICIAL_FORGE = "https://git.romarr.app/romarr/"

#: The sections every official plugin README carries, in this order, so a
#: reader who knows one plugin's page can find their way round any other.
README_SECTIONS = (
    "What's new in",
    "What it does",
    "Install",
    "Settings",
    "How to use it",
    "Network access",
    "Troubleshooting",
    "Development",
)


def strip_brand(readme: str) -> str:
    """The README without the shared Cartridge banner table."""
    return _BRAND_BLOCK.sub("", readme or "")


def readme_settings(readme: str) -> dict[str, str]:
    """``key -> meaning`` from a README settings table.

    The table is ``| `key` | type | default | meaning |``; the last non-empty
    cell is the meaning, with Markdown emphasis removed. When the README has
    a "## Settings" (or "## Config") section only that section is read, so a
    capability table elsewhere is not mistaken for settings.
    """
    text = readme or ""
    section = re.search(r"^##\s+(?:Settings|Config(?:uration)?)\b.*$", text, re.M)
    if section:
        nxt = re.search(r"^##\s+\S", text[section.end():], re.M)
        text = text[section.end():section.end() + nxt.start()] if nxt else text[section.end():]
    out: dict[str, str] = {}
    for key, rest in _SETTING_ROW.findall(text):
        cells = [c.strip() for c in rest.split("|")]
        if cells and cells[-1]:
            out[key] = re.sub(r"\*\*|`", "", cells[-1])
    return out


def whats_new(readme: str, version: str | None = None) -> dict:
    """The README's newest "What's new in X" section.

    Returns ``{"version": "0.3.0", "items": [...]}`` with one entry per
    bullet (or per paragraph when the section has no bullets), or an empty
    dict when the README has no such section. With ``version`` given, only
    that version's section counts.
    """
    text = readme or ""
    for match in _WHATS_NEW.finditer(text):
        found = match.group("v") or match.group("w") or ""
        if version and found != version:
            continue
        start = match.end()
        nxt = _HEADING.search(text, start)
        body = text[start:nxt.start() if nxt else len(text)].strip()
        bullets = [re.sub(r"\s+", " ", b).strip()
                   for b in re.findall(r"^[-*]\s+(.+(?:\n(?![-*]\s)(?!\s*\n).+)*)", body, re.M)]
        if not bullets:
            bullets = [re.sub(r"\s+", " ", p).strip() for p in body.split("\n\n") if p.strip()]
        return {"version": found, "items": bullets[:12]}
    return {}


def _version_key(value: str) -> tuple[int, int, int] | None:
    match = _VERSION.match(str(value or "").lstrip("v"))
    return tuple(int(x) for x in match.groups()) if match else None


def update_available(installed: str | None, listed: str | None) -> bool:
    """Whether the catalogue lists a newer version than the one installed."""
    a, b = _version_key(installed or ""), _version_key(listed or "")
    return bool(a and b and b > a)


def build(*, slug: str, manifest=None, entry=None, readme: str = "",
          config: dict | None = None, installed: bool = False,
          enabled: bool = False, secrets_set: set[str] | None = None) -> dict:
    """The card: one plugin as every surface should describe it.

    ``manifest`` is a parsed :class:`rom_hub.manifest.Manifest` (or ``None``
    when the plugin is not installed); ``entry`` is a catalogue entry as a
    dict or an object with the catalogue's field names. Secret values are
    never included -- only whether each one is set.
    """
    entry_d = _as_dict(entry)
    config = dict(config or {})
    secrets_set = set(secrets_set or ())
    capabilities = sorted(getattr(manifest, "capabilities", None) or entry_d.get("capabilities") or [])
    schema = dict(getattr(manifest, "config_schema", None) or {})
    help_text = readme_settings(readme)
    settings = []
    for key, spec in schema.items():
        spec = spec if isinstance(spec, dict) else {}
        kind = str(spec.get("type") or "str")
        row = {"key": key, "type": kind, "default": spec.get("default"),
               "help": help_text.get(key, "")}
        if kind == "secret":
            row["set"] = key in secrets_set or bool(config.get(key))
        else:
            row["value"] = config.get(key, spec.get("default"))
        settings.append(row)
    version = getattr(manifest, "version", "") or ""
    listed = str(entry_d.get("version") or "")
    repository = str(entry_d.get("repository") or "")
    delivery_modes: list[str] = []
    if "importer" in capabilities:
        delivery_modes.append("import")
    if "torrent" in capabilities:
        delivery_modes.append("torrent")
    if "stream" in capabilities:
        delivery_modes.append("browser")
    from .safety import INSTALLER_CAPABLE_PLUGINS
    has_importer = "importer" in capabilities
    allows_installers = slug.strip().lower() in INSTALLER_CAPABLE_PLUGINS
    if has_importer and allows_installers:
        safety_mode = "pc-installer-scanned"
    elif has_importer:
        safety_mode = "strict-rom-only"
    elif "cores" in capabilities or "assets" in capabilities or "firmware" in capabilities:
        safety_mode = "tool-or-asset-unscanned"
    else:
        safety_mode = "no-direct-import"
    return {
        "slug": slug,
        "name": getattr(manifest, "name", "") or entry_d.get("name") or slug,
        "summary": str(entry_d.get("description") or ""),
        "installed": bool(installed),
        "enabled": bool(enabled),
        "version": version,
        "catalogue_version": listed,
        "update_available": bool(installed) and update_available(version, listed),
        "capabilities": capabilities,
        "delivery_modes": delivery_modes,
        "safety": {
            "mode": safety_mode,
            "inspects_imports": has_importer,
            "allows_installers": allows_installers,
            "blocks_executables": has_importer and not allows_installers,
        },
        "guide": [{"capability": c, "title": CAPABILITY_GUIDE[c][0], "steps": CAPABILITY_GUIDE[c][1]}
                  for c in capabilities if c in CAPABILITY_GUIDE],
        "settings": settings,
        "settings_without_help": [s["key"] for s in settings if not s["help"]],
        "network": list(getattr(manifest, "network", None) or entry_d.get("network") or []),
        "platforms": list(entry_d.get("platforms") or []),
        "key_required": bool(entry_d.get("key_required")),
        "status": str(entry_d.get("status") or ""),
        "terms": str(entry_d.get("terms") or ""),
        "repository": repository,
        "docs": repository if repository.startswith("https://") else "",
        "whats_new": whats_new(readme, version or None) or whats_new(readme),
    }


def _as_dict(entry) -> dict:
    if entry is None:
        return {}
    if isinstance(entry, dict):
        return dict(entry)
    try:
        import dataclasses
        if dataclasses.is_dataclass(entry):
            return dataclasses.asdict(entry)
    except Exception:  # noqa: BLE001 - fall back to attributes
        pass
    return {k: getattr(entry, k) for k in dir(entry) if not k.startswith("_")
            and not callable(getattr(entry, k, None))}


@dataclass
class LintResult:
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def _host_of(source: str) -> str:
    """The host an install source names, lower case; "" for a slug or path.

    Read with urlsplit rather than a substring test, so a forge URL that
    merely mentions github.com in its path is not mistaken for a mirror.
    """
    from urllib.parse import urlsplit

    if source.startswith("git@"):
        return source[4:].split(":", 1)[0].lower()
    return (urlsplit(source).hostname or "").lower()


def lint(path: str | Path, *, catalogue_version: str | None = None) -> LintResult:
    """Check a plugin repository against the shared standard.

    The manifest has to parse; every setting has a row in the README's
    settings table; the README has the shared sections and a "What's new"
    for the manifest's version; ``CHANGELOG.md`` has an entry for it; the
    install line points at the official forge, not a GitHub mirror; and
    the plugin has tests. With ``catalogue_version`` given, the manifest's
    version must be newer, because publishing the same version twice
    leaves installs on the old code.
    """
    from .manifest import ManifestError, parse_manifest

    root = Path(path)
    result = LintResult()
    try:
        manifest = parse_manifest((root / "manifest.toml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        result.problems.append("manifest.toml is missing")
        return result
    except (ManifestError, tomllib.TOMLDecodeError) as exc:
        result.problems.append(f"manifest.toml does not parse: {exc}")
        return result

    try:
        readme = (root / "README.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        result.problems.append("README.md is missing")
        readme = ""

    rows = readme_settings(readme)
    for key in manifest.config_schema:
        if key not in rows:
            result.problems.append(f"setting `{key}` has no row in the README's settings table")
    for key in sorted(set(rows) - set(manifest.config_schema)):
        result.notes.append(f"README describes `{key}`, which the manifest does not declare")

    body = strip_brand(readme)
    headings = [h.strip() for h in re.findall(r"^##\s+(.+)$", body, re.M)]
    for section in README_SECTIONS:
        if not any(h.lower().startswith(section.lower()) for h in headings):
            result.problems.append(f"README has no \"## {section}\" section")
    if readme and not whats_new(readme, manifest.version):
        result.problems.append(f"README has no \"## What's new in {manifest.version}\" section")

    try:
        changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
        if not re.search(rf"^##\s+\[?v?{re.escape(manifest.version)}\]?", changelog, re.M):
            result.problems.append(f"CHANGELOG.md has no entry for {manifest.version}")
    except FileNotFoundError:
        result.problems.append("CHANGELOG.md is missing")

    for line in re.findall(r"rom-hub plugin install\s+(\S+)", readme):
        if _host_of(line) in {"github.com", "www.github.com"}:
            result.problems.append(
                f"the install line points at {line}; official plugins install from "
                f"{OFFICIAL_FORGE}rom-hub-{manifest.slug}")

    tests = root / "tests"
    if not tests.is_dir() or not any(tests.glob("test_*.py")):
        result.problems.append("the plugin has no tests (tests/test_*.py)")

    for problem, note in portability(root):
        (result.problems if problem else result.notes).append(note)

    if catalogue_version and not update_available(catalogue_version, manifest.version):
        result.problems.append(
            f"version {manifest.version} is not newer than the catalogue's {catalogue_version}")
    return result


#: Modules a plugin cannot use anywhere ROM Hub runs it. The sandbox has no
#: sockets and no child processes on Linux, and the same code has to run on
#: Windows and macOS hosts too, so these fail somewhere even when they work
#: on the author's machine.
_NEVER = {
    "subprocess": "starts processes, which the Linux sandbox refuses",
    "socket": "opens sockets, which the Linux sandbox refuses; use ctx.http",
    "ctypes": "loads native code, which differs per OS and CPU",
    "multiprocessing": "starts processes, which the Linux sandbox refuses",
    "winreg": "exists only on Windows",
    "msvcrt": "exists only on Windows",
    "_winapi": "exists only on Windows",
}
#: Modules that exist on Linux, macOS and Android but not on Windows.
_POSIX_ONLY = {"fcntl", "pwd", "grp", "resource", "termios", "pty", "tty"}
#: Network clients that bypass the broker. Inside ROM Hub they are refused,
#: so a capability must not depend on them; a library helper may.
_DIRECT_NET = {"urllib.request", "http.client", "requests", "httpx", "aiohttp"}
_IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.M)
_GUARD = re.compile(r"^\s*(?:try:|if\s+(?:sys\.platform|os\.name))", re.M)


def portability(path: str | Path) -> list[tuple[bool, str]]:
    """Problems (True) and notes (False) about running on every host OS.

    Reads the plugin's own modules, not its tests or tools: an import that
    cannot work in ROM Hub's sandbox, or on one of the operating systems it
    runs on (Linux, Windows, macOS, and Android, where plugins run inside
    the app), is a problem. A direct network client is
    a note, because a plugin may keep one for use as a plain library.
    """
    root = Path(path)
    out: list[tuple[bool, str]] = []
    for file in sorted(root.rglob("*.py")):
        rel = file.relative_to(root)
        if rel.parts[0] in {"tests", "tools", "scripts", ".git", "build", "dist"}:
            continue
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        guarded = bool(_GUARD.search(text))
        for match in _IMPORT.finditer(text):
            name = match.group(1) or match.group(2) or ""
            top = name.split(".")[0]
            if top in _NEVER:
                out.append((True, f"{rel} imports {top}, which {_NEVER[top]}"))
            elif top in _POSIX_ONLY and not guarded:
                out.append((True, f"{rel} imports {top}, which Windows does not have; "
                                  f"guard it with a try or a sys.platform check"))
            elif name in _DIRECT_NET or top in _DIRECT_NET:
                out.append((False, f"{rel} imports {name}, a network client ROM Hub's "
                                   f"broker refuses inside the sandbox; capabilities must use ctx.http"))
    seen: set[tuple[bool, str]] = set()
    return [x for x in out if not (x in seen or seen.add(x))]
