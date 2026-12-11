"""Installing a plugin where git cannot run (Android's embedded Python).

The forge's archive of a pinned ref is the tree git would have checked out,
and `git archive` records the commit in the tarball, so the installed commit
is still pinned. These tests stand in for the forge with a real `git archive`.
"""

import io
import subprocess
import tarfile

import pytest

from rom_hub import registry
from rom_hub.registry import Registry, RegistryError

MANIFEST = """
[plugin]
slug = "demo"
name = "Demo"
version = "0.1.0"
rpp_version = "1"

[capabilities]
search = "demo:Search"

[permissions]
network = ["demo.example"]
romm_api = []
"""


@pytest.fixture
def no_git(monkeypatch):
    monkeypatch.setenv("ROM_HUB_NO_GIT", "1")


@pytest.fixture
def forge(tmp_path, monkeypatch):
    """A repo, and a stand-in download that serves `git archive` of a ref."""
    repo = tmp_path / "src-repo"
    repo.mkdir()
    (repo / "manifest.toml").write_text(MANIFEST, encoding="utf-8")
    (repo / "demo.py").write_text("class Search:\n    pass\n", encoding="utf-8")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], cwd=repo, check=True)
    subprocess.run([*git, "add", "-A"], cwd=repo, check=True)
    subprocess.run([*git, "commit", "-qm", "init"], cwd=repo, check=True)
    subprocess.run([*git, "tag", "v1"], cwd=repo, check=True)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True,
                            capture_output=True, text=True).stdout.strip()
    asked: list[str] = []

    def download(url, dest):
        asked.append(url)
        subprocess.run(["git", "archive", "--format=tar.gz", "--prefix=demo-v1/",
                        "-o", str(dest), "v1"], cwd=repo, check=True)

    monkeypatch.setattr(registry, "_download_archive", download)
    return {"commit": commit, "asked": asked}


def test_git_can_be_switched_off_for_tests(no_git):
    assert not registry.git_available()


def test_archive_urls_for_each_forge():
    assert (registry.archive_url("https://git.romarr.app/romarr/rom-hub-homebrew", "v0.3.0")
            == "https://git.romarr.app/romarr/rom-hub-homebrew/archive/v0.3.0.tar.gz")
    assert (registry.archive_url("https://github.com/o/repo.git", "v1")
            == "https://github.com/o/repo/archive/v1.tar.gz")
    assert (registry.archive_url("https://gitlab.com/g/repo", "v1")
            == "https://gitlab.com/g/repo/-/archive/v1/repo-v1.tar.gz")


def test_a_pinned_https_plugin_installs_from_the_archive(tmp_path, no_git, forge):
    plugin = Registry(tmp_path / "hub").install("https://forge.example/o/demo", ref="v1")
    assert forge["asked"] == ["https://forge.example/o/demo/archive/v1.tar.gz"]
    assert plugin.slug == "demo"
    assert (plugin.path / "demo.py").is_file()
    assert plugin.commit == forge["commit"]


def test_without_a_ref_it_explains_that_git_is_needed(tmp_path, no_git, forge):
    with pytest.raises(RegistryError, match="git is not installed"):
        Registry(tmp_path / "hub").install("https://forge.example/o/demo")
    assert forge["asked"] == []


def test_a_hostile_archive_cannot_write_outside_the_staging_folder(tmp_path, no_git, monkeypatch):
    def download(url, dest):
        with tarfile.open(dest, "w:gz") as tar:
            entry = tarfile.TarInfo("top/../../escaped")
            entry.size = 1
            tar.addfile(entry, io.BytesIO(b"x"))

    monkeypatch.setattr(registry, "_download_archive", download)
    with pytest.raises(RegistryError, match="cannot unpack"):
        Registry(tmp_path / "hub").install("https://forge.example/o/demo", ref="v1")
    assert not list(tmp_path.rglob("escaped"))
