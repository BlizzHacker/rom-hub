# Cemu Compatibility Wiki (`cemu-compat`)

> **Official (git.romarr.app)** · Capabilities: `metadata`, `search`

Searches the official Cemu Wii U Compatibility Wiki OpenSearch API for per-game playability notes.

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`cemu-compat`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install cemu-compat
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `Zelda` returned **1** hit(s), e.g. `Zelda II: The Adventure of Link` -> `https://wiki.cemu.info/wiki/Zelda_II:_The_Adventure_of_Link`.

## Metadata
- **Slug:** `cemu-compat`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-cemu-compat
- **Capabilities:** `metadata`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
