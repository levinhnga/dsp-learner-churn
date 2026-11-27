from core.stats import aggregate_error_counts


def test_counts_are_summed_by_category_and_type():
    rows = [
        {"category": "completeness", "error_type": "null_customer_id", "count": 2},
        {"category": "completeness", "error_type": "null_customer_id", "count": 3},
        {"category": "validity", "error_type": "age_out_of_range", "count": 1},
    ]
    assert aggregate_error_counts(rows) == [
        {"category": "completeness", "error_type": "null_customer_id", "count": 5},
        {"category": "validity", "error_type": "age_out_of_range", "count": 1},
    ]
