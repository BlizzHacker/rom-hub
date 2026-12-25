"""Tests for ROM Hub's strict payload & executable safety guard."""

from __future__ import annotations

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
    assert allows_installers("exo2romm", "dos")
    assert not allows_installers("repacks", "gba")
    assert not allows_installers("dosgames", "dos")
    assert check_target(filename="setup.exe", platform="win", plugin_slug="repacks").allowed
    assert not check_target(filename="setup.exe", platform="gba", plugin_slug="repacks").allowed


def test_inspect_blocks_mz_magic_and_malicious_zip_members_and_unlinks(tmp_path: Path):
    fake_rom = tmp_path / "mario.sfc"
    fake_rom.write_bytes(b"MZ\x90\x00" + b"\x00" * 64)
    verdict = inspect_downloaded_file(fake_rom, platform="snes", plugin_slug="smwcentral")
    assert not verdict.allowed
    assert not fake_rom.exists()

    bad_zip = tmp_path / "hack.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("SuperMario.bps", b"BPS1cleanpatch")
        zf.writestr("Setup_Installer.exe", b"MZ\x90\x00" + b"\x00" * 64)
    zverdict = inspect_downloaded_file(bad_zip, platform="snes", plugin_slug="smwcentral")
    assert not zverdict.allowed
    assert not bad_zip.exists()

    good_zip = tmp_path / "clean.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("AnotherMario.bps", b"BPS1cleanpatch")
    assert inspect_downloaded_file(good_zip, platform="snes", plugin_slug="smwcentral").allowed
    assert good_zip.exists()
