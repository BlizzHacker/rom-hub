"""`rom-hub plugin info` and `rom-hub plugin lint`: the CLI side of the shared card."""

import json
import subprocess
from pathlib import Path

from rom_hub.cli import main

MANIFEST = """
[plugin]
slug = "demo"
name = "Demo"
version = "0.2.0"
rpp_version = "1"

[capabilities]
search = "demo:Search"

[permissions]
network = ["demo.example"]
romm_api = []

[config]
max_pages = { type = "int", default = 4 }
token = { type = "secret" }
"""

PLUGIN = """
from rom_hub_sdk import SearchProvider, SearchResult


class Search(SearchProvider):
    def search(self, query, platform, limit):
        return [SearchResult(source_id="1", title=query)]
"""

README = """# Demo plugin for ROM Hub

## What's new in 0.2.0

- **Page limit:** read more pages. Setting: `max_pages`.

## Settings

| Key | Type | Default | Meaning |
|---|---|---|---|
| `max_pages` | `int` | `4` | How many pages one search reads |
| `token` | `secret` | | Your demo.example token |
"""


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "demo-src"
    repo.mkdir()
    (repo / "manifest.toml").write_text(MANIFEST, encoding="utf-8")
    (repo / "demo.py").write_text(PLUGIN, encoding="utf-8")
    (repo / "README.md").write_text(README, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=t",
                    "commit", "-q", "-m", "init"], cwd=repo, check=True)
    return repo


def test_info_shows_settings_with_their_readme_help(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROM_HUB_HOME", str(tmp_path / "home"))
    assert main(["plugin", "install", str(_make_repo(tmp_path))]) == 0
    capsys.readouterr()
    assert main(["plugin", "info", "demo"]) == 0
    out = capsys.readouterr().out
    assert "Demo (demo) 0.2.0, enabled" in out
    assert "What's new in 0.2.0:" in out
    assert "Page limit: read more pages." in out
    assert "max_pages (int) = 4" in out
    assert "How many pages one search reads" in out
    assert "token (secret) = not set" in out
    assert "search: Finds games" in out


def test_info_json_is_the_shared_card(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROM_HUB_HOME", str(tmp_path / "home"))
    main(["plugin", "install", str(_make_repo(tmp_path))])
    capsys.readouterr()
    assert main(["plugin", "info", "demo", "--json"]) == 0
    card = json.loads(capsys.readouterr().out)
    assert card["slug"] == "demo" and card["installed"] is True
    assert {s["key"] for s in card["settings"]} == {"max_pages", "token"}
    assert card["whats_new"]["version"] == "0.2.0"


def test_info_reads_a_listed_plugin_before_install(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROM_HUB_HOME", str(tmp_path / "home"))
    assert main(["plugin", "info", "aminet"]) == 0
    out = capsys.readouterr().out
    assert "(aminet)" in out and "not installed" in out


def test_info_refuses_an_unknown_slug(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ROM_HUB_HOME", str(tmp_path / "home"))
    assert main(["plugin", "info", "no-such-plugin-anywhere"]) == 1
    assert "no-such-plugin-anywhere" in capsys.readouterr().err


def test_lint_reports_problems_and_exit_code(tmp_path, capsys):
    repo = _make_repo(tmp_path)
    assert main(["plugin", "lint", str(repo)]) == 1
    out = capsys.readouterr().out
    assert "CHANGELOG.md is missing" in out
    assert main(["plugin", "lint", str(repo), "--json"]) == 1
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is False and body["problems"]
