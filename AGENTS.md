# AGENTS.md — ROM Hub Engineering Rules

## Repository role

`BlizzHacker/rom-hub` is the **plugin engine, SDK, and clean catalog** for ROMarr and standalone backends (RomM, Gaseous, Retrom).

## Hard invariants

1. **No plugins on GitHub**: Plugin source repositories live on self-hosted forges (`https://git.romarr.app/romarr/` for clean plugins; `https://git.moveweight.com/BlizzHacker/` and `https://git.blizzhackers.net/moveweight/` for private/download-aiding plugins). Do **not** add `plugins-dev/` or point bundled catalog entries to `github.com/BlizzHacker/rom-hub-*`.
2. **Catalogs grant nothing**: Never let catalog metadata widen a plugin's network allowlist or permissions. `manifest.toml` is the sole authority enforced by `src/rom_hub/netpolicy.py` and `src/rom_hub/broker/`.
3. **Keep bundled catalogs in sync**: `catalog/plugins.json` and `src/rom_hub/catalog/plugins.json` must remain byte-identical and pass `rom_hub.catalog.parse_catalog`.
4. **Test before pushing**: Run `pytest -q -k "not live_e2e"` after every change.
5. **Security & privacy**: Never commit tokens, credentials, or private employer/host data.
