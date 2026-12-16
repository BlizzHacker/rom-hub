# Host companion protocol proposal (not an install route)

This prototype defines a separate inert descriptor. It is deliberately not a ROM Plug-in Protocol manifest or an entry in an official or community catalog. Older versions will not show an install button. No descriptor is distributed by this patch.

A future ROMarr consumer must obtain the exact descriptor via the existing reviewed first-party release/package path (or an explicitly approved pinned artifact), not trust a matching name, third-party catalog or a checksum supplied by that catalog itself. Require independently verified provenance and a supported ROMarr host-contract handshake before showing registration; unsupported releases must show unavailable. No new signature or custom trust root is introduced by the parser.

The only approved identifier is romm-on-demand, governed by client contract epoch 1. An exact first-party allowlist maps it to a native ROMarr capability; it cannot supply executable names, paths, URLs, settings, secrets or grants. The host independently verifies native ABI, configuration and readiness. Explicit user activation may register only an affordance; launch remains a separately authorized local-host action on an exact user-selected file. Registration does not install binaries or invoke any worker, and the descriptor itself has no application authority.
