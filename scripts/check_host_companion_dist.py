"""Check the fixed first-party data declaration in both staged distributions."""

import argparse
import base64
import csv
from hashlib import sha256
from pathlib import Path
import tarfile
from zipfile import ZipFile

RESOURCE = "rom_hub/host_companions/romm-on-demand.host-companion.json"
DIGEST = "08104389ac8e4d231831d4b1d7c0a078058565f796d47db8f602c30f0bf72a5c"
SIZE = 76


def check_descriptor(data: bytes) -> None:
    if len(data) != SIZE or sha256(data).hexdigest() != DIGEST:
        raise ValueError("invalid companion resource bytes")


def verify(wheel: Path, sdist: Path) -> None:
    with ZipFile(wheel) as archive:
        entries = archive.namelist()
        records = [name for name in entries if name.endswith(".dist-info/RECORD")]
        if entries.count(RESOURCE) != 1 or len(records) != 1:
            raise ValueError("missing or duplicate wheel resource/RECORD")
        wheel_content = archive.read(RESOURCE)
        check_descriptor(wheel_content)
        rows = csv.reader(archive.read(records[0]).decode("utf-8").splitlines())
        member_rows = [row for row in rows if row and row[0] == RESOURCE]
        record_hash = base64.urlsafe_b64encode(sha256(wheel_content).digest()).rstrip(b"=").decode("ascii")
        if member_rows != [[RESOURCE, f"sha256={record_hash}", str(SIZE)]]:
            raise ValueError("incorrect wheel RECORD size or checksum")

    with tarfile.open(sdist, "r:gz") as archive:
        matches = [member for member in archive if member.name.partition("/")[2] == f"src/{RESOURCE}"]
        if len(matches) != 1 or not matches[0].isreg() or matches[0].size != SIZE:
            raise ValueError("missing or duplicate sdist resource")
        with archive.extractfile(matches[0]) as member:
            check_descriptor(member.read(SIZE + 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("sdist", type=Path)
    args = parser.parse_args()
    verify(args.wheel, args.sdist)
    print(f"{DIGEST}  {RESOURCE}")
