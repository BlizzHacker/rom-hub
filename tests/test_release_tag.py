import runpy
from pathlib import Path

import pytest


release_channel = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "check_release_tag.py")
)["release_channel"]


@pytest.mark.parametrize(("tag", "version", "channel"), [
    ("v0.1.0", "0.1.0", "stable"),
    ("v0.1.0-alpha.2", "0.1.0a2", "prerelease"),
    ("v0.1.0-beta.3", "0.1.0b3", "prerelease"),
    ("v0.1.0-rc.1", "0.1.0rc1", "prerelease"),
])
def test_matches_tag(tag, version, channel):
    assert release_channel(tag, version, version) == channel


@pytest.mark.parametrize(("tag", "version", "wheel"), [
    ("v0.1.0", "0.1.0rc1", "0.1.0rc1"),
    ("v0.1.0-rc.2", "0.1.0rc1", "0.1.0rc1"),
    ("v0.1.0-rc.1", "0.1.0rc1", "0.1.0"),
    ("v0.1.0rc1", "0.1.0rc1", "0.1.0rc1"),
    ("v0.1.0-rc.01", "0.1.0rc1", "0.1.0rc1"),
])
def test_rejects_wrong_or_noncanonical_tag(tag, version, wheel):
    with pytest.raises(SystemExit):
        release_channel(tag, version, wheel)
