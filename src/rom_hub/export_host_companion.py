"""Export only the reviewed ROM Hub host companion declaration; no network."""
import argparse
import hashlib
from importlib.resources import files
from pathlib import Path

from rom_hub.host_companion import Adapter, parse_host_companion

NAME = "romm-on-demand.host-companion.json"


def artifact_bytes() -> bytes:
    blob = files("rom_hub").joinpath("host_companions", NAME).read_bytes()
    entry = parse_host_companion(blob)
    if (entry.adapter is not Adapter.ROMM_ON_DEMAND
            or not entry.compatible_with(client_id="romarr", client_contract=1)):
        raise ValueError("Unexpected packaged companion identity")
    return blob


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Existing private staging directory")
    args = parser.parse_args()
    target = args.destination / NAME
    blob = artifact_bytes()
    with target.open("xb") as out:
        out.write(blob)
    print(f"{hashlib.sha256(blob).hexdigest()}  {NAME}")


if __name__ == "__main__":
    main()
