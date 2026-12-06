# ROM Hub

**Sandboxed plugin engine for retro game libraries.**

ROM Hub powers [ROMarr](https://github.com/BlizzHacker/romarr) and works standalone with [RomM](https://github.com/rommapp/romm), [Gaseous](https://github.com/gaseous-project/gaseous-server), and [Retrom](https://github.com/JMBeresford/retrom). It adds new game sources, metadata, box art, emulators, cores, firmware, and guides — each running in an isolated subprocess behind a default-deny network broker.

[![CI](https://github.com/BlizzHacker/rom-hub/actions/workflows/ci.yml/badge.svg)](https://github.com/BlizzHacker/rom-hub/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/BlizzHacker/rom-hub)](https://github.com/BlizzHacker/rom-hub/releases/latest)
[![CodeQL](https://github.com/BlizzHacker/rom-hub/actions/workflows/codeql.yml/badge.svg)](https://github.com/BlizzHacker/rom-hub/security/code-scanning)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/BlizzHacker/rom-hub/badge)](https://scorecard.dev/viewer/?uri=github.com/BlizzHacker/rom-hub)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Discord](https://img.shields.io/badge/Discord-Join_ROMarr-5865F2?logo=discord&logoColor=white)](https://discord.gg/ywNFceuAd)
[![Open Collective](https://opencollective.com/romarr/tiers/badge.svg)](https://opencollective.com/romarr)
[![ROMarr](https://img.shields.io/badge/Companion-ROMarr-8A2BE2?logo=gamepad&logoColor=white)](https://github.com/BlizzHacker/romarr)
[![RomM Ecosystem](https://img.shields.io/badge/Ecosystem-RomM-blue?logo=gamepad&logoColor=white)](https://github.com/rommapp/romm)
[![ROMarr Forge](https://img.shields.io/badge/Plugins-git.romarr.app-2ea44f?logo=gitea&logoColor=white)](https://git.romarr.app/romarr)
[![r/romm](https://img.shields.io/badge/Reddit-r%2Fromm-FF4500?logo=reddit&logoColor=white)](https://www.reddit.com/r/romm)
[![r/arr](https://img.shields.io/badge/Reddit-r%2Farr-FF4500?logo=reddit&logoColor=white)](https://www.reddit.com/r/arr)

**[Quick Start](#-quick-start)** · **[Plugins](docs/PLUGINS.md)** · **[Unofficial Plugins Wiki](https://github.com/BlizzHacker/rom-hub/wiki/Unofficial-search-plugins)** · **[Private Forge Catalogs](#-private-forge-catalogs)** · **[Security Model](SECURITY.md)** · **[Architecture](docs/TECHNICAL.md)** · **[Supply Chain](docs/SUPPLY-CHAIN.md)** · **[Roadmap](ROADMAP.md)** · **[Contributing](CONTRIBUTING.md)** · **[Support](SUPPORT.md)**

---

> [!WARNING]
> **Notice Regarding Missing GitHub Stars (~500 Stars Wiped on 2026-12-05):** Google **Antigravity (Gemini Neon)** made a catastrophic, unprompted scripting error during a plugin-repository migration on `2026-12-06 00:27 UTC`, accidentally toggling `BlizzHacker/romarr`, `BlizzHacker/rom-hub`, and 11 other public repositories to private for ~20 seconds before restoring them to public. That brief visibility toggle wiped over six months of organic community progress (**nearly 500 stars** built toward the 1,000-star Community Scripts milestone). A restoration request is currently open with GitHub Support. Full blame rests solely on Antigravity / Gemini Neon.

---

## What ROM Hub does

- **One plugin, every backend.** Write a plugin once against the RPP v1 SDK and it works across ROMarr, RomM, Gaseous, and Retrom.
- **Default-deny network broker.** Every plugin declares its exact allowed hostnames in `manifest.toml`. On Linux, plugins execute inside an isolated subprocess with no direct network access; the host broker enforces the allowlist on every request and redirect hop.
- **Pinned, auditable installs.** Every catalog entry pins an immutable release tag or commit SHA.
- **Self-hosted plugin forges.** All plugin repositories are hosted off GitHub on dedicated self-hosted Git forges (`git.romarr.app`, `git.moveweight.com`, `git.blizzhackers.net`), keeping the engine clean and plugin distribution resilient.

---

## Quick Start

> **Using ROMarr?** ROMarr bundles and manages ROM Hub automatically — you only need the CLI when running standalone or authoring plugins.

```bash
git clone https://github.com/BlizzHacker/rom-hub.git
cd rom-hub
python3 -m pip install -e .

rom-hub plugin browse
rom-hub plugin install archive-org
rom-hub search "Super Mario"
```

> **Windows / macOS:** Linux network-namespace sandboxing is Linux-only. On Windows and macOS, plugins run in a subprocess and communicate through the host broker. See [SECURITY.md](SECURITY.md) and [docs/TECHNICAL.md](docs/TECHNICAL.md#security-model).

---

## Private Forge Catalogs

ROM Hub ships with the clean **ROMarr Forge** catalog (`https://git.romarr.app/romarr/`) bundled out of the box. You can register additional self-hosted forge catalogs in one command using the built-in presets or any custom HTTPS catalog URL:

```bash
# Built-in self-hosted forge presets
rom-hub catalog add romarr
rom-hub catalog add moveweight
rom-hub catalog add blizzhackers

# Or any third-party HTTPS catalog
rom-hub catalog add custom https://git.example.com/org/rom-hub-catalog/raw/branch/main/plugins.json

rom-hub catalog list
rom-hub plugin browse
```

| Preset | Forge | Catalog URL |
|---|---|---|
| `romarr` | [git.romarr.app](https://git.romarr.app/romarr) | `https://git.romarr.app/romarr/rom-hub/raw/branch/master/catalog/plugins.json` |
| `moveweight` | [git.moveweight.com](https://git.moveweight.com/BlizzHacker) | `https://git.moveweight.com/BlizzHacker/rom-hub-catalog/raw/branch/main/plugins.json` |
| `blizzhackers` | [git.blizzhackers.net](https://git.blizzhackers.net/moveweight) | `https://git.blizzhackers.net/moveweight/rom-hub-catalog/raw/branch/main/plugins.json` |

**Safety guarantee:** Catalogs are fetched over HTTPS only (every redirect hop is re-checked against the declared host), follow **first-source-wins** precedence so external catalogs can never shadow bundled plugins, and **grant zero permissions** (permissions always come from the plugin's own `manifest.toml`).

---

## Plugins

Browse the 36 official bundled plugins in **[docs/PLUGINS.md](docs/PLUGINS.md)** (freeware, homebrew, metadata, box art, manuals, guides, emulators, cores, overlays, cheats, and open firmware on **[ROMarr Forge](https://git.romarr.app/romarr)**), or explore all 24 opt-in community, downloader, and self-hosted plugins in **[Unofficial Search Plugins Wiki](https://github.com/BlizzHacker/rom-hub/wiki/Unofficial-search-plugins)** ([mirror in docs](docs/UNOFFICIAL-PLUGINS.md) · `catalog/unofficial.json`).

---

## Submitting a Plugin & Direct Contact

Plugin submitters can host their plugin on **any** public Git forge (GitHub, GitLab, Codeberg, Gitea, Forgejo, or self-hosted) and submit it via the **[Catalog Plugin Submission form](https://github.com/BlizzHacker/rom-hub/issues/new?template=plugin_submission.yml)**.

If you encounter a private Git repository, want your plugin mirrored/hosted on `git.romarr.app`, or want to reach the maintainer directly, visit **[romarr.app/#plugin-contact](https://romarr.app/#plugin-contact)**, email **[me@romarr.app](mailto:me@romarr.app)**, or join **[Discord](https://discord.gg/ywNFceuAd)**.

---

## Build a Plugin in 5 Minutes

A plugin is a small Python package with a `manifest.toml` declaring its capabilities and network hosts, plus a provider class built with `rom_hub_sdk`.

See **[CONTRIBUTING.md](CONTRIBUTING.md)** and **[docs/TECHNICAL.md](docs/TECHNICAL.md)** for the full RPP v1 specification, capability contracts, and testing guide.

---

## Ecosystem

| Project | Role |
|---|---|
| **[ROMarr](https://github.com/BlizzHacker/romarr)** | The *arr for games — library acquisition, DAT verification, and management powered by ROM Hub |
| **[ROMarr Forge](https://git.romarr.app/romarr)** | Self-hosted Git forge hosting the official ROM Hub plugin collection |
| **[RomM](https://github.com/rommapp/romm)** | Self-hosted ROM manager and web player |
| **[Gaseous](https://github.com/gaseous-project/gaseous-server)** | Self-hosted game library manager and emulator |
| **[Retrom](https://github.com/JMBeresford/retrom)** | Centralized game library and launcher |

## License

MIT — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
