"""The shared plugin card: one description of a plugin for the CLI and ROMarr."""

import json
from pathlib import Path

from rom_hub import plugin_card
from rom_hub.manifest import parse_manifest

MANIFEST = """
[plugin]
slug = "demo"
name = "Demo"
version = "0.3.0"
rpp_version = "1"
license = "MIT"

[capabilities]
search = "demo:Search"
importer = "demo:Importer"

[permissions]
network = ["demo.example"]
romm_api = []

[config]
max_pages = { type = "int", default = 4 }
exclude_words = { type = "list[str]", default = [] }
api_key = { type = "secret" }
"""

README = """# Demo plugin for ROM Hub

<table><tr><td>banner</td></tr></table>

Finds demo games.

## What's new in 0.3.0

- **Sort order:** results can be sorted. Setting: `sort`.
- **Exclude words:** skips what you list.
  It reads the title.

## What it does

| Capability | Where you use it | What it does |
|---|---|---|
| `search` | Interactive Search | finds games |

## Install

    rom-hub plugin install https://git.romarr.app/romarr/rom-hub-demo --ref v0.3.0

## Settings

| Key | Type | Default | Meaning |
|---|---|---|---|
| `max_pages` | `int` | `4` | How many **pages** to read |
| `exclude_words` | `list[str]` | `[]` | Words to skip |
| `api_key` | `secret` | | Your `demo.example` key |

## How to use it

Search.

## Network access

`demo.example` only.

## Troubleshooting

- Nothing.

## Development

Run the tests.

## What changed in 0.2.0

- Older notes.
"""

CHANGELOG = "# Changelog\n\n## 0.3.0\n\n- Sort order.\n\n## 0.2.1\n\n- Earlier.\n"


