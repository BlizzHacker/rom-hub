# Security

ROM Hub runs untrusted third-party plugins on home servers next to library
servers (RomM, Gaseous, Retrom), download clients, and private networks. This
document states what ROM Hub protects, what it does not, and how to report a
vulnerability.

## Reporting a vulnerability

Report privately through GitHub's
[security advisories](https://github.com/BlizzHacker/rom-hub/security/advisories/new).
Please do not open a public issue for anything exploitable.

Include the version or commit you ran, the reproduction steps, and the observed
behavior. Expect an acknowledgement within a week. Fixes land on `master` with
a regression test, and an advisory is published once a release carries the fix.

## Supported versions

Fixes land on `master` and in the next release. Only the latest release is
supported; older tags do not receive backports.

## Security model

- **Default-deny network broker**: Every plugin runs as a separate subprocess
  with no direct network access on Linux (isolated network namespace via
  `unshare` / bubblewrap when available). All HTTP requests pass through the
  host broker and are checked against the plugin's `manifest.toml` allowlist
  at every redirect hop.
- **No secret leakage**: Plugin secrets live in the host secret store and are
  injected only for the plugin that owns them, never exposed to sibling plugins.
- **Catalogs grant nothing**: Adding a remote catalog (`rom-hub catalog add`)
  only lists plugin locations. Permissions always come from the plugin's own
  `manifest.toml` reviewed at install time.
- **Pinned installs**: Every catalog entry pins an immutable tag or commit SHA.
- **Platform caveat**: Full Linux namespace sandboxing requires Linux. On
  Windows and macOS, plugins run in a subprocess without OS network namespaces
  and rely on the host broker contract.
