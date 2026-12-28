#!/usr/bin/env python3
"""Print the LedFx to build for a major version, such as `ledfx_version.py 3`.

That is its newest finished release on PyPI. While there is none yet, it is the
newest candidate: 3.0.0rc2 until 3.0.0 is out, and no 3.1.0rc1 after that.
"""
import json
import re
import sys
import urllib.request

URL = "https://pypi.org/pypi/ledfx/json"
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?")
FINAL = "z"  # sorts after a, b and rc: 3.0.0 is newer than 3.0.0rc9


def key(version):
    """Sortable form of a version, or None for one we do not build (.dev, .post)."""
    match = VERSION.fullmatch(version)
    if not match:
        return None
    major, minor, patch, stage, number = match.groups()
    return int(major), int(minor), int(patch), stage or FINAL, int(number or 0)


def newest(releases, major):
    """Pick from PyPI's `releases`, leaving out versions that were withdrawn."""
    usable = [
        version for version, files in releases.items()
        if key(version) and key(version)[0] == major
        and any(not file.get("yanked") for file in files)
    ]
    if not usable:
        raise SystemExit("no LedFx %d on PyPI" % major)
    finished = [version for version in usable if key(version)[3] == FINAL]
    return max(finished or usable, key=key)


if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=30) as response:
        print(newest(json.load(response)["releases"], int(sys.argv[1])))
