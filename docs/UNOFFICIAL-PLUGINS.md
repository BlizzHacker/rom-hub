# Unofficial & Third-Party Plugin Listings

> [!IMPORTANT]
> **Unofficial / Community Directory:** The plugins and catalog feeds listed on this page are **not bundled** in ROM Hub or ROMarr, are **never auto-installed**, and are **independent third-party / self-hosted community projects** (not affiliated with or endorsed by RomM, Gaseous, Retrom, or official app stores). Operators opt in explicitly and are solely responsible for complying with upstream site terms and local laws.

For the **36 official bundled plugins** (open-source, freeware, homebrew, metadata, box art, manuals, guides, emulators, and tooling), see **[docs/PLUGINS.md](PLUGINS.md)**.

---

## Quick-Add Unofficial & Self-Hosted Catalogs

Add the full unofficial index or individual self-hosted forge catalogs with a single CLI command:

```bash
# Add all 21 unofficial listings at once
rom-hub catalog add unofficial

# Or add specific self-hosted forge catalogs
rom-hub catalog add moveweight      # https://git.moveweight.com/BlizzHacker/rom-hub-catalog/raw/branch/main/plugins.json
rom-hub catalog add blizzhackers    # https://git.blizzhackers.net/moveweight/rom-hub-catalog/raw/branch/main/plugins.json

rom-hub catalog list
rom-hub plugin browse
```

