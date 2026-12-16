import ast
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rom_hub.host_companion import Adapter, CompanionError, parse_host_companion


VALID = {"schema_version": 1, "adapter": "romm-on-demand", "minimum_client_contract": 1}


def test_reviewed_adapter_and_exact_host_handshake():
    companion = parse_host_companion(json.dumps(VALID).encode())
    assert companion.adapter is Adapter.ROMM_ON_DEMAND
    assert companion.compatible_with(client_id="romarr", client_contract=1)
    for client, contract in [("rom-hub", 1), ("romarr", 0), ("romarr", 2), ("romarr", True)]:
        assert not companion.compatible_with(client_id=client, client_contract=contract)


@pytest.mark.parametrize("key,value", [
    ("schema_version", 2), ("schema_version", True),
    ("minimum_client_contract", 2), ("minimum_client_contract", True),
    ("adapter", "other-adapter"), ("adapter", ["romm-on-demand"]),
    ("url", "https://example.invalid"), ("command", "none"), ("path", "local"),
    ("credentials", {}), ("settings", {}), ("network", []), ("token", "none"),
])
def test_no_unreviewed_fields_or_versions(key, value):
    with pytest.raises(CompanionError):
        parse_host_companion(json.dumps({**VALID, key: value}).encode())


@pytest.mark.parametrize("payload", [b"", b"x" * 1025, b"\xff", b"[]",
    b'{"schema_version":1,"schema_version":1,"adapter":"romm-on-demand","minimum_client_contract":1}'])
def test_invalid_encoding_size_shape_and_duplicate_fields(payload):
    with pytest.raises(CompanionError):
        parse_host_companion(payload)


def test_packaged_first_party_companion_is_reproducible_and_separate():
    import hashlib
    from importlib.resources import files
    from rom_hub.export_host_companion import NAME, artifact_bytes

    blob = artifact_bytes()
    assert blob == b'{"adapter":"romm-on-demand","minimum_client_contract":1,"schema_version":1}\n'
    assert hashlib.sha256(blob).digest() == hashlib.sha256(artifact_bytes()).digest()
    assert NAME not in files("rom_hub").joinpath("catalog", "plugins.json").read_text(encoding="utf-8")
