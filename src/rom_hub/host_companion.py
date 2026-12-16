"""Inert descriptor validation; not plugin loading, registration, or authorization.

Only an independently verified first-party client artifact may supply bytes to an
eventual consumer. Parsing untrusted bytes never confers that provenance.
"""
from dataclasses import dataclass
from enum import Enum
import json


class CompanionError(ValueError):
    """Malformed or unsupported host-companion declaration."""


class Adapter(str, Enum):
    ROMM_ON_DEMAND = "romm-on-demand"


@dataclass(frozen=True)
class HostCompanion:
    adapter: Adapter
    minimum_client_contract: int

    def compatible_with(self, *, client_id: str, client_contract: int) -> bool:
        # Contract numbers describe a shared protocol, not an application version.
        # Later epochs must be reviewed explicitly instead of silently inherited.
        return (type(client_id) is str and client_id == "romarr"
                and type(client_contract) is int
                and client_contract == self.minimum_client_contract == 1)


def _unique(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise CompanionError("Duplicate companion key")
        obj[name] = value
    return obj


def parse_host_companion(blob: bytes) -> HostCompanion:
    """Parse bounded data only; no imports, paths, URL opening, or settings changes."""
    if type(blob) is not bytes or not 0 < len(blob) <= 1024:
        raise CompanionError("Invalid companion size")
    try:
        raw = json.loads(blob.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise CompanionError("Invalid companion JSON") from error
    if type(raw) is not dict or set(raw) != {"schema_version", "adapter", "minimum_client_contract"}:
        raise CompanionError("Unknown companion fields")
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 1:
        raise CompanionError("Unsupported companion schema")
    if type(raw["minimum_client_contract"]) is not int or raw["minimum_client_contract"] != 1:
        raise CompanionError("Unsupported client contract")
    if type(raw["adapter"]) is not str:
        raise CompanionError("Invalid adapter ID")
    try:
        adapter = Adapter(raw["adapter"])
    except ValueError as error:
        raise CompanionError("Unreviewed adapter") from error
    return HostCompanion(adapter, raw["minimum_client_contract"])
