# ProtonDB Compatibility (`protondb`)

> **Official (git.romarr.app)** · Capabilities: `metadata`, `search`

Fetches ProtonDB Linux and Steam Deck compatibility summaries by Steam AppID (defaults to Portal 2 AppID 620).

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`protondb`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install protondb
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `620` returned **1** hit(s), e.g. `Steam App 620 — ProtonDB Tier: PLATINUM` -> `https://www.protondb.com/app/620`.

## Metadata
- **Slug:** `protondb`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-protondb
- **Capabilities:** `metadata`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
