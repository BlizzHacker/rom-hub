# Steam Storefront Search (`steam-store`)

> **Official (git.romarr.app)** · Capabilities: `metadata`, `search`

Queries Steam's public storesearch API for PC AppIDs, store links, pricing, and metadata.

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`steam-store`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install steam-store
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `portal` returned **5** hit(s), e.g. `Portal 2` -> `https://store.steampowered.com/app/620/`.

## Metadata
- **Slug:** `steam-store`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-steam-store
- **Capabilities:** `metadata`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