def _repo(tmp_path: Path, *, readme=README, changelog=CHANGELOG, tests=True, extra=None) -> Path:
    root = tmp_path / "rom-hub-demo"
    (root / "demo").mkdir(parents=True)
    (root / "manifest.toml").write_text(MANIFEST, encoding="utf-8")
    (root / "demo" / "__init__.py").write_text("", encoding="utf-8")
    if readme is not None:
        (root / "README.md").write_text(readme, encoding="utf-8")
    if changelog is not None:
        (root / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    if tests:
        (root / "tests").mkdir()
        (root / "tests" / "test_demo.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    for name, text in (extra or {}).items():
        (root / name).write_text(text, encoding="utf-8")
    return root


def test_readme_settings_reads_only_the_settings_section():
    help_text = plugin_card.readme_settings(README)
    assert help_text == {
        "max_pages": "How many pages to read",
        "exclude_words": "Words to skip",
        "api_key": "Your demo.example key",
    }
    # The capability table's `search` row is not a setting.
    assert "search" not in help_text


def test_readme_settings_falls_back_to_the_whole_readme_without_a_section():
    old = "| `collection` | `str` | `X` | Where imports go |\n"
    assert plugin_card.readme_settings(old) == {"collection": "Where imports go"}


def test_whats_new_picks_the_version_and_joins_wrapped_bullets():
    news = plugin_card.whats_new(README, "0.3.0")
    assert news["version"] == "0.3.0"
    assert news["items"][0].startswith("**Sort order:**")
    assert news["items"][1] == "**Exclude words:** skips what you list. It reads the title."
    assert plugin_card.whats_new(README, "0.2.0")["items"] == ["Older notes."]
    assert plugin_card.whats_new(README, "9.9.9") == {}
    assert plugin_card.whats_new("no news here") == {}


def test_update_available_compares_versions_numerically():
    assert plugin_card.update_available("0.9.0", "0.10.0")
    assert plugin_card.update_available("v1.2.1", "1.3.0")
    assert not plugin_card.update_available("0.3.0", "0.3.0")
    assert not plugin_card.update_available("0.4.0", "0.3.0")
    assert not plugin_card.update_available("", "0.3.0")
    assert not plugin_card.update_available("0.3.0", "not-a-version")


def test_card_for_an_installed_plugin_never_carries_a_secret_value():
    manifest = parse_manifest(MANIFEST)
    entry = {"slug": "demo", "name": "Demo listing", "version": "0.4.0",
             "description": "Finds demo games.", "repository": "https://git.romarr.app/romarr/rom-hub-demo",
             "platforms": ["snes"], "terms": "Free.", "key_required": True}
    card = plugin_card.build(slug="demo", manifest=manifest, entry=entry, readme=README,
                             config={"max_pages": 7, "api_key": "hunter2"},
                             installed=True, enabled=True)
    assert card["name"] == "Demo"
    assert card["version"] == "0.3.0" and card["catalogue_version"] == "0.4.0"
    assert card["update_available"] is True
    assert [g["capability"] for g in card["guide"]] == ["importer", "search"]
    by_key = {s["key"]: s for s in card["settings"]}
    assert by_key["max_pages"]["value"] == 7
    assert by_key["max_pages"]["help"] == "How many pages to read"
    assert by_key["api_key"] == {"key": "api_key", "type": "secret", "default": None,
                                 "help": "Your demo.example key", "set": True}
    assert "hunter2" not in json.dumps(card)
    assert card["whats_new"]["version"] == "0.3.0"
    assert card["docs"] == "https://git.romarr.app/romarr/rom-hub-demo"
    assert card["settings_without_help"] == []


def test_card_for_a_listed_plugin_uses_the_catalogue():
    card = plugin_card.build(slug="demo", entry={"slug": "demo", "name": "Demo",
                                                 "version": "0.3.0", "capabilities": ["search"],
                                                 "repository": "http://insecure.example/x"})
    assert card["installed"] is False and card["update_available"] is False
    assert card["capabilities"] == ["search"]
    assert card["settings"] == []
    assert card["docs"] == ""  # only an https repository is offered as documentation


def test_lint_passes_a_plugin_in_the_shared_shape(tmp_path):
    result = plugin_card.lint(_repo(tmp_path), catalogue_version="0.2.1")
    assert result.ok, result.problems


def test_lint_names_each_missing_piece(tmp_path):
    readme = README.replace("| `exclude_words` | `list[str]` | `[]` | Words to skip |\n", "")
    readme = readme.replace("## Troubleshooting\n\n- Nothing.\n\n", "")
    readme = readme.replace("rom-hub plugin install https://git.romarr.app/romarr/rom-hub-demo",
                            "rom-hub plugin install https://github.com/BlizzHacker/rom-hub-demo")
    root = _repo(tmp_path, readme=readme, changelog="# Changelog\n\n## 0.2.1\n", tests=False)
    problems = "\n".join(plugin_card.lint(root, catalogue_version="0.3.0").problems)
    assert "`exclude_words` has no row" in problems
    assert '"## Troubleshooting"' in problems
    assert "CHANGELOG.md has no entry for 0.3.0" in problems
    assert "github.com/BlizzHacker/rom-hub-demo" in problems
    assert "no tests" in problems
    assert "is not newer than the catalogue's 0.3.0" in problems


def test_lint_refuses_an_unparseable_manifest(tmp_path):
    root = _repo(tmp_path)
    (root / "manifest.toml").write_text("[plugin]\nslug = 'Bad Slug'\n", encoding="utf-8")
    result = plugin_card.lint(root)
    assert not result.ok
    assert "does not parse" in result.problems[0]


def test_portability_flags_what_cannot_run_on_every_host(tmp_path):
    root = _repo(tmp_path)
    (root / "demo" / "bad.py").write_text(
        "import subprocess\nimport winreg\nimport fcntl\nimport urllib.request\n", encoding="utf-8")
    (root / "demo" / "guarded.py").write_text(
        "try:\n    import fcntl\nexcept ImportError:\n    fcntl = None\n", encoding="utf-8")
    (root / "tests" / "test_net.py").write_text("import socket\n", encoding="utf-8")
    found = plugin_card.portability(root)
    problems = [text for is_problem, text in found if is_problem]
    notes = [text for is_problem, text in found if not is_problem]
    assert any("subprocess" in p for p in problems)
    assert any("winreg" in p for p in problems)
    assert any("bad.py imports fcntl" in p for p in problems)
    assert not any("guarded.py" in p for p in problems)
    assert not any("socket" in p for p in problems)  # tests are not the plugin
    assert any("urllib.request" in n for n in notes)
    assert not plugin_card.lint(root).ok


def test_every_capability_the_host_knows_has_plain_words():
    from rom_hub.manifest import KNOWN_CAPABILITIES

    assert set(KNOWN_CAPABILITIES) <= set(plugin_card.CAPABILITY_GUIDE)
