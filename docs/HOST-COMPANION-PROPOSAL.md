# Host companion protocol proposal (not an install route)

This prototype defines a separate inert descriptor. It is deliberately not a ROM Plug-in Protocol manifest or an entry in an official or community catalog. Older versions will not show an install button. No descriptor is distributed by this patch.

A future ROMarr consumer must obtain the exact descriptor via the existing reviewed first-party release/package path (or an explicitly approved pinned artifact), not trust a matching name, third-party catalog or a checksum supplied by that catalog itself. Require independently verified provenance and a supported ROMarr host-contract handshake before showing registration; unsupported releases must show unavailable. No new signature or custom trust root is introduced by the parser.

The only approved identifier is romm-on-demand, governed by client contract epoch 1. An exact first-party allowlist maps it to a native ROMarr capability; it cannot supply executable names, paths, URLs, settings, secrets or grants. The host independently verifies native ABI, configuration and readiness. Explicit user activation may register only an affordance; launch remains a separately authorized local-host action on an exact user-selected file. Registration does not install binaries or invoke any worker, and the descriptor itself has no application authority.


## Reviewed data artifact and coordinated release

The first-party package includes one fixed-size, deterministic JSON resource in rom_hub/host_companions. It is not in the runnable catalog because no ordinary RPP worker can install or execute it. From the exact reviewed ROM Hub package/source, use python -m rom_hub.export_host_companion <existing-stage-dir> to export exact canonical bytes and SHA-256. Export never overwrites. Check identity against the reviewed ROM Hub commit and the authenticated package/release source; the export checksum alone authenticates no publisher. No signature is introduced by this change.

Recommended sequence: review this ROM Hub change and verify a release wheel contains the exact resource; publish only the impacted ROM Hub release using its authorized release path and record exact immutable release/commit/bytes. Independently review those bytes for ROMarr; in a separate ROMarr change bundle the descriptor at its fixed package path, compile the approved digest, and pin the compatible ROM Hub validator. Verify the actual installed ROMarr owner flow before updating only impacted ROMarr packages, and keep launch authorization in ROMarr. Do not target a development fixture, auto-enable installations, or advertise this as an ordinary catalog plugin on old clients. Until that sequence is authorized and completed, there is zero automatic installation or public availability.

Native engine: joonboi's MIT-licensed RomM-On-Demand (https://github.com/joonboi/RomM-On-Demand). Nothing in this artifact ships or starts it.
