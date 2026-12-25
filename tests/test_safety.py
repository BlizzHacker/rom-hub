"""Tests for ROM Hub's strict payload & executable safety guard."""

from __future__ import annotations

import io
import tarfile
import zipfile
from pathlib import Path

from rom_hub.safety import allows_installers, check_target, inspect_downloaded_file


def test_blocks_console_executables_and_disguised_double_extensions():
    assert not check_target(filename="Game.exe", platform="gba", plugin_slug="homebrew").allowed
    assert not check_target(filename="Zelda.gba.exe", platform="gba", plugin_slug="homebrew").allowed
    assert not check_target(filename="Setup.zip.scr", platform="win", plugin_slug="repacks").allowed
    assert check_target(filename="Game.gba", platform="gba", plugin_slug="homebrew").allowed


def test_allows_installers_only_for_pc_installer_plugins():
    assert allows_installers("repacks", "win")
    assert allows_installers("repacks", "dos")
    assert not allows_installers("repacks", "gba")
    assert not allows_installers("dosgames", "dos")
    assert check_target(filename="setup.exe", platform="win", plugin_slug="repacks").allowed
    assert not check_target(filename="setup.exe", platform="gba", plugin_slug="repacks").allowed


def _fake_pe_bytes() -> bytes:
    """Minimal valid Windows PE header (MZ -> e_lfanew=0x40 -> PE\\0\\0)."""
    return b"MZ\x90\x00" + b"\x00" * 56 + (0x40).to_bytes(4, "little") + b"PE\x00\x00" + b"\x00" * 32


def test_inspect_blocks_mz_magic_and_malicious_zip_members_and_unlinks(tmp_path: Path):
    fake_rom = tmp_path / "mario.sfc"
    fake_rom.write_bytes(_fake_pe_bytes())
    verdict = inspect_downloaded_file(fake_rom, platform="snes", plugin_slug="smwcentral")
    assert not verdict.allowed
    assert not fake_rom.exists()

    bad_zip = tmp_path / "hack.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("SuperMario.bps", b"BPS1cleanpatch")
        zf.writestr("Setup_Installer.exe", _fake_pe_bytes())
    zverdict = inspect_downloaded_file(bad_zip, platform="snes", plugin_slug="smwcentral")
    assert not zverdict.allowed
    assert not bad_zip.exists()

    good_zip = tmp_path / "clean.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("AnotherMario.bps", b"BPS1cleanpatch")
    assert inspect_downloaded_file(good_zip, platform="snes", plugin_slug="smwcentral").allowed
    assert good_zip.exists()


def test_inspect_checks_outer_magic_before_archive_suffix(tmp_path: Path):
    """CWE-646: PE/MZ bytes disguised as game.zip must be blocked and unlinked."""
    fake_zip = tmp_path / "game.zip"
    fake_zip.write_bytes(_fake_pe_bytes())
    verdict = inspect_downloaded_file(fake_zip, platform="snes", plugin_slug="smwcentral")
    assert not verdict.allowed
    assert verdict.code == "executable_magic"
    assert not fake_zip.exists()

    fake_dos_zip = tmp_path / "doom.zip"
    fake_dos_zip.write_bytes(_fake_pe_bytes())
    verdict_dos = inspect_downloaded_file(fake_dos_zip, platform="dos", plugin_slug="dosgames")
    assert not verdict_dos.allowed
    assert verdict_dos.code == "executable_magic"
    assert not fake_dos_zip.exists()


def test_inspect_fails_closed_on_corrupted_zip(tmp_path: Path):
    """Corrupted or unreadable archives must fail closed and be unlinked."""
    corrupt = tmp_path / "broken.zip"
    corrupt.write_bytes(b"PK\x03\x04not-a-valid-zip-central-dir")
    verdict = inspect_downloaded_file(corrupt, platform="snes", plugin_slug="smwcentral")
    assert not verdict.allowed
    assert verdict.code == "corrupt_archive"
    assert not corrupt.exists()


def test_inspect_allows_wiiu_homebrew_elf_but_blocks_windows_exe(tmp_path: Path):
    """Wii U .rpx/.elf homebrew packages must pass; desktop .exe must fail."""
    wiiu_zip = tmp_path / "am64ds.zip"
    with zipfile.ZipFile(wiiu_zip, "w") as zf:
        zf.writestr("wiiu/apps/am64ds/am64ds.rpx", b"\x7fELF\x01\x02\x01\x00" + b"\x00" * 32)
        zf.writestr("wiiu/apps/am64ds/meta.xml", b"<app/>")
    assert inspect_downloaded_file(wiiu_zip, platform="wiiu", plugin_slug="hb-app-store").allowed
    assert wiiu_zip.exists()

    bad_wiiu = tmp_path / "bad_wiiu.zip"
    with zipfile.ZipFile(bad_wiiu, "w") as zf:
        zf.writestr("wiiu/apps/am64ds/am64ds.rpx", b"\x7fELF\x01\x02\x01\x00" + b"\x00" * 32)
        zf.writestr("installer.exe", _fake_pe_bytes())
    assert not inspect_downloaded_file(bad_wiiu, platform="wiiu", plugin_slug="hb-app-store").allowed
    assert not bad_wiiu.exists()


def test_dos_archive_allows_native_dos_binaries_but_blocks_scripts_and_msi(tmp_path: Path):
    """Classic DOS archives allow .exe/.com/.bat, never .ps1/.msi/.sh/ELF."""
    dos_ok = tmp_path / "doom19s.zip"
    with zipfile.ZipFile(dos_ok, "w") as zf:
        zf.writestr("DOOM.EXE", b"MZ\x90\x00" + b"\x00" * 56 + (0x40).to_bytes(4, "little") + b"This program runs in DOS mode")
        zf.writestr("README.TXT", b"Shareware DOOM")
    assert inspect_downloaded_file(dos_ok, platform="dos", plugin_slug="dosgames").allowed

    for bad_name, payload in (
        ("payload.ps1", b"Invoke-WebRequest evil"),
        ("payload.msi", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32),
        ("setup.sh", b"#!/bin/sh\nrm -rf /"),
        ("game.bin", b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 32),
    ):
        bad_dos = tmp_path / f"bad_{bad_name}.zip"
        with zipfile.ZipFile(bad_dos, "w") as zf:
            zf.writestr(bad_name, payload)
        verdict = inspect_downloaded_file(bad_dos, platform="dos", plugin_slug="dosgames")
        assert not verdict.allowed, f"expected {bad_name} to be blocked in DOS archive"
        assert not bad_dos.exists()


def test_inspect_tar_gz_and_tar_member_magic(tmp_path: Path):
    """CWE-184 & CWE-434: .tar.gz compound suffix and TAR member magic must be inspected."""
    targz = tmp_path / "hack.tar.gz"
    with tarfile.open(targz, "w:gz") as tf:
        data = _fake_pe_bytes()
        info = tarfile.TarInfo("game.sfc")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    verdict = inspect_downloaded_file(targz, platform="snes", plugin_slug="smwcentral")
    assert not verdict.allowed
    assert verdict.code == "archive_executable_magic"
    assert not targz.exists()

    targz_ext = tmp_path / "hack2.tar.gz"
    with tarfile.open(targz_ext, "w:gz") as tf:
        data = b"echo hi"
        info = tarfile.TarInfo("setup.exe")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    verdict2 = inspect_downloaded_file(targz_ext, platform="snes", plugin_slug="smwcentral")
    assert not verdict2.allowed
    assert not targz_ext.exists()