| Preset | Catalog Feed URL | Hosted Forge | Plugins |
|---|---|---|---:|
| `unofficial` | `https://git.romarr.app/romarr/rom-hub/raw/branch/master/catalog/unofficial.json` | Multi-forge index | 21 |
| `moveweight` | `https://git.moveweight.com/BlizzHacker/rom-hub-catalog/raw/branch/main/plugins.json` | [git.moveweight.com](https://git.moveweight.com/BlizzHacker) | 20 |
| `blizzhackers` | `https://git.blizzhackers.net/moveweight/rom-hub-catalog/raw/branch/main/plugins.json` | [git.blizzhackers.net](https://git.blizzhackers.net/moveweight) | 1 (`vimm-net` mirror) |

---

## Complete Unofficial Plugin Index (21 Plugins)

Install any plugin below after running `rom-hub catalog add unofficial` (or directly via `rom-hub plugin install <repository-url> --ref <tag>`):

| Slug | Plugin & Repository | Version / Ref | Capabilities | Host | Description |
|---|---|---|---|---|---|
| **`arcade-punks`** | [Arcade Punks (retro builds over Usenet)](https://git.moveweight.com/BlizzHacker/rom-hub-arcade-punks) | `0.1.0` (`v0.1.0`) | `search`, `stream` | `git.moveweight.com` | arcade-punks plugin hosted on git.moveweight.com. |
| **`c-bios`** | [C-BIOS (MSX)](https://git.romarr.app/romarr/rom-hub-c-bios) | `0.1.0` (`v0.1.0`) | `firmware` | `git.romarr.app` | C-BIOS (MSX) community plugin hosted on git.romarr.app. |
| **`downloaders`** | [Download Clients](https://git.moveweight.com/BlizzHacker/rom-hub-downloaders) | `0.1.0` (`v0.1.0`) | `cores` | `git.moveweight.com` | External download client adapters (qBittorrent, Transmission, Deluge, NZBGet, SABnzbd, aria2, JDownloader) separated from ROMarr into a standalone ROM Hub plugin. |
| **`emuparadise`** | [EmuParadise](https://git.moveweight.com/BlizzHacker/rom-hub-emuparadise) | `0.1.0` (`v0.1.0`) | `search` | `git.moveweight.com` | emuparadise plugin hosted on git.moveweight.com. |
| **`emutos`** | [EmuTOS (Atari ST)](https://git.romarr.app/romarr/rom-hub-emutos) | `0.1.0` (`v0.1.0`) | `firmware` | `git.romarr.app` | EmuTOS (Atari ST) community plugin hosted on git.romarr.app. |
| **`ggn`** | [GazelleGames.net (GGn)](https://git.moveweight.com/BlizzHacker/rom-hub-ggn) | `0.1.2` (`v0.1.2`) | `search`, `torrent` | `git.moveweight.com` | ggn plugin hosted on git.moveweight.com. |
| **`hosters`** | [File Hosters & Debrid](https://git.moveweight.com/BlizzHacker/rom-hub-hosters) | `0.1.0` (`v0.1.0`) | `cores` | `git.moveweight.com` | File-host and debrid downloader routes (Real-Debrid, AllDebrid, Rapidgator, 1fichier, Pixeldrain, MultiUp) separated from ROMarr into a standalone ROM Hub plugin. |
| **`indexers`** | [Indexers (Prowlarr & Hydra)](https://git.moveweight.com/BlizzHacker/rom-hub-indexers) | `0.1.0` (`v0.1.0`) | `cores` | `git.moveweight.com` | Prowlarr Torznab/Newznab and Hydra Launcher source indexers separated from ROMarr into a standalone ROM Hub plugin. |
| **`mdm`** | [Mister Download Manager (direct downloads)](https://git.moveweight.com/BlizzHacker/rom-hub-mdm) | `0.1.1` (`v0.1.1`) | `cores` | `git.moveweight.com` | Holds the settings ROMarr's Mister Download Manager clients (standalone direct HTTP and BitTorrent) use, and offers MDM's official release archives (by anefzaoui) per host. Preinstalled with ROMarr. |
| **`minerva-archive`** | [MiNERVA Archive](https://git.moveweight.com/BlizzHacker/rom-hub-minerva) | `0.3.0` (`v0.3.0`) | `search`, `torrent` | `git.moveweight.com` | Searches MiNERVA's public ROM API and keeps each matching archive row distinct, including its exact path. A host-supplied platform is translated through the plugin's own slug-to-console mapping and searched per console name, so a platform-specific search pages within that system. Selecting a result still hands the whole collection torrent to your configured torrent client; the API requires no key. |
| **`nointro-archive`** | [No-Intro sets on Archive.org](https://git.moveweight.com/BlizzHacker/rom-hub-nointro-archive) | `0.4.1` (`v0.4.1`) | `census`, `importer`, `search` | `git.moveweight.com` | Censuses all 71 `identifier:nointro*` items on Archive.org -- 31,366 declared files, every one accounted for -- and serves search and import from the catalogue it built. `rom-hub census build nointro-archive`. |
| **`open-shop-channel`** | [Open Shop Channel (Wii)](https://git.romarr.app/romarr/rom-hub-open-shop-channel) | `0.1.0` (`v0.1.0`) | `importer`, `search` | `git.romarr.app` | Open Shop Channel (Wii) community plugin hosted on git.romarr.app. |
| **`repacks`** | [FitGirl & DODI Repacks](https://git.moveweight.com/BlizzHacker/rom-hub-repacks) | `0.1.0` (`v0.1.0`) | `search`, `torrent` | `git.moveweight.com` | Subscribes to official FitGirl Repacks (fitgirl-repacks.site/feed/) and DODI Repacks (dodi-repacks.site/feed/) RSS 2.0 feeds for automatic latest-release updates, searches both sites' WordPress feeds and REST APIs, and resolves embedded BitTorrent v1 magnets with twelve public trackers. |
| **`retrostic`** | [Retrostic](https://git.moveweight.com/BlizzHacker/rom-hub-retrostic) | `0.1.0` (`v0.1.0`) | `search`, `stream` | `git.moveweight.com` | retrostic plugin hosted on git.moveweight.com. |
| **`romulation`** | [RomuLation](https://git.moveweight.com/BlizzHacker/rom-hub-romulation) | `0.1.0` (`v0.1.0`) | `search` | `git.moveweight.com` | romulation plugin hosted on git.moveweight.com. |
| **`switchfoil`** | [Tinfoil / CyberFoil Shops](https://git.moveweight.com/BlizzHacker/rom-hub-switchfoil) | `0.1.0` (`v0.1.0`) | `search`, `importer` | `git.moveweight.com` | Searches operator-run Tinfoil and CyberFoil shops, such as a self-hosted Ownfoil, and hands Nintendo Switch files to ROMarr's import. |
| **`theromdepot`** | [The ROM Depot](https://git.moveweight.com/BlizzHacker/rom-hub-theromdepot) | `0.2.2` (`v0.2.2`) | `search`, `stream` | `git.moveweight.com` | Browser-assisted provider. Searches a local export of the signed-in user's one-call /api/getContents directory tree and hands /api/download paths back to that user's browser, where the existing site session authenticates them. |
| **`torrents`** | [Torrents](https://git.moveweight.com/BlizzHacker/rom-hub-torrents) | `0.2.0` (`61abfce20987b76688daa46ae659a5006436292a`) | `torrent` | `git.moveweight.com` | Resolves a search result to a torrent whatever produced it: an Internet Archive identifier, a magnet, a bare info-hash, or a .torrent URL. Archive.org items come back with the torrent the Archive publishes and seeds, its btih as a cross-check, and the item's own files named as wanted; everything else comes back as a magnet carrying nineteen declared public trackers. |
| **`usenet`** | [Usenet (NNTP/NZB)](https://git.moveweight.com/BlizzHacker/rom-hub-usenet) | `0.1.0` (`v0.1.0`) | `cores` | `git.moveweight.com` | Pure-Python standalone Usenet (NNTP / NZB / yEnc) download engine separated from ROMarr into a standalone ROM Hub plugin. |
| **`vimm-net`** | [Vimm.net](https://git.moveweight.com/BlizzHacker/rom-hub-vimm) | `0.2.7` (`v0.2.7`) | `importer`, `search`, `stream` | `git.moveweight.com` | vimm plugin hosted on git.moveweight.com. |
| **`webmulator`** | [Webmulator](https://git.romarr.app/romarr/rom-hub-webmulator) | `0.1.0` (`v0.1.0`) | `search`, `stream` | `git.romarr.app` | Webmulator community plugin hosted on git.romarr.app. |

### Documented, not installable

CDRomance, CoolROM and Gamulator keep their repositories as records of why no
standalone plugin can serve them, and are no longer listed above because an
install of any of them fails: none ships a `manifest.toml`. CDRomance answers
every path with a Cloudflare managed challenge, CoolROM has no standalone provider
yet (its `robots.txt` blocks several named crawlers, not every client), and
Gamulator's domain no longer resolves. CDRomance and
CoolROM pages you open yourself are covered by the ROMarr Capture browser
extension. See [cdromance](plugins/cdromance.md), [coolrom](plugins/coolrom.md)
and [gamulator](plugins/gamulator.md).

---

## Submitting an Unofficial or Third-Party Plugin

Anyone can publish a plugin on **any** public Git host (GitHub, GitLab, Codeberg, Gitea, Forgejo, or self-hosted) and list it here:

1. Open a **[Catalog Plugin Submission](https://github.com/BlizzHacker/rom-hub/issues/new?template=plugin_submission.yml)** issue on GitHub (indicate whether you are nominating for `catalog/plugins.json` or `catalog/unofficial.json`).
2. Need self-hosted Git mirror hosting or hit a private repository link? Reach out at **[romarr.app/#plugin-contact](https://romarr.app/#plugin-contact)**, email **[me@romarr.app](mailto:me@romarr.app)**, or join **[Discord](https://discord.gg/ywNFceuAd)**.
