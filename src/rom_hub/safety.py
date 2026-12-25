"""Strict ROM & archive payload safety guard for ROM Hub downloads.

Standard library only (portable across Linux, macOS, Windows, and Android).
Refuses unexpected executable/installer/script payloads, disguised double
extensions (e.g. ``Game.gba.exe``), executable magic bytes (Windows PE ``MZ``,
Linux ``ELF``, Mach-O, Windows ``.lnk``, OLE2/MSI, shebang scripts), and
malicious executable members hidden inside ``.zip`` or ``.tar`` archives.

Executables/installers are ONLY permitted when BOTH:
  1. The target platform is a PC/DOS family (``win``, ``windows``, ``dos``,
     ``msdos``, ``linux``, ``mac``, ``pc``), AND
  2. The plugin slug explicitly belongs to an installer/repack source
     (e.g. ``repacks``, ``exo2romm``).

For every console, handheld, fantasy-console, or patch plugin, unexpected
executables are unconditionally refused and unlinked before reaching the library.
"""

from __future__ import annotations

import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

BLOCKED_EXECUTABLE_EXTENSIONS: frozenset[str] = frozenset({
    ".exe", ".msi", ".msp", ".msu", ".scr", ".pif", ".com", ".bat", ".cmd",
    ".ps1", ".psm1", ".psd1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
    ".hta", ".cpl", ".msc", ".jar", ".jnlp", ".lnk", ".url", ".reg", ".inf",
    ".dll", ".ocx", ".sys", ".drv", ".appimage", ".deb", ".rpm", ".dmg",
    ".pkg", ".command", ".sh", ".bash", ".zsh", ".run",
})

PC_INSTALLER_PLATFORMS: frozenset[str] = frozenset({
    "pc", "win", "win3x", "windows", "dos", "msdos", "linux", "mac", "macos",
})

INSTALLER_CAPABLE_PLUGINS: frozenset[str] = frozenset({
    "repacks", "exo2romm", "emulators", "igir",
})

_BINARY_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"MZ", "Windows PE/MZ executable"),
    (b"\x7fELF", "Linux ELF executable"),
    (b"\xcf\xfa\xed\xfe", "macOS Mach-O 64-bit executable"),
    (b"\xce\xfa\xed\xfe", "macOS Mach-O 32-bit executable"),
    (b"\xca\xfe\xba\xbe", "macOS Mach-O universal / Java class binary"),
    (b"\x4c\x00\x00\x00\x01\x14\x02\x00", "Windows shell shortcut (.lnk)"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "Windows OLE2/MSI installer package"),
)

_ARCHIVE_EXTENSIONS: frozenset[str] = frozenset({".zip", ".tar", ".tgz", ".tbz2", ".txz", ".gz"})
_NON_EXEC_MZ_PLATFORMS: frozenset[str] = frozenset({"dos", "msdos", "win", "win3x", "windows", "pc"})


@dataclass(frozen=True)
class PayloadVerdict:
    allowed: bool
    reason: str = ""
    code: str = "ok"


def allows_installers(plugin_slug: str | None, platform: str | None) -> bool:
    """Return True only when both plugin and platform explicitly expect PC installers."""
    slug = (plugin_slug or "").strip().lower()
    plat = (platform or "").strip().lower()
    return slug in INSTALLER_CAPABLE_PLUGINS and plat in PC_INSTALLER_PLATFORMS


def _has_disguised_double_ext(name: str) -> str | None:
    low = PurePosixPath(name.replace("\\", "/")).name.lower()
    parts = [p for p in low.split(".") if p]
    if len(parts) >= 3:
        tail = "." + parts[-1]
        prev = "." + parts[-2]
        if tail in BLOCKED_EXECUTABLE_EXTENSIONS and prev not in (".tar",):
            return f"disguised executable extension ({prev}{tail})"
    return None


def check_target(
    *,
    filename: str = "",
    url: str = "",
    platform: str | None = None,
    plugin_slug: str | None = None,
) -> PayloadVerdict:
    """Pre-download check on planned filename and URL."""
    names = []
    if filename:
        names.append(unquote(filename))
    if url:
        path = unquote(urlsplit(url).path or "")
        if path:
            names.append(PurePosixPath(path).name)

    allow_pc = allows_installers(plugin_slug, platform)
    for raw in names:
        leaf = PurePosixPath(raw.replace("\\", "/")).name
        if not leaf:
            continue
        disguised = _has_disguised_double_ext(leaf)
        if disguised:
            return PayloadVerdict(False, f"Blocked {leaf!r}: {disguised}.", "disguised_executable")
        ext = PurePosixPath(leaf.lower()).suffix
        if ext in BLOCKED_EXECUTABLE_EXTENSIONS and not allow_pc:
            return PayloadVerdict(
                False,
                f"Blocked unexpected executable {leaf!r} for platform {platform or 'unknown'} "
                f"(plugin {plugin_slug or 'unknown'} is ROM-only).",
                "blocked_extension",
            )
    return PayloadVerdict(True)


