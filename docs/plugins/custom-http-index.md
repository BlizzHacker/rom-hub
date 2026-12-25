# Custom HTTP Directory Adapter (`custom-http-index`)

> **Unofficial / Community (git.moveweight.com)** · Capabilities: `importer`, `search`, `stream`

Connects ROMarr to any operator-supplied Apache, Nginx, or Caddy HTTP directory index with safe archive filtering.

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`custom-http-index`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install https://git.moveweight.com/romarr-unofficial/rom-hub-custom-http-index
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `zelda` returned **1** hit(s), e.g. `Zelda_Homebrew.gba.zip` -> `http://127.0.0.1:54785/dir/Zelda_Homebrew.gba.zip`.

## Metadata
- **Slug:** `custom-http-index`
- **Catalog Tier:** Unofficial / Community (git.moveweight.com)
- **Repository:** https://git.moveweight.com/romarr-unofficial/rom-hub-custom-http-index
- **Capabilities:** `importer`, `search`, `stream`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
