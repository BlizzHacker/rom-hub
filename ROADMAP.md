# Roadmap

ROM Hub is the sandboxed plugin engine behind [ROMarr](https://github.com/BlizzHacker/romarr) and works standalone with RomM, Gaseous, and Retrom.

## Shipped

- **RPP v1 protocol**: JSON-RPC plugin contract covering `search`, `importer`, `metadata`, `stream`, `census`, `cores`, `firmware`, `assets`, and `torrent` capabilities.
- **Host broker & Linux sandbox**: Default-deny host allowlisting, redirect re-checking, per-plugin secret store, and Linux namespace isolation.
- **Multi-catalog federation**: `rom-hub catalog add` supporting HTTPS catalogs with first-source-wins collision protection and built-in forge presets (`romarr`, `moveweight`, `blizzhackers`).
- **Self-hosted forge migration**: All plugins moved off GitHub to dedicated self-hosted Git forges (`git.romarr.app` for clean/open-source/metadata/tooling plugins; `git.moveweight.com` and `git.blizzhackers.net` for private/self-hosted catalogs).
- **Multi-backend support**: RomM, Gaseous, and Retrom adapters.

## Next

- **Signed catalog manifests**: Detached cryptographic signatures verified before accepting remote catalog updates.
- **Automated plugin conformance runner**: CI harness to run RPP v1 contract tests against any forge-hosted plugin repo.
- **Cross-platform sandbox hardening**: Job objects / AppContainer exploration on Windows and seatbelt profiles on macOS.
- **Live progress streaming**: Richer structured progress events across sync, import, and census jobs.