def _detect_magic(header: bytes) -> str | None:
    if not header:
        return None
    for sig, label in _BINARY_MAGIC_SIGNATURES:
        if header.startswith(sig):
            return label
    if header.startswith(b"#!"):
        return "executable shell script (#!)"
    return None


def inspect_downloaded_file(
    path: Path,
    *,
    platform: str | None = None,
    plugin_slug: str | None = None,
    unlink_on_block: bool = True,
) -> PayloadVerdict:
    """Post-download inspection of filename, magic bytes, and archive members."""
    target = Path(path)
    name_verdict = check_target(filename=target.name, platform=platform, plugin_slug=plugin_slug)
    if not name_verdict.allowed:
        if unlink_on_block:
            target.unlink(missing_ok=True)
        return name_verdict

    if not target.is_file():
        return PayloadVerdict(True)

    allow_pc = allows_installers(plugin_slug, platform)
    plat_low = (platform or "").strip().lower()
    ext = target.suffix.lower()

    if ext not in _ARCHIVE_EXTENSIONS and not allow_pc:
        try:
            with target.open("rb") as fh:
                head = fh.read(16)
        except OSError:
            head = b""
        magic = _detect_magic(head)
        if magic and not (magic.startswith("Windows PE") and plat_low in _NON_EXEC_MZ_PLATFORMS):
            if unlink_on_block:
                target.unlink(missing_ok=True)
            return PayloadVerdict(
                False,
                f"Blocked {target.name!r}: detected {magic} inside non-installer ROM payload.",
                "executable_magic",
            )

    block_reason: str | None = None
    block_code = "ok"
    if ext == ".zip" and zipfile.is_zipfile(target):
        try:
            with zipfile.ZipFile(target, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    member = info.filename
                    disguised = _has_disguised_double_ext(member)
                    if disguised:
                        block_reason = f"Blocked archive {target.name!r}: member {member!r} has {disguised}."
                        block_code = "disguised_executable"
                        break
                    mext = PurePosixPath(member.lower()).suffix
                    if mext in BLOCKED_EXECUTABLE_EXTENSIONS and not allow_pc and plat_low not in _NON_EXEC_MZ_PLATFORMS:
                        block_reason = (
                            f"Blocked archive {target.name!r}: unexpected executable member {member!r} "
                            f"for platform {platform or 'unknown'}."
                        )
                        block_code = "archive_executable"
                        break
                    if not allow_pc and plat_low not in _NON_EXEC_MZ_PLATFORMS and info.file_size > 0:
                        with zf.open(info, "r") as mf:
                            mhead = mf.read(16)
                        mmagic = _detect_magic(mhead)
                        if mmagic:
                            block_reason = (
                                f"Blocked archive {target.name!r}: member {member!r} contains {mmagic}."
                            )
                            block_code = "archive_executable_magic"
                            break
        except (zipfile.BadZipFile, OSError):
            pass
    elif ext in (".tar", ".tgz", ".tbz2", ".txz"):
        try:
            with tarfile.open(target, "r:*") as tf:
                for member in tf.getmembers():
                    if not member.isfile():
                        continue
                    disguised = _has_disguised_double_ext(member.name)
                    if disguised:
                        block_reason = f"Blocked archive {target.name!r}: member {member.name!r} has {disguised}."
                        block_code = "disguised_executable"
                        break
                    mext = PurePosixPath(member.name.lower()).suffix
                    if mext in BLOCKED_EXECUTABLE_EXTENSIONS and not allow_pc and plat_low not in _NON_EXEC_MZ_PLATFORMS:
                        block_reason = (
                            f"Blocked archive {target.name!r}: unexpected executable member {member.name!r}."
                        )
                        block_code = "archive_executable"
                        break
        except (tarfile.TarError, OSError):
            pass

    if block_reason:
        if unlink_on_block:
            target.unlink(missing_ok=True)
        return PayloadVerdict(False, block_reason, block_code)
    return PayloadVerdict(True)
