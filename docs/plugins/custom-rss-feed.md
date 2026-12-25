# Custom RSS & Atom Feed Adapter (`custom-rss-feed`)

> **Unofficial / Community (git.moveweight.com)** · Capabilities: `importer`, `search`

Searches any operator-supplied RSS 2.0 or Atom XML release feed and resolves direct enclosure or page links.

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`custom-rss-feed`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install https://git.moveweight.com/romarr-unofficial/rom-hub-custom-rss-feed
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `release` returned **1** hit(s), e.g. `Homebrew Release v1.2` -> `http://127.0.0.1:65498/dl/homebrew_v12.gb.zip`.

## Metadata
- **Slug:** `custom-rss-feed`
- **Catalog Tier:** Unofficial / Community (git.moveweight.com)
- **Repository:** https://git.moveweight.com/romarr-unofficial/rom-hub-custom-rss-feed
- **Capabilities:** `importer`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
