# GameTDB Disc Metadata (`gametdb-info`)

> **Official (git.romarr.app)** · Capabilities: `metadata`, `search`

Looks up Nintendo Wii, GameCube, Wii U, 3DS, and Switch disc metadata pages on GameTDB by Game ID (e.g. RMGE01).

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`gametdb-info`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install gametdb-info
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `RMGE01` returned **1** hit(s), e.g. `RMGE01 - Super Mario Galaxy` -> `https://www.gametdb.com/Wii/RMGE01`.

## Metadata
- **Slug:** `gametdb-info`
- **Catalog Tier:** Official (git.romarr.app)
- **Repository:** https://git.romarr.app/romarr/rom-hub-gametdb-info
- **Capabilities:** `metadata`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
