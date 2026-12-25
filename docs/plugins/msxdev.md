# MSXdev Homebrew Contest (`msxdev`)

> **Official (git.romarr.app)** · Capabilities: `importer`, `search`, `stream`

Searches the annual MSXdev homebrew game contest via its public WordPress REST API, resolving official .zip and .rom downloads for MSX systems.

## Install

### Inside ROMarr
1. Open **Hub → Plugins** in ROMarr (or connect the official/community forge catalog in **Setup Guide → Step 4**).
2. Search for **`msxdev`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install msxdev
```

## Delivery & Safety
- Supports **ROM Hub Import** and **Browser** handoff (plus JDownloader 2 handoff when used inside ROMarr).
- Files downloaded through **ROM Hub imports** are inspected by ROM Hub's Strict Payload Guard (blocks unexpected executables, scripts, disguised double extensions, and executable archive members). Manual browser downloads bypass the import guard.

## Metadata
- **Slug:** `msxdev`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-msxdev
- **Capabilities:** `importer`, `search`, `stream`

---
[← Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
