"""Strict ROM & archive payload safety guard for ROM Hub imports.

Standard library only (portable across Linux, macOS, Windows, and Android).
Refuses unexpected executable/installer/script payloads, disguised double
extensions (e.g. ``Game.gba.exe``), executable magic bytes (Windows PE ``MZ``,
Linux ``ELF``, Mach-O, Windows ``.lnk``, OLE2/MSI, shebang scripts),
corrupted/unreadable archives, and malicious executable members hidden inside
``.zip`` or ``.tar``/``.tar.gz``/``.tgz``/``.tar.bz2``/``.tar.xz`` archives.

Rules:
  * Outer binary magic is ALWAYS checked BEFORE trusting any archive suffix
    (so an ``MZ`` executable renamed ``game.zip`` is caught and unlinked).
  * Console/handheld ROMs refuse all desktop executables and scripts.
  * Native ELF homebrew platforms (e.g. ``wiiu``, ``wii``, ``switch``, ``ps2``,
    ``ps3``, ``psp``, ``psvita``, ``ngc``) permit native console ELF binaries
    (``.rpx``, ``.elf``, ``.dol``, ``.nro``) while still refusing desktop
    executables/scripts (``.exe``, ``.msi``, ``.ps1``, ``.sh``, etc.) and
    disguised double extensions.
  * Classic DOS/MS-DOS archives (``dos``/``msdos``) permit ONLY native classic
    DOS program formats (``.exe``, ``.com``, ``.bat`` with DOS/MZ header) and
    still refuse modern installers/scripts (``.msi``, ``.ps1``, ``.vbs``,
    ``.hta``, ``.lnk``, ``.scr``, ``.sh``, ELF, Mach-O).
  * Full PC installers/executables are ONLY permitted when BOTH platform is in
    ``PC_INSTALLER_PLATFORMS`` AND plugin is in ``INSTALLER_CAPABLE_PLUGINS``.
  * Corrupted or unreadable archives fail CLOSED (refused and unlinked).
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

# Only plugins whose importer pipeline legitimately delivers PC/DOS installers.
INSTALLER_CAPABLE_PLUGINS: frozenset[str] = frozenset({
    "repacks",
})

# Console platforms whose legitimate homebrew archives contain console ELF
# binaries (e.g. Wii U .rpx/.elf, Wii .dol/.elf, Switch .nro, PS2/PSP .elf).
ELF_NATIVE_CONSOLE_PLATFORMS: frozenset[str] = frozenset({
    "wiiu", "wii", "switch", "ngc", "gc", "gamecube",
    "ps2", "ps3", "psp", "psvita",
})

# Native MS-DOS archive member extensions needed by real DOS freeware/shareware.
DOS_PLATFORMS: frozenset[str] = frozenset({"dos", "msdos"})
DOS_NATIVE_ARCHIVE_EXTENSIONS: frozenset[str] = frozenset({".exe", ".com", ".bat"})

_BINARY_MAGIC_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"MZ", "Windows PE/MZ executable"),
    (b"\x7fELF", "ELF executable"),
    (b"\xcf\xfa\xed\xfe", "macOS Mach-O 64-bit executable"),
    (b"\xce\xfa\xed\xfe", "macOS Mach-O 32-bit executable"),
    (b"\xca\xfe\xba\xbe", "macOS Mach-O universal / Java class binary"),
    (b"\x4c\x00\x00\x00\x01\x14\x02\x00", "Windows shell shortcut (.lnk)"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "Windows OLE2/MSI installer package"),
)

_TAR_SUFFIXES: tuple[str, ...] = (
    ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz",
)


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


def _is_tar_name(name: str) -> bool:
    low = PurePosixPath(name.replace("\\", "/")).name.lower()
    return any(low.endswith(sfx) for sfx in _TAR_SUFFIXES)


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


_ZIP_MAGIC: tuple[bytes, ...] = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_COMPRESSED_TAR_MAGIC: tuple[bytes, ...] = (b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00")


def _has_pe_signature(blob: bytes) -> bool:
    """Return True when `blob` carries a valid Windows PE (`MZ` -> `PE\\0\\0`) header."""
    if len(blob) < 64 or not blob.startswith(b"MZ"):
        return False
    pe_off = int.from_bytes(blob[60:64], "little")
    return 0x40 <= pe_off <= len(blob) - 4 and blob[pe_off:pe_off + 4] == b"PE\x00\x00"


def _is_mz_executable(blob: bytes) -> bool:
    """Confirm a genuine Windows PE / DOS MZ executable rather than an accidental 2-byte 'MZ'."""
    if len(blob) < 64 or not blob.startswith(b"MZ"):
        return False
    pe_off = int.from_bytes(blob[60:64], "little")
    if 0x40 <= pe_off <= len(blob) - 4 and blob[pe_off:pe_off + 4] == b"PE\x00\x00":
        return True
    if b"This program" in blob[:256] or b"DOS mode" in blob[:256] or (0x40 <= pe_off <= 0x400):
        return True
    return False


def _detect_magic(header: bytes, *, full_head: bytes = b"") -> str | None:
    if not header:
        return None
    sample = full_head or header
    if _has_pe_signature(sample):
        return "Windows PE executable"
    for sig, label in _BINARY_MAGIC_SIGNATURES:
        if header.startswith(sig):
            if sig == b"MZ" and not _is_mz_executable(sample):
                continue
            return label
    if header.startswith(b"#!"):
        return "executable shell script (#!)"
    return None


def _magic_allowed_for_member(
    magic: str,
    *,
    member_ext: str,
    plat_low: str,
    allow_pc: bool,
    inside_archive: bool,
) -> bool:
    if allow_pc:
        return True
    if magic == "ELF executable" and plat_low in ELF_NATIVE_CONSOLE_PLATFORMS:
        return member_ext not in BLOCKED_EXECUTABLE_EXTENSIONS
    if plat_low in DOS_PLATFORMS:
        # Windows PE binaries disguised as an archive (.zip) are NEVER allowed;
        # classic 16-bit DOS MZ headers inside native DOS archive members (.exe/.com)
        # or non-PE DOS binary payloads are allowed.
        if magic == "Windows PE executable":
            return inside_archive and member_ext in DOS_NATIVE_ARCHIVE_EXTENSIONS
        if magic == "Windows PE/MZ executable":
            if inside_archive:
                return member_ext in DOS_NATIVE_ARCHIVE_EXTENSIONS
            return True
    return False


def _check_archive_member(
    archive_name: str,
    member_name: str,
    header: bytes,
    *,
    platform: str | None,
    plat_low: str,
    allow_pc: bool,
) -> tuple[str, str] | None:
    disguised = _has_disguised_double_ext(member_name)
    if disguised:
        return (
            f"Blocked archive {archive_name!r}: member {member_name!r} has {disguised}.",
            "disguised_executable",
        )
    mext = PurePosixPath(member_name.replace("\\", "/").lower()).suffix
    if mext in BLOCKED_EXECUTABLE_EXTENSIONS and not allow_pc:
        if not (plat_low in DOS_PLATFORMS and mext in DOS_NATIVE_ARCHIVE_EXTENSIONS):
            return (
                f"Blocked archive {archive_name!r}: unexpected executable member {member_name!r} "
                f"for platform {platform or 'unknown'}.",
                "archive_executable",
            )
    mmagic = _detect_magic(header)
    if mmagic and not _magic_allowed_for_member(
        mmagic,
        member_ext=mext,
        plat_low=plat_low,
        allow_pc=allow_pc,
        inside_archive=True,
    ):
        return (
            f"Blocked archive {archive_name!r}: member {member_name!r} contains {mmagic}.",
            "archive_executable_magic",
        )
    return None


def inspect_downloaded_file(
    path: Path,
    *,
    platform: str | None = None,
    plugin_slug: str | None = None,
    unlink_on_block: bool = True,
) -> PayloadVerdict:
    """Post-download inspection of filename, outer magic bytes, and archive members."""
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

    # ALWAYS inspect outer file magic BEFORE trusting an archive suffix (CWE-646).
    try:
        with target.open("rb") as fh:
            full_head = fh.read(4096)
    except OSError as exc:
        if unlink_on_block:
            target.unlink(missing_ok=True)
        return PayloadVerdict(False, f"Blocked unreadable file {target.name!r}: {exc}", "unreadable_file")

    head = full_head[:16]
    outer_magic = _detect_magic(head, full_head=full_head)
    if outer_magic and not _magic_allowed_for_member(
        outer_magic,
        member_ext=ext,
        plat_low=plat_low,
        allow_pc=allow_pc,
        inside_archive=False,
    ):
        if unlink_on_block:
            target.unlink(missing_ok=True)
        return PayloadVerdict(
            False,
            f"Blocked {target.name!r}: detected {outer_magic} inside non-installer ROM payload.",
            "executable_magic",
        )

    block_reason: str | None = None
    block_code = "ok"

    is_zip_bytes = head.startswith(_ZIP_MAGIC) or zipfile.is_zipfile(target)
    if ext == ".zip" and is_zip_bytes:
        try:
            with zipfile.ZipFile(target, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    mhead = b""
                    if info.file_size > 0:
                        with zf.open(info, "r") as mf:
                            mhead = mf.read(512)
                    hit = _check_archive_member(
                        target.name,
                        info.filename,
                        mhead,
                        platform=platform,
                        plat_low=plat_low,
                        allow_pc=allow_pc,
                    )
                    if hit:
                        block_reason, block_code = hit
                        break
        except (zipfile.BadZipFile, OSError, RuntimeError, ValueError) as exc:
            block_reason = f"Blocked {target.name!r}: could not inspect ZIP archive ({exc})."
            block_code = "corrupt_archive"
    elif _is_tar_name(target.name) and (
        head.startswith(_COMPRESSED_TAR_MAGIC) or full_head[257:262] == b"ustar" or tarfile.is_tarfile(target)
    ):
        try:
            with tarfile.open(target, "r:*") as tf:
                for member in tf.getmembers():
                    if not member.isfile():
                        continue
                    mhead = b""
                    if member.size > 0:
                        extracted = tf.extractfile(member)
                        if extracted is not None:
                            try:
                                mhead = extracted.read(512)
                            finally:
                                extracted.close()
                    hit = _check_archive_member(
                        target.name,
                        member.name,
                        mhead,
                        platform=platform,
                        plat_low=plat_low,
                        allow_pc=allow_pc,
                    )
                    if hit:
                        block_reason, block_code = hit
                        break
        except (tarfile.TarError, OSError, EOFError, ValueError) as exc:
            block_reason = f"Blocked {target.name!r}: could not inspect TAR archive ({exc})."
            block_code = "corrupt_archive"

    if block_reason:
        if unlink_on_block:
            target.unlink(missing_ok=True)
        return PayloadVerdict(False, block_reason, block_code)
    return PayloadVerdict(True)
