# Official Distribution & Self-Hosted Forges

ROM Hub's engine and SDK are developed on GitHub (`BlizzHacker/rom-hub`) and mirrored to ROMarr Forge (`https://git.romarr.app/romarr/rom-hub`).

All ROM Hub plugins are hosted **off GitHub** on dedicated self-hosted Git forges so plugin distribution is independent of third-party repository takedowns or rate limits:

| Source preset | Forge URL | Catalog URL | Contents |
|---|---|---|---|
| `romarr` (bundled) | `https://git.romarr.app/romarr/` | `https://git.romarr.app/romarr/rom-hub/raw/branch/master/catalog/plugins.json` | Open-source, freeware, homebrew, metadata, assets, emulators, and tooling plugins |
| `moveweight` | `https://git.moveweight.com/BlizzHacker/` | `https://git.moveweight.com/BlizzHacker/rom-hub-catalog/raw/branch/main/plugins.json` | Self-hosted MoveWeight plugin catalog |
| `blizzhackers` | `https://git.blizzhackers.net/moveweight/` | `https://git.blizzhackers.net/moveweight/rom-hub-catalog/raw/branch/main/plugins.json` | BlizzHackers self-hosted plugin catalog |

## Registering additional forge catalogs

```bash
rom-hub catalog add romarr
rom-hub catalog add moveweight
rom-hub catalog add blizzhackers
rom-hub catalog list
```

Every catalog is fetched over HTTPS only, with every redirect hop checked against the named host. Precedence is first-source-wins: the bundled catalog is always first and cannot be shadowed.
