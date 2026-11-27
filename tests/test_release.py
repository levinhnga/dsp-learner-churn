import pytest

from core.release import next_version


def test_first_release():
    assert next_version(None, ["chore: initial project"]) == "v1.0.0"


def test_feature_bumps_minor():
    assert next_version("v1.2.3", ["feat: add training dag", "fix: typo"]) == "v1.3.0"


def test_fix_bumps_patch():
    assert next_version("v1.2.3", ["fix: null learner id"]) == "v1.2.4"


def test_breaking_marker_bumps_major():
    assert next_version("v1.2.3", ["feat!: change the predict payload"]) == "v2.0.0"
    assert next_version("v1.2.3", ["fix: something\n\nBREAKING CHANGE: drop column"]) == "v2.0.0"


def test_invalid_tag():
    with pytest.raises(ValueError):
        next_version("1.0", ["fix: x"])
