#!/usr/bin/env python3
"""Print the newest LedFx on PyPI: `candidate`, or the newest release of a major.

    ledfx_version.py candidate   newest of all, release candidates included
    ledfx_version.py 2           newest finished 2.x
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


def newest(releases, want):
    """Pick from PyPI's `releases`, leaving out versions that were withdrawn."""
    usable = [
        version for version, files in releases.items()
        if key(version) and any(not file.get("yanked") for file in files)
    ]
    if want != "candidate":
        usable = [v for v in usable if key(v)[0] == int(want) and key(v)[3] == FINAL]
    if not usable:
        raise SystemExit("no LedFx on PyPI for %r" % want)
    return max(usable, key=key)


if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=30) as response:
        print(newest(json.load(response)["releases"], sys.argv[1]))
