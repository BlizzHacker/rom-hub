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

**[What's new](#whats-new)** · **[Install](#install-in-one-line)** · **[Where it runs](#where-it-runs)** · **[Plugins](docs/PLUGINS.md)** · **[Plugin standard](docs/PLUGIN-STANDARD.md)** · **[Unofficial Listings](docs/UNOFFICIAL-PLUGINS.md)** · **[Private Forge Catalogs](#private-forge-catalogs)** · **[Security Model](SECURITY.md)** · **[Architecture](docs/TECHNICAL.md)** · **[Supply Chain](docs/SUPPLY-CHAIN.md)** · **[Roadmap](ROADMAP.md)** · **[Contributing](CONTRIBUTING.md)** · **[Support](SUPPORT.md)**

---

## What's new

- **`rom-hub plugin info <slug>`** prints the same card ROMarr shows for a plugin: what it does, every setting with its meaning, what changed in this version, whether an update is listed, and which hosts it may reach. It works for installed plugins and for ones you have only seen in the catalogue. `--json` for scripts.
- **`rom-hub plugin lint [path]`** checks a plugin against the [official plugin standard](docs/PLUGIN-STANDARD.md): README sections, a help row for every setting, a changelog entry, tests, a newer version than the catalogue lists, and code that works on every platform.
- **One README shape for every official plugin** ([template](docs/PLUGIN-README-TEMPLATE.md)). Its Settings table is the help text ROMarr shows under each setting.

Releases and earlier changes are on the [releases page](https://github.com/BlizzHacker/rom-hub/releases).

## Install in one line

> **Using ROMarr?** ROM Hub is already inside the Windows app and the amd64/arm64 Docker images. Open **Hub → Plugins** and install from there; you only need the CLI to run ROM Hub on its own or to write plugins.

Linux, macOS or Windows with Python 3.12 or newer:

```bash
git clone https://github.com/BlizzHacker/rom-hub.git && cd rom-hub && python3 -m pip install -e .
```

Then:

```bash
rom-hub plugin browse                 # everything the catalogue lists
rom-hub plugin info archive-org       # what one plugin does and its settings
rom-hub plugin install archive-org
rom-hub search "Super Mario"          # every enabled plugin, merged and grouped by game
```

## Where it runs

| Platform | Plugins | How they are confined |
|---|---|---|
| **Linux** (and Docker on any host) | Yes | Own subprocess, seccomp filter installed before plugin code loads, no sockets of its own; the broker checks every request against the plugin's declared hosts |
| **Windows** | Yes | Own subprocess; the broker still enforces the host allowlist, but there is no OS-level confinement. ROMarr's Windows app turns this mode on for you |
| **macOS** | Yes | Same as Windows |
| **Android** (ROMarr app) | Yes | Android cannot start a second Python, so each plugin runs on a thread inside the app with its own modules swapped in per call. There is no confinement; the broker still checks every request against the plugin's declared hosts, and releases install from the forge's archive of the pinned tag because there is no git |

Details are in [SECURITY.md](SECURITY.md) and [docs/TECHNICAL.md](docs/TECHNICAL.md#security-model).

## What can I use it for?

| I want to… | Command | Plugins that do it |
|---|---|---|
| Find a game across free and homebrew sources | `rom-hub search "<title>"` | Archive.org, Aminet, Homebrew Hub, IF Archive, ScummVM freeware, itch.io and more |
| Put a found game into RomM, Gaseous or Retrom | `rom-hub import <slug> <id>` | Every plugin with `importer` |
| Fill in metadata, box art and hashes | `rom-hub enrich <slug> <rom-id>` | Hasheous, OpenVGDB, libretro Thumbnails, RetroAchievements, Demozoo |
| Get emulator cores, overlays, cheats and controller profiles | `rom-hub cores list <slug>`, `rom-hub assets list <slug>` | libretro cores, overlays, cheats, RetroArch autoconfig, standalone emulators |
| Find open BIOS replacements | `rom-hub firmware list open-bios` | Open BIOS |
| Read a manual, guide or walkthrough | `rom-hub stream <slug> <id>` | Game Manuals, GameFAQs, StrategyWiki, YouTube tutorials |
| Find mods | `rom-hub search "<game>"` | CurseForge, Modrinth, GameBanana, Thunderstore, Nexus Mods, ModDB |
| Know how much of a source you have | `rom-hub census build <slug>` | Archive.org |
| See which platforms a plugin covers | `rom-hub platforms` | All |

## Plugins

**40 official plugins** live on [ROMarr Forge](https://git.romarr.app/romarr) and are listed in **[docs/PLUGINS.md](docs/PLUGINS.md)**: free and homebrew games, metadata, box art, manuals and guides, emulators and cores, overlays, cheats, controller profiles, mods and open firmware. **21 community plugins** are listed, opt-in, in **[docs/UNOFFICIAL-PLUGINS.md](docs/UNOFFICIAL-PLUGINS.md)** (`catalog/unofficial.json`).

Every official plugin:

- follows the [official plugin standard](docs/PLUGIN-STANDARD.md), so its card in ROMarr and in `rom-hub plugin info` reads the same,
- declares every host it may reach in `manifest.toml`; the broker refuses all others, including on each redirect hop,
- pins a release tag in the catalogue, so an install is the code that was reviewed,
- has offline tests that run on Linux, Windows and macOS.

```bash
rom-hub plugin list                          # what you have, and whether each is enabled
rom-hub plugin config <slug> --set key=value
rom-hub plugin secret set <slug> <key>       # stored on the host, never in the plugin's config
rom-hub plugin enable <slug>                # or: rom-hub plugin disable <slug>
```

## Private forge catalogs

ROM Hub ships with the **ROMarr Forge** catalogue (`https://git.romarr.app/romarr/`) built in. Add more self-hosted catalogues with one command:

```bash
rom-hub catalog add romarr
rom-hub catalog add moveweight
rom-hub catalog add blizzhackers
rom-hub catalog add custom https://git.example.com/org/rom-hub-catalog/raw/branch/main/plugins.json

rom-hub catalog list
```

| Preset | Forge | Catalog URL |
|---|---|---|
| `romarr` | [git.romarr.app](https://git.romarr.app/romarr) | `https://git.romarr.app/romarr/rom-hub/raw/branch/master/catalog/plugins.json` |
| `moveweight` | [git.moveweight.com](https://git.moveweight.com/BlizzHacker) | `https://git.moveweight.com/BlizzHacker/rom-hub-catalog/raw/branch/main/plugins.json` |
| `blizzhackers` | [git.blizzhackers.net](https://git.blizzhackers.net/moveweight) | `https://git.blizzhackers.net/moveweight/rom-hub-catalog/raw/branch/main/plugins.json` |

Catalogues are fetched over https only, with every redirect hop checked again. The first source wins, so another catalogue can add plugins but never replace an official one. A catalogue grants no permissions: those always come from the plugin's own `manifest.toml`.

## Build a plugin

A plugin is a small Python package: a `manifest.toml` that declares its capabilities, settings and network hosts, and a provider class built with `rom_hub_sdk`. Every network call goes through `ctx.http`.

1. Copy the [README template](docs/PLUGIN-README-TEMPLATE.md) and fill in the Settings table; it becomes the help text in ROMarr.
2. Write offline tests against a fake `ctx.http`.
3. Run `rom-hub plugin lint .` until it says `ok`.
4. Host it on any public forge and [submit it](https://github.com/BlizzHacker/rom-hub/issues/new?template=plugin_submission.yml).

The full RPP v1 specification, capability contracts and testing guide are in **[CONTRIBUTING.md](CONTRIBUTING.md)** and **[docs/TECHNICAL.md](docs/TECHNICAL.md)**.

## Help and contact

- **Questions and chat:** [Discord](https://discord.gg/ywNFceuAd)
- **Bugs and requests:** [GitHub issues](https://github.com/BlizzHacker/rom-hub/issues) and [SUPPORT.md](SUPPORT.md)
- **Security reports:** [SECURITY.md](SECURITY.md)
- **A private repository, hosting on git.romarr.app, or the maintainer directly:** [romarr.app/#plugin-contact](https://romarr.app/#plugin-contact) or [me@romarr.app](mailto:me@romarr.app)

## Works with

| Project | Role |
|---|---|
| **[ROMarr](https://github.com/BlizzHacker/romarr)** | The *arr for games: finds, verifies and imports games, with ROM Hub as its plugin engine |
| **[ROMarr Forge](https://git.romarr.app/romarr)** | Self-hosted Git forge with the official plugins |
| **[RomM](https://github.com/rommapp/romm)** | Self-hosted ROM manager and web player |
| **[Gaseous](https://github.com/gaseous-project/gaseous-server)** | Self-hosted game library manager and emulator |
| **[Retrom](https://github.com/JMBeresford/retrom)** | Centralized game library and launcher |

<sub>Unofficial; not affiliated with or endorsed by RomM, Gaseous or Retrom.</sub>

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md) first. Plugins never live in this repository: they are hosted on a forge and listed in the catalogue. Run the tests with `python -m pytest -q`.

## License

MIT, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
