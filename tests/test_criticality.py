from core.criticality import criticality, should_alert


def test_boundaries_on_one_hundred_rows():
    assert criticality(100, 0, False) == "none"
    assert criticality(100, 9, False) == "low"
    assert criticality(100, 10, False) == "medium"
    assert criticality(100, 50, False) == "medium"
    assert criticality(100, 51, False) == "high"


def test_missing_column_is_high_even_with_no_invalid_rows():
    assert criticality(10, 0, True) == "high"


def test_empty_file_is_high():
    assert criticality(0, 0, False) == "high"


def test_alerts_skip_low_and_none():
    assert should_alert("none") is False
    assert should_alert("low") is False
    assert should_alert("medium") is True
    assert should_alert("high") is True
