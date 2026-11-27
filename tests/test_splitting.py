import pandas as pd

from core.files import ROWS_PER_FILE, split_dataset
from core.splitting import split_frame, without_helpers


def test_mixed_rows_go_to_both_sides():
    frame = pd.DataFrame({"_row_id": [0, 1, 2], "value": [1, 2, 3]})
    good, bad = split_frame(frame, [1], schema_failure=False)
    assert good["_row_id"].tolist() == [0, 2]
    assert bad["_row_id"].tolist() == [1]


def test_schema_failure_sends_every_row_to_bad():
    frame = pd.DataFrame({"_row_id": [0, 1], "value": [1, 2]})
    good, bad = split_frame(frame, [], schema_failure=True)
    assert len(good) == 0
    assert len(bad) == 2


def test_all_invalid_rows_go_to_bad():
    frame = pd.DataFrame({"_row_id": [0, 1], "value": [1, 2]})
    good, bad = split_frame(frame, [0, 1], schema_failure=False)
    assert len(good) == 0
    assert len(bad) == 2


def test_helpers_are_removed_before_saving():
    frame = pd.DataFrame({"_row_id": [0], "age_as_text": ["20"], "age_at_enrollment": [20]})
    saved = without_helpers(frame)
    assert list(saved.columns) == ["age_at_enrollment"]


def test_split_dataset_writes_exact_ten_row_files(tmp_path):
    frame = pd.DataFrame({"value": range(25)})
    written = split_dataset(frame, tmp_path, n_files=2)
    assert len(written) == 2
    for path in written:
        assert len(pd.read_csv(path)) == ROWS_PER_FILE
