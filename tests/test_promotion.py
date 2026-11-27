from core.promotion import promotion_decision


def test_first_model_is_promoted_when_it_is_fast_enough():
    decision = promotion_decision(0.6, None, 12.0, 500)
    assert decision["promote"] is True


def test_matching_f1_is_enough():
    decision = promotion_decision(0.61, 0.61, 20.0, 500)
    assert decision["promote"] is True


def test_lower_f1_is_rejected():
    decision = promotion_decision(0.4, 0.6, 20.0, 500)
    assert decision["promote"] is False
    assert "F1" in decision["reason"]


def test_slow_model_is_rejected():
    decision = promotion_decision(0.9, 0.6, 800.0, 500)
    assert decision["promote"] is False
    assert "inference time" in decision["reason"]
