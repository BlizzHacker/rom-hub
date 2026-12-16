"""Validate that a release's tag, source and wheel versions agree."""
import re
import sys
import tomllib
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile


def release_channel(tag: str, version: str, wheel_version: str) -> str:
    match = re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(alpha|beta|rc)\.(0|[1-9][0-9]*))?", tag)
    if not match:
        raise SystemExit("Invalid ROM Hub release tag")
    major, minor, patch, label, iteration = match.groups()
    expected = ".".join((major, minor, patch))
    if label:
        expected += {"alpha": "a", "beta": "b", "rc": "rc"}[label] + iteration
    if version != expected or wheel_version != expected:
        raise SystemExit("Release tag, pyproject and wheel metadata must match")
    return "prerelease" if label else "stable"


if __name__ == "__main__":
    tag, wheel = sys.argv[1:]
    source_version = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    with ZipFile(wheel) as archive:
        metadata, = (n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
        wheel_version = BytesParser().parsebytes(archive.read(metadata))["Version"]
    print(release_channel(tag, source_version, wheel_version))
