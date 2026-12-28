"""Which LedFx goes into which image."""
import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location(
    "ledfx_version", os.path.join(ROOT, ".github", "scripts", "ledfx_version.py"))
ledfx_version = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ledfx_version)

FILE = [{"yanked": False}]


def releases(*versions):
    return {version: FILE for version in versions}


def test_a_candidate_is_used_until_there_is_a_release():
    assert ledfx_version.newest(releases("2.2.1", "3.0.0rc1"), 3) == "3.0.0rc1"


def test_candidates_are_compared_as_numbers():
    found = releases("3.0.0rc2", "3.0.0rc10", "3.0.0b11")
    assert ledfx_version.newest(found, 3) == "3.0.0rc10"


def test_the_finished_version_follows_its_candidates():
    assert ledfx_version.newest(releases("3.0.0rc10", "3.0.0"), 3) == "3.0.0"


def test_later_candidates_do_not_replace_a_release():
    assert ledfx_version.newest(releases("3.0.0", "3.1.0rc1"), 3) == "3.0.0"


def test_a_major_never_gets_another_one():
    found = releases("2.2.1", "2.10.0", "2.11.0rc1", "3.0.0")
    assert ledfx_version.newest(found, 2) == "2.10.0"


def test_withdrawn_and_empty_releases_are_left_out():
    found = {"2.2.1": FILE, "2.2.2": [{"yanked": True}], "2.2.3": []}
    assert ledfx_version.newest(found, 2) == "2.2.1"


def test_nothing_to_build_is_an_error():
    with pytest.raises(SystemExit):
        ledfx_version.newest(releases("2.2.1"), 3)
