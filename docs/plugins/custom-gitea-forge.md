# Custom Gitea & Forgejo Adapter (`custom-gitea-forge`)

> **Unofficial / Community (git.moveweight.com)** · Capabilities: `importer`, `search`

Searches any operator-supplied self-hosted Gitea or Forgejo instance via /api/v1/repos/search for homebrew or asset repos.

## Install

### Inside ROMarr
1. Open **Hub -> Plugins** in ROMarr.
2. Search for **`custom-gitea-forge`** and click **Install**.

### Via ROM Hub CLI
```bash
rom-hub plugin install https://git.moveweight.com/romarr-unofficial/rom-hub-custom-gitea-forge
```

## Delivery & Safety
- Supports safe delivery via **ROM Hub Import** (when enabled), **JDownloader 2**, and **Browser** handoff.
- Unexpected executable payloads (`.exe`, `.msi`, scripts, or disguised double extensions) are blocked automatically by the plugin safety filter and ROMarr's Payload Guard.

## Verification Proof
- Live-verified query `rom` returned **2** hit(s), e.g. `homebrew/rom-demo-gb` -> `http://127.0.0.1:65498/homebrew/rom-demo-gb.zip`.

## Metadata
- **Slug:** `custom-gitea-forge`
- **Catalog Tier:** Unofficial / Community (git.moveweight.com)
- **Repository:** https://git.moveweight.com/romarr-unofficial/rom-hub-custom-gitea-forge
- **Capabilities:** `importer`, `search`

---
[<- Back to All ROM Hub Plugins](README.md) · [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub)
