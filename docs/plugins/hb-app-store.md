# ForTheUsers Homebrew App Store (`hb-app-store`)

> **Official (git.romarr.app)** · Capabilities: `importer`, `search`, `stream`

Searches the ForTheUsers public Homebrew App Store repositories for open-source Nintendo Switch and Wii U homebrew packages, supporting direct import, JDownloader 2, and browser handoff.

## Install

### Inside ROMarr
1. Open **Hub → Plugins** in ROMarr (or connect the official/community forge catalog in **Setup Guide → Step 4**).
2. Search for **`hb-app-store`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install hb-app-store
```

## Delivery & Safety
- Supports **ROM Hub Import** and **Browser** handoff (plus JDownloader 2 handoff when used inside ROMarr).
- Files downloaded through **ROM Hub imports** are inspected by ROM Hub's Strict Payload Guard (permits native Switch/Wii U console ELF homebrew such as `.rpx`/`.elf`/`.nro` while blocking desktop executables, scripts, and disguised installers). Manual browser downloads bypass the import guard.

## Metadata
- **Slug:** `hb-app-store`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-hb-app-store
- **Capabilities:** `importer`, `search`, `stream`

---
[← Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
