# {Plugin name} plugin for ROM Hub

<table><tr><td>

**Part of [Cartridge](https://github.com/BlizzHacker/rom-hub/blob/master/BRAND.md) by MoveWeight** — a self-hosted retro-gaming ecosystem. Run the whole stack, not just this piece:

```
MoveWeight
└── Cartridge                                  play + acquire your library
    ├── ROMarr  ─────────────  request a game, it finds / grabs / files it
    │   └── ROM Hub + plugins   backend-agnostic sources (RomM/Gaseous/Retrom)
    └── Apps                    Desktop · Xbox · Roku · Stream server
```

**Acquire:** [ROMarr](https://github.com/BlizzHacker/romarr) · [ROM Hub](https://github.com/BlizzHacker/rom-hub) — **Play:** [Desktop](https://github.com/BlizzHacker/RommForDesktop) · [Xbox](https://github.com/BlizzHacker/RommForXbox) · [Roku](https://github.com/BlizzHacker/RommForRoku) · [Stream](https://github.com/BlizzHacker/RommStreamServer)

<sub>Unofficial; not affiliated with or endorsed by RomM, Gaseous or Retrom.</sub>

</td></tr></table>

{One or two plain sentences: what this plugin finds or adds, from which source, and who it is for. No hype.}

**[What's new](#whats-new-in-xyz)** · **[Install](#install)** · **[Settings](#settings)** · **[How to use it](#how-to-use-it)** · **[Troubleshooting](#troubleshooting)** · **[ROM Hub](https://github.com/BlizzHacker/rom-hub)** · **[ROMarr](https://github.com/BlizzHacker/romarr)** · **[Discord](https://discord.gg/ywNFceuAd)**

## What's new in X.Y.Z

- **{Feature in a few words}:** {what it gets the user, one sentence}. Setting: `{key}` (if any).
- {one bullet per new feature, 2 to 10 of them}

Earlier changes are in [CHANGELOG.md](CHANGELOG.md).

## What it does

| Capability | Where you use it | What it does |
|---|---|---|
| `search` | ROMarr: Interactive Search, Wanted, the plugin's Try it box · CLI: `rom-hub search "<title>"` (searches every enabled plugin; disable others to see this one alone) | {…} |
| `importer` | ROMarr: Grab on a result · CLI: `rom-hub import {slug} <id>` | {…} |
| {one row per capability in manifest.toml} | | |

## Install

**In ROMarr:** open **Hub → Plugins**, find **{Plugin name}** and select **Install**. Its settings, a Try it box and this README open from **Open** on its card.

**From the command line:**

    rom-hub plugin install {slug}
    # or pin this release from the official forge:
    rom-hub plugin install https://git.romarr.app/romarr/rom-hub-{slug} --ref vX.Y.Z

Then `rom-hub plugin info {slug}` shows the same card ROMarr shows: what it does, every setting with its meaning, and what changed in this version.

## Settings

Every key below appears in ROMarr's settings form for this plugin, and the **Meaning** column is the help text shown under it, so keep the table in this exact shape.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `{key}` | `{str/int/bool/list[str]/secret}` | `{default}` | {plain-language meaning; say what changes when you set it} |

Set one from the CLI with `rom-hub plugin config {slug} --set key=value`; a secret with `rom-hub plugin secret set {slug} <key>`.

## How to use it

{Short worked examples, ROMarr first then CLI. Real commands only.}

## Network access

This plugin can reach only the hosts in its manifest; ROM Hub's broker refuses everything else.

| Host | Why |
|---|---|
| `{host}` | {why} |

## Troubleshooting

- **{Symptom}:** {cause and fix}.

## Terms and sources

{Why the material is legitimate to fetch; the source's own terms. Keep any existing text.}

## Development

    git clone https://git.romarr.app/romarr/rom-hub-{slug}
    cd rom-hub-{slug}
    PYTHONPATH=/path/to/rom-hub/src python -m pytest -q
    rom-hub plugin lint .

Tests run offline: every HTTP call goes to a fake `ctx.http`, so they never touch the source.

## Notes for the next person

{Keep the existing deep notes here, unchanged in substance.}

## License and credits

{License from manifest} — see [LICENSE](LICENSE). {Credit the source/project the data comes from.}
