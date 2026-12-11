# The official plugin standard

Every official plugin on [ROMarr Forge](https://git.romarr.app/romarr) follows one shape, so a plugin looks and behaves the same whether you meet it in ROMarr's **Hub → Plugins** page, in `rom-hub plugin info`, or on its forge page. Unofficial plugins are welcome to follow it too; nothing here is required to be listed in `catalog/unofficial.json`.

## One card, three places

`rom_hub.plugin_card` builds the card a host shows for a plugin. ROMarr's plugin dashboard and the CLI both read it, so they can never disagree:

| Field | Where it comes from |
|---|---|
| What it does | One plain line per capability (`CAPABILITY_GUIDE`), for each capability in `manifest.toml` |
| Settings and their help | `[config]` in `manifest.toml`, with the help text taken from the README's **Settings** table |
| What's new | The bullets under the README's `## What's new in X.Y.Z` heading for the installed version |
| Update available | The installed version compared with the version the catalogue lists |
| Network | `[permissions] network` in `manifest.toml`, exactly what the broker enforces |
| Docs | The plugin's repository, https only |

A secret setting shows only whether it is set, never its value.

```console
$ rom-hub plugin info aminet
Aminet (Amiga) (aminet) 0.3.0, enabled
  Searches all 85,453 Aminet packages and browses the 5,737 on its fourteen game shelves, then imports the archive directly.

What's new in 0.3.0:
  - Sort order: results can be ordered by newest, oldest, most downloaded or name instead of Aminet's own order. Setting: sort.
  ...

What it does:
  search: Finds games
  ...

Settings:
  sort (str) = "relevance"
    Result order: relevance (Aminet's own order), newest, oldest, downloads or name.
  ...

Connects to: aminet.net
Documentation: https://git.romarr.app/romarr/rom-hub-aminet
```

A plugin the catalogue lists but you have not installed gets the same card, built from the catalogue entry.

`rom-hub plugin info <slug> --json` prints the same card as JSON for scripts and other hosts.

## The README shape

Start from [PLUGIN-README-TEMPLATE.md](PLUGIN-README-TEMPLATE.md). The sections every official README has, in this order:

1. **What's new in X.Y.Z**: the bullets for this release. The card reads them, so keep one bullet per change.
2. **What it does**: a row per capability, saying where you use it in ROMarr and on the CLI.
3. **Install**: ROMarr first, then `rom-hub plugin install <slug>` and the forge line pinned to the release tag.
4. **Settings**: one row per key in `[config]`, in the form `` | `key` | type | default | meaning | ``. The **meaning** column is the help text ROMarr shows under the setting.
5. **How to use it**: real commands and clicks, no invented flags.
6. **Network access**: every host in the manifest, and why.
7. **Troubleshooting**: symptom, cause, fix.
8. **Development**: how to run the offline tests and the lint.

## Checking a plugin: `rom-hub plugin lint`

```console
$ rom-hub plugin lint ~/src/rom-hub-aminet --catalogue-version 0.2.0
ok
```

It fails (exit code 1) when:

- a README section above is missing,
- a `[config]` key has no row in the Settings table,
- `CHANGELOG.md` has no entry for the manifest version,
- the README has no forge install line for the plugin,
- there are no tests,
- the version is not newer than the one the catalogue lists (with `--catalogue-version`),
- the code uses something that cannot work on every platform ROM Hub runs plugins on (see below).

`--json` prints the problems and notes as JSON.

## Portability

Plugins run on Linux, Windows and macOS hosts, and the same code has to work on all three. The lint refuses:

- `subprocess`, `socket`, `ctypes` and `multiprocessing`: a plugin has no process or socket of its own, and on Linux the sandbox kills it for trying,
- `winreg`, `msvcrt` and `_winapi`, which exist only on Windows,
- `fcntl`, `pwd`, `grp`, `resource`, `termios`, `pty` and `tty` unless the import is guarded, because they do not exist on Windows.

It notes, but does not fail, `urllib.request`, `http.client`, `requests`, `httpx` and `aiohttp`: the broker blocks them inside ROM Hub, so they are fine only as a fallback for running the module outside it. Every network call a plugin makes should go through `ctx.http`.

Android is different: its embedded Python cannot start a second interpreter, so ROM Hub runs each plugin on a thread inside the app and swaps that plugin's own modules in for each call. Calls into plugins there run one at a time, app-wide, and a plugin that hangs holds up the others until the app restarts, so every network call needs a timeout and no loop may wait forever. There is no confinement, so the host refuses an in-process plugin unless unconfined plugins are allowed, as on Windows and macOS. `python scripts/check_catalog_plugins.py --android` checks the whole catalogue this way on Linux, and `ROM_HUB_IN_PROCESS=1` runs one plugin's host the same way.

## Tests

Each official plugin keeps its tests offline: a fake `ctx.http` answers every request from recorded fixtures, so the tests run anywhere, never depend on the source being up, and never send a request to it. Its `.github/workflows/plugin-tests.yml` runs them on Linux, Windows and macOS, then runs `rom-hub plugin lint`.

```bash
PYTHONPATH=/path/to/rom-hub/src python -m pytest -q
rom-hub plugin lint .
```
